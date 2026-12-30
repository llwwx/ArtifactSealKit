<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ArtifactSealKit · 清单只声明 metrics.csv，交付目录里还多一个文件" width="100%">

**核对清单中的文件与 SHA-256 摘要，在交付目录中找出未声明的旧文件。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ArtifactSealKit/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

交付结果目录前要回答两个问题。**声明的文件是否完好？有没有夹带其他文件？** 校验和匹配只回答了第一个问题。

## 一分钟上手 · 找出混进新交付包的旧结果

[metrics.csv](examples/bundle/metrics.csv) 的校验值正确。增加 `"inventory_dirs":["bundle"]` 后，还能找到上一次导出遗留的 [old.csv](examples/bundle/old.csv)。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python artifactsealkit.py examples/stale_export.json --json
```

[完整输入](examples/stale_export.json) · [完整报告](examples/stale_export.report.json) · 退出码 `1` · `details.failures`

```json
[{"path": "bundle/old.csv", "reason": "undeclared"}]
```

填写非空目录列表，路径相对清单。递归清点包含隐藏文件，拒绝链接和特殊文件，按相对路径排序列出未声明文件，重叠目录不重复计数。请把清单放在这些目录之外。`failed` 统计缺失或校验不符的声明项，`undeclared` 统计额外文件，任一非零即需复核。省略该列表时只检查声明路径。核验期间请保持目录内容稳定。

<img src="assets/demo.zh-CN.svg" alt="stale_export.json 的终端结果及退出码 1" width="100%">

## 为什么用 ArtifactSealKit

- 拷贝时遗漏文件。
- 旧内容覆盖新文件。
- 清单引用目录外的路径。

<img src="assets/concept.zh-CN.svg" alt="清单只声明 metrics.csv，交付目录里还多一个文件" width="100%">

`failed: 0` 表示声明的文件已通过核对。`undeclared: 1` 指向 `bundle/old.csv`。交付前应确认这个额外导出物是否应当保留。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python artifactsealkit.py examples/clean.json
python -m pip install .
artifactsealkit examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
artifactsealkit examples/flagged.json
```

## 工作原理

分块读取声明的文件并核对 SHA-256 摘要。缺失文件和摘要不符计入 `failed`。设置 `inventory_dirs` 后，多出的文件单列为 `undeclared`，也会触发复核。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "declared": 1,
  "matched": 0,
  "failed": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
artifactsealkit examples/clean.json --json > report.json
```

## 输入与输出

非空对象 `files` 将相对 POSIX 路径映射到 64 位十六进制摘要。路径以清单所在目录为基准，不允许空路径段、`.`、`..`、反斜杠或冒号。指向目录外的链接会被拒绝。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `files` | 对象 (1) | 对象 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `declared` | `1` | `2` |
| `matched` | `1` | `0` |
| `failed` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
artifactsealkit [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

校验只读取字节，不执行文件。摘要相符无法证明文件的作者身份，也无法验证科研结论是否正确。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
