"""Verify portable experiment manifests against real files."""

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


def _relative(name):
    if (
        not isinstance(name, str)
        or not name
        or "\\" in name
        or ":" in name
        or any(part in ("", ".", "..") for part in name.split("/"))
    ):
        raise ValueError("unsafe path or invalid digest")
    return name


def _inventory(base, folders):
    """Walk only explicitly scoped artifact directories and reject linked paths."""
    import stat

    if not isinstance(folders, list) or not folders:
        raise ValueError("inventory_dirs must be a nonempty list")
    roots = [_relative(name) for name in folders]
    if len(roots) != len(set(roots)):
        raise ValueError("duplicate inventory directory")
    pending = []
    for name in roots:
        folder = base / name
        if folder.resolve() != folder or not folder.is_dir():
            raise ValueError(f"expected a local directory: {name}")
        pending.append(folder)
    seen = set()
    found = set()
    while pending:
        directory = pending.pop()
        if directory in seen:
            continue
        seen.add(directory)
        for entry in directory.iterdir():
            info = entry.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError(f"linked entry in inventory: {entry.name}")
            if stat.S_ISDIR(info.st_mode):
                pending.append(entry)
            elif stat.S_ISREG(info.st_mode):
                found.add(entry.relative_to(base).as_posix())
            else:
                raise ValueError(f"special entry in inventory: {entry.name}")
    return found


def analyze(data, base_dir):
    import re

    files = data["files"]
    if not isinstance(files, dict) or not files:
        raise ValueError("files must be a nonempty mapping")
    base = base_dir.resolve()
    failures = []
    matched = 0
    inventory = _inventory(base, data["inventory_dirs"]) if "inventory_dirs" in data else None
    for name in files:
        _relative(name)
    for k, v in sorted(files.items()):
        if not isinstance(v, str) or not re.fullmatch("[0-9a-fA-F]{64}", v):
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
    summary = {"declared": len(files), "matched": matched, "failed": len(failures)}
    if inventory is not None:
        extras = sorted(inventory - files.keys())
        summary["undeclared"] = len(extras)
        failures.extend({"path": name, "reason": "undeclared"} for name in extras)
    return report(not failures, summary, {"failures": failures})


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
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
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
