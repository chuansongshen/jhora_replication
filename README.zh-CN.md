# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[English](README.md) | 简体中文

`jhora_replication` 是一个 Python 工程，目标是复刻 Jagannatha Hora，也就是 JHora 的核心排盘计算行为。项目提供统一的 `generate_chart` 入口，可以根据出生信息和 JHora 风格配置文件，生成结构化的印度占星排盘数据。

本项目是独立的开源实现，不隶属于 Jagannatha Hora 官方项目，也不代表其官方发布版本。

## 当前与 Jagannatha Hora 的差距

实测结果拆成两块，避免和历史核心结果混在一起：

1. **原有基线指标**：本轮功能之前就在测的核心盘面（星位、分盘标签、Vimsottari 等）。
2. **本轮新增/改动指标**：Bhava Bala 表、扩展 Dasa、辅助标记等。

所有模块统一采用 [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md)。该标准将结果分为“合格、需调查、失败”，以下状态已按这一口径重新标注。

---

### 1. 原有基线指标

基于 2026-07-11 对 `cases/` 中 `zhao`、`2`、`3`、`dai1`、`4`、`5`、`6` 七份本地 JHora 文本导出的重新计算。下表**不含**本轮新加的 Bhava Bala / 扩展 Dasa / Arudha 标记。

#### 正式验收口径

- 连续数值必须达到正式合格线；落入诊断线只标记为“需调查”。
- 星座、星宿、Pada、分盘落座和 Dasha 顺序等离散结果必须完全一致。
- 不再使用 A/B/C 等级，也不以“多数结果接近”代替逐项验收。
- 标准前文详细表与最终汇总表存在不同口径时，正式测试执行第 10 节最终汇总线：普通行星 `10″`、两位小数 Bhava Bala `0.01 Rupa`。

#### 基线实测 vs JHora

| 项目 | 与 JHora 实测差距 | 正式标准 | 状态 |
| --- | --- | --- | --- |
| 普通行星黄经（不含月亮） | 最大 `0.009″`，平均 `0.004″` | 合格 ≤10″；诊断 ≤36″ | ✅ 合格 |
| 月亮黄经 | 最大 `0.008″`，平均 `0.003″` | 合格 ≤1″；诊断 ≤10″ | ✅ 合格 |
| 上升点 Lagna | 最大 `0.007″`，平均 `0.003″` | 合格 ≤30″；诊断 ≤1′ | ✅ 合格 |
| MC / 等宫制宫位参考经度 | 已按当前 30° 等宫制输出；现有导出未提供可对照数值 | 合格 ≤30″；诊断 ≤1′ | ⚠️ 未正式验收 |
| Rahu / Ketu | 最大 `0.279″`，平均 `0.086″` | 合格 ≤10″；诊断 ≤36″ | ✅ 合格 |
| 星宿 / Pada / 星座 / Navamsa 标签 | 7 样本 × 10 主体 × 4 类标签，共 `280` 项，`0` 处不一致 | 必须一致；分盘禁止误跨界 | ✅ 合格 |
| 出生时 Panchanga | Tithi、Nakshatra、Yoga、Karana 共 `28` 个名称和 `28` 个显示百分比全部一致 | 名称及序号一致；当前无交界时刻参考 | ✅ 已测范围合格 |
| 配置一致的 D2～D144 分盘 | `1,360` 个主体落座一致；另有 `180` 个落座来自 6 类不同配置变体，明确按无效参考排除 | 每个可比的分盘落座必须一致 | ✅ 已测范围合格 |
| 时间型 Upagraha（Maandi、Gulika、Kaala 等） | 最大 `0.985′`，平均 `0.320′` | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| 太阳派生点 | 最大 `0.0001′`，平均 `0.0001′` | 合格 ≤1′ | ✅ 合格 |
| Bhava / Hora / Ghati / Vighati Lagna（当前配置） | 4 样本共 `16` 项，最大 `0.030′`，平均 `0.007′` | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| Varnada / Sree / Indu Lagna（当前配置） | 4 样本共 `12` 项，最大 `0.165′`，平均 `0.056′` | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| Kunda | 最大 `0.0067′`，平均 `0.0041′` | 按特殊 Lagna 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| Pranapada | 最大 `0.347′`，平均 `0.191′` | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| Sphuta | 最大 `0.506′`，平均 `0.075′` | 正式标准尚未单列 Sphuta 类别 | ⚠️ 未正式验收 |
| Vimsottari / Ashtottari | 当前配置可比的 `580` 条阶段标签和日期全部一致 | 全阶段顺序一致且日期相同 | ✅ 合格 |
| Ashtakavarga 已测范围 | 主矩阵 `672` 个整数、Graha Pinda `49` 个整数全部一致 | 已测结构必须精确一致 | ✅ 已测范围合格 |

基线说明：

- Varga 看**边界一致性**，不能只看平均误差。
- 现实中的出生时间不确定度不用于放宽软件复刻误差。
- 常见差异源：Ayanāṃśa、真/平交点、坐标、时区/夏令时、分盘规则。
- 月亮与交点达到上述精度需要锁定的 DE431 Swiss Ephemeris 数据和 JHora 8 兼容模式；正式测试会拒绝静默降级的低精度结果。
- Lagna 现按回归上升点减去 JHora 显示岁差计算；日出派生点使用真太阳中心通过真实地平线的时刻，与当前 JHora 配置一致。
- 自定义 Ayanamsa 按 UTC 时刻锚定；当前配置的主 Dasha 使用回归太阳年，避免本地时间锚定和错误年长造成的跨日差异。
- 文本盘已经提供 D2～D144 严格参考；`2`、`3`、`dai1` 中有 6 类变体与当前 INI 不同，按标准作为无效参考排除，不计入合格或失败。
- Vimsottari / Ashtottari 已比较当前配置可确认一致的全部阶段；`2`、`3`、`dai1` 的 `435` 条记录因未记录相同的 Dasha 年长配置，且已确认存在其他配置差异，按无效参考排除。
- `2`、`3`、`dai1` 的 Bhava/Hora/Ghati/Vighati 使用日出太阳基准，与当前 INI 的出生太阳基准不同，相关 `12` 项按无效参考排除。

---

### 2. 本轮新增/改动指标（单独列表）

**本轮范围**（勿与上一节基线表混报）：

| 分组 | 指标项 |
| --- | --- |
| Bhava Bala 表 | `Bhava Bala`、`In rupas`、`Lord’s bala`、`DigBala`、`DrigBala`（12 宫） |
| 扩展 Dasa | Lagna Kendradi Rasi Dasa、Drigdasa、Shoola、Niryana Shoola、Yogini、Vimsottari Tribhagi |
| 辅助标记 | `AL`、`A2`–`A11`、`UL`、`SL`、`BB`、`PP` |

**开启方式：** `birth_data["include_extended_metrics"] = True`（默认 `False`）。

**代码：** `jhora_replication/bala.py`、`dasa_ext.py`、`aux_markers.py`；测试 `tests/test_bhava_bala_dasa_extensions.py`。

**对照数据：** `cases/pdf_metrics_txt/`（`2`/`3`/`dai1` 的地点一致，但 D3/D7 设置与当前 INI 不同，因此不能用于完整 Bhava Bala 正式验收；Arudha 用 `zhao`）。正式目标统一见 [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md)。

#### 本轮实测结果

| 项目 | 与 JHora 实测差距 | 目标 | 状态 |
| --- | --- | --- | --- |
| **DigBala**（12 宫 × 3 样本） | 观察到的最大差 `0` virupa / `0` Rupa | 整数 virupa 必须相同 | ⚠️ 仅作诊断；完整参考配置无效 |
| **Lord’s bala** | 观察到的最大差 `1.6983 Rupa` | 合格 ≤0.01 Rupa；诊断 ≤0.03 Rupa | ⚪ 参考无效，未正式验收 |
| **DrigBala** | 观察到的最大差 `0.4537 Rupa` | 合格 ≤0.01 Rupa；诊断 ≤0.03 Rupa | ⚪ 参考无效，未正式验收 |
| **Bhava Bala 总值** | 观察到的最大差 `2.1340 Rupa`；In Rupas `2.1312`；排序不同 | 合格 ≤0.01 Rupa；诊断 ≤0.03 Rupa；排序一致 | ⚪ 参考无效，未正式验收 |
| **Lagna Kendradi Rasi Dasa** | `432` 条阶段标签全部一致；1 个日期相差 1 天 | 日期相同才合格；相差 1 日需调查 | ⚠️ 需调查 |
| **Shoola Dasa** | `432` 条阶段标签全部一致；1 个日期相差 1 天 | 日期相同才合格；相差 1 日需调查 | ⚠️ 需调查 |
| **Drigdasa** | `432` 条阶段标签和日期全部一致 | 全阶段顺序一致且日期相同 | ✅ 合格 |
| **Niryana Shoola Dasa** | `432` 条阶段标签全部一致；1 个日期相差 1 天 | 日期相同才合格；相差 1 日需调查 | ⚠️ 需调查 |
| **Yogini Dasa** | `576` 条阶段标签和日期全部一致 | 全阶段顺序一致且日期相同 | ✅ 合格 |
| **Vimsottari Tribhagi** | `729` 条阶段标签和日期全部一致 | 全阶段顺序一致且日期相同 | ✅ 合格 |
| **AL / A2–A11 / UL**（zhao） | 12 项最大 `0.0034′`，平均 `0.0003′`，星座无不一致 | 精确模式合格 ≤1′ | ✅ 合格 |
| **SL（Sree Lagna）** | 7 样本最大 `0.273′`，星座无不一致 | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |
| **BB（Bhrigu Bindu）** | 7 样本最大 `0.140″`，星座无不一致 | 合格 ≤10″；诊断 ≤1′ | ✅ 合格 |
| **PP（Pranapada Lagna）** | 7 样本最大 `0.347′`，平均 `0.191′`，星座无不一致 | 合格 ≤1′；诊断 ≤5′ | ✅ 合格 |

#### 本轮 API 字段

| 字段 | 内容 |
| --- | --- |
| `vedic["bhava_bala"]` | 12 宫表：`bhava_bala`、`in_rupas`、`lords_bala`、`digbala`、`drigbala` |
| `vedic["extended_dasa"]` | `lagna_kendradi`、`drigdasa`、`shoola`、`niryana_shoola`、`yogini`、`vimsottari_tribhagi`（及 `*_maha_sequence`） |
| `vedic["aux_markers"]` | `AL`、`A2`–`A11`、`UL`、`SL`、`BB`、`PP`（同时并入 `planet_longitudes`） |
| `vedic["panchanga"]` | 出生时 Tithi、Nakshatra、Yoga、Karana，以及序号和剩余比例 |
| `vedic["calculation_config"]` | 实际生效的岁差、节点模式、宫制编号/名称、宫位参考点位置、相位规则和年长源配置 |
| 顶层 `vargas` | 按配置计算的 D2～D150 落座、分盘内经度和所用方法 |
| 顶层 `mc` / `cusps` | 恒星黄道 MC，以及当前 30° 等宫制的 12 个宫位参考经度 |

本轮说明：

- 三份地点一致的 Bhava PDF 使用了与当前 INI 不同的 D3/D7 变体。Saptavargaja Bala 依赖 D1/D2/D3/D7/D9/D12/D30，因此按验收标准第 2.2 节，完整 Bhava 对比必须排除，不得计为失败。
- DigBala 在这些文件中观察到完全一致，可用于诊断，但不能将配置无效的完整 Bhava 表宣称为正式合格。
- Arudha：`2×宫主经度 − (Lagna+h×30°)`，`NodesInArudhas`（水瓶→Rahu），对齐 `配置/jhora.ini`。
- Paksha 与 Cheshta 已按 360°/0° 圆周最短角距计算，在不使用样本偏移的前提下降低了 Lord’s bala 和 Bhava Bala 总值误差。
- Natonnata 现按 JHora 的 Lagna–太阳黄经夹角计算，不再使用民用钟点近似。
- 行星 DigBala 现将行星到无力方向的角距折叠到圆周 `0°–180°` 内，避免在 `0°/360°` 附近出现超过 60 virupa 的值。在配置无效的诊断文件上，Lord’s 平均绝对差由 `34.91` 降至 `33.60 virupa`，总值由 `39.30` 降至 `38.42 virupa`；最大差仅有约 `0.0002 Rupa` 的舍入波动。
- 行星 Shadbala 与 Bhava 特殊相位均执行 `AspectEvalAsPerParasara=1`，并补全 JHora 中火星、木星、土星的侧翼角区间。36 个 Bhava DrigBala 值的平均绝对误差由 `9.88` 降至 `7.84 virupa`，均方误差由 `13.14` 降至 `11.20`，最大误差由 `35.29` 降至 `27.22`。
- 对 JHora 8.0 菜单的静态核对确认 `HouseTypeWanted=1` 是 30° 等宫制，不是 Placidus/Koch。MC 和当前配置的 12 个宫位参考经度已按此填充。
- 每次输出都会携带实际生效的宫制、宫位参考点位置、节点、岁差、相位和年长源配置，便于日后在比较前就排除配置不同的 JHora 参考。
- 在取得同配置 Bhava/Shadbala 导出前，无法可靠区分 Lord’s/总值差异是算法问题还是输入配置问题；实现不使用样本偏移。
- 扩展 Dasa 使用地点一致的 `2`、`3`、`dai1` 三份样本比较全部可解析阶段，不再只用首起点代表整体结果。
- 三个相差一天的 Dasa 均落在仅显示日期的午夜边界，仍按“需调查”处理，不计入合格。
- 汇总历史「核心盘面」精度时，请只用上一节基线表，不要把本轮行混进去。

#### 尚未达到正式验收覆盖的项目

- MC 和 12 个等宫制宫位参考经度已实现，但当前 JHora 导出未打印 MC/宫头，因此数值一致性仍标记为“未验收”，不宣称合格。
- 当前没有一份 Bhava Bala 样本的全部 Shadbala 相关分盘设置与当前 INI 一致；因此 Bhava Bala 状态是“未验收”，而不是对无效参考的“失败”。
- 出生时 Tithi、Yoga、Karana、Nakshatra 分类已经合格，但当前输出和参考资料都没有交界时刻。
- D2～D144 中配置一致的落座已通过当前样本验收；D150 没有打印参考，上述 6 类变体差异仍属于参考无效，不能宣称已验收。
- 本地星历数据已锁定为官方历史 DE431 文件。当前运行库为 Swiss Ephemeris `2.10.03`，参考环境记录为 `2.02.01`；输出会同时报告数据版本与运行版本。
- `zhao` 的 PDF 与完整文本地点不一致，不计入 Bhava Bala 和扩展 Dasa 的严格样本。
- 当前回归测试仍含开发期宽松阈值；独立正式验收在 2026-07-11 的结果为 `77 passed, 9 skipped, 3 xfailed`。3 个预期未通过项全部是仅日期 Dasha 午夜边界，且均恰好相差一天；`xfail` 对应标准中的“需调查”，不计为合格。9 个跳过项包括 6 个配置不完整的主 Dasha 参考，以及 3 个 D3/D7 与当前 INI 不同的 Bhava 参考。其余回归测试为 `204 passed, 9 skipped`，其中 3 个跳过项是特殊 Lagna 配置不同的参考。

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
    # 可选：开启 Bhava Bala、Kendradi/Drigdasa/Shoola/Yogini/Tribhagi、A2–A11 等
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="配置/jhora.ini")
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

- 与 JHora 的核心对比测试使用 `cases/`（以及 PDF 对应的 `cases/pdf_metrics_txt/`）。
- 正式验收测试见 `jhora_replication/tests/test_formal_acceptance.py`。
- 正式数值阈值已按验收标准第 9.4 节集中定义在该文件顶部。
- 扩展指标测试见 `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`。
- 从 PDF 重建指标文本：`python scripts/extract_pdf_metrics.py`。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `jhora_replication/engine.py` | 主要排盘入口 |
| `jhora_replication/bala.py` | Bhava Bala（Dig / Lord / Drig / 总分） |
| `jhora_replication/dasa_ext.py` | Kendradi、Drigdasa、Shoola、Niryana Shoola、Yogini、Tribhagi |
| `jhora_replication/aux_markers.py` | A2–A11、UL、SL、BB、PP |
| `jhora_replication/panchanga.py` | 出生时 Tithi、Nakshatra、Yoga、Karana |
| `jhora_replication/varga.py` | JHora 配置对应的分盘方法与落座 |
| `jhora_replication/config.py` | 运行配置读取 |
| `jhora_replication/jhora_config.py` | JHora INI 配置解析 |
| `jhora_replication/postprocess.py` | 计算结果后处理 |
| `jhora_replication/tests/` | 回归测试 |
| `scripts/extract_pdf_metrics.py` | 从 `cases/*.pdf` 抽取指标 |
| `配置/jhora.ini` | 默认 JHora 风格配置 |
| `cases/` | 本地 Jagannatha Hora 对比样本 |
| `cases/pdf_metrics_txt/` | PDF 对应完整文本与纯指标抽取 |

## 许可证

本项目使用 [MIT License](LICENSE)。这是宽松的开源许可证，允许自由使用、修改、分发和商用。
