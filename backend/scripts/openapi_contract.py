"""Export and verify the committed FastAPI OpenAPI contract.

Run from the backend directory:
    python scripts/openapi_contract.py --write
    python scripts/openapi_contract.py --check
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from app.main import app

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = REPOSITORY_ROOT / "docs" / "specs" / "openapi.yaml"


def render_contract() -> str:
    """Render a stable YAML representation of the application OpenAPI schema."""
    schema = app.openapi()

    # The contract is environment-independent: deployment-specific server URLs
    # belong in runtime configuration, not in a committed API schema.
    if schema.get("servers"):
        raise ValueError(
            "OpenAPI schema contains server URLs. Remove environment-specific "
            "servers before exporting the committed contract."
        )

    rendered = yaml.safe_dump(
        schema,
        allow_unicode=True,
        default_flow_style=False,
        sort_keys=True,
        width=100,
    )
    return rendered.rstrip() + "\n"


def write_contract() -> None:
    CONTRACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONTRACT_PATH.write_text(render_contract(), encoding="utf-8")
    print(f"Wrote {CONTRACT_PATH.relative_to(REPOSITORY_ROOT)}")


def check_contract() -> int:
    if not CONTRACT_PATH.is_file():
        print(
            f"Missing committed contract: {CONTRACT_PATH.relative_to(REPOSITORY_ROOT)}",
            file=sys.stderr,
        )
        print("Generate it with: python scripts/openapi_contract.py --write", file=sys.stderr)
        return 1

    expected = render_contract()
    actual = CONTRACT_PATH.read_text(encoding="utf-8")
    if actual != expected:
        print(
            "OpenAPI contract is stale. Regenerate it with "
            "'python scripts/openapi_contract.py --write' and commit the result.",
            file=sys.stderr,
        )
        return 1

    print("Committed OpenAPI contract matches the FastAPI application.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the generated contract")
    mode.add_argument("--check", action="store_true", help="fail if the committed contract is stale")
    args = parser.parse_args()

    if args.write:
        write_contract()
        return 0
    return check_contract()


if __name__ == "__main__":
    raise SystemExit(main())
