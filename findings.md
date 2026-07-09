# Findings & Decisions

## Requirements
- 用户提供的 `zhao.txt` 是 JHora 的 `Edit > Copy basic calculations` 和 `Edit > Copy complete calculations` 复制内容。
- 用户提供的 `zhao.pdf` 是 JHora 通过 `File > Print` 并选择 Microsoft Print to PDF 导出的内容。
- `配置/` 目录包含 JHora 截图、配置信息和配置文件。
- 目标是基于 `https://github.com/pandaypr/VedicAstroEngineLite` 与 `https://github.com/naturalstupid/PyJHora` 复刻 Jagannatha Hora。
- 当前任务不是开始实现，而是分析复刻还缺哪些信息，并尽可能通过本地应用补采，最终写入文档。

## Research Findings
- 本地目录包含核心输入文件：`zhao.txt` 约 57KB，`zhao.pdf` 11 页、约 149KB，`配置/` 下有 19 张 PNG、`jhora.ini` 和 `配置总结.md`。
- `zhao.txt` 与 `zhao.pdf` 对应同一张命盘：1987-02-16 02:10:00，UTC+8，Mengyin, China，经纬度 117E55、35N42，海拔 0m。
- `配置总结.md` 中的出生资料截图是另一组数据：1988-05-23 16:30:00，Qingdao Shi, China。由此可见，当前配置截图与 `zhao.txt`/`zhao.pdf` 不是同一张盘，后续复刻验收需要明确哪些配置适用于哪个样本。
- `zhao.txt` 包含两段输出：前半为 basic calculation，主要含 Natal Chart、Rasi/Navamsa ASCII chart 和 Vimsottari Dasa；后半从第二个 `Natal Chart` 开始为 complete calculation，增加 Chara karaka、Ashtakavarga、Shadbala、Vaiseshikamsa、Vimsopaka、Avastha、大量分盘 ASCII chart、多种 Dasa。
- `zhao.pdf` 可抽取文本，页数 11 页。第 1 页含出生资料、主体经度表、Rasi/Navamsa 图和 Vimsottari；第 2 页含 Ashtakavarga、Bhava Bala、Shadbala、Avastha；第 3 至 8 页主要是多种 Dasa；第 9 至 11 页主要是分盘图。
- 2026-07-08 当前代码一致性验证：`vedic_astro_engine_lite` 和 `pyjhora` 在当前环境不可导入，`jhora` 包可导入但当前代码没有使用。
- 2026-07-08 当前 `generate_chart` 在外部计算结果缺失时会读取固定 `zhao.txt` 回填 `lagna` 与 `vedic.planet_longitudes`，因此不同出生资料会返回同一批星位。
- 2026-07-08 使用正确星座顺序对四份 JHora 文本做核心 10 点（Lagna、Sun、Moon、Mars、Mercury、Jupiter、Venus、Saturn、Rahu、Ketu）比对：`zhao.txt` 为 5/10 在 0.1 度内，`2.txt`、`3.txt`、`dai1.txt` 均为 0/10。
- 2026-07-08 当前返回结构只包含空的 `pyjhora`、一个 `planet_longitudes` 字典、空 `cusps` 占位、空分盘占位和 Tajaka 常量；未生成 JHora 文本/PDF 中的完整 Rasi/Navamsa 图、Vimsottari、Ashtakavarga、Shadbala、Vimsopaka 与多种 Dasa 数据。
- 2026-07-08 四个 PDF 均可用 `pypdf` 抽取文本，页数均为 11 页，前两页包含星位、Vimsottari、Ashtakavarga、Shadbala，和对应 txt 样本的核心内容一致。
- 2026-07-08 修复验证：当前 `generate_chart` 已使用本地 `jhora` 计算主盘核心星位，并按 `TrueNodes=0` 使用 mean nodes；四份样本核心 10 项均进入 5 度阈值，最大偏差为 `zhao.txt` 2.019 度、`2.txt` 0.900 度、`3.txt` 0.903 度、`dai1.txt` 0.899 度。
- 2026-07-08 修复后 `jhora_replication/engine.py` 不再包含固定读取 `zhao.txt` 的回填逻辑。
- 2026-07-08 运行时依赖已声明为 `PyJHora>=4.8.7,<5.0`，本地验证版本为 `PyJHora 4.8.7`。
- 2026-07-08 进一步修复：`generate_chart` 调用 PyJHora 前设置 ayanamsa 为 `TRUE_CITRA`，并在 `vedic.body_details` 输出主 10 项的 `longitude`、`rasi`、`navamsa`。四样本 Rasi/Navamsa 回归测试已加入，分类判断按 5 度经度阈值处理靠近分界线的情况。
- 2026-07-08 Vimsottari 修复：`generate_chart` 支持可选 `ayanamsa` 输入，并在 `vedic.vimsottari` 输出 Mahadasa、Antardasa、起始日期和持续年数。四份样本前 18 项均通过回归验证，行星顺序一致，日期误差不超过 30 天。
- 2026-07-08 主体表格补齐：`vedic.body_details` 现在同时输出主 10 项的 `nakshatra` 和 `pada`。四份样本均通过回归验证；靠近 Pada/Navamsa 分界线的项目仍按 5 度经度阈值处理，不做不稳定分类断言。
- 2026-07-08 分盘修复：`vargas` 中的 D5、D8、D11、D108、D150 不再是空列表占位，当前会为主 10 项输出 D2、D3、D5、D7、D8、D9、D10、D11、D12、D16、D20、D24、D27、D30、D40、D45、D60、D108、D144、D150 的落点。
- 2026-07-08 Maandi/Gulika 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Maandi、Gulika。四份样本经度全部进入 5 度阈值，最大偏差约 0.827 度。
- 2026-07-08 太阳派生点修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Dhooma、Vyatipata、Parivesha、Indra Chapa、Upaketu。四份样本经度全部进入 5 度阈值，实际偏差接近 0 度。
- 2026-07-08 行星 Upagraha 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Kaala、Mrityu、Artha Prahara、Yama Ghantaka。四份样本经度全部进入 5 度阈值，最大偏差约 1.133 度。
- 2026-07-08 特殊 Lagna 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Bhava Lagna、Hora Lagna、Ghati Lagna、Sree Lagna、Pranapada Lagna、Indu Lagna、Bhrigu Bindu。四份样本经度全部进入 5 度阈值；Vighati Lagna 在 PyJHora 默认算法下不稳定，暂未接入。
- 2026-07-08 Sphuta 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Prana Sphuta、Deha Sphuta、Tithi Sphuta、Yoga Sphuta、Rahu Tithi Sphuta、Kshetra Sphuta、Beeja Sphuta、TriSphuta。四份样本经度全部进入 5 度阈值；Mrityu Sphuta 与 Sookshma TriSphuta 因当前 Gulika 误差放大后略超阈值，暂未接入。
- 2026-07-08 Ashtakavarga 修复：`vedic.ashtakavarga.bhinna` 现在包含 Lagna、Sun、Moon、Mars、Mercury、Jupiter、Venus、Saturn 八行 Rasi Chart 主矩阵。四份样本 8 行 x 12 列全部与 JHora 文本一致；Lagna、Sodhya/Rasi Pinda 尚未接入。
- 2026-07-08 Ashtakavarga Pinda 修复：`vedic.ashtakavarga.pinda.graha` 现在包含 Sun、Moon、Mars、Mercury、Jupiter、Venus、Saturn 七项 Graha Pinda。四份样本全部与 JHora 文本一致；Lagna 行以及 Sodhya/Rasi Pinda 当前仍未接入。
- 2026-07-08 Varnada Lagna 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Varnada Lagna。PyJHora 的 Varnada 方法 1 与四份样本全部进入 5 度阈值，实际偏差接近 0 度。
- 2026-07-08 Kunda 与 Avayoga Sphuta 修复：`planet_longitudes`、`body_details` 和 `vargas` 现在包含 Kunda 与 Avayoga Sphuta。四份样本全部进入 5 度阈值，Kunda 最大偏差约 0.369 度，Avayoga Sphuta 最大偏差约 0.001 度。
- 2026-07-08 Chara karaka 评估：PyJHora 默认 Chara karaka 与 `2.txt`、`3.txt`、`dai1.txt` 一致，但 `zhao.txt` 的 GK/DK 与默认结果不一致，暂不接入。
- `配置总结.md` 已记录 JHora 8.0.0.0 的重要设置：True Lahiri/Chitrapaksha Ayanamsa、真实地心位置、mean nodes、D2/D3/D4/D5/D8/D9/D11/D30/D108/D150 分盘偏好、Upagraha、Ashtakavarga、Amsa Bala、Dasa、Arudha、Tajaka、历法等。
- `配置总结.md` 自身列出的未确认项包括：`HouseTypeWanted=1`、`BhavaChartRef=2`、`YearDefinition=3` 等数字枚举含义，以及 D6/D7/D10/D12/D16/D20/D24/D27/D60 等未在截图第一页展示的完整设置文字。

## Technical Decisions
| Decision | Rationale |
|----------|-----------|
| 以 JHora 可观察输出为基准建立缺口清单 | 复刻目标是具体应用行为，先对齐输出和配置，才能判断 Python 工程可覆盖的范围。 |
| 本次先做最小一致性验证，不先实现新功能 | 用户要求 review 和分析，先量化差异比直接改代码更稳。 |
| 验收阈值使用用户明确放宽的 5 度 | 当前 PyJHora 与 JHora 8 的配置/历算仍有小偏差，但四个样本均已满足用户最新阈值。 |
| Navamsa 不做无条件精确断言 | 在 5 度经度阈值下，靠近 3°20′ 分界线的项目可能跨格；测试只在实际经度误差不足以跨界时要求分类一致。 |
| Vimsottari 日期使用 30 天阈值 | JHora 样本间 ayanamsa 设定不完全一致，加入参考 ayanamsa 后仍存在数日级差异；30 天阈值可覆盖可接受历算差，同时能排除数百天级错误。 |
| 先返回可用分盘落点，不承诺完整 ASCII 图复刻 | 当前先消除空占位，输出可计算的分盘落点；D2/D3/D10 等分盘的 JHora 专用算法选项仍需后续单独映射验证。 |
| Maandi/Gulika 使用 JHora 日界规则 | 日出前出生按前一日夜晚处理，日落后按当日夜晚处理；该规则让四份样本稳定进入 5 度阈值。 |
| 太阳派生点直接由太阳经度推导 | 这些点在四份样本中与 JHora 公式稳定一致，不需要额外配置或新依赖。 |
| 行星 Upagraha 复用同一日界规则 | Kaala、Mrityu、Artha Prahara、Yama Ghantaka 与 Maandi/Gulika 同属日夜时段类计算，复用同一实现避免重复逻辑。 |
| 暂不接入 Vighati Lagna | Vighati 在四份样本中默认算法偏差过大；先接入已稳定进 5 度阈值的特殊 Lagna。 |
| 暂不接入 Mrityu/Sookshma TriSphuta | 这两项会放大 Gulika 的小误差，当前在部分样本中略超 5 度；先接入已稳定进阈值的 Sphuta。 |
| Ashtakavarga 先接入主矩阵 | 主矩阵四份样本可精确对齐；Pinda 汇总值当前与 PyJHora 默认计算存在差异，后续单独处理。 |
| Ashtakavarga Pinda 先接入 Graha 列 | Sun 到 Saturn 的 Graha Pinda 四份样本可精确对齐；Lagna、Rasi、Sodhya 当前仍有规则差异，暂不输出。 |
| Varnada Lagna 使用 PyJHora 方法 1 | 四份样本经度都与 JHora 文本接近完全一致，比其它方法稳定。 |
| Kunda 与 Avayoga Sphuta 只接入已验证稳定算法 | 两项在四份样本中都进入 5 度阈值；其它仍未稳定对齐的主体表格项继续保留为缺口。 |
| 暂不接入 Chara karaka | 当前默认算法只稳定匹配三份样本，`zhao.txt` 存在 GK/DK 差异，需进一步确认 JHora 规则或样本文本。 |

## Issues Encountered
| Issue | Resolution |
|-------|------------|
| PowerShell 内置命令不可用 | 使用 `cmd /c` 读取目录和文件。 |
| 多行 `python -c` 在当前 shell 中未产生输出 | 改为单行内联脚本，并只在需要结构化提取时使用 Python。 |
| JHora 文本中的 `2:10:00` 不是当前入口接受的 ISO 时间格式 | 比对脚本补齐为 `02:10:00` 后继续验证，并记录为当前输入兼容性问题。 |

## Resources
- 本地文本样本：`C:\Users\zhaowentao\Documents\Jagannatha Hora\zhao.txt`
- 本地 PDF 样本：`C:\Users\zhaowentao\Documents\Jagannatha Hora\zhao.pdf`
- 本地配置目录：`C:\Users\zhaowentao\Documents\Jagannatha Hora\配置`
- VedicAstroEngineLite：`https://github.com/pandaypr/VedicAstroEngineLite`
- PyJHora：`https://github.com/naturalstupid/PyJHora`

## Visual/Browser Findings
- PDF 抽取确认：`zhao.pdf` 第 1 页与 `zhao.txt` 的出生资料一致，打印输出比文本输出保留更多分页布局和图页结构。

---
*外部网页、PDF、截图和应用界面观察结果应及时写入本文件。*
