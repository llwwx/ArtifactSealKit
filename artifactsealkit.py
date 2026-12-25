"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ArtifactSealKit"
TAGLINE = "Verify portable experiment manifests against real files."


def analyze(data, base_dir):
    import re

    files = data["files"]
    if not isinstance(files, dict) or not files:
        raise ValueError("files must be a nonempty mapping")
    base = base_dir.resolve()
    failures = []
    matched = 0
    for k, v in sorted(files.items()):
        if (
            not isinstance(k, str)
            or not k
            or "\\" in k
            or ":" in k
            or any(x in ("", ".", "..") for x in k.split("/"))
            or not isinstance(v, str)
            or not re.fullmatch("[0-9a-fA-F]{64}", v)
        ):
            raise ValueError("unsafe path or invalid digest")
        path = (base / k).resolve()
        if not path.is_relative_to(base):
            raise ValueError("path escapes manifest directory")
        if not path.is_file():
            failures.append({"path": k, "reason": "missing"})
            continue
        h = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        if h.hexdigest() != v.lower():
            failures.append({"path": k, "reason": "digest_mismatch", "actual": h.hexdigest()})
        else:
            matched += 1
    return report(
        not failures,
        {"declared": len(files), "matched": matched, "failed": len(failures)},
        {"failures": failures},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
