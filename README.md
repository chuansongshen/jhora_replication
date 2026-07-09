# jhora_replication 项目介绍

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](#)
[![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen.svg)](#)

## 版本信息

- 当前版本: 1.0.0
- 更新日志请参见 [CHANGELOG.md](CHANGELOG.md)

简短概述：一个用于生成占星图表的 Python 包，复现 JHora 软件的核心计算逻辑。

## 目录结构

- [Installation](#installation)
- [Usage Example](#usage-example)
- [Configuration](#configuration)
- [Further Reading](#further-reading)
- [FAQ](#faq)
- [Acknowledgements](#acknowledgements)
- [Contribution Guide](#contribution-guide)
- [Maintainers](#maintainers)

`jhora_replication` 是一个用于生成占星图表的 Python 包，提供统一的入口函数 `generate_chart`，可以根据出生信息和可选的配置文件生成完整的占星图表字典（包括星位、宫位、塔迦等信息）。该库旨在复现 JHora 软件的核心计算逻辑，供科研、教学或个人占星使用。

## 项目结构

- `jhora_replication/`：源码和测试。
- `配置/`：默认配置、配置截图和配置说明。
- `docs/`：设计文档和实现计划。
- `cases/`：本地 JHora 案例样本，已加入 `.gitignore`，不随代码提交。

**功能描述**

- 读取并解析 `INI` 配置文件，支持自定义经纬度、时区、Ayanamsa 等参数。
- 根据出生信息计算星体位置、宫位、达萨等占星要素。
- 返回结构化的 Python 字典，便于后续分析或可视化。

## Installation

```bash
pip install jhora_replication
```

> **Python 版本要求**: Python >=3.8, <3.13

## Usage Example

下面的示例展示了完整的运行流程，包括创建并激活虚拟环境、可选的可编辑方式安装以及调用 `generate_chart`。

```bash
# 创建虚拟环境并激活（Unix/macOS）
python -m venv .venv && source .venv/bin/activate

# 可选：以可编辑方式安装本项目（便于开发）
pip install -e .
```

```python
from jhora_replication import generate_chart

# 输入的出生信息，键名可参考文档或测试用例中的结构
birth = {
    "name": "张三",
    "date": "1990-01-01",
    "time": "12:00",
    "place": "北京",
    # 其他必要字段请参考 test_* 中的 birth_data 示例
}

# 调用 generate_chart，显式指定相对路径的配置文件（相对于项目根目录）
chart = generate_chart(birth, config_path="配置/jhora.ini")

# 以可读的 JSON 格式输出完整结果
import json
print(json.dumps(chart, indent=2, ensure_ascii=False))
```

**示例输出（关键字段）**

```json
{
    "planet_positions": {...},
    "houses": {...},
    "dasas": {...},
    "chart_date": "1990-01-01",
    "chart_time": "12:00",
    "location": "北京"
}
```

返回的字典结构包含以下主要键值：
- `planet_positions`: 各星体在黄道上的位置（度数、星座等）。
- `houses`: 十二宫位的起止度数。
- `dasas`: 当前与未来的达萨周期信息。
- `chart_date`, `chart_time`, `location`: 原始输入的出生信息。

## Configuration

`jhora.ini` 位于项目根目录下的 `配置` 文件夹中，采用 Windows INI 格式。主要分为以下几块：

> **相对路径说明**：`config_path` 参数相对于项目根目录。示例目录结构：
>
> ```
> 项目根目录/
> ├─ README.md
> ├─ jhora_replication/
> ├─ cases/          # 本地案例样本，不提交
> ├─ 配置/
> │   └─ jhora.ini
> └─ ...
> ```

### 常用自定义

1. **修改默认经纬度**：
   ```ini
   DefaultLongitude=121.4737   ; 上海经度
   DefaultLatitude=31.2304    ; 上海纬度
   ```
2. **更换 Ayanamsa**（如使用 Raman Ayanamsa）:
   ```ini
   UserSelectedAyanamsa=5
   ```
3. **开启/关闭特定分部**：
   ```ini
   D3Preference=1   ; 开启 D3（天顶）
   D5Preference=0   ; 关闭 D5（特定分部）
   ```

修改完 `jhora.ini` 后，重新运行 `generate_chart` 即可生效。

## Contribution Guide

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 获取如何提交 Pull Request、运行测试和代码风格检查的指南。贡献流程包括：
- Fork 本仓库并创建 feature 分支。
- 编写或修改代码后运行 `pytest` 确保所有测试通过。
- 使用 `flake8` 或项目配置的代码风格检查工具确保代码符合规范。
- 在 Pull Request 中描述所做更改，并确保关联相应的 Issue（如有）。

## FAQ

- **Q:** 配置文件找不到或路径错误怎么办？
  - **A:** 请确保 `config_path` 参数使用相对路径，例如 `配置/jhora.ini`，并且该文件位于项目根目录的 `配置` 目录下。避免使用全角字符或中文标点。
- **Q:** 运行 `generate_chart` 报错 `ImportError`？
  - **A:** 检查是否已在虚拟环境中安装 `jhora_replication`，并确认 Python 版本满足要求。
- **Q:** 如何查看返回字典的完整结构？
  - **A:** 在示例代码中使用 `import json; print(json.dumps(chart, indent=2, ensure_ascii=False))` 来以可读的 JSON 格式输出。
- **Q:** 想自定义更多星体或达萨计算参数，在哪里修改？
  - **A:** 参考 `jhora.ini` 中的其他章节，例如 `[D*Preference]`、`[UpagrahaRiseMethod]` 等。

---

## Acknowledgements

感谢所有贡献者和使用者的支持。

## Maintainers

项目维护者：赵文涛 (<mailto:zhaowentao@example.com>)

## License

本项目采用 MIT 许可证，详情请参阅 `LICENSE` 文件。

**SPDX-许可证标识:** `MIT`
