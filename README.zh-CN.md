# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[English](README.md) | 简体中文

`jhora_replication` 是一个 Python 工程，目标是复刻 Jagannatha Hora，也就是 JHora 的核心排盘计算行为。项目提供统一的 `generate_chart` 入口，可以根据出生信息和 JHora 风格配置文件，生成结构化的印度占星排盘数据。

本项目是独立的开源实现，不隶属于 Jagannatha Hora 官方项目，也不代表其官方发布版本。

## 当前与 Jagannatha Hora 的差距

下面的数据基于 2026-07-09 对本地 `cases/` 中 14 份 Jagannatha Hora 文本导出样本的对比。角度单位是度；Dasha 的单位是日历天。

| 指标 | 对比内容 | 与 Jagannatha Hora 的差距 |
| --- | --- | --- |
| 核心星体经度 | Lagna、Sun、Moon、Mars、Mercury、Jupiter、Venus、Saturn、Rahu、Ketu | 最大 `0.006946°`，平均 `0.000605°` |
| Rahu / Ketu | 交点经度 | 最大 `0.006946°`，平均 `0.001869°` |
| Upagraha | Maandi、Gulika、Kaala、Mrityu、Artha Prahara、Yama Ghantaka | 最大 `0.016405°`，平均 `0.005475°` |
| 太阳派生点 | Dhooma、Vyatipata、Parivesha、Indra Chapa、Upaketu | 最大 `0.000125°`，平均 `0.000022°` |
| 特殊 Lagna | Bhava、Hora、Ghati、Sree、Pranapada、Indu、Bhrigu Bindu、Varnada、Kunda | 最大 `0.616307°`，平均 `0.135944°` |
| 日出基准 Lagna | Bhava Lagna、Hora Lagna、Ghati Lagna | 最大 `0.616307°`，平均 `0.336935°` |
| Pranapada Lagna | Pranapada Lagna | 最大 `0.105367°`，平均 `0.056318°` |
| Sphuta | Prana、Deha、Tithi、Yoga、Avayoga、Rahu Tithi、Kshetra、Beeja、TriSphuta | 最大 `0.036545°`，平均 `0.003323°` |
| 星座 / 星宿 / Pada / 九分标签 | 主要星体 | `0` 处不一致 |
| Vimsottari Dasha | 每个样本前 18 行 | 最大 `4` 天，平均 `1.762` 天，顺序 `0` 处不一致，超过 4 天 `0` 行 |
| Ashtottari Dasha | 每个样本前 18 行 | 最大 `4` 天，平均 `1.560` 天，顺序 `0` 处不一致，超过 4 天 `0` 行 |
| Ashtakavarga | Bhinna 行、Bhinna 单元格、Graha Pinda | `0` 处差异 |

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
```

需要 Python 3.10 或更高版本。

## 使用示例

```python
from jhora_replication import generate_chart

birth = {
    "date": "1990-01-01",
    "time": "12:00:00",
    "timezone": 8,
    "lat": 39.9042,
    "lon": 116.4074,
    "altitude": 0,
}

chart = generate_chart(birth, config_path="配置/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
```

## 验证

```bash
python -m pytest jhora_replication/tests
```

与 JHora 的对比测试使用 `cases/` 目录下的本地导出样本。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `jhora_replication/engine.py` | 主要排盘入口 |
| `jhora_replication/config.py` | 运行配置读取 |
| `jhora_replication/jhora_config.py` | JHora INI 配置解析 |
| `jhora_replication/postprocess.py` | 计算结果后处理 |
| `jhora_replication/tests/` | 回归测试 |
| `配置/jhora.ini` | 默认 JHora 风格配置 |
| `cases/` | 本地 Jagannatha Hora 对比样本 |

## 许可证

本项目使用 [MIT License](LICENSE)。这是宽松的开源许可证，允许自由使用、修改、分发和商用。
