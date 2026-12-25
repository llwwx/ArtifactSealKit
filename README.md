# ArtifactSealKit

**Verify portable experiment manifests against real files.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Results copied between machines may change or disappear. Resolve explicitly declared relative files inside a manifest's directory and compare SHA-256 hashes without executing content.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
artifactsealkit examples/clean.json
artifactsealkit examples/flagged.json --json
```

Or run without installing: `python artifactsealkit.py examples/clean.json`.

## Input contract

files maps safe, relative POSIX-style paths to SHA-256 hex strings. Files resolve relative to the input JSON directory; paths outside that directory and symlinks to external paths are rejected. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from artifactsealkit import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
declared: 1
matched: 1
failed: 0
exit: 0
```
### Flagged fixture

```text
declared: 2
matched: 0
failed: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Integrity only: a matching digest does not authenticate the author or scientific result.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
