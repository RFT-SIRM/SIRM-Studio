"""Command-line entry point for the local SIRM-Studio service."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from sirm_studio.config import ConfigurationError, Settings
from sirm_studio.gateway import CoreClient, StudioGateway
from sirm_studio.keys import create_key_bundle
from sirm_studio.security import SecurityMaterial
from sirm_studio.server import serve


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sirm-studio")
    subparsers = parser.add_subparsers(dest="command")

    serve_parser = subparsers.add_parser("serve", help="start the loopback Studio service")
    serve_parser.add_argument("--host", default=None)
    serve_parser.add_argument("--port", type=int, default=None)
    serve_parser.add_argument("--core-url", default=None)

    keys_parser = subparsers.add_parser(
        "keys", help="manage local demonstration/deployment keys"
    )
    keys_subparsers = keys_parser.add_subparsers(dest="keys_command", required=True)
    create_parser = keys_subparsers.add_parser(
        "create", help="create a new ML-KEM / ML-DSA key bundle"
    )
    create_parser.add_argument("--output-dir", type=Path, required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command or "serve"

    if command == "keys":
        try:
            paths = create_key_bundle(args.output_dir)
        except FileExistsError:
            parser.error("output directory already exists; choose a new empty path")
        except (OSError, ValueError) as exc:
            parser.error(f"key generation failed: {exc}")
        print("Key bundle created. Keep both private seed files outside version control.")
        for name, path in paths.items():
            print(f"{name}: {path}")
        print(
            "Configure SIRM_STUDIO_SIGNING_SEED_FILE and "
            "SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE."
        )
        return 0

    try:
        settings = Settings.from_env()
        if args.command == "serve":
            settings = replace(
                settings,
                host=args.host if args.host is not None else settings.host,
                port=args.port if args.port is not None else settings.port,
                core_url=(
                    args.core_url.rstrip("/")
                    if args.core_url is not None
                    else settings.core_url
                ),
            )
            settings.validate()
        security = SecurityMaterial.from_settings(settings)
        gateway = StudioGateway(
            core=CoreClient(settings.core_url, settings.timeout_seconds),
            security=security,
        )
        serve(gateway, host=settings.host, port=settings.port)
    except (ConfigurationError, OSError, ValueError) as exc:
        print(f"SIRM-Studio configuration error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
