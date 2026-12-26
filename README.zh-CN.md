# jhora_replication

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[English](README.md) | 简体中文

`jhora_replication` 是一个 Python 工程，目标是复刻 Jagannatha Hora，也就是 JHora 的核心排盘计算行为。项目提供统一的 `generate_chart` 入口，可以根据出生信息和 JHora 风格配置文件，生成结构化的印度占星排盘数据。

本项目是独立的开源实现，不隶属于 Jagannatha Hora 官方项目，也不代表其官方发布版本。

## 当前与 Jagannatha Hora 的差距

所有模块统一采用 [`docs/JHora复刻验收标准.md`](docs/JHora复刻验收标准.md)。

**判定规则（§3.2 / §3.3 / §10）：** 正式通过上界为 **诊断线**。落在诊断带（更优目标与诊断线之间）、以及允许的边界差（例如仅日期 Dasha 相差 ≤1 个日历日）一律计为 **合格**。离散不一致或超过诊断线为 **失败**。参考无效 / 未验收既不计通过也不计失败。

正式验收覆盖 **42 个出生输入、47 组原版导出**。原有 20 盘和新增 22 盘各计一次，另有 5 组同输入的平均交点对照。全量测试 **2,149 项通过**，其中正式验收 **1,782 项通过**，无失败、跳过或预期失败。

- 全部 470 个主盘黄经按 0.01″ 显示一致。12 套大运共 75,482 行，名序、起日逐行一致。
- [新补样](docs/JHora补样清单.md)的七曜六项力量 1,134 个显示值、D150 的 1,512 行分段及编号全部相同。Vimsottari 主期起止 486 项中，275 项同秒，211 项差 1 秒。相邻两期的共同端点在起止两栏各计一次。
- 新批次的默认 INI 与项目相同，导出的分盘变体却不同。复现新批次时在出生参数中传入 `jhora_profile="traditional"` 和 `include_extended_metrics=True`。原有 20 盘继续用默认的 `ini` 模式。下面的表只统计原有 20 盘。

### 原有 20 盘的基线

- 默认配置为 `TrueNodes=1`、`UserSelectedAyanamsa=21`、`D3Preference=0`、`D7Preference=0`。直接传出生信息和 INI 即可复现主星位。10 份文本打印的岁差与配置计算结果最大相差 `0.0049″`。
- 已支持岁差编号 17（True Citra）和 21（True Pushya），按 [JHora INI 编号实测表](https://github.com/normalmystic/JHoraKit/blob/main/JHoraInternals.md) 核对。`DeltaFromUserSelectedAyanamsa` 以度为单位。显式传入 `ayanamsa` 会覆盖选择和偏移，`true_nodes` 会覆盖交点设置。
- 仅用出生信息与默认 INI，20 盘四套 Vimsopaka 的 720 个分数均在原版显示精度内，80 组最高分星体全部一致。
- 开启扩展指标后，默认配置下 20 盘的 12 套大运共 32,120 行，主期、子期名称、顺序及起日全部一致。另将 10 份文本中的打印岁差传回计算，PDF 保持默认配置，32,113 行同日，7 行相差 1 天，涉及 5 盘。下表报告默认配置结果。

### 正式验收口径

- 正式兼容性以诊断线为界。另按[第 9.5 节](docs/JHora复刻验收标准.md#95-固定样本的精度回归)检查精度回归，默认配置要求每条大运起日同日。
- 星座、星宿、Pada、分盘落座和 Dasha 阶段名称/顺序等离散结果必须完全一致。
- 边界 / 诊断带内且仍满足上述条件 → 合格（含仅日期 Dasha 相差 ≤1 日）。
- 默认配置的数值回归要求至少达到 A 级。2,770 个可比字段中，2,758 个显示值相同（S 级），其余 12 个符合高精度上限（A 级）。其中主盘 200/200 项显示一致。大运日期和其他离散测试单独统计。
- 正式 assert 使用第 10 节诊断列（例如普通行星 `36″`、月亮 `10″`、特殊 Lagna/Upagraha `5′`、Bhava Bala `0.03 Rupa`、仅日期 Dasha ≤1 日）。

### 实测结果

| 指标 | 当前实测 | 正式标准（通过 = ≤ 诊断线） | 状态 |
| --- | --- | --- | --- |
| 普通行星黄经（不含月亮） | 最大 `0.0050″`，平均 `0.0027″`（120 个值） | 正式 ≤36″（更优 ≤10″） | ✅ 合格 |
| 月亮黄经 | 最大 `0.0047″`，平均 `0.0023″`（20 个值） | 正式 ≤10″（更优 ≤1″） | ✅ 合格 |
| Lagna | 最大 `0.0048″`，平均 `0.0022″`（20 个值） | 正式 ≤1′（更优 ≤30″） | ✅ 合格 |
| Rahu / Ketu | 最大 `0.00472″`，平均 `0.0025″`（40 个值） | 正式 ≤36″（更优 ≤10″） | ✅ 合格 |
| Nakshatra / Pada / Rasi / Navamsa 分类 | 主星体 `800` 项（20×10×4）全部一致 | 必须一致 | ✅ 合格 |
| 出生 Panchanga | 四类名称、序号、已打印的剩余百分比及小时主星一致 | 名称及序号一致 | ✅ 合格 |
| 当前配置兼容的 Varga D2–D144 | 文本 2,200 个、PDF 1,900 个落座全部一致 | 每个可比落座必须一致 | ✅ 合格 |
| Vimsopaka | 720 项分数及百分比的最大差分别为 0.005 分和 0.005 个百分点，80 组最高分星体相同 | 两位小数显示精度，计入并列 | ✅ 合格 |
| Vaiseshikamsas | 十盘和十六盘的 360 格均符合原版标注。空白仅能确认有利分盘数少于 2 | 有数值时须相同 | ✅ 合格 |
| Chara Karaka 与行星状态 | 160 个角色、180 行年龄、清醒程度、情绪列表与活动均相同 | 逐项一致 | ✅ 合格 |
| 时间型 Upagraha（Maandi、Gulika、Kaala 等） | 最大 `0.00513″`，平均 `0.0025″`（80 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| 太阳派生 Upagraha | 最大 `0.0050″`，平均 `0.0030″`（50 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Bhava / Hora / Ghati / Vighati Lagna | 最大 `0.00499″`，平均 `0.00258″`（80 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Varnada / Sree / Indu Lagna | 最大 `0.0049″`，平均 `0.0025″`（50 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Kunda | 最大 `0.0133″`，平均 `0.0081″`（10 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| Pranapada | 最大 `0.00432″`，平均 `0.00219″`（10 个值） | 正式 ≤5′（更优 ≤1′） | ✅ 合格 |
| V2 至 V12 | 110 个黄经最大差 `0.0048″` | 正式 ≤5′，分类一致 | ✅ 合格 |
| Sphuta（按 §8.3 分型） | 40 个重要点最大差 `0.00495″`，100 个普通与多点相加项最大差 `0.00511″` | 重要点 ≤2′，普通与多点相加项 ≤5′ | ✅ 合格 |
| Vimsottari / Ashtottari | Vimsottari 1,620 行、Ashtottari 1,280 行起日均相同 | 名序精确；仅日期 ≤1 日合格 | ✅ 合格 |
| Ashtakavarga 已测范围 | Bhinna 1,920 格、含上升点的三列 Pinda 480 格、PDF 合计 SAV 120 格均相同 | 整数精确一致 | ✅ 合格 |
| 七曜 Shadbala | 700 格按两位小数显示全部相同，总分最大差 0.00495 virupa，强度最大差 0.00485 个百分点，原版可区分的高低关系均保持 | 各列相差 ≤0.01，保留排序 | ✅ 合格 |
| DigBala | 20 盘 `240/240` 个宫位值全部精确一致 | 正式误差 ≤1 virupa | ✅ 合格 |
| DrigBala | 240 项最大差 0.00499 virupa（约 0.000083 Rupa） | 正式 ≤0.03 Rupa | ✅ 合格 |
| Lord’s bala / Bhava 总分 | 宫主最大差 0.00495 virupa，总分最大差 0.00536 virupa，Rupa 列最大差 0.00495 Rupa。五列 1,198/1,200 项显示一致，20 盘排序一致 | 正式 ≤0.03 Rupa，排序一致 | ✅ 合格 |
| 扩展大运 | 200 组名序全部一致，29,220 行起日全部同日 | 名序精确，日期差 ≤1 日 | ✅ 合格 |
| AL / A2–A11 / UL | 240 个星座一致。文本另有 120 个精确经度，最大差 `0.00495″`，平均 `0.0026″` | 正式 ≤5′（更优 ≤1′）；星座必须一致 | ✅ 合格 |
| BB（Bhrigu Bindu） | 10 份文本最大差 `0.00496″` | 正式 ≤1′（更优 ≤10″） | ✅ 合格 |

### 说明与扩展输出

- Varga 看**边界一致性**，不能只看平均误差。
- 现实中的出生时间不确定度不用于放宽软件复刻误差。
- 常见差异源：Ayanāṃśa、真/平交点、坐标、时区/夏令时、分盘规则。
- 月亮与交点达到上述精度需要锁定的 DE431 Swiss Ephemeris 数据和 JHora 8 兼容模式；正式测试会拒绝静默降级的低精度结果。
- 主验收使用出生资料、INI 和明确选择的计算模式。JHora 8 兼容模式使用旧版 ΔT 年表和 True Pushya 星表，按出生 UTC 锚定岁差，并对月亮和真交点统一换算。详见[验收标准与数据来源](docs/JHora复刻验收标准.md#21-参考版本)。
- 当前 INI 各组 `YearDefinition` 均为 3。`ini` 模式共用回归太阳年。`traditional` 模式按导出结果推断使用恒星太阳年，详见[验收标准](docs/JHora复刻验收标准.md#95-固定样本的精度回归)。未验证不同系统混用年制的配置。
- 七曜运动力中的时分、经度转换、水星平日行量和年修正由样本反推。补样已覆盖同一分钟的 00、01、30、59 秒，含带秒的经度和负时区。宫位力量总分仍有两处显示末位差异，分别为 case13 第 8 宫、case20 第 3 宫。
- 文本含 22 套分盘（D2 至 D144），PDF 含 19 套（D2 至 D60）。两者都核对标题中的分盘算法。
- JHora 8 模式按真太阳中心过地平线求日出日落，Pranapada 保留日出后时长的完整精度，时间型 Upagraha 计入对应时刻的岁差变化。大运太阳回归使用每个起日对应的 ΔT。
- 开启扩展指标后，文本星位表每盘 68 行和 PDF 首页每盘 18 行都有对应输出。原版的 `Yoga Sphuta (Sun-Moon)` 沿用 `Yoga Sphuta`，另一行 `Yoga Sphuta` 用 `Yogi Sphuta` 表示。原有的 `mrityu_sphuta`、`sookshma_trisphuta` 别名保留。
- 四套新大运按当前 INI 和导出的首轮主期、子期验收。Sudasa 同组多宫有七曜擢升时优先比较宫主奇偶的规则由 case19 推断。行星情绪 Kopita 的 6° 日距边界也由样本推断，精确交界仍需更多原版数据。
- Chara Karaka 的同度处理参考 [P. V. R. Narasimha Rao 的计算说明](https://www.vedicastrologer.org/articles/c_karaka.pdf#page=4)，活动状态参考[同作者的行星状态章节](https://www.vedicastrologer.org/articles/vedic_astro_textbook.pdf#page=204)。
- 所有有效 DigBala、完整 Bhava、扩展 Dasa 和 Arudha 参考均会执行，不通过 `skip` 或 `xfail` 隐藏有效参考差异。
- Arudha 的等宫宫中点例外、天蝎/水瓶动态共同守护星及节点逆向推进均按当前 JHora 配置处理。

**开启方式：** `birth_data["include_extended_metrics"] = True`（默认 `False`）。

**代码：** `jhora_replication/bala.py`、`dasa_ext.py`、`aux_markers.py`；测试 `tests/test_bhava_bala_dasa_extensions.py`。

**对照数据**包括原有 10 份完整文本、10 份 PDF 和新增 27 组配套导出，见[验收标准](docs/JHora复刻验收标准.md)。

#### 扩展输出字段

| 字段 | 内容 |
| --- | --- |
| `vedic["bhava_bala"]` | 12 宫表：`bhava_bala`、`in_rupas`、`lords_bala`、`digbala`、`drigbala` |
| 顶层及 `vedic` 下的 `shadbala` | 七曜编号 0–6。总分 `virupas` 保留旧别名 `rupas`，实际 Rupa 为 `in_rupas`。比值 `strength` 保留中间精度，百分数为 `strength_percent`。另有 `ishta_phala`、`kashta_phala` |
| `vedic["ashtakavarga"]["pinda"]` | `sodhya`、`rasi`、`graha` 各含 Lagna 及七曜。遍历旧 graha 字典时请注意新增的 Lagna 键 |
| `vedic["extended_dasa"]` | `lagna_kendradi`、`drigdasa`、`shoola`、`niryana_shoola`、`yogini`、`vimsottari_tribhagi`、`moola`、`kalachakra`、`narayana`、`sudasa` 及 `*_maha_sequence`。Kalachakra 另有 `maha_pada`、`antara_pada` |
| `vedic["aux_markers"]` | `SL`、`BB`、`PP`。默认模式另含 `AL`、`A2`–`A11`、`UL`。经度同时并入 `planet_longitudes` |
| `vedic["panchanga"]` | 出生时 Tithi、Nakshatra、Yoga、Karana，以及序号和剩余比例 |
| `vedic["calculation_config"]` | 实际生效的岁差、节点模式、宫制编号/名称、宫位参考点位置、相位规则和年长源配置 |
| `vedic["chara_karakas"]`、`vedic["planet_states"]` | 角色对应的星体，九星的年龄、清醒程度、情绪和活动 |
| 顶层及 `vedic` 下的 `vimsopaka` | 按体系和星体编号返回有利分盘数、名称及 20 分制分数。星体编号从太阳 0 到计都 8 |
| 顶层 `vargas` | 按配置计算的 D2～D150 落座、分盘内经度和所用方法 |
| `vedic["nadyamsa"]` | D150 非等分专表的 `division`、`index`，与通用等分盘分开 |
| `vedic["solar_events"]`、`vedic["vimsottari_maha"]` | 当地日出日落、Janma Ghatis、小时主星及九段主期当地起止时间 |
| `vedic["arudha_signs"]` | 传统模式开启扩展指标时，AL 至 UL 按星座计数的落座。此模式不输出这些标记的假定黄经 |
| `shadbala[p]["cheshta_bala"]` | 原版附表的运动力。总分仍使用 `chesta`，日月的该项按零计 |
| 顶层 `mc` / `cusps` | 恒星黄道 MC，以及当前 30° 等宫制的 12 个宫位参考经度 |

#### 参考覆盖说明

- Panchanga 交界时刻：导出中无。
- 补样 D150 专表没有独立星座列。分段名称仅核对原表内的一致性。
- 负时区、非整数时区、平均交点和分盘交界均有原版对照，合成测试单独计数。
- 星历：锁定 DE431；运行库 Swiss Ephemeris `2.10.03`（参考环境记录 `2.02.01`）。
- PDF 仅核对印出的信息。Arudha 只有星座，Yoga、Karana 没有剩余百分比。未打印的 Sphuta、Bhrigu Bindu 经度等仅在文本案例中验收。

## 安装

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test,dev]"
python -m pip check
python scripts/install_ephemeris.py
```

需要 Python 3.10 或更高版本。最后一条命令会安装并校验正式月亮/交点精度所需的两个锁定 DE431 Swiss Ephemeris 数据文件；离线安装可增加 `--source-dir /星历文件目录`。

## 使用示例

`timezone` 可传 UTC 小时偏移（如 `5.5`）或地区名（如 `Asia/Shanghai`）。地区名按出生时刻换算。夏令时跳过的时刻会报错，重复时刻默认取第一次，可在 `time` 中附上 UTC 偏移来区分。

```python
from jhora_replication import generate_chart

birth = {
    "date": "1990-01-01",
    "time": "12:00:00",
    "timezone": 8,
    "lat": 39.9042,
    "lon": 116.4074,
    "altitude": 0,
    # 开启宫位强度、十套扩展大运和 Arudha 标记
    "include_extended_metrics": True,
}

chart = generate_chart(birth, config_path="config/jhora.ini")
print(chart["vedic"]["planet_longitudes"])
print(chart["vedic"]["panchanga"]["tithi"])
print(chart["vargas"]["Moon"]["D9"])
print(chart["vimsopaka"]["shadvarga"][5][2])
print(chart["vedic"]["chara_karakas"]["AK"])
print(chart["vedic"]["planet_states"]["Moon"])
print(chart["vedic"]["extended_dasa"]["sudasa"][0])
print(chart["vedic"]["bhava_bala"]["digbala"])
print(chart["vedic"]["extended_dasa"]["lagna_kendradi_maha_sequence"])
print(chart["vedic"]["aux_markers"]["A2"])
```

## 验证

```bash
python -m pytest -q -ra jhora_replication/tests/test_formal_acceptance.py
python -m pytest -q -ra jhora_replication/tests
python -m scripts.compare_jhora --output-dir tmp/jhora
```

- 测试直接读取原有 10 份文本、10 份 PDF 及 `cases/待验收/` 的 27 组导出。无需移动或改写原始文件。
- 对照命令写出 `precision-summary.csv`（分项评级）、`precision-fields.csv`（数值明细）、`precision-differences.csv`（未达 S 级的数值），并保留两组日期差异和七曜力量 CSV。日期全同的文件仅含表头。
- `supplement-summary.csv` 按案例汇总补样，`supplement-maha.csv` 和 `supplement-d150.csv` 分别保留秒差和分段明细。分组报告见 `supplement/`。
- 正式验收测试见 `jhora_replication/tests/test_formal_acceptance.py`。
- 正式数值阈值已按验收标准第 9.4 节集中定义在该文件顶部。
- 扩展指标测试见 `jhora_replication/tests/test_bhava_bala_dasa_extensions.py`。
- Arudha 规则测试见 `jhora_replication/tests/test_aux_marker_rules.py`。
- `python scripts/extract_pdf_metrics.py` 可另存 `*_metrics_extract.txt`。仅在已有完整文本时更新指标段，未提供文本时不会生成 `caseN.txt`。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `jhora_replication/engine.py` | 主要排盘入口 |
| `jhora_replication/bala.py` | Bhava Bala、Shadbala、Phala 和 Pinda |
| `jhora_replication/dasa_ext.py` | 十套扩展大运、太阳回归和子期起日 |
| `jhora_replication/planet_states.py` | Chara Karaka、行星状态和友敌关系 |
| `jhora_replication/aux_markers.py` | AL、A2–A11、UL、SL、BB、PP |
| `jhora_replication/panchanga.py` | 出生时 Tithi、Nakshatra、Yoga、Karana |
| `jhora_replication/varga.py` | JHora 分盘方法、落座和 Vimsopaka 评分 |
| `jhora_replication/config.py` | 运行配置读取 |
| `jhora_replication/jhora_config.py` | JHora INI 配置解析 |
| `jhora_replication/postprocess.py` | 计算结果后处理 |
| `jhora_replication/tests/` | 回归测试 |
| `scripts/extract_pdf_metrics.py` | 从 `cases/*.pdf` 抽取指标 |
| `config/jhora.ini` | 默认 JHora 风格配置 |
| `cases/` | 原有 case1～20 及 `待验收/` 下的 case21～42 和平均交点对照 |

## 许可证

本项目使用 [MIT License](LICENSE)。这是宽松的开源许可证，允许自由使用、修改、分发和商用。
