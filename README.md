<div align="center">

<img src="assets/banner.svg" alt="ArtifactSealKit · The manifest contains metrics.csv but the bundle contains one more file" width="100%">

**Verify declared SHA-256 files and catch undeclared leftovers in the folders you plan to ship.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ArtifactSealKit/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Before sending a results folder, answer two questions. **Did the declared files arrive intact?** **Did anything else get in?** A matching checksum answers only the first.

## One minute · Catch an old result in a new bundle

The checksum for [metrics.csv](examples/bundle/metrics.csv) matches. Adding `"inventory_dirs":["bundle"]` also finds [old.csv](examples/bundle/old.csv), left behind by an earlier export.

Run from the checkout with Python 3.11+. No install needed.

```bash
python artifactsealkit.py examples/stale_export.json --json
```

[Input](examples/stale_export.json) · [Full report](examples/stale_export.report.json) · Exit `1` · `details.failures`

```json
[{"path": "bundle/old.csv", "reason": "undeclared"}]
```

Choose nonempty, manifest-relative directories. The recursive inventory includes hidden files, rejects linked and special entries, and lists undeclared files in sorted relative-path order. Overlapping roots count once. Keep the manifest outside these folders. `failed` counts missing or mismatched declarations, `undeclared` counts extras. Either causes review. Omit the list to check declared paths only. Use a stationary directory tree.

<img src="assets/demo.svg" alt="stale_export.json · ArtifactSealKit terminal output and exit 1" width="100%">

## Why ArtifactSealKit?

- A file disappears in transit.
- A copied file contains stale bytes.
- A manifest points outside its directory.

<img src="assets/concept.svg" alt="The manifest contains metrics.csv but the bundle contains one more file" width="100%">

`failed: 0` covers the declared file. `undeclared: 1` points to `bundle/old.csv`. Review the extra export before shipping the folder.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python artifactsealkit.py examples/clean.json
python -m pip install .
artifactsealkit examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
artifactsealkit examples/flagged.json
```

## How it works

Read declared files in blocks and compare their SHA-256 digests. A missing file or mismatched digest counts toward `failed`. With `inventory_dirs`, extra files count separately under `undeclared` and also trigger review.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from artifactsealkit import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["files"]["record.txt"] = "0000000000000000000000000000000000000000000000000000000000000000"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "declared": 1,
  "matched": 0,
  "failed": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
artifactsealkit examples/clean.json --json > report.json
```

## Input and output

The nonempty `files` object maps relative POSIX paths to 64 hexadecimal digits per digest. Paths resolve from the manifest directory. Empty components, `.`, `..`, backslashes and colons are invalid. A link resolving outside the directory is rejected.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `files` | object (1) | object (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `declared` | `1` | `2` |
| `matched` | `1` | `0` |
| `failed` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
artifactsealkit [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The checker reads bytes without executing the files. A matching digest cannot establish who produced a file or whether its scientific conclusions are correct.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
