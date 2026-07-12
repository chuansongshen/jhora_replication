# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[English](README.md) | 简体中文

`jhora_replication` 是一个 Python 工程，目标是复刻 Jagannatha Hora，也就是 JHora 的核心排盘计算行为。项目提供统一的 `generate_chart` 入口，可以根据出生信息和 JHora 风格配置文件，生成结构化的印度占星排盘数据。

本项目是独立的开源实现，不隶属于 Jagannatha Hora 官方项目，也不代表其官方发布版本。

## 当前与 Jagannatha Hora 的差距

所有模块统一采用 [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md)。

**判定规则（§3.2 / §3.3 / §10）：** 正式通过上界为 **诊断线**。落在诊断带（更优目标与诊断线之间）、以及允许的边界差（例如仅日期 Dasha 相差 ≤1 个日历日）一律计为 **合格**。离散不一致或超过诊断线为 **失败**。参考无效 / 未验收既不计通过也不计失败。

2026-07-12 对 `cases/` 中已纳入版本管理的 **`case1.txt` … `case10.txt` 十份**样本重新验证。

- 当前排盘设置：**`Calculation Options as recommended by author`**；可复现的具体值保存在 `config/jhora.ini`。
- 全部样本真交点（`true_nodes=True`）；`config/jhora.ini` 兼容集（`D3Preference=0`、`D7Preference=0`、`UserSelectedAyanamsa=17` 等）。
- case8–10 **已重新接入**且分盘 method 与 INI 一致；十盘 DigBala 全部精确。
- 本次 pytest：全量 **`501 passed`**；正式 **`221 passed`**；**0 个失败、0 个 xfail、0 个跳过**。

### 正式验收口径

- 连续数值：误差 ≤ **诊断线** → 合格（更紧的「更优目标」只用于报告，不单独判未通过）。
- 星座、星宿、Pada、分盘落座和 Dasha 阶段名称/顺序等离散结果必须完全一致。
- 边界 / 诊断带内且仍满足上述条件 → 合格（含仅日期 Dasha 相差 ≤1 日）。
- 不再使用 A/B/C 等级，也不以“多数结果接近”代替逐项验收。
- 正式 assert 使用第 10 节诊断列（例如普通行星 `36″`、月亮 `10″`、特殊 Lagna/Upagraha `5′`、Bhava Bala `0.03 Rupa`、仅日期 Dasha ≤1 日）。

### 实测结果

| 指标 | 当前实测 | 正式标准（通过 = ≤ 诊断线） | 状态 |
| --- | --- | --- | --- |
| 普通行星黄经（不含月亮） | 最大 `0.012″`，平均 `0.004″`（60 个值） | 正式 ≤36″（更优 ≤10″） | ✅ 合格 |
| 月亮黄经 | 最大 `0.061″`，平均 `0.019″`（10 个值） | 正式 ≤10″（更优 ≤1″） | ✅ 合格 |
| Lagna | 最大 `0.008″`，平均 `0.005″` | 正式 ≤1′（更优 ≤30″） | ✅ 合格 |
| Rahu / Ketu | 最大 `0.460″`，平均 `0.279″`（20 个值） | 正式 ≤36″（更优 ≤10″） | ✅ 合格 |
| Nakshatra / Pada / Rasi / Navamsa 分类 | `400` 项（10×10×4），`0` 处不一致 | 必须一致 | ✅ 合格 |
| 出生 Panchanga | Tithi / Nakshatra / Yoga / Karana 名称、序号和显示百分比一致 | 名称及序号一致 | ✅ 合格 |
| 当前配置兼容的 Varga D2–D144 | 当前 INI 下 `2,200` 个落座一致 | 每个可比落座必须一致 | ✅ 合格 |
| 时间型 Upagraha（Maandi、Gulika、Kaala 等） | 最大 `1.022′`，平均 `0.359′`（60 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| 太阳派生 Upagraha | 最大 `0.0001′`，平均 `0.0001′`（50 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Bhava / Hora / Ghati / Vighati Lagna | `40` 项：最大 `0.033′`，平均 `0.007′` | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Varnada / Sree / Indu Lagna | `30` 项：最大 `0.311′`，平均 `0.060′` | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Kunda | 最大 `0.0075′`，平均 `0.0037′`（10 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Pranapada | 最大 `0.361′`，平均 `0.140′`（10 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Sphuta（按 §8.3 分型） | 重要最大 `0.008′`（n=30）；普通/多点相加最大 `0.621′`，平均 `0.198′`（n=60） | 重要正式 ≤2′；普通/多点正式 ≤5′ | ✅ 合格 |
| Vimsottari / Ashtottari | Vimsottari `810/810` 精确；Ashtottari `638/640` 精确 + `2` 条仅差 1 日（计合格） | 名序精确；仅日期 ≤1 日合格 | ✅ 合格 |
| Ashtakavarga 已测范围 | Bhinna `960/960`，Graha Pinda `70/70` | 整数精确一致 | ✅ 合格 |
| DigBala | 10 份参考共 `120/120` 个宫位值全部精确一致 | 正式误差 ≤1 virupa | ✅ 合格 |
| DrigBala | `120/120` 个值全部合格；最大差 `0.02 virupa`（`0.00033 Rupa`） | 正式 ≤0.03 Rupa | ✅ 合格 |
| Lord’s bala / Bhava 总分 | 10 份参考全部执行；Lord’s 与总分最大差均为 `0.0044 Rupa`；`10/10` 份排序一致 | 正式 ≤0.03 Rupa；排序一致 | ✅ 合格 |
| 扩展 Dasa（Kendradi / Drig / Shoola / Niryana / Yogini / Tribhagi） | `60/60` 个盘×系统组合全部合格；阶段名称和顺序全部一致 | 名序精确；仅日期 ≤1 日合格 | ✅ 合格 |
| AL / A2–A11 / UL | 10 份参考共 `120/120` 个值全部合格；最大差 `0.0154′`（`0.926″`），平均 `0.000612′`（`0.0367″`）；星座全部一致 | 正式 ≤5′（更优 ≤1′）；星座必须一致 | ✅ 合格 |
| BB（Bhrigu Bindu） | 最大 `0.261″` | 正式 ≤1′（更优 ≤10″） | ✅ 合格 |

### 说明与扩展输出

- Varga 看**边界一致性**，不能只看平均误差。
- 现实中的出生时间不确定度不用于放宽软件复刻误差。
- 常见差异源：Ayanāṃśa、真/平交点、坐标、时区/夏令时、分盘规则。
- 月亮与交点达到上述精度需要锁定的 DE431 Swiss Ephemeris 数据和 JHora 8 兼容模式；正式测试会拒绝静默降级的低精度结果。
- Lagna 现按回归上升点减去 JHora 显示岁差计算；日出派生点使用真太阳中心通过真实地平线的时刻，与当前 JHora 配置一致。
- 自定义 Ayanamsa 按 UTC 时刻锚定；当前配置的主 Dasha 使用回归太阳年，避免本地时间锚定和错误年长造成的跨日差异。
- 文本盘在当前 INI 下提供 D2～D144 严格参考。
- Vimsottari / Ashtottari 全阶段比较覆盖 case1–10。
- 时间型 Upagraha 可能超过更优目标 `1′`，但仍 ≤ 正式诊断上界 `5′` → 合格。
- 所有有效 DigBala、完整 Bhava、扩展 Dasa 和 Arudha 参考均会执行，不通过 `skip` 或 `xfail` 隐藏有效参考差异。
- Arudha 的等宫宫中点例外、天蝎/水瓶动态共同守护星及节点逆向推进均按当前 JHora 配置处理。

**开启方式：** `birth_data["include_extended_metrics"] = True`（默认 `False`）。

**代码：** `jhora_replication/bala.py`、`dasa_ext.py`、`aux_markers.py`；测试 `tests/test_bhava_bala_dasa_extensions.py`。

**对照数据：** `cases/case1.txt` … `case10.txt` 内嵌指标段。正式目标见 [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md)。

#### 扩展输出字段

| 字段 | 内容 |
| --- | --- |
| `vedic["bhava_bala"]` | 12 宫表：`bhava_bala`、`in_rupas`、`lords_bala`、`digbala`、`drigbala` |
| `vedic["extended_dasa"]` | `lagna_kendradi`、`drigdasa`、`shoola`、`niryana_shoola`、`yogini`、`vimsottari_tribhagi`（及 `*_maha_sequence`） |
| `vedic["aux_markers"]` | `AL`、`A2`–`A11`、`UL`、`SL`、`BB`、`PP`（同时并入 `planet_longitudes`） |
| `vedic["panchanga"]` | 出生时 Tithi、Nakshatra、Yoga、Karana，以及序号和剩余比例 |
| `vedic["calculation_config"]` | 实际生效的岁差、节点模式、宫制编号/名称、宫位参考点位置、相位规则和年长源配置 |
| 顶层 `vargas` | 按配置计算的 D2～D150 落座、分盘内经度和所用方法 |
| 顶层 `mc` / `cusps` | 恒星黄道 MC，以及当前 30° 等宫制的 12 个宫位参考经度 |

#### 参考覆盖说明

- Panchanga 交界时刻：导出中无。
- D150：无打印参考。
- 星历：锁定 DE431；运行库 Swiss Ephemeris `2.10.03`（参考环境记录 `2.02.01`）。
- 2026-07-12 复验（case1–10）：正式 **`221 passed`**；全量 **`501 passed`**；**0 个失败、0 个 xfail、0 个跳过**。

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
python scripts/install_ephemeris.py
```

需要 Python 3.10 或更高版本。最后一条命令会安装并校验正式月亮/交点精度所需的两个锁定 DE431 Swiss Ephemeris 数据文件；离线安装可增加 `--source-dir /星历文件目录`。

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
    # 可选：开启 Bhava Bala、Kendradi/Drigdasa/Shoola/Yogini/Tribhagi、AL/A2–A11/UL 等
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="config/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
print(chart["vedic"]["panchanga"]["tithi"])
print(chart["vargas"]["Moon"]["D9"])
print(chart["vedic"]["bhava_bala"]["digbala"])
print(chart["vedic"]["extended_dasa"]["lagna_kendradi_maha_sequence"])
print(chart["vedic"]["aux_markers"]["A2"])
```

## 验证

```bash
python -m pytest jhora_replication/tests
```

- 与 JHora 的核心对比测试使用 `cases/case1.txt` … `case10.txt`。
- 正式验收测试见 `jhora_replication/tests/test_formal_acceptance.py`。
- 正式数值阈值已按验收标准第 9.4 节集中定义在该文件顶部。
- 扩展指标测试见 `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`。
- Arudha 规则测试见 `jhora_replication/tests/test_aux_marker_rules.py`。
- 如需从 PDF 重建指标文本：`python scripts/extract_pdf_metrics.py`。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `jhora_replication/engine.py` | 主要排盘入口 |
| `jhora_replication/bala.py` | Bhava Bala（Dig / Lord / Drig / 总分） |
| `jhora_replication/dasa_ext.py` | Kendradi、Drigdasa、Shoola、Niryana Shoola、Yogini、Tribhagi |
| `jhora_replication/aux_markers.py` | AL、A2–A11、UL、SL、BB、PP |
| `jhora_replication/panchanga.py` | 出生时 Tithi、Nakshatra、Yoga、Karana |
| `jhora_replication/varga.py` | JHora 配置对应的分盘方法与落座 |
| `jhora_replication/config.py` | 运行配置读取 |
| `jhora_replication/jhora_config.py` | JHora INI 配置解析 |
| `jhora_replication/postprocess.py` | 计算结果后处理 |
| `jhora_replication/tests/` | 回归测试 |
| `scripts/extract_pdf_metrics.py` | 从 `cases/*.pdf` 抽取指标 |
| `config/jhora.ini` | 默认 JHora 风格配置 |
| `cases/` | 已纳入版本管理的 Jagannatha Hora 对比样本（`case1.txt` … `case10.txt`） |

## 许可证

本项目使用 [MIT License](LICENSE)。这是宽松的开源许可证，允许自由使用、修改、分发和商用。
