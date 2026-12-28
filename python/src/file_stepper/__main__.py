import argparse
import sys
from pathlib import Path

from behave.runner_util import load_step_modules
from behave.step_registry import registry

from .manifest import (
    MANIFEST_NAME,
    ManifestError,
    build_manifest,
    dump_manifest,
)


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m file_stepper")
    commands = parser.add_subparsers(dest="command", required=True)
    manifest = commands.add_parser(
        "manifest",
        help=f"write {MANIFEST_NAME} next to the files the steps reference",
    )
    manifest.add_argument("steps_dir", type=Path)
    manifest.add_argument(
        "--check",
        action="store_true",
        help="only check that the manifest is up to date",
    )
    args = parser.parse_args()

    load_step_modules([str(args.steps_dir.resolve())])
    try:
        root, content = build_manifest(registry)
    except ManifestError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    path = root / MANIFEST_NAME
    expected = dump_manifest(content)
    if args.check:
        actual = path.read_text(encoding="utf-8") if path.exists() else None
        if actual != expected:
            print(
                f"{path} is outdated, run `python -m file_stepper manifest`",
                file=sys.stderr,
            )
            return 1
        return 0
    path.write_text(expected, encoding="utf-8")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
