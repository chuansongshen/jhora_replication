# JHora Replication

[English](README.md) · **简体中文** | [安装](#安装) · [使用示例](#使用示例) · [计算模式](#计算模式) · [输出字段](#输出字段) · [复刻精度](#复刻精度) · [验证](#验证)

`jhora_replication` 是一个开源的印度占星排盘库，旨在用 Python 高精度复现 **Jagannatha Hora 8.0（JHora）** 的排盘结果。输入出生日期、当地时间、时区和经纬度，即可按选定的计算规则在本地排盘，无需安装 JHora 桌面软件。

- **研究命盘时**，可以逐秒调整出生时间，观察月亮何时跨过星宿边界、九分盘（D9）落座如何变化。也可以固定出生资料，比较真交点与平均交点两种设置下罗睺、计都的位置。
- **开发排盘应用时**，可以直接从 `generate_chart` 返回的 Python 字典中读取主盘、分盘、印度历法（Panchanga）和行星力量。开启扩展计算后，还可读取十二宫力量以及 12 套大运的主期与子期，便于批量分析和生成报告。

**与原版有多接近？** [103 组完整导出](#复刻精度)中，1,030 个主盘黄经按 0.01″ 显示全部一致，165,418 行大运的名称、顺序和起日逐行一致。提供秒级参考的 83 组中，Vimsottari 主期起止时刻最多相差 1 秒。

## 安装

需要 Python 3.10 或更高版本。在仓库根目录执行以下命令。Windows PowerShell 用户将第二行替换为 `.\.venv\Scripts\Activate.ps1`。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python scripts/install_ephemeris.py
```

最后一步将锁定版本的 DE431 星历文件 `sepl_18.se1` 和 `semo_18.se1` 下载到 `ephe/` 并校验 SHA-256。离线安装可在该命令后加 `--source-dir /path/to/ephe`，指向已有这两个文件的目录。

## 使用示例

[case27](cases/待验收/默认/case27.txt) 和 [case28](cases/待验收/默认/case28.txt) 的出生地点都在北京，当地时间只差一秒。用这两个案例可以检查月亮跨越星座边界时，星宿和九分盘是否也正确切换。

```python
from jhora_replication import generate_chart

birth = {
    "date": "2025-03-22",
    "timezone": 8,
    "lat": 39.9,
    "lon": 116 + 23 / 60,
    "jhora_profile": "traditional",
    "strict_ephemeris": True,
    "include_extended_metrics": True,
}

for time in ("02:03:03", "02:03:04"):
    birth["time"] = time
    chart = generate_chart(birth)
    moon = chart["vedic"]["body_details"]["Moon"]
    print(time, moon["rasi"], moon["nakshatra"], moon["pada"], moon["navamsa"])
```

两行输出依次为当地时间、月亮星座、星宿、星宿分段（Pada）和九分盘（D9）星座。

```text
02:03:03 Sc Jye 4 Pi
02:03:04 Sg Mool 1 Ar
```

月亮从天蝎座（Sc）29°59′59.74″ 进入射手座（Sg）0°00′00.25″，九分盘落座从双鱼座（Pi）变为白羊座（Ar）。

换成自己的出生资料时，`date` 和 `time` 填当地日期和时间，`lat`、`lon` 用十进制度，北纬、东经为正。`timezone` 支持 UTC 小时偏移（如 `5.75`、`-3.5`）或时区名（如 `Asia/Shanghai`）。使用时区名时，夏令时跳过的时间会报错，重复的时间默认取第一次，可在 `time` 中附上 UTC 偏移来区分。

## 计算模式

**默认按 INI 读取计算选项。** 传入 JHora 当次从菜单导出的偏好文件即可复现本次核对的两套设置。随附 INI 的相关选项已更新为作者推荐设置 B，保持原有 20 盘的算法。此前随项目分发的旧 INI 实际保存的是 A，继续使用旧副本会得到传统盘结果。

| 原版样本 | 传给 `generate_chart` 的 `config_path` | 交点 |
| --- | --- | --- |
| [case1～20](cases/) | 省略，使用 [项目配置](config/jhora.ini) | 真交点 |
| case21～42 | [首轮默认组](cases/待验收/默认/jhora.ini) | 真交点 |
| case21、22、27、28、30 交点对照 | [首轮平均交点组](cases/待验收/平均交点/jhora.ini) | 平均交点 |
| case43～68 | [第二轮共用配置](cases/第二轮/定向/jhora.ini) | 真交点 |
| case69～78 | [第三轮 A 传统设置](cases/第三轮/A/jhora.ini) | 真交点 |
| case79～98 | [第三轮 B 作者推荐设置](cases/第三轮/B/jhora.ini) | 真交点 |

示例的 `"jhora_profile": "traditional"` 仍可直接启用 A 的计算方式。按文件切换时省略该参数或设为 `"ini"`。

- **配置文件**默认从当前工作目录读取 [`config/jhora.ini`](config/jhora.ini)。在其他目录调用时，用 `generate_chart(birth, config_path="/path/to/config/jhora.ini")` 指定路径。`true_nodes` 和以度为单位的 `ayanamsa` 可分别覆盖配置中的交点和岁差设置。
- **星历**可用 `birth["ephemeris_path"]` 或环境变量 `JHORA_EPHE_PATH` 指定目录。示例开启 `strict_ephemeris`，无法使用所需的高精度星历时会报错。
- **扩展指标**默认关闭。示例开启 `include_extended_metrics`，同时计算十二宫力量、十套扩展大运和辅助标记。

<details>
<summary>两种模式的计算依据</summary>

随附 INI 选择 True Pushya（[编号 21](https://github.com/normalmystic/JHoraKit/blob/main/JHoraInternals.md)）、真交点和回归太阳年。`ini` 模式也支持 True Citra（编号 17）。`traditional` 需要 JHora 8 兼容模式及 True Pushya，按日出时太阳计算特殊上升点，以八颗星的精确度数排序 Chara Karaka，按星座计算 Arudha，以恒星太阳回归计算交运。两套设置的实测对照见[配置依据](docs/JHora复刻验收标准.md#22-输入必须完全一致)。

核对配置时查看 `chart["vedic"]["calculation_config"]`。`year_definition` 保留 INI 读取值，`jhora_year_definition` 是实际使用的原版年制编号，3 为真恒星太阳年，7 为真回归太阳年。`effective_year_definition` 是 PyJHora 换算期长使用的内部编号。`special_lagna_sun`、`chara_karaka_mode`、`arudha_mode` 和 `node_mode` 分别记录太阳取时、角色规则、Arudha 和交点。

[星历兼容说明](docs/JHora复刻验收标准.md#21-参考版本)记录了 JHora 8.0 与当前运行库的差异。Chara Karaka 同度处理和行星活动状态分别参考 P. V. R. Narasimha Rao 的[计算说明](https://www.vedicastrologer.org/articles/c_karaka.pdf#page=4)和[行星状态章节](https://www.vedicastrologer.org/articles/vedic_astro_textbook.pdf#page=204)。

</details>

## 输出字段

以下用 `vedic = chart["vedic"]` 简写。表中路径可直接用于上面的示例。

| 想查什么 | 读取位置 | 内容 |
| --- | --- | --- |
| 主盘 | `vedic["body_details"]["Moon"]` | 月亮黄经、星座、星宿、Pada 和 D9 落座。所有黄经见 `vedic["planet_longitudes"]` |
| 分盘 | `chart["vargas"]["Moon"]["D9"]` | 分盘内黄经、星座和计算方法 |
| 非等分 D150 | `vedic["nadyamsa"]["Moon"]` | 原版附表的 `division`、`index` 和 `name`。通用 `vargas` 中的 D150 采用等分法 |
| 历法与日出日落 | `vedic["panchanga"]`、`vedic["solar_events"]` | Tithi、Nakshatra、Yoga、Karana、当地日出日落、Janma Ghatis 和小时主星 |
| 大运 | `vedic["vimsottari_maha"][0]` | 第一段主期的 `maha`、`start`、`end`。主期与子期表见 `vimsottari`、`ashtottari` |
| 力量与评分 | `chart["shadbala"]`、`chart["vimsopaka"]` | 七曜六力、分盘评分和有利分盘 |
| 扩展结果 | `vedic["bhava_bala"]`、`vedic["extended_dasa"]`、`vedic["aux_markers"]` | 十二宫力量、扩展大运和辅助点。传统模式的 AL 至 UL 落座见 `vedic["arudha_signs"]` |
| 运行环境 | `vedic["ephemeris"]` | 星历版本、实际计算后端和是否发生回退（`fallback_used`） |

<details>
<summary>字段单位、兼容别名与扩展大运列表</summary>

- `chart["shadbala"][p]` 的星体编号从太阳 0 到土星 6。总分 `virupas` 的旧别名为 `rupas`，换算后的 Rupa 值为 `in_rupas`。`strength` 是比值，`strength_percent` 是百分数。`cheshta_bala` 对应原版附表的运动力，计入总分的 `chesta` 对日月取零。
- `vedic["bhava_bala"]` 含 `bhava_bala`、`in_rupas`、`lords_bala`、`digbala` 和 `drigbala`。`vedic["ashtakavarga"]["pinda"]` 的 `sodhya`、`rasi`、`graha` 均含上升点和七曜。
- `vedic["chara_karakas"]` 给出角色对应的星体，`vedic["planet_states"]` 给出九星状态。`chart["mc"]` 和 `chart["cusps"]` 分别为天顶和十二宫参考经度。
- `extended_dasa` 含 `lagna_kendradi`、`drigdasa`、`shoola`、`niryana_shoola`、`yogini`、`vimsottari_tribhagi`、`moola`、`kalachakra`、`narayana`、`sudasa`，各有对应的 `*_maha_sequence`。
- `aux_markers` 含 SL、BB、PP。按黄经计算时另含 AL、A2～A11、UL 的黄经，按星座计算时只返回这些 Arudha 的星座。原版的 `Yoga Sphuta (Sun-Moon)` 和 `Yoga Sphuta` 分别对应 `Yoga Sphuta` 和 `Yogi Sphuta`。

</details>

## 复刻精度

固定样本包含 **98 个不同的出生输入、103 组完整导出**，其中 5 组为平均交点对照。另有 case25 的 4 组配置对照，单独核对。

| 对照项目 | 原有 20 组 | [首轮 27 组](docs/JHora补样清单.md) | [第二轮 26 组](docs/JHora第二轮验收结果.md) | [第三轮 30 组](docs/JHora第三轮修复回归.md) | 合计 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 主盘黄经显示一致（0.01″） | 200 / 200 | 270 / 270 | 260 / 260 | 300 / 300 | **1,030 / 1,030** |
| 大运名称、顺序和起日一致 | 32,120 / 32,120 | 43,362 / 43,362 | 41,756 / 41,756 | 48,180 / 48,180 | **165,418 / 165,418** |
| 数值与原版显示一致（S 级） | 2,769 / 2,770 | 5,229 / 5,238 | 5,036 / 5,044 | 6,047 / 6,060 | **19,081 / 19,112** |
| 显示有差异、误差符合高精度上限（A 级） | 1 | 9 | 8 | 13 | **31** |

黄经、岁差和力量的显示一致率为 **99.84%**。主盘黄经最大绝对误差小于 0.005″。大运和分盘单独验收。三轮补样的 18,260 个分盘落座、3,486 个七曜力量分项和 4,648 行 D150 分段、编号及名称全部一致。

### 仍有差异或缺少参考的项目

- **31 处显示差异**分布在 Bhava Bala（9）、特殊上升点（7）、Sphuta（6）、时间型 Upagraha（4）、Shadbala（3）和岁差（2）。各项原值和上限见[差异报告](#验证)。
- **秒级交运**只核对了九段 Vimsottari 主期。1,494 个起止值中，918 个同秒，576 个相差 1 秒。相邻主期的交接在两栏各计一次。恒星太阳年的秒级校准取自首轮数据。子期和其他大运只验证到日期。
- **参考限制**包括 D150 缺少独立星座列、Panchanga 未提供交界时刻，以及 case25 的 A 组重启前后 Rahu 十盘计数不一致。
- **首次盲测**首轮 10 盘通过 282/300 项，[第二轮 20 盘](docs/JHora第二轮验收结果.md)通过 551/600 项，[第三轮 30 盘](docs/JHora第三轮验收结果.md)通过 819/900 项。第三轮首次有 5 盘通过高精度检查，[修复后回归](docs/JHora第三轮修复回归.md)为 30 盘。三批均已用于修复。

[正式验收](docs/JHora复刻验收标准.md)要求离散结果完全一致，连续误差不超过各项诊断线。[固定样本回归](docs/JHora复刻验收标准.md#95-固定样本的精度回归)要求每项至少达到 A 级，所有大运起日同日，主盘黄经、Kunda 和补样七曜六力分项达到 S 级。缺少有效参考的项目单列为未验收。

<details>
<summary>原有 20 盘的逐项误差与正式验收上限</summary>

以下数据来自 10 份文本和 10 份 PDF，使用默认 INI、锁定的 DE431 和扩展指标。文本包含 22 套分盘，PDF 包含 19 套。PDF 的 Arudha 只核对星座。

| 指标 | 实测结果 | 正式验收上限或要求 |
| --- | --- | --- |
| 普通行星黄经（不含月亮） | 最大 `0.0050″`，平均 `0.0027″`（120 个值） | ≤36″（更优 ≤10″） |
| 月亮黄经 | 最大 `0.0047″`，平均 `0.0023″`（20 个值） | ≤10″（更优 ≤1″） |
| Lagna | 最大 `0.0049″`，平均 `0.0022″`（20 个值） | ≤1′（更优 ≤30″） |
| Rahu / Ketu | 最大 `0.00472″`，平均 `0.0025″`（40 个值） | ≤36″（更优 ≤10″） |
| Nakshatra / Pada / Rasi / Navamsa 分类 | 主星体 `800` 项（20×10×4）全部一致 | 必须一致 |
| 出生 Panchanga | 四类名称、序号、已打印的剩余百分比及小时主星一致 | 名称及序号一致 |
| 当前配置兼容的 Varga D2–D144 | 文本 2,200 个、PDF 1,900 个落座全部一致 | 每个可比落座必须一致 |
| Vimsopaka | 720 项分数及百分比的最大差分别为 0.005 分和 0.005 个百分点，80 组最高分星体相同 | 两位小数显示精度，计入并列 |
| Vaiseshikamsas | 十盘和十六盘的 360 格均符合原版标注。空白仅能确认有利分盘数少于 2 | 有数值时须相同 |
| Chara Karaka 与行星状态 | 160 个角色、180 行年龄、清醒程度、情绪列表与活动均相同 | 逐项一致 |
| 时间型 Upagraha（Maandi、Gulika、Kaala 等） | 最大 `0.00502″`，平均 `0.0025″`（80 个值） | ≤5′（更优 ≤1′） |
| 太阳派生 Upagraha | 最大 `0.0050″`，平均 `0.0030″`（50 个值） | ≤5′（更优 ≤1′） |
| Bhava / Hora / Ghati / Vighati Lagna | 最大 `0.00499″`，平均 `0.00258″`（80 个值） | ≤5′（更优 ≤1′） |
| Varnada / Sree / Indu Lagna | 最大 `0.00495″`，平均 `0.0025″`（50 个值） | ≤5′（更优 ≤1′） |
| Kunda | 最大 `0.00476″`，平均 `0.00292″`（10 个值） | ≤5′（更优 ≤1′） |
| Pranapada | 最大 `0.00432″`，平均 `0.00219″`（10 个值） | ≤5′（更优 ≤1′） |
| V2 至 V12 | 110 个黄经最大差 `0.00487″` | ≤5′，分类一致 |
| Sphuta（按 §8.3 分型） | 40 个重要点最大差 `0.00495″`，100 个普通与多点相加项最大差 `0.00495″` | 重要点 ≤2′，普通与多点相加项 ≤5′ |
| Vimsottari / Ashtottari | Vimsottari 1,620 行、Ashtottari 1,280 行起日均相同 | 名称与顺序一致，仅日期 ≤1 日合格 |
| Ashtakavarga 已测范围 | Bhinna 1,920 格、含上升点的三列 Pinda 480 格、PDF 合计 SAV 120 格均相同 | 整数精确一致 |
| 七曜 Shadbala | 700 格按两位小数显示全部相同，总分最大差 0.00495 virupa，强度最大差 0.00489 个百分点，原版可区分的高低关系均保持 | 各列相差 ≤0.01，保留排序 |
| DigBala | 20 盘 `240/240` 个宫位值全部精确一致 | 正式误差 ≤1 virupa |
| DrigBala | 240 项最大差 0.00499 virupa（约 0.000083 Rupa） | ≤0.03 Rupa |
| Lord’s bala / Bhava 总分 | 宫主最大差 0.00495 virupa，总分最大差 0.00499 virupa，Rupa 列最大差 0.00495 Rupa。五列 1,200 项显示全部一致，20 盘排序一致 | ≤0.03 Rupa，排序一致 |
| 扩展大运 | 200 组名序全部一致，29,220 行起日全部同日 | 名序精确，日期差 ≤1 日 |
| AL / A2–A11 / UL | 240 个星座一致。文本另有 120 个精确经度，最大差 `0.00496″`，平均 `0.0026″` | ≤5′（更优 ≤1′），星座必须一致 |
| BB（Bhrigu Bindu） | 10 份文本最大差 `0.00496″` | ≤1′（更优 ≤10″） |

另做敏感性对照时，将 10 份文本中舍入后的岁差作为输入，PDF 保持默认设置，结果有 6 盘共 8 行起日相差 1 天。此对照单独报告。

Sudasa 跨双鱼和白羊的起宫规则、B 组 D150 的末段处理、MK 空缺时的补位、金星运动力参数、自动 True Pushya 上升点的微角秒校准和 Kopita 的 6° 日距边界均由样本推断。详见[推断依据和适用范围](docs/JHora第三轮修复回归.md)。

</details>

## 验证

在完成安装的环境中运行。正式验收是全量测试的子集，只跑全量测试时可省略第三行。

```bash
python -m pip install -e ".[test]"
python -m pip check
python -m pytest -q -ra jhora_replication/tests/test_formal_acceptance.py
python -m pytest -q -ra jhora_replication/tests
python -m scripts.compare_jhora --output-dir tmp/jhora
```

测试读取 [`cases/`](cases/) 顶层的 10 份文本和 10 份 PDF、[首轮索引](cases/待验收/索引.csv)的 27 组、[第二轮录入表](docs/JHora第二轮录入表.csv)的 26 组、[第三轮录入表](docs/JHora第三轮录入表.csv)的 30 组，以及 4 组配置对照。[阅读版 PDF](cases/阅读版/) 不重复计数。全量测试通过 3,853 项，其中正式验收 3,469 项。

最后一条命令在 `tmp/jhora/` 生成对照报告。

| 要核对的内容 | 查看文件 |
| --- | --- |
| 原有 20 盘的分项评级、逐项数值和未达 S 级的差异 | `precision-summary.csv`、`precision-fields.csv`、`precision-differences.csv` |
| 默认配置与打印岁差对照的起日差异、七曜力量明细 | `dasha-default.csv`、`dasha-printed.csv`、`shadbala.csv` |
| 补样逐盘汇总、主期秒差和 D150 分段明细 | `supplement-summary.csv`、`supplement-maha.csv`、`supplement-d150.csv` |
| 全部 103 组的汇总和 31 处显示差异 | `all/precision-summary.csv`、`all/precision-differences.csv`。分组明细见 `supplement/<组别>/` |

## 项目结构

| 用途 | 入口 |
| --- | --- |
| 排盘与配置 | [排盘入口](jhora_replication/engine.py) · [运行配置](jhora_replication/config.py) · [INI 解析](jhora_replication/jhora_config.py) · [星历](jhora_replication/ephemeris.py) · [结果处理](jhora_replication/postprocess.py) |
| 计算模块 | [分盘](jhora_replication/varga.py) · [力量](jhora_replication/bala.py) · [大运](jhora_replication/dasa_ext.py) · [行星状态](jhora_replication/planet_states.py) · [辅助点](jhora_replication/aux_markers.py) · [历法](jhora_replication/panchanga.py) |
| 验收与测试 | [验收标准](docs/JHora复刻验收标准.md) · [正式阈值与测试](jhora_replication/tests/test_formal_acceptance.py) · [全部测试](jhora_replication/tests/) · [补样清单](docs/JHora补样清单.md) |
| 数据工具 | [安装星历](scripts/install_ephemeris.py) · [生成对照报告](scripts/compare_jhora.py) · [提取 PDF 指标](scripts/extract_pdf_metrics.py) · [原版导出说明](cases/待验收/README.md) |

## 许可证

项目代码采用 [MIT 许可证](LICENSE)，与 Jagannatha Hora 官方无隶属关系。
