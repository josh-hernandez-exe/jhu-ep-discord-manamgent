"""Discord application command entry point."""

from __future__ import annotations

import logging
import re
import sys
from datetime import UTC, date, datetime
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import tasks

from .adapter import DiscordAdapter
from .catalog import (
    PROGRAM_NAMES,
    CatalogError,
    Course,
    autocomplete,
    load_catalog,
    normalize_course_code,
)
from .config import Settings, get_settings, term_archive_target
from .errors import CourseManagerError, ErrorCode
from .lifecycle import CourseSnapshot, preview_term_close
from .storage import CourseRecord, OperationClaim, Storage

log = logging.getLogger("course_manager")
_TERM_PATTERN = re.compile(r"^\d{4}-(?:spring|summer|fall)$")
_MENTION_PATTERN = re.compile(r"(?:@everyone|@here|<@!?\d+>|<@&\d+>)", re.IGNORECASE)
_MANUAL_SOURCE_HOSTS = {"ep.jhu.edu", "e-catalogue.jhu.edu", "engineering.jhu.edu"}


def _visible_link(channel: discord.abc.GuildChannel, member: discord.Member) -> str | None:
    permissions = channel.permissions_for(member)
    if permissions.view_channel and permissions.read_message_history:
        return f"https://discord.com/channels/{channel.guild.id}/{channel.id}"
    return None


def _course_summary(course: Course) -> str:
    return "\n".join(
        [
            f"**{course.code} - {course.title}**",
            f"Program: {course.program}",
            f"Next offered: {course.next_offered}",
            f"Official source: {course.source_url}",
        ]
    )


def _requested_course_title(value: str | None, existing: CourseRecord | None) -> str:
    text = value.strip() if value is not None else ""
    if not text and existing is not None and existing.status == "requested":
        text = existing.title.strip()
    if not text or len(text) > 200 or any(ord(character) < 32 for character in text):
        raise CourseManagerError(
            ErrorCode.CATALOG_INVALID,
            "unlisted courses require an official title of 1-200 characters",
        )
    if _MENTION_PATTERN.search(text):
        raise CourseManagerError(
            ErrorCode.CATALOG_INVALID, "course title must not contain a mention"
        )
    return text


def _operator_reason(value: str) -> str:
    reason = value.strip()
    if not reason or len(reason) > 300 or any(ord(character) < 32 for character in reason):
        raise CourseManagerError(
            ErrorCode.UNSUPPORTED, "reason must contain 1-300 printable characters"
        )
    if _MENTION_PATTERN.search(reason):
        raise CourseManagerError(ErrorCode.UNSUPPORTED, "reason must not contain a mention")
    return reason


def _manual_source_url(value: str) -> str:
    source = value.strip()
    parsed = urlparse(source)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.hostname not in _MANUAL_SOURCE_HOSTS
        or parsed.username
        or parsed.password
        or any(character.isspace() or ord(character) < 32 for character in source)
    ):
        raise CourseManagerError(
            ErrorCode.CATALOG_INVALID,
            "source must be a public HTTPS Johns Hopkins URL without credentials",
        )
    return source


def _is_mod(member: discord.Member, settings: Settings) -> bool:
    allowed = {int(settings.admin_role_id), int(settings.moderator_role_id)}
    return member.guild_permissions.administrator or any(
        role.id in allowed for role in member.roles
    )


class CourseGroup(app_commands.Group):
    def __init__(self, cog: CourseManagerCog) -> None:
        super().__init__(name="course", description="Course information and requests")
        self.cog = cog

    @app_commands.command(name="info", description="Show a course's catalogue and channel status")
    @app_commands.describe(code="Course code")
    async def info(self, interaction: discord.Interaction, code: str) -> None:
        try:
            member, guild = self.cog.require_member(interaction)
            course = self.cog.catalogue_course(code)
            record = await self.cog.storage.get_course(self.cog.settings.guild_id, course.code)
            line = _course_summary(course)
            if record is None or record.channel_id is None:
                line += "\nStatus: no managed course channel yet. Use `/course request`."
            else:
                channel = guild.get_channel(int(record.channel_id))
                line += f"\nStatus: {record.status}"
                if channel is not None:
                    link = _visible_link(channel, member)
                    if link is not None:
                        line += f"\nChannel: {link}"
            await interaction.response.send_message(line, ephemeral=True)
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(name="request", description="Request or refresh demand for a course")
    @app_commands.describe(
        code="Course code",
        title="Official title, required only when the course is not in the public catalogue",
    )
    async def request(
        self, interaction: discord.Interaction, code: str, title: str | None = None
    ) -> None:
        try:
            member, guild = self.cog.require_member(interaction)
            if self.cog.settings.request_channel_required:
                channel = interaction.channel
                channel_id = getattr(channel, "id", None)
                parent_id = getattr(channel, "parent_id", None)
                expected = int(self.cog.settings.course_requests_channel_id)
                if channel_id != expected and parent_id != expected:
                    raise CourseManagerError(
                        ErrorCode.UNSUPPORTED,
                        "run `/course request` in the configured #course-requests forum",
                    )
            await interaction.response.defer(ephemeral=True, thinking=True)
            try:
                canonical = normalize_course_code(code)
            except CatalogError as exc:
                raise CourseManagerError(ErrorCode.CATALOG_INVALID, str(exc)) from exc
            term = await self.cog.storage.current_term(self.cog.settings.guild_id)
            existing = await self.cog.storage.get_course(self.cog.settings.guild_id, canonical)
            if existing is not None and existing.status == "needs_repair":
                raise CourseManagerError(
                    ErrorCode.NEEDS_REPAIR,
                    f"{canonical} has an unresolved operator repair state",
                )
            review = await self.cog.storage.catalog_review(
                self.cog.settings.guild_id, canonical, term
            )
            if review is not None and review.decision == "rejected":
                raise CourseManagerError(
                    ErrorCode.CATALOG_INVALID,
                    f"{canonical} was not approved for {term}: {review.reason}",
                )
            course = self.cog.catalogue.get(canonical)
            unlisted = course is None
            if course is None:
                proposed_title = _requested_course_title(title, existing)
                proposed_program = "Other"
            else:
                proposed_title = course.title
                proposed_program = course.program
            managed_channel: discord.TextChannel | None = None
            if existing is not None and existing.channel_id is not None:
                if unlisted:
                    raise CourseManagerError(
                        ErrorCode.NEEDS_REPAIR,
                        f"{canonical} maps to a channel without an approved catalogue entry",
                    )
                managed_channel = await self.cog.adapter.validate_adoption_channel(
                    guild, int(existing.channel_id), existing.status
                )
                await self.cog.storage.associate_course_term(
                    guild_id=self.cog.settings.guild_id,
                    code=canonical,
                    term=term,
                    actor_id=str(member.id),
                )
                link = (
                    _visible_link(managed_channel, member) if managed_channel is not None else None
                )
                if existing.status == "active":
                    destination = link or "but the channel is not visible to your account"
                    await interaction.followup.send(
                        f"{canonical} is already active: {destination}", ephemeral=True
                    )
                    return
            kind = "restore" if existing and existing.status == "archived" else "new"
            result = await self.cog.storage.record_request(
                guild_id=self.cog.settings.guild_id,
                user_id=str(member.id),
                code=canonical,
                title=proposed_title,
                program=proposed_program,
                term=term,
                daily_limit=self.cog.settings.daily_request_limit,
                kind=kind,
            )
            eligible = await self.cog.eligible_requesters(guild, result.requester_ids)

            if len(eligible) >= self.cog.settings.request_threshold:
                if unlisted:
                    claim = await self.cog.request_manual_review(
                        code=canonical,
                        title=proposed_title,
                        term=term,
                        eligible_count=len(eligible),
                    )
                    state = (
                        "sent for moderator verification"
                        if claim.state == "succeeded"
                        else claim.state
                    )
                    await interaction.followup.send(
                        f"{canonical} - {proposed_title} is {state}. Operation {claim.id}.",
                        ephemeral=True,
                    )
                    return
                assert course is not None
                channel, claim = await self.cog.activate_requested_course(
                    guild=guild,
                    course=course,
                    existing=existing,
                    term=term,
                    kind=kind,
                    actor_id=str(member.id),
                    eligible_count=len(eligible),
                    idempotency_key=f"course-request:{course.code}:{term}:{kind}",
                )
                if not claim.should_send:
                    state = "already completed" if claim.state == "succeeded" else "in progress"
                    await interaction.followup.send(
                        f"Request for {course.code} is {state}. Operation {claim.id}.",
                        ephemeral=True,
                    )
                    return
                assert channel is not None
                await interaction.followup.send(
                    f"{course.code} was automatically {kind}d: "
                    f"https://discord.com/channels/{guild.id}/{channel.id}. "
                    f"Operation {claim.id}.",
                    ephemeral=True,
                )
                return
            if not result.charged:
                await interaction.followup.send(
                    f"Request already recorded for {canonical} in {term}. "
                    f"Distinct eligible requests: {len(eligible)}.",
                    ephemeral=True,
                )
                return
            await interaction.followup.send(
                f"Request recorded for {canonical} in {term}. "
                f"Distinct eligible requests: {len(eligible)} of "
                f"{self.cog.settings.request_threshold}.",
                ephemeral=True,
            )
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(
        name="adopt", description="Register an exact manually created course channel"
    )
    @app_commands.describe(
        code="Course code",
        channel="Existing course channel",
        term="Open term such as 2027-spring",
        reason="Moderation reason",
        status="Current channel state",
    )
    @app_commands.choices(
        status=[
            app_commands.Choice(name="active", value="active"),
            app_commands.Choice(name="archived", value="archived"),
        ]
    )
    async def adopt(
        self,
        interaction: discord.Interaction,
        code: str,
        channel: discord.TextChannel,
        term: str,
        reason: str,
        status: app_commands.Choice[str],
    ) -> None:
        try:
            member, guild = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            reason = _operator_reason(reason)
            if not _TERM_PATTERN.fullmatch(term):
                raise CourseManagerError(
                    ErrorCode.TERM_NOT_OPEN,
                    "term must follow YYYY-spring, YYYY-summer, or YYYY-fall",
                )
            await interaction.response.defer(ephemeral=True, thinking=True)
            course = self.cog.catalogue_course(code)
            current_term = await self.cog.storage.current_term(self.cog.settings.guild_id)
            if term != current_term:
                raise CourseManagerError(
                    ErrorCode.TERM_NOT_OPEN, "adoption must use the current open term"
                )
            adopted_channel = await self.cog.adapter.validate_adoption_channel(
                guild, channel.id, status.value
            )
            record = await self.cog.storage.adopt_course(
                guild_id=self.cog.settings.guild_id,
                code=course.code,
                title=course.title,
                program=course.program,
                channel_id=str(adopted_channel.id),
                term=term,
                actor_id=str(member.id),
                status=status.value,
                reason=reason,
            )
            await interaction.followup.send(
                f"Adopted {record.code} as {status.value} without moving or "
                f"changing <#{adopted_channel.id}>.",
                ephemeral=True,
            )
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)

    @app_commands.command(name="approve", description="Approve a manually verified unlisted course")
    @app_commands.describe(
        code="Requested course code",
        title="Verified official course title",
        reason="Review record; do not include personal information",
        program="Verified primary program, or Other",
        source_url="Public Johns Hopkins source, or the EP course directory",
    )
    async def approve(
        self,
        interaction: discord.Interaction,
        code: str,
        title: str,
        reason: str,
        program: str = "Other",
        source_url: str = "https://ep.jhu.edu/courses/",
    ) -> None:
        try:
            member, guild = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            canonical = normalize_course_code(code)
            title = _requested_course_title(title, None)
            reason = _operator_reason(reason)
            program = program.strip()
            if program not in PROGRAM_NAMES:
                raise CourseManagerError(
                    ErrorCode.CATALOG_INVALID, "program is not a reviewed EP program name"
                )
            source_url = _manual_source_url(source_url)
            await interaction.response.defer(ephemeral=True, thinking=True)
            term = await self.cog.storage.current_term(self.cog.settings.guild_id)
            existing = await self.cog.storage.get_course(self.cog.settings.guild_id, canonical)
            if existing is None or existing.status != "requested":
                raise CourseManagerError(
                    ErrorCode.COURSE_NOT_FOUND,
                    "approval requires a pending unlisted course request",
                )
            review = await self.cog.storage.review_unlisted_course(
                guild_id=self.cog.settings.guild_id,
                code=canonical,
                term=term,
                decision="approved",
                title=title,
                program=program,
                source_url=source_url,
                actor_id=str(member.id),
                reason=reason,
            )
            course = Course(
                code=review.code,
                title=review.title,
                program=review.program,
                source_url=review.source_url,
                verified_on=date.fromisoformat(review.verified_on),
            )
            self.cog.catalogue[course.code] = course
            requester_ids = await self.cog.storage.pending_requester_ids(
                self.cog.settings.guild_id, course.code, term
            )
            eligible = await self.cog.eligible_requesters(guild, requester_ids)
            if len(eligible) < self.cog.settings.request_threshold:
                await interaction.followup.send(
                    f"Approved {course.code} - {course.title}; eligible requests are "
                    f"{len(eligible)} of {self.cog.settings.request_threshold}. "
                    "The bot will act when the threshold is reached.",
                    ephemeral=True,
                )
                return
            channel, claim = await self.cog.activate_requested_course(
                guild=guild,
                course=course,
                existing=existing,
                term=term,
                kind="new",
                actor_id=str(member.id),
                eligible_count=len(eligible),
                idempotency_key=f"manual-approval:{course.code}:{term}",
            )
            if channel is None:
                await interaction.followup.send(
                    f"Approval for {course.code} is already handled. Operation {claim.id}.",
                    ephemeral=True,
                )
                return
            await interaction.followup.send(
                f"Approved and created {course.code}: "
                f"https://discord.com/channels/{guild.id}/{channel.id}. "
                f"Operation {claim.id}.",
                ephemeral=True,
            )
        except (CatalogError, CourseManagerError) as exc:
            error = (
                exc
                if isinstance(exc, CourseManagerError)
                else CourseManagerError(ErrorCode.CATALOG_INVALID, str(exc))
            )
            await self.cog.reply_error(interaction, error)

    @app_commands.command(name="reject", description="Reject one term's unlisted-course demand")
    @app_commands.describe(
        code="Requested course code",
        reason="Review reason shown to members when they retry",
    )
    async def reject(self, interaction: discord.Interaction, code: str, reason: str) -> None:
        try:
            member, _ = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            reason = _operator_reason(reason)
            canonical = normalize_course_code(code)
            await interaction.response.defer(ephemeral=True, thinking=True)
            term = await self.cog.storage.current_term(self.cog.settings.guild_id)
            existing = await self.cog.storage.get_course(self.cog.settings.guild_id, canonical)
            if existing is None or existing.status != "requested":
                raise CourseManagerError(
                    ErrorCode.COURSE_NOT_FOUND,
                    "rejection requires a pending unlisted course request",
                )
            await self.cog.storage.review_unlisted_course(
                guild_id=self.cog.settings.guild_id,
                code=canonical,
                term=term,
                decision="rejected",
                title=existing.title,
                program=existing.program,
                source_url="https://ep.jhu.edu/courses/",
                actor_id=str(member.id),
                reason=reason,
            )
            await interaction.followup.send(
                f"Rejected {canonical} for {term}. Existing pending requests were "
                "closed; a new term can be reviewed separately.",
                ephemeral=True,
            )
        except (CatalogError, CourseManagerError) as exc:
            error = (
                exc
                if isinstance(exc, CourseManagerError)
                else CourseManagerError(ErrorCode.CATALOG_INVALID, str(exc))
            )
            await self.cog.reply_error(interaction, error)

    @app_commands.command(name="policy", description="Set an exceptional course lifecycle policy")
    @app_commands.describe(
        code="Course code",
        policy="Keep active, hold closure, or clear protection",
        reason="Moderation reason",
    )
    @app_commands.choices(
        policy=[
            app_commands.Choice(name="keep active", value="keep-active"),
            app_commands.Choice(name="hold closure", value="hold"),
            app_commands.Choice(name="clear", value="clear"),
        ]
    )
    async def policy(
        self,
        interaction: discord.Interaction,
        code: str,
        policy: app_commands.Choice[str],
        reason: str,
    ) -> None:
        try:
            member, _ = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            reason = _operator_reason(reason)
            await interaction.response.defer(ephemeral=True, thinking=True)
            course = self.cog.catalogue_course(code)
            record = await self.cog.storage.set_course_policy(
                guild_id=self.cog.settings.guild_id,
                code=course.code,
                policy=policy.value,
                actor_id=str(member.id),
                reason=reason,
            )
            await interaction.followup.send(
                f"Course policy for {record.code} is now `{policy.value}`.",
                ephemeral=True,
            )
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)

    @info.autocomplete("code")
    @request.autocomplete("code")
    @adopt.autocomplete("code")
    @policy.autocomplete("code")
    async def code_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        del interaction
        return [
            app_commands.Choice(
                name=f"{course.code} - {course.title}"[:100],
                value=course.code,
            )
            for course in autocomplete(self.cog.catalogue, current)
        ]


class ArchiveGroup(app_commands.Group):
    def __init__(self, cog: CourseManagerCog) -> None:
        super().__init__(name="archive", description="Archive access controls")
        self.cog = cog

    @app_commands.command(name="access", description="Show or hide archived courses")
    @app_commands.describe(enabled="Whether Archive Access should be enabled")
    async def access(self, interaction: discord.Interaction, enabled: bool) -> None:
        try:
            member, _ = self.cog.require_member(interaction)
            await interaction.response.defer(ephemeral=True, thinking=True)
            changed = await self.cog.adapter.toggle_archive_access(member, enabled)
            state = "enabled" if enabled else "disabled"
            suffix = "" if changed else " (already set)"
            await interaction.followup.send(f"Archive Access {state}{suffix}.", ephemeral=True)
        except (CourseManagerError, discord.HTTPException) as exc:
            error = (
                exc
                if isinstance(exc, CourseManagerError)
                else CourseManagerError(ErrorCode.NEEDS_REPAIR, "Discord role update failed")
            )
            await self.cog.reply_error(interaction, error)


class TermGroup(app_commands.Group):
    def __init__(self, cog: CourseManagerCog) -> None:
        super().__init__(name="term", description="Course term administration")
        self.cog = cog

    @app_commands.command(name="set", description="Set the current open term")
    @app_commands.describe(
        name="Term in YYYY-spring, YYYY-summer, or YYYY-fall format",
        end_date="Optional planned archive date; defaults to month end",
    )
    async def set_term(
        self,
        interaction: discord.Interaction,
        name: str,
        end_date: str | None = None,
    ) -> None:
        try:
            member, _ = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            term = name.strip().lower()
            if not _TERM_PATTERN.fullmatch(term):
                raise CourseManagerError(
                    ErrorCode.TERM_NOT_OPEN,
                    "term must follow YYYY-spring, YYYY-summer, or YYYY-fall",
                )
            if end_date is None:
                parsed_end_date = term_archive_target(term)
            else:
                try:
                    parsed_end_date = date.fromisoformat(end_date)
                except ValueError as exc:
                    raise CourseManagerError(
                        ErrorCode.TERM_NOT_OPEN,
                        "end_date must be a real YYYY-MM-DD date",
                    ) from exc
            await interaction.response.defer(ephemeral=True, thinking=True)
            await self.cog.storage.set_current_term(
                self.cog.settings.guild_id, term, parsed_end_date
            )
            await interaction.followup.send(
                f"Current term set to {term}; planned automatic archive target "
                f"{parsed_end_date.isoformat()}. The target can be adjusted.",
                ephemeral=True,
            )
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)


class OpsGroup(app_commands.Group):
    def __init__(self, cog: CourseManagerCog) -> None:
        super().__init__(name="ops", description="Course Manager operations")
        self.cog = cog

    @app_commands.command(name="status", description="Show one durable operation")
    @app_commands.describe(operation_id="Operation UUID")
    async def status(self, interaction: discord.Interaction, operation_id: str) -> None:
        try:
            member, _ = self.cog.require_member(interaction)
            if not _is_mod(member, self.cog.settings):
                raise CourseManagerError(
                    ErrorCode.NOT_AUTHORIZED, "moderator authorization is required"
                )
            self.cog.require_operator_channel(interaction)
            operation = await self.cog.storage.operation(operation_id)
            if operation is None:
                raise CourseManagerError(ErrorCode.NEEDS_REPAIR, "operation was not found")
            detail = (
                f"Operation {operation['id']}\n"
                f"Action: {operation['action']}\n"
                f"Course: {operation['code'] or '-'}\n"
                f"State: {operation['state']}\n"
                f"Updated: {operation['updated_at']}\n"
                f"Next: {operation['detail'] or '-'}"
            )
            await interaction.response.send_message(detail, ephemeral=True)
        except CourseManagerError as exc:
            await self.cog.reply_error(interaction, exc)


class CourseManagerCog:
    def __init__(
        self,
        bot: discord.Client,
        settings: Settings,
        storage: Storage,
        catalogue: dict[str, Course],
    ) -> None:
        self.bot = bot
        self.settings = settings
        self.storage = storage
        self.catalogue = catalogue
        self.adapter = DiscordAdapter(bot, settings)

    def require_operator_channel(self, interaction: discord.Interaction) -> None:
        channel = interaction.channel
        channel_id = getattr(channel, "id", None)
        parent_id = getattr(channel, "parent_id", None)
        expected = int(self.settings.bot_admin_channel_id)
        if channel_id != expected and parent_id != expected:
            raise CourseManagerError(
                ErrorCode.UNSUPPORTED,
                "run this operator command in the configured #bot-admin channel",
            )

    async def eligible_requesters(
        self, guild: discord.Guild, requester_ids: tuple[str, ...]
    ) -> list[int]:
        eligible: list[int] = []
        for user_id in requester_ids:
            try:
                await self.adapter.eligible_member(guild, int(user_id))
            except CourseManagerError:
                continue
            eligible.append(int(user_id))
        return eligible

    async def activate_requested_course(
        self,
        *,
        guild: discord.Guild,
        course: Course,
        existing: CourseRecord | None,
        term: str,
        kind: str,
        actor_id: str,
        eligible_count: int,
        idempotency_key: str,
    ) -> tuple[discord.TextChannel | None, OperationClaim]:
        claim = await self.storage.claim_operation(
            self.settings.guild_id,
            course.code,
            "course.request.fulfill",
            f"{eligible_count} eligible requests in {term}",
            idempotency_key,
        )
        if not claim.should_send:
            return None, claim
        try:
            if kind == "restore" and existing is not None and existing.channel_id:
                channel = await self.adapter.move_course_channel(
                    guild, existing.channel_id, "active", claim.id
                )
            elif kind == "new":
                channel = await self.adapter.create_course_channel(guild, course, claim.id)
            else:
                raise CourseManagerError(
                    ErrorCode.NEEDS_REPAIR,
                    "request state did not match a managed create or restore",
                )
            await self.storage.set_course_state(
                guild_id=self.settings.guild_id,
                code=course.code,
                term=term,
                channel_id=str(channel.id),
                status="active",
                actor_id=actor_id,
                reason=f"automatic {kind} after {eligible_count} eligible requests",
                fulfill_requests=True,
            )
            notice_id = await self.adapter.post_course_lifecycle_notice(
                channel,
                (
                    f"{course.code} is active for {term}. Discuss concepts and "
                    "permitted resources; do not post graded work, exam content, "
                    "or solutions. This channel is persistent across terms."
                ),
            )
        except (CourseManagerError, discord.HTTPException) as exc:
            await self.storage.finish_operation(
                claim.id,
                succeeded=False,
                detail=str(exc),
            )
            await self.operator_alert(
                f"course-request-alert:{claim.id}",
                course.code,
                f"Course request operation needs repair: operation {claim.id}, "
                f"course {course.code}, term {term}. Original request is stored; "
                "verify the channel before retrying.",
            )
            raise CourseManagerError(
                ErrorCode.NOTICE_UNCERTAIN,
                f"request was stored; lifecycle operation {claim.id} needs repair",
            ) from exc
        await self.storage.finish_operation(claim.id, succeeded=True, external_id=notice_id)
        return channel, claim

    async def request_manual_review(
        self,
        *,
        code: str,
        title: str,
        term: str,
        eligible_count: int,
    ) -> OperationClaim:
        claim = await self.storage.claim_operation(
            self.settings.guild_id,
            code,
            "catalog.manual.review",
            f"{eligible_count} eligible requests in {term}",
            f"catalog-review:{code}:{term}",
        )
        if not claim.should_send:
            return claim
        try:
            message_id = await self.adapter.post_operator_message(
                f"Unlisted course reached {eligible_count} eligible requests for "
                f"{term}: {code} - {title}. Verify the official SIS/EP course "
                f"record, then run `/course approve` or `/course reject` here. "
                f"Operation {claim.id}."
            )
        except (CourseManagerError, discord.HTTPException) as exc:
            await self.storage.finish_operation(claim.id, succeeded=False, detail=str(exc))
            raise CourseManagerError(
                ErrorCode.NOTICE_UNCERTAIN,
                f"manual review alert {claim.id} needs repair",
            ) from exc
        await self.storage.finish_operation(claim.id, succeeded=True, external_id=message_id)
        return OperationClaim(claim.id, "succeeded", True)

    async def operator_alert(self, idempotency_key: str, code: str, message: str) -> None:
        """Post each repair alert at most once until Discord state changes."""
        claim = await self.storage.claim_operation(
            self.settings.guild_id,
            code,
            "operator.alert",
            "repair alert",
            idempotency_key,
        )
        if not claim.should_send:
            return
        try:
            external_id = await self.adapter.post_operator_message(message)
        except (CourseManagerError, discord.HTTPException) as exc:
            await self.storage.finish_operation(claim.id, succeeded=False, detail=str(exc))
            log.warning("Repair alert %s needs repair: %s", claim.id, exc)
            return
        await self.storage.finish_operation(claim.id, succeeded=True, external_id=external_id)

    async def process_due_terms(self) -> None:
        """Automatically archive eligible courses at each configured term end."""
        today = datetime.now(UTC).date()
        due_terms = await self.storage.due_terms(self.settings.guild_id, today)
        if not due_terms:
            return
        guild = self.adapter.configured_guild()
        for term in due_terms:
            await self.storage.set_term_state(self.settings.guild_id, term, "closing")
            courses = await self.storage.managed_courses_for_term(self.settings.guild_id, term)
            snapshots = [
                CourseSnapshot(
                    code=course.code,
                    status=course.status,
                    terms=course.terms,
                    kept=course.kept,
                    held=course.held,
                    needs_repair=course.needs_repair,
                )
                for course in courses
            ]
            actions = preview_term_close(term, snapshots)
            by_code = {course.code: course for course in courses}
            complete = True
            for action in actions:
                if action.action == "skip":
                    continue
                if action.action == "block":
                    complete = False
                    await self.operator_alert(
                        f"term-close-blocked:{term}:{action.code}:{action.reason}",
                        action.code,
                        f"Automatic close for {term} is blocked on {action.code}: "
                        f"{action.reason}. No channel was changed.",
                    )
                    continue

                course = by_code[action.code]
                if course.channel_id is None:
                    complete = False
                    await self.operator_alert(
                        f"term-close-blocked:{term}:{course.code}:missing-channel",
                        course.code,
                        f"Automatic archive is blocked for {course.code}: "
                        "the managed channel ID is missing.",
                    )
                    continue
                claim = await self.storage.claim_operation(
                    self.settings.guild_id,
                    course.code,
                    "term.archive",
                    f"automatic archive for {term}",
                    f"term-close:{term}:{course.code}",
                )
                if not claim.should_send:
                    if claim.state != "succeeded":
                        complete = False
                    continue
                try:
                    channel = await self.adapter.move_course_channel(
                        guild,
                        course.channel_id,
                        "archived",
                        claim.id,
                    )
                    await self.storage.set_course_state(
                        guild_id=self.settings.guild_id,
                        code=course.code,
                        term=term,
                        channel_id=str(channel.id),
                        status="archived",
                        actor_id=str(self.bot.user.id if self.bot.user else 0),
                        reason=f"automatic term close for {term}",
                    )
                    notice_id = await self.adapter.post_course_lifecycle_notice(
                        channel,
                        (
                            f"{course.code} was automatically archived for {term}. "
                            "Its ID and history are unchanged. Request the course for "
                            "a new term and the bot will restore this channel."
                        ),
                    )
                    await self.storage.finish_operation(
                        claim.id,
                        succeeded=True,
                        external_id=notice_id,
                    )
                except (CourseManagerError, discord.HTTPException) as exc:
                    await self.storage.finish_operation(
                        claim.id,
                        succeeded=False,
                        detail=str(exc),
                    )
                    complete = False
                    await self.operator_alert(
                        f"term-archive-alert:{claim.id}",
                        course.code,
                        f"Automatic archive needs repair: operation {claim.id}, "
                        f"course {course.code}, term {term}. {exc}",
                    )
            if complete:
                await self.storage.set_term_state(self.settings.guild_id, term, "closed")
                await self.adapter.post_operator_message(
                    f"Automatic term close completed for {term}. "
                    f"{len(actions)} course decisions were processed."
                )

    def require_member(
        self, interaction: discord.Interaction
    ) -> tuple[discord.Member, discord.Guild]:
        guild = interaction.guild
        member = interaction.user
        if guild is None or str(guild.id) != self.settings.guild_id:
            raise CourseManagerError(
                ErrorCode.WRONG_GUILD, "this command is not enabled in this server"
            )
        if not isinstance(member, discord.Member) or member.bot or member.pending:
            raise CourseManagerError(
                ErrorCode.MEMBER_INELIGIBLE,
                "member must be an accepted human user",
            )
        if member.is_timed_out():
            raise CourseManagerError(
                ErrorCode.MEMBER_INELIGIBLE, "timed-out members cannot use this command"
            )
        return member, guild

    def catalogue_course(self, code: str) -> Course:
        try:
            canonical = normalize_course_code(code)
        except CatalogError as exc:
            raise CourseManagerError(ErrorCode.CATALOG_INVALID, str(exc)) from exc
        course = self.catalogue.get(canonical)
        if course is None:
            raise CourseManagerError(
                ErrorCode.CATALOG_INVALID,
                "course is not in the reviewed catalogue; use `course-requests`",
            )
        return course

    async def reply_error(
        self, interaction: discord.Interaction, error: CourseManagerError
    ) -> None:
        message = f"`{error.code}` - {error.message}"
        if interaction.response.is_done():
            await interaction.followup.send(
                message,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        else:
            await interaction.response.send_message(
                message,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )


class CourseManagerBot(discord.Client):
    def __init__(self, settings: Settings) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        super().__init__(intents=intents)
        self.settings = settings
        self.tree = app_commands.CommandTree(self)
        self.storage = Storage(settings.database_path)
        self.catalogue = load_catalog(settings.catalog_path)
        self.course_manager: CourseManagerCog | None = None

    @tasks.loop(hours=24)
    async def retention_task(self) -> None:
        await self.storage.apply_retention()

    @retention_task.before_loop
    async def before_retention_task(self) -> None:
        await self.wait_until_ready()

    @tasks.loop(minutes=15)
    async def lifecycle_task(self) -> None:
        await self.run_lifecycle_once()

    async def run_lifecycle_once(self) -> None:
        if self.course_manager is None:
            return
        try:
            await self.course_manager.process_due_terms()
        except CourseManagerError as exc:
            if exc.code is not ErrorCode.WRONG_GUILD:
                raise
            log.warning(
                "Course lifecycle is waiting for configured guild %s to become available",
                self.settings.guild_id,
            )

    @lifecycle_task.before_loop
    async def before_lifecycle_task(self) -> None:
        await self.wait_until_ready()

    async def setup_hook(self) -> None:
        await self.storage.open()
        await self.storage.apply_retention()
        if self.settings.current_term is not None:
            try:
                persisted_term = await self.storage.current_term(self.settings.guild_id)
            except CourseManagerError as exc:
                if exc.code is not ErrorCode.TERM_NOT_OPEN:
                    raise
                await self.storage.set_current_term(
                    self.settings.guild_id,
                    self.settings.current_term,
                    self.settings.effective_term_end_date,
                )
            else:
                if persisted_term == self.settings.current_term:
                    await self.storage.set_current_term(
                        self.settings.guild_id,
                        persisted_term,
                        self.settings.effective_term_end_date,
                    )
                else:
                    log.warning(
                        "Ignoring configured bootstrap term %s; persisted term is %s",
                        self.settings.current_term,
                        persisted_term,
                    )
        for review in await self.storage.approved_catalog_reviews(self.settings.guild_id):
            self.catalogue[review.code] = Course(
                code=review.code,
                title=review.title,
                program=review.program,
                source_url=review.source_url,
                verified_on=date.fromisoformat(review.verified_on),
            )
        cog = CourseManagerCog(self, self.settings, self.storage, self.catalogue)
        self.course_manager = cog
        self.course_group = CourseGroup(cog)
        self.archive_group = ArchiveGroup(cog)
        self.term_group = TermGroup(cog)
        self.ops_group = OpsGroup(cog)
        self.tree.add_command(self.course_group, guild=discord.Object(int(self.settings.guild_id)))
        self.tree.add_command(self.archive_group, guild=discord.Object(int(self.settings.guild_id)))
        self.tree.add_command(self.term_group, guild=discord.Object(int(self.settings.guild_id)))
        self.tree.add_command(self.ops_group, guild=discord.Object(int(self.settings.guild_id)))
        self.retention_task.start()
        self.lifecycle_task.start()
        log.info("Course Manager ready; command sync is an explicit operator action")

    async def close(self) -> None:
        self.retention_task.cancel()
        self.lifecycle_task.cancel()
        await self.storage.close()
        await super().close()

    async def sync_commands(self) -> None:
        guild = discord.Object(int(self.settings.guild_id))
        commands = await self.tree.sync(guild=guild)
        log.info("Synced %s guild commands", len(commands))


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )
    settings = get_settings()
    if "--check-config" in sys.argv:
        catalogue = load_catalog(settings.catalog_path)
        target = settings.effective_term_end_date
        print(
            "Course Manager config is valid: "
            f"{len(catalogue)} catalogue entries; "
            f"term={settings.current_term or 'unset'}; "
            f"archive_target={target.isoformat() if target else 'unset'}; "
            f"mutations_enabled={str(settings.mutations_enabled).lower()}"
        )
        return
    bot = CourseManagerBot(settings)

    @bot.event
    async def on_ready() -> None:
        assert bot.user is not None
        log.info("Logged in as %s", bot.user.id)
        if "--sync-commands" in sys.argv:
            await bot.sync_commands()

    bot.run(settings.discord_token.get_secret_value())
