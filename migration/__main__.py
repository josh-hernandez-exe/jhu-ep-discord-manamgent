"""Command-line entry point for the migration toolkit."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from .diff import diff_manifests
from .manifest import ManifestError, load_manifest
from .render import render_manifest
from .site import render_site


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m migration",
        description="Validate and render approved migration resource manifests.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    validate_parser = subcommands.add_parser("validate")
    validate_parser.add_argument("manifest")

    render_parser = subcommands.add_parser("render")
    render_parser.add_argument("manifest")
    render_parser.add_argument("--out", required=True)
    render_parser.add_argument(
        "--replace-empty",
        action="store_true",
        help="Remove an existing output directory only after verifying it is empty.",
    )

    site_parser = subcommands.add_parser("site")
    site_parser.add_argument("manifest")
    site_parser.add_argument("--out", required=True)
    site_parser.add_argument("--base-url", required=True)
    site_parser.add_argument(
        "--replace-empty",
        action="store_true",
        help="Remove an existing output directory only after verifying it is empty.",
    )

    diff_parser = subcommands.add_parser("diff")
    diff_parser.add_argument("before")
    diff_parser.add_argument("after")

    args = parser.parse_args()
    try:
        if args.command == "validate":
            manifest = load_manifest(args.manifest)
            print(
                json.dumps(
                    {
                        "valid": True,
                        "entries": len(manifest["entries"]),
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "render":
            output = Path(args.out)
            if args.replace_empty and output.exists() and not any(output.iterdir()):
                shutil.rmtree(output)
            counts = render_manifest(load_manifest(args.manifest), output)
            print(json.dumps(counts, sort_keys=True))
            return 0
        if args.command == "site":
            output = Path(args.out)
            if args.replace_empty and output.exists() and not any(output.iterdir()):
                shutil.rmtree(output)
            pages = render_site(
                load_manifest(args.manifest),
                output,
                base_url=args.base_url,
            )
            print(
                json.dumps(
                    {"approved_pages": len(pages), "base_url": args.base_url},
                    sort_keys=True,
                )
            )
            return 0
        result = diff_manifests(load_manifest(args.before), load_manifest(args.after))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (ManifestError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
