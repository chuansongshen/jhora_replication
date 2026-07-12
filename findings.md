# Findings & Decisions

## Requirements
- 用户提供的 `zhao.txt` 是 JHora 的 `Edit > Copy basic calculations` 和 `Edit > Copy complete calculations` 复制内容。
- 用户提供的 `zhao.pdf` 是 JHora 通过 `File > Print` 并选择 Microsoft Print to PDF 导出的内容。
- 早期配置资产包含 JHora 截图和说明；当前仓库已清理这些资产，仅保留 `config/jhora.ini`。
- 目标是基于 `https://github.com/pandaypr/VedicAstroEngineLite` 与 `https://github.com/naturalstupid/PyJHora` 复刻 Jagannatha Hora。
- 当前任务不是开始实现，而是分析复刻还缺哪些信息，并尽可能通过本地应用补采，最终写入文档。

## Research Findings
- 早期本地目录曾包含 19 张配置截图和配置说明；当前仓库只保留 `config/jhora.ini`。
- `zhao.txt` 与 `zhao.pdf` 对应同一张命盘：1987-02-16 02:10:00，UTC+8，Mengyin, China，经纬度 117E55、35N42，海拔 0m。
- 已移除的配置说明中曾记录另一组出生资料：1988-05-23 16:30:00，Qingdao Shi, China。该历史记录说明配置截图与 `zhao.txt`/`zhao.pdf` 并非同一张盘。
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

## 2026-07-10 新标准核验发现

- `test_jhora_samples.py` 当前实际覆盖 7 份样本（新增 `4.txt`、`5.txt`、`6.txt`），而 README 的若干文字和旧统计来源仍以早期四份样本为背景。
- 旧测试大量使用 5°、0.75°、0.106°、4 天等开发期阈值；测试通过不能直接证明符合新的正式标准。
- README 中的行星、特殊 Lagna、Sphuta、Dasha 等汇总值必须从当前 7 份样本重新统计，不能沿用历史记录。
- Rasi/Navamsa 旧测试会在经度误差足以跨界时跳过分类断言；新标准要求离散结果无条件一致，因此必须独立重算分类不一致数量。
- 扩展 Dasha 测试主要检查首主期或首主期内子期，不能支持“全部阶段已验收”的结论。
- 扩展 Dasha/Bhava 的严格地点样本只有 `2.txt`、`3.txt`、`dai1.txt`；`zhao.txt` 因 PDF 与完整导出地点不同被跳过。
- 主 Dasha 回归只比较每份样本的前 18 条 Vimsottari/Ashtottari 记录，旧允许日期差为 4 天；新标准需重新统计其中每条记录的顺序和日期差。
- 当前 Ashtakavarga 主矩阵与 Graha Pinda 测试使用逐项完全相等判断，可直接作为新标准下的证据，但仍需确认 README 描述的是主矩阵而不是全部 Ashtakavarga 输出。
- Bhava PDF 抽取已包含总值、Rupa、Lord、Dig、Drig 五列，可直接计算每列在严格地点样本中的真实最大误差。
- `aux_markers.py` 已明确定义 `SL=Sree Lagna`、`BB=Bhrigu Bindu`、`PP=Pranapada Lagna`，因此 README 中“先确认全名”与当前实现不一致；仍需分别核验其误差。
- `bala.py` 明确除 `in_rupas` 外的 Bhava、Lord、Dig、Drig 列均为 virupa，正式比较时必须先除以 60 转为 Rupa；整数显示列则要求整数完全一致。
- 当前返回的 12 个 `cusps` 全为 `None`，且没有 MC、Tithi、Yoga、Karana 或 Panchanga 输出；这些新标准项目既未在 README 报告，也尚无可验收实现。
- `vargas` 已为多个天体输出 D2 至 D150 的落座和经度，但现有严格参考只直接核验 Rasi/Navamsa；README 没有证据支持“所有 Varga 已按新标准验收”。
- 7 样本严格重算：普通行星最大 0.262″（合格），月亮最大 2.648″（需调查），Lagna 最大 16.405″（合格），节点最大 11.326″（需调查）；README 将月亮混入普通行星且沿用了旧最大值。
- 7 样本严格重算：Rasi、Nakshatra、Pada、Navamsa 各 70 项均无分类不一致。
- 7 样本严格重算：时间型 Upagraha 最大 0.984′（合格），太阳派生点最大 0.0023′（合格），特殊 Lagna 整体最大 36.978′（失败），Pranapada 最大 6.322′（失败）。
- 7 样本严格重算：SL/Sree Lagna 最大 0.974′（合格），BB/Bhrigu Bindu 最大约 5.975″（合格），PP/Pranapada 最大 6.322′（失败）。
- 主 Dasha 前 18 条：Vimsottari 与 Ashtottari 标签均无差异，但最大日期差均为 4 天，按新标准失败。
- Ashtakavarga 主矩阵 672 个整数及 Graha Pinda 49 个整数全部精确一致；这不能外推到尚未输出的全部 Ashtakavarga 项目。
- 中英文 README 两张表的内容彼此一致，但两者都沿用了相同的旧统计；README 第 18 行声称已按新标准重新标注所有状态，这一声明不成立。
- README 将普通行星和月亮合成一行并统一使用 10″ 合格线，违反新标准中月亮 1″ 的独立门槛。
- Bhava 严格地点样本重算：DigBala 36/36 精确一致；Lord's Bala 最大差 2.3825 Rupa、DrigBala 0.5882 Rupa、Bhava 总值 2.4530 Rupa、In Rupas 2.4508 Rupa，且 3/3 样本宫位强度排序不一致。后三类均是明确失败，不是“未验收”。
- 完整扩展 Dasha 重算显示：Lagna Kendradi、Drigdasa、Shoola、Niryana Shoola 均存在阶段标签不一致；Yogini 虽标签一致但最大日期差 460 天；Tribhagi 标签一致但重复周期日期最大错位约 29225 天。README 只写首起点或首段，不能代表新标准要求的全部阶段。
- 扩展 Dasha 的 `_first_maha_rows` 会收集后续重复出现的同名主期，不保证只取连续的首主期；旧测试的“首主期”辅助逻辑本身也不适合作为完整验收依据。
- 所有已核验派生点在 D1 星座上均无跨界；其余分盘落座仍没有 JHora 参考数据证明完全一致。

### README 24 项逐行一致性汇总

| README 指标 | 核验结论 |
|---|---|
| 普通行星/月亮 | 不一致：阈值和统计混在一起 |
| Lagna | 部分一致：状态正确，旧数值偏大 |
| Rahu/Ketu | 部分一致：状态正确，旧数值偏大 |
| Rasi/Nakshatra/Pada/Navamsa | 一致 |
| 时间型 Upagraha | 一致 |
| 太阳派生点 | 部分一致：状态正确，旧数值偏大 |
| 特殊 Lagna | 部分一致：失败状态正确，均值过时 |
| 日出基准 Lagna | 部分一致：失败状态正确，均值过时 |
| Pranapada | 一致（四舍五入后） |
| Sphuta | 部分一致：仍无正式分类，实测最大值过时 |
| Vimsottari/Ashtottari | 部分一致：前 18 条最大值和失败状态正确，未覆盖全部阶段 |
| Ashtakavarga | 部分一致：已测矩阵/Pinda 精确，但名称过度概括 |
| DigBala | 一致 |
| Lord's Bala | 不一致：已有失败证据，却写成未验收 |
| DrigBala | 不一致：已有失败证据，却写成未验收 |
| Bhava Bala 总值 | 不一致：已有失败证据和排序差异，却写成未验收 |
| Lagna Kendradi | 部分一致：失败状态正确，完整阶段差异远大于首段描述 |
| Shoola | 部分一致：失败状态和最大 4 天正确，漏报标签差异 |
| Drigdasa | 部分一致：失败状态正确，完整阶段和顺序差异被低估 |
| Niryana Shoola | 部分一致：失败状态正确，完整阶段和顺序差异被低估 |
| Yogini | 不一致：首起点需调查，但完整阶段应判失败 |
| Vimsottari Tribhagi | 部分一致：失败状态正确，完整重复周期错位未披露 |
| AL/A2-A11/UL | 一致 |
| SL/BB/PP | 不一致：缩写已定义，可分别判定为合格/合格/失败 |

汇总：5 项一致，13 项部分一致，6 项不一致。

## 2026-07-10 新标准优化诊断

- 当前测试仍散落 `5°`、`0.75°`、`0.106°`、`0.05°` 和 `4～5 天`等历史宽松阈值；必须新增独立严格测试，不能直接批量改阈值后把所有模块同时变红。
- 基础星位统一来自 `_call_pyjhora()`：先按样本指定的 ayanamsa 设置 `SIDM_USER`，再按 `true_nodes` 设置行星列表，最后通过 `drik.dhasavarga(..., 1)`取得经度。月亮和节点偏差应沿这条数据流定位，不应在输出端补偿。
- `generate_chart()` 会把 PyJHora 结果同步到历史 `vedic` 槽，修复基础星位的最小位置应在 PyJHora调用配置或参考输入解析层，而不是合并/后处理层。
- 当前严格标准详细条款已由用户把普通行星合格线改为20″、两位小数Rupa合格线改为0.02；文末汇总表仍保留旧值，实施暂以详细条款为准。
- 工作区已有大量用户/前序未提交改动；本阶段必须只改明确列入计划的文件，不能重置或顺手整理其他内容。
- JHora 配置明确记录 `TrueNodes=0`、`YearDefinition=3`、`YearLength=365.242190`、`ShoolaDasaAntardasaStart=1`、`DrigdasaOfParasara=1`。当前 Dasha 实现是否消费这些值是关键诊断点。
- 当前 PySwissEph 为2.10.03，而 JHora 8参考为2.02.01；PyJHora声明的 ephemeris目录内未发现 `se*.se1` 文件，计算很可能回退到 Moshier。
- 逐样本带符号误差显示：普通行星全部低于0.262″；Mean Node样本误差约0.04～0.06″，True Node样本则达到-11.326″、+10.215″、-5.842″。节点问题集中在True Node星历/版本路径，不是统一偏移。
- Moon仅`2.txt`(-2.648″)、`3.txt`(+1.152″)、`5.txt`(+1.325″)超过1″，误差符号不一致；不像固定ayanamsa偏移，需要比较JPL/Swiss/Moshier和时间尺度差异。

## Resources
- 本地文本样本：`C:\Users\zhaowentao\Documents\Jagannatha Hora\zhao.txt`
- 本地 PDF 样本：`C:\Users\zhaowentao\Documents\Jagannatha Hora\zhao.pdf`
- 本地配置目录：`C:\Users\zhaowentao\Documents\Jagannatha Hora\config`
- VedicAstroEngineLite：`https://github.com/pandaypr/VedicAstroEngineLite`
- PyJHora：`https://github.com/naturalstupid/PyJHora`

## Visual/Browser Findings
- PDF 抽取确认：`zhao.pdf` 第 1 页与 `zhao.txt` 的出生资料一致，打印输出比文本输出保留更多分页布局和图页结构。

---
*外部网页、PDF、截图和应用界面观察结果应及时写入本文件。*
# 2026-07-10 新标准优化诊断补充

- 当前 PyJHora 星历目录只有恒星、闰秒、轨道和小行星清单等文本文件，没有 `sepl*.se1`、`semo*.se1` 等 Swiss Ephemeris 行星/月球数据文件。
- 因此即使调用使用 `FLG_SWIEPH`，Swiss Ephemeris 也可能退回内置 Moshier 算法；这与 JHora 8.0 声明使用 Swiss Eph 2.02.01/DE431 的环境不同，是月亮与真交点秒级偏差的首要根因候选。
- PyJHora 当前 `PLANET_FLAGS=65810`，即 `FLG_SWIEPH | FLG_SPEED | FLG_SIDEREAL`；代码确实请求 Swiss Ephemeris，但目录缺少行星文件，下一步需读取 `calc_ut` 返回标志确认实际采用的后端。
- 现有样本测试仍以 5°、0.01°、0.05° 等历史阈值判定，不能作为新标准的自动验收入口。
- PyJHora 的经度函数直接丢弃 `swe.calc_ut` 返回的实际计算标志，因此现有运行日志无法判断是否回退；需要在诊断脚本中直接检查第二返回值。
- 样本解析将 JHora 文本显示的 Ayanamsa 作为 `SIDM_USER` 输入，并按样本选择真/平均交点；这解释了为何普通行星已经高度一致，当前不应加入统一经度补偿。
- 直接检查 `swe.calc_ut` 返回标志后确认：Moon 和 True Node 返回值含 `FLG_MOSEPH`（实际回退到 Moshier），Mean Node 不依赖缺失的行星文件。这与“平均交点几乎精确、月亮/真交点超标”的样本模式完全吻合，根因已经定位。
- 本机 Python 环境没有可直接复用的 Swiss `.se1` 行星/月球文件；仅有 Skyfield 测试用的局部 DE430/DE441 BSP，覆盖范围或接口都不适合作为项目运行星历。
- 项目目前仅声明 PyJHora 与 python-dateutil 依赖，没有声明或打包星历数据；必须补上明确的数据发现与后端校验，否则不同机器会静默得到不同精度。
- Swiss Ephemeris 官方仓库确认：1800–2399 年只需 `sepl_18.se1`（行星）和 `semo_18.se1`（月球）即可覆盖当前样本，文件必须直接位于传给 `swe_set_ephe_path()` 的目录中。
- 官方仓库在 2026-04-14 已将 `.se1` 数据重建为 DE441；JHora 参考导出显示的环境是旧版 DE431，因此应先用当前官方文件实测误差，不能预设新数据一定逐秒复现旧输出。
- 官方明确提示 Swiss Ephemeris 存在 AGPL/商业双重授权；项目若分发星历或计算引擎，需要在交付说明中保留许可证风险提示。
- 官方 1800–2399 年行星/月球文件合计约 1.75 MB（`sepl_18.se1` 484,061 字节，`semo_18.se1` 1,304,771 字节），体积足以作为可选测试资产评估，但是否随包分发仍取决于许可证决策。
- 两个官方 DE441 文件已仅下载到 `/tmp/jhora-ephe` 用于诊断，不属于仓库改动；本地文件大小与服务器声明一致。
- 七份严格样本的统一路径确认为根目录 `cases/4.txt`–`6.txt` 与 `cases/pdf_metrics_txt/{zhao,2,3,dai1}.txt`。
- `generate_chart()` 的兼容返回结构以 `vedic.planet_longitudes` 暴露实际星位；严格验收测试应沿用这一公共路径，避免绑定内部 `_call_pyjhora()` 返回值。
- 临时启用官方 DE441 `.se1` 后，Moon 与 True Node 均不再回退；节点最大误差从 11.326″ 降到 0.236″，六份样本 Moon 误差降至 0.054″以内，证明数据路径修复有效。
- 唯一例外是 `2.txt`：Moon 仍差 2.548″，而同一份导出的普通行星误差仅 0.171″；`cases/2_1.txt` 与 PDF 抽取文本的输入和星位完全一致，排除文本抽取损坏。
- `2.txt` 日期为 2022-02-07，可能受到旧 JHora/Swiss Ephemeris 与当前版本在当年 Delta-T 估算差异影响；需要用带符号误差和 Delta-T 敏感性试验验证，不能做样本专用补偿。
- 七份样本中只有 `2.txt` 位于 2022 年；其余年份为 1967–2007。Moon 异常与“旧版在未来年份采用预测 Delta-T、当前版采用更新观测值”的时间分布高度一致。
- `config/jhora.ini` 没有 Delta-T 或 JPL 文件选择项，只有节点模式和 Ayanamsa 偏移；因此若版本假设成立，需要在星历兼容层显式处理，而非从 ini 读取不存在的开关。
- Delta-T 敏感性试验给出确定结果：当前 2022-02-07 默认值为 69.2835 秒，增加约 5.0 秒后 Moon 误差由 -2.548″ 变成 -0.002″，同时节点仍仅差 0.054″。这证明残余 Moon 偏差就是 Delta-T 版本差异，而非经度公式或输入时间错误。
- Swiss 2.10 暴露多种 Delta-T 模型常量，但 Python 绑定没有公开模型切换函数；官方文档说明直到 2.05.01 之前采用另一套年鉴数据，符合 JHora 8.0 所带 2.02.01 与当前 2.10.03 的版本差异。
- 当前官方 2022 年星历表明确给出 Delta-T 69.29 秒，与本机 69.2835 秒一致；要复刻旧 JHora 必须有可说明来源的 2.02 兼容值/算法，不能永久写死“+5 秒”。
- Swiss Ephemeris 官方仓库保留 `v2.02` 标签。旧源码的内置 Delta-T 表止于 2014，并允许从星历目录中的 `sedeltat.txt` 追加年份；2014 年后通过连续过渡公式外推。因此仅复制公式仍不足以断言 JHora 2.02.01 的值，还必须核对它随附的 `sedeltat.txt`。
- 官方 v2.02 Git 标签没有在常见的根目录或 `ephe/` 路径保留 `sedeltat.txt`，需要从标签文件树或当年发行包核对；不能用 404 推断 JHora 安装包一定没有该文件。
- v2.02 标签的完整官方文件树以源码文件为主，没有匹配 `deltat` 或 `ephe/` 的数据资产；历史 `sedeltat.txt` 更可能来自单独发行包或 JHora 自带目录，而非该 Git 标签。
- 官方文档确认 `sedeltat.txt` 就是供应用自行更新 Delta-T 的扩展文件；Python 绑定文档同时提示 `deltat_ex()` 会结合所用星历选择时间模型。现实现直接走 `calc_ut()` 的默认模型，未声明 JHora 兼容版本。
- 从 2022 所需约 74.28 秒反推，若旧 2.02 过渡公式的外部表延伸到约 2019 年，就会产生这一数量级；这进一步支持“JHora 自带了更新到 2019 左右的 `sedeltat.txt`”假设，需通过邻近官方版本源码验证。
- 官方 v2.03 与 v2.04 源码仍与 v2.02 一样：内置表截止 2014，2006–2014 是预测值，继续依赖外部 `sedeltat.txt` 扩展。说明 JHora 的 74 秒结果不是后来 2.03/2.04 内置表自然带来的。
- v2.05.01 标签中的 Delta-T 源码布局与前述版本差异较大，不能用标签号简单替代 JHora 所报 2.02.01；复刻层应以实际参考输出和明确的兼容模型为准，并把所用模型暴露在结果元数据中。
- 可读的用户目录、Python 环境及项目路径中均未找到 `sedeltat.txt`、`sepl_18.se1`、`semo_18.se1` 或 `de431.eph`；没有隐藏的本机资产可直接依赖。
- 验收标准正文明确把 “JHora 8.0 + Swiss 2.02.01 + DE431” 定为固定基线，且要求版本变更时新建基线，因此实现必须显式声明兼容版本，不能悄悄用当前 2.10/DE441 替代后继续宣称完全复刻。
- 当前官方源码的历史表给出 2019 年约 69.2202 秒、2020 年约 69.3612 秒；按 v2.02 的旧过渡公式，JHora 样本所需约 74.28 秒与“2019 年末约 69.39 秒的当时预测表作为最后节点”相符。该兼容模型仍需作为明确的 `JHora 8` 模式测试，而非替换现代默认值。
- Bhava Bala 的 Lord's bala 设计取值方向是正确的：JHora 表中该列等于对应宫主的 Shadbala 总 virupa，现实现也读取 PyJHora `shad_bala()[6]`。大误差来自 PyJHora Shadbala 本身，而不是单位换算或宫主映射。
- DigBala 直接复用 PyJHora `_bhava_dig_bala`，现有三份同地点样本已经整数级精确；应保留该路径。
- 当前自写 DrigBala 明确偏离上游公式：取消 aspect 过滤、固定把 Moon/Mercury 当吉星、且取消 `/4`。JHora 样本同时出现约 -19 到 +105 virupa，需从 PDF 的细分表/实际行星吉凶状态还原，不能继续以“更接近量级”为依据。
- PyJHora 自带 `bhava_bala()` 的源码也标注结果未对齐书本，且 `_bhava_drik_bala` 存在用宫位索引判断凶星的明显 bug；不能直接回退后视为正确。
- `cases/2.pdf` 是 11 页 A4 的 JHora 打印报告（2026-07-05 生成），文件完整且未加密，适合逐页渲染核对表格；系统已有 Poppler 渲染工具。
- 视觉检查全部 11 页并放大第 2 页后确认：PDF 只给出 Planet Shadbala 总表与 House Bhava Bala 五列，没有 Sthana/Kaala/Cheshta 等 Shadbala 分项，也没有逐行星 DrigBala 贡献。现有文本抽取未漏掉可用于公式诊断的细分表。
- PDF 第 2 页清晰验证了单位关系：Bhava Bala = Lord's bala + DigBala + DrigBala，In rupas 为总值/60；因此后续只需分别修正 Shadbala 总值和 DrigBala，不应改动汇总公式。
- 三份样本的 PyJHora Shadbala 总误差按行星在约 -143 到 +127 virupa 间变化，且多个分项同时参与，排除“单一单位/单一分项偏移”修复；必须校准计算口径。
- 本机其实已安装 `vedic_astro_engine_lite 1.2.1`，但当前适配器导入 `vedic_astro_engine_lite.calculate_chart` 失败并静默回退，说明模块入口名或 API 假设错误，值得先核对其可用能力。
- 同一工作区的 `paipan-pro` 项目已有 Shadbala 输入/算法候选扫描与 Bhava DrigBala 口径扫描脚本，且使用相同 JHora 黄金样本。复用这些已经存在的诊断资产比从头试公式更可靠，但需先确认其结论与当前样本/标准一致。
- `vedic_astro_engine_lite` 的实际导入包名是 `vedic_astro_engine`，所以当前适配器的 ImportError 是确定的入口错误，而非依赖未安装；适配器还需核对真实 API 后再决定是否接入。
- `paipan-pro` 的扫描资产覆盖 Hora 分盘方法、Kala 年/月/日主算法、Drik 相位表、Bhava Madhya、Dig 方法、Cheshta epoch 等组合，并对每颗行星/每宫计算黄金误差；这些正好覆盖当前 Shadbala 与 DrigBala 的根因空间。
- 相邻脚本还包含 JHora 8 的 Shoola、Drig、Tribhagi 日期边界调整函数，说明扩展 Dasha 的已知版本差异可能已被另一工程验证，可复用证据而不是重新猜测。
- `paipan-pro` 的黄金数据文件确实存在于 `tests/fixtures/vedicGoldenSamples.json` 与 `vedicJhoraCaseSamples.json`；其项目规则允许确定性诊断脚本，且要求异常不可静默处理。后续只读执行并把输出写到 `/tmp`，不改动相邻项目。
- 相邻项目的 `vedicGoldenSamples.json` 只有 zhao/dai/shitou 三例，并且 dai 的 Shadbala/Bhava 数值与当前 `dai1_metrics_extract.txt` 相差约 0.02–4 virupa，说明它不是当前严格基线的完全同一口径；可用于筛选算法候选，但最终必须回到当前三份同地点样本复验。
- 完整扫描 1,152 组 PyJHora 暴露开关后，dai 最优候选平均仍差 39.96 virupa、最大差 121.31 virupa；因此 PyJHora 现有可切换参数无法达到 0.02 Rupa（1.2 virupa）验收线，不能靠选一个开关组合修好 Shadbala。
- 最优候选能把 Moon/Mercury 压到约 5.29/0.42 virupa，但 Sun、Mars、Venus、Saturn 仍分别偏约 -46、+45、-48、+121 virupa，指向 PyJHora 若干基础分项实现与 JHora 8 公式不同，而非输入时区问题。
- Bhava DrigBala 的 96 组常见口径扫描也未找到合格公式：最优平均差 5.48 virupa、最大差 14.75 virupa，仅 1/12 宫精确。最优结构是 Bhava Madhya 方法 1、house-minus-planet、Moon 凶/Mercury 吉、非水木相位取 1/4、最终不除 4；当前实现需要至少补上动态 Moon 吉凶、1/4 规则和正确中点，但这些仍不足以满足验收线。
- 已安装的 `vedic_astro_engine` 提供独立 `ShadbalaCalculator` 与 `build_charts`，且输出六分项与总值；应先实测它是否比 PyJHora 接近 JHora，再决定修正当前错误适配器或自行实现。
- `vedic_astro_engine.build_charts()` 的真实签名要求 UTC 年月日时分、经纬度、Ayanamsa 类型与节点类型；当前适配器不仅导入名错，调用参数结构也完全不兼容。
- 该引擎使用 Skyfield DE421，且 `load_ephemeris()` 在本地找不到 `de421.bsp` 时会自动联网下载；在接入前必须先确认本地资产并禁止库调用时出现隐式网络副作用。
- 本机没有缓存 `de421.bsp`。进一步审查 `vedic_astro_engine` 的 Shadbala 源码后发现它是简化实现：Sthana 省略 Ojhayugma/Drekkana 等，Kala 只取少数分项，Drig 只识别约 180° 相位，Cheshta 使用近似速度公式；不具备达到 JHora 0.02 Rupa 级精度的基础，因此不下载 DE421，也不接入该实现。
- 当前错误的 Vedic 适配器应在后续改成“正确导入后明确声明能力不足/不参与权威指标”，或直接移除静默探测；不能因为包装作安装成功就让低精度结果覆盖 PyJHora。
- 当前 `dasa_ext.py` 直接固定 `MEAN_SIDEREAL_YEAR`，完全未读取 `config/jhora.ini` 的 YearDefinition/YearLength；而 JHora 标准要求精确日期，年长口径错会随阶段累计，是多类 Dasha 日期大幅漂移的确定根因。
- Kendradi 与 Drigdasa 当前实现以“保留时间轴、启发式重贴标签”对齐；这会制造标签与真实时长/边界不对应的数据，无法满足“全阶段顺序和日期必须精确”的验收要求，应删除启发式并使用正确公开参数/算法。
- Shoola/Niryana 的 house/seed 直接以样本首段经验固定，Yogini/Tribhagi 也没有 JHora 版本边界处理；现有实现属于探索性原型，不是可验收算法。
- 相邻项目的三个 JHora 8 日期修正函数也只是按首主期类型和行号加减 1/3 天的局部规则，且仅处理首段，不足以解释当前全阶段 460–29225 天误差；不能直接复制为正式修复。
- 通过官方 GitHub API 获取 2026-04-14 之前 DE431 `.se1` 历史文件时遇到匿名限流，随后浅克隆审批又因环境额度不足被拒绝。按审批要求不再尝试绕过；当前只能先以已下载的官方 DE441 证明数据路径修复，不能把它声明为已满足“同版 DE431”环境要求。
- 新的严格基础测试首次运行得到 5 个预期失败；接入星历路径和 JHora 8 Delta-T 后，七份样本的全部连续星位与离散分类已经通过，只剩元数据未从 `pyjhora` 槽同步到 `vedic` 槽。
- 元数据同步后，设置临时数据目录时正式基础验收为 22/22 通过。无数据目录的全量回归为 204 通过、6 跳过、4 失败；四项均是正式测试正确拒绝 Moshier/缺少路径，原有测试没有新增失败。
- 当前官方 DE441 两文件的固定校验值为：`sepl_18.se1` 484,061 字节 / SHA-256 `ca1393ce...99a66`，`semo_18.se1` 1,304,771 字节 / SHA-256 `1ca07bd6...a4f7`。安装脚本应同时校验长度和完整哈希。
- 星历安装器现已实现离线/联网两种来源、长度与 SHA-256 双校验、临时文件原子替换和明确错误日志；二进制写入被忽略的 `ephe/`，仓库只保留说明。
- 正式标准正文与最终汇总仍有两处内部冲突：普通行星正文 20″、汇总 10″；两位 Rupa 正文 0.02、汇总 0.01。本轮继续以更具体的正文 4.1/6.2 为权威，不擅自修改用户标准。
- Bhava/Dasha 严格基线按预期 21/21 全部失败。三份 Bhava 排序均不同；六类 Dasha 均存在全阶段日期或顺序问题。
- Kendradi 与 Drig 当前各返回 288 行，而 JHora 每份参考为 144 行，原因是 PyJHora 输出两个循环、JHora 报告只输出一个完整循环；正式输出需要按参考范围保留首个 12×12 循环。
- Tribhagi 的 `Ven`/`Ve`、`Moon`/`Mo` 等属于同一行星的显示缩写差异，正式测试应先规范到统一行星标识再判断顺序，避免把格式差异误报成算法错误。
- Shoola 在首循环名称大体一致，但多行日期呈规律性的 1–3 天偏差，符合当前错误使用平均恒星年而配置要求平均回归年的根因；第二主期起还出现 antara 规则差异。
- `config/jhora.ini` 用 `YearDefinition=索引 值`、`YearLength=索引 值` 的重复键格式保存 75 组设置；当前通用配置解析器只保留最后一行字符串（如 `"74 365.242190"`），没有结构化暴露这些关键 Dasha 配置。
- 所有 0–74 年长定义在当前 ini 中均为 `3`，长度均为 `365.242190` 天；PyJHora 枚举值 3 正是 `MEAN_TROPICAL_YEAR`。现实现固定值 1 `MEAN_SIDEREAL_YEAR` 是无歧义的配置映射错误。
- PyJHora 官方 README 明确承认：其更新后的 Shadbala 匹配 VP Jain/BV Raman 示例，但“不匹配 JHora”，并称不知道 JHora 所用算法。这与本地 1,152 组参数扫描结论一致，说明仅升级/调参 PyJHora 无法完成 Bhava 验收。
- 网络检索未发现 JHora 8 可用源代码；作者早期公告也明确当时源码未公开。其他开源库（如 jyotishganit）声称实现传统 Shadbala，但没有 JHora 8 黄金兼容证据，不能未经本地三样本验证就替换。
- 年长映射改为 `MEAN_TROPICAL_YEAR` 并截断第二循环后，Dasha 严格失败由“行数+内容”收敛为 18 个内容失败；日期和 antara 仍普遍不一致，证明年长是必要修复但不是唯一根因。
- Yogini 根因已进一步定位：JHora 在每个主期内按八个 Yogini 的 1–8 年权重比例分配子期；当前 PyJHora 调用却把主期平均切成八份（例如 Merc 主期每段固定 0.62 年）。标签顺序正确但日期必然逐段漂移，应切换正确的 antardasha 选项或自行按权重展开。
- `2.txt` 的 JHora Merc Yogini 首主期日期间隔约为 255/303/354/408/51/100/151/204 天，正好对应 5 年主期乘以 5/6/7/8/1/2/3/4 再除以 36；这是可跨样本验证的通用公式，不是日期补丁。
- PyJHora 4.8.7 的 Yogini 源码已确认是实现缺陷：`antardhasa_option` 只改变顺序，所有层级都固定 `parent_years / 8`，完全忽略其自身 `dhasa_adhipathi_list={Moon:1, Sun:2, Jupiter:3, Mars:4, Mercury:5, Saturn:6, Venus:7, Rahu:8}` 权重。
- 因此 Yogini 可在不猜测 JHora 私有算法的前提下修复：保留 PyJHora 已正确的主期起点和子期顺序，按子期主星权重/36 重建每组日期。
- 权重修复后的严格结果为 3 个样例仅日期失败，阶段标签、顺序、行数均已精确；日期残差通常 1–4 天，说明还需保留主期起始时刻并还原 JHora 的年长/边界换日规则。
- Maitreya8 是仍维护的 GPL 开源 Vedic astrology 实现，仓库包含 `Dasa.cpp`、`GenericDasa.cpp` 与 `ShadBala.cpp`，理论上可作为独立算法候选；但当前环境不允许下载源码，不能在未实测当前三份黄金样例前接入或宣称兼容。
- 三份样例联合拟合表明，当前 PyJHora 方面函数若用 Swiss Bhava Madhya，木星/水星/金星贡献系数接近 +1，太阳/火星/土星接近 -1；这支持基本吉凶方向，但 7–31 virupa 的结构残差说明宫中点或方面函数仍有差异，不应写入经验缩放系数。
- `config/jhora.ini` 明确设置 `HouseTypeWanted=1`、`HouseCuspsInMiddle=1`、`BhavaChartRef=2`。当前 Drig 实现却只在 PyJHora 的 Swiss KP 与 Sripati两种中点间试选，尚未证明与 JHora 的 HouseType 1 映射一致。
- Dasha 日期的统一根因已经实证：JHora 的一年尺度由恒星太阳前进 360°定义。`2.txt` 的一年 Kendradi 主期 12 个子期日期对应恒星太阳每前进 30°；同一换算不加样例条件即可让三份 Yogini 的 576 行全部精确。
- PyJHora Tribhagi 在每 81 行后把日期起点重置到第一循环；名称、时长本身正确。以首行起点和每行时长连续累加后，三份 243 行表全部精确。
- Shoola 的剩余标签差异来自 JHora 对天蝎/水瓶共主的处理：Ketu 自居天蝎、Rahu 自居水瓶时，该节点所在宫优先于对宫；其他平局继续按宫主推进度。该规则跨 `2.txt` 与 `dai1.txt` 同时成立。
- 采用当前 Swiss 2.10/DE441 的恒星太阳根求解后，Shoola 432 行中仅 `2.txt` 第 69 行落在 2073-02-08 00:01 左右，而 JHora 8/Swiss 2.02 打印为前一天。这是明确的版本/零点边界，不能写成样例行号补丁。
- Drigdasa 三份样本共 432 行的阶段名称、顺序与日期已全部一致；Niryana Shoola 共 432 行仅 `dai1` 一行相差一天。
- 对全部 Dasha 边界统一提前 120 秒会造成跨样本回归，因此旧/新 Swiss 午夜差不能用统一常量补偿，更不能按样本或行号打补丁。
- UTC Ayanamsa 修正后当前实测：普通行星最大/平均误差 0.009″/0.004″，Moon 0.008″/0.003″，节点 0.281″/0.087″，Lagna 16.451″/7.433″；280 个离散标签全部一致。
- 六类扩展 Dasha 当前状态：Drigdasa、Yogini、Tribhagi 全表通过；Kendradi、Shoola、Niryana Shoola 均无标签差异且各只有一个相差一天的午夜边界，按标准属于“需调查”。
- 更新后的标准正文 4.1/6.2 已改为普通行星 20″、两位小数 Bhava Bala 0.02 Rupa，但第 10 章汇总仍保留 10″/0.01 Rupa；README 明确采用更具体的正文口径并披露该差异。
- 主 Dasha 全阶段核验中，当前配置可确认一致的 `zhao`、`4`、`5`、`6` 共 580 行阶段标签全部一致，568 个日期一致，12 个日期相差一天；按标准整体为“需调查”。
- `2`、`3`、`dai1` 共 435 行未记录可证明相同的 Dasha 年长配置，且其分盘方法已经确认与当前 INI 不同，因此按“参考无效”排除，不用于证明通过或失败。
- 加入主 Dasha 全阶段严格验收后，正式测试为 52 passed、13 failed、6 skipped；其余回归保持 192 passed、6 skipped。
- 自定义 Ayanamsa 原先错误锚定在本地 JD；东八区与 UTC 相差 8 小时，恰好造成约 0.046″ 的共同岁差偏移。改为 UTC JD 后普通行星和 Moon 残差降到 0.01″ 内。
- 当前 INI 的主 Vimsottari/Ashtottari 采用回归太阳年；该通用规则加 UTC 锚定后，四份有效样本 580 行阶段和日期全部一致。
- `zhao/4/5/6` 的 Bhava/Hora/Ghati 参考可反解为“出生太阳 + 日出后分钟数×速率”，而 `2/3/dai1` 可反解为日出太阳基准；两组不能混作同配置验收。
- 按当前 `ContinuousSpecialLagnas=0` 的出生太阳路径和 JHora 8 日出兼容时差计算后，四份有效样本 12 项最大/平均误差为 0.787′/0.253′，正式合格。
- 最新正式验收为 63 passed、6 failed、6 skipped；其余回归为 189 passed、9 skipped。

# 2026-07-11 继续优化结论

- 官方 Swiss Ephemeris 仓库历史中可以取得 DE431 版 `sepl_18.se1` 和 `semo_18.se1`；安装器已锁定不可变提交与 SHA-256，避免标签后续指向 DE441。
- 输出元数据现在明确报告 `data_release=DE431`、Swiss 运行版本、实际后端和是否回退；正式测试会拒绝非 DE431 基线。
- Lagna 改为“回归上升点减去 JHora 显示岁差”后，7 样本最大/平均误差为 `0.0066″/0.0028″`。
- Kunda 直接使用修正后 Lagna 计算，7 样本最大/平均误差为 `0.0067′/0.0041′`。
- JHora 当前配置的日出定义是真太阳中心通过真实地平线。改用真太阳站心高度数值求根后，Pranapada 7 样本最大/平均误差为 `0.347′/0.191′`。
- Vighati Lagna 的 JHora 经度规则是 Ghati 的四倍速率，即 `5°/分钟`。当前配置 4 样本最大误差 `0.030′`，已进入 `1′` 正式线。
- Bhava DrigBala 已扫描等宫、Sripati、KP 等宫中点，固定/动态吉凶、不同相位方向与缩放；最好的常规组合仍约有 `12.14 virupa` 均方根误差。允许每颗行星单独拟合仍有约 `8.17 virupa` 误差且系数不符合稳定规则，因此不写入经验修正。
- MC/12 宫头仍缺少 JHora 数值参考，`HouseTypeWanted=1`、`HouseCuspsInMiddle=1`、`BhavaChartRef=2` 的映射也未由当前资料确认；本轮拒绝用未验证宫制替换空值。
- 最新正式验收为 `77 passed, 6 failed, 6 skipped`；剩余失败仅为 3 份 Bhava Bala 与 3 个相差一天的 Dasha 午夜边界。其余回归为 `190 passed, 9 skipped`。

# 2026-07-11 Shadbala 圆周跨界修正

- JHora 的 Ishta/Kashta Phala 可反解 Uccha 与 Cheshta Bala。三份严格样本一致证明：Moon Cheshta 等于日月最短角距的三分之一；Mars～Saturn 沿用现有均值经度公式时，最终 Cheshta Kendra 也必须取圆周最短角距。
- PyJHora 4.8.7 的 Paksha 与 Cheshta 都可能直接使用普通绝对差，跨越 360°/0° 时产生负值或超过 60 virupa 的无效值；修正后所有相关值回到合法范围。
- 该通用修正使 Lord's Bala 最大误差从 `2.3825 Rupa` 降至 `1.6780 Rupa`，Bhava Bala 总值从 `2.4530` 降至 `2.0893 Rupa`，In Rupas 从 `2.4508` 降至 `2.0865`；DrigBala 与三份排序失败不变。
- Sun Cheshta、其余 Shadbala 分项和 Bhava DrigBala 仍没有能跨三份样本成立的算法证据。Maitreya8 的传统实现也不能直接解释 JHora 数值，因此没有加入样本拟合或固定偏移。
- 对 3,033 条扩展 Dasha 行穷举太阳真/视位置、章动/光行差标志、恒星/回归坐标及多种岁差模式后，最佳结果始终是现有精确恒星太阳方案，且始终只剩同三个午夜日期边界；继续保留“需调查”。
- 最新正式验收仍为 `77 passed, 6 failed, 6 skipped`；其余回归因新增两个公式边界测试变为 `192 passed, 9 skipped`。

# 2026-07-11 Parasara 行星/Bhava 特殊相位修正

- JHora 官方 7.6 版本说明记录：火星、木星、土星的特殊相位可选择 Raman 或 Parasara，默认改为 Parasara；当前配置也明确为 `AspectEvalAsPerParasara=1`。
- 当前行星 Shadbala 与 Bhava DrigBala 均调用旧的特殊相位增量函数，没有消费上述配置。两条路径现统一执行 Parasara 覆盖规则；Bhava 三份样本 36 项的 MAE 从 `9.88` 降至 `8.49 virupa`，RMSE 从 `13.14` 降至 `11.21`，最大差从 `35.29` 降至 `26.14`。
- DrigBala 最大差由 `0.5882` 降至 `0.4357 Rupa`；`2.txt` 的最强宫与参考一致，`dai1.txt` 的前两名与参考一致，但三份完整排序仍未通过。
- 行星相位配置同步后 Lord's Bala 最大差为 `1.7350 Rupa`，Bhava Bala 单点最大差为 `2.1707 Rupa`。两项仍由未还原的 Shadbala 分项主导；实现以显式配置和官方版本行为为依据，并如实保留失败状态。
- 正式验收仍为 `77 passed, 6 failed, 6 skipped`；新增两个配置行为测试后，其余回归为 `194 passed, 9 skipped`。

# 2026-07-11 JHora 宫制与特殊相位侧翼静态还原

- 官方 JHora 8.0 菜单资源和对应写入函数共同证明宫制编号：`0` 整星座、`1` 30° 等宫、`2` 星宿 Pada 等宫、`3` Porphyry/Sripathi，随后为 Placidus、Koch、Regiomontanus、Campanus、Axial、Topocentric、Alcabitius，`11` 为 SSS。
- 因此旧实现把 `HouseTypeWanted=1` 映射为 `PlacidusKoch` 属于确定性错误，不是宫制名称差异。当前配置已改为 30° 等宫，并输出 MC 及 12 个宫位参考经度。
- JHora 内部 Parasara 相位函数在 PyJHora 4.8.7 之外还包含：Mars `60°–90°`、`180°–210°`等段，Jupiter `240°–270°`，Saturn `240°–270°`。已按内部分段函数还原，不使用样本系数。
- 36 个 Bhava DrigBala 值的 MAE 由最初 `9.88` 降至 `7.84 virupa`，RMSE 由 `13.14` 降至 `11.20`；最大差为 `27.22 virupa` (`0.4537 Rupa`)。最大差略高于上一候选，但平均误差更低且算法有 JHora 直接证据，因此优先保留真实规则。
- 正式验收仍为 `77 passed, 6 failed, 6 skipped`；其余回归因新增宫制、MC/宫位及相位测试变为 `199 passed, 9 skipped`。

# 2026-07-11 Bhava Bala 参考配置有效性复核

- 正式分盘测试已确认 `2.txt`/`3.txt`/`dai1.txt` 的 D3 和 D7 方法与当前 `config/jhora.ini` 不同；这三份正是全部 Bhava Bala PDF 参考。
- Lord's Bala 使用 Shadbala，其中 Saptavargaja 明确依赖 D1/D2/D3/D7/D9/D12/D30。因此 D3/D7 不同会直接改变 Lord's Bala、Bhava 总值和 12 宫排序。
- 验收标准第 2.2 节要求此类案例标记为“参考无效”，不得通过放宽误差或继续拟合来吸收配置差异。旧正式测试在分盘项排除这些参考，却在 Bhava 项将它们计为失败，口径自相矛盾。
- 现保留 DigBala 完全一致、Drig/Lord/总值观测差异作开发诊断，但不作正式合格或失败证据。
- 修正后正式验收为 `77 passed, 3 failed, 9 skipped`；仅剩 3 个 Dasha 午夜边界失败，三份 Bhava 参考改为配置无效跳过。

# 2026-07-11 正式验收三态映射

- 验收标准第 3.2 节明确将结果分为“合格、需调查、失败”，且“需调查”不计入通过。旧 pytest 结果将诊断区与失败区合并为 `failed`，无法如实表达标准状态。
- 现在只有当 Dasha 阶段名称/顺序完全一致，且所有差异均仅为日期相差 1 天时，才动态标记 `xfail`；任何名称、顺序或超过 1 天的差异仍会触发真实失败。
- 正式验收结果为 `77 passed, 9 skipped, 3 xfailed`；三个 `xfailed` 对应 Kendradi、Shoola、Niryana Shoola 各一个午夜边界，不计为通过。

# 2026-07-11 正式阈值集中化

- 验收标准第 9.4 节要求所有正式阈值集中定义。旧测试虽已集中 Bhava Rupa 阈值，但普通行星、Moon、节点、Lagna、特殊 Lagna、节点对冲和 Dasha 诊断天数仍有行内数值。
- 现已将这些数值统一收口为模块顶部常量，判定逻辑和错误信息共用同一来源，未改变任何验收线。
- 全量结果保持 `276 passed, 18 skipped, 3 xfailed`，证明此次为纯口径集中，没有放宽阈值或改变状态。

# 2026-07-11 Natonnata Bala 直接公式还原

- JHora 内部 Natonnata 函数直接计算 `(Lagna - Sun + 90°) mod 360°`，取到 `0°/360°` 的最短距离后除以 3；这是白昼星 Sun/Jupiter/Venus 的强度，Moon/Mars/Saturn 取 `60 - value`，Mercury 固定 60。
- PyJHora 4.8.7 的 `_nathonnath_bala` 以民用钟点相对午夜的差作近似，忽略黄赤交角、地理纬度与当时黄道方向，与 JHora 公式不等价。
- 新实现通过午夜、正午和跨 0° 三类边界测试，并通过差量同时修正 Kala Bala 与 Shadbala 总值。
- 在配置无效的三份诊断参考上，Lord's 最大观察差由 `1.7350` 降至 `1.6982 Rupa`，Bhava 总值由 `2.1707` 降至 `2.1338 Rupa`，In Rupas 由 `2.1678` 降至 `2.1310`。这些仅用于方向诊断，不作正式通过证据。
- 全量测试为 `279 passed, 18 skipped, 3 xfailed`，无真实失败。

# 2026-07-11 行星 DigBala 圆周边界修正

- JHora 以 Lagna 为基准，Sun/Mars 的无力方向为第 4 宫，Moon/Venus 为第 10 宫，Mercury/Jupiter 为第 7 宫，Saturn 为第 1 宫。行星到对应方向的角距先按圆周折叠到 `0°–180°`，再除以 3。
- PyJHora `_dig_bala` 直接使用普通绝对值，经度分居 `0°/360°` 两侧时可得到大于 180° 的错误距离，继而产生超过 60 virupa 的无效 DigBala。
- 新实现直接使用 JHora 无力方向偏移与最短角距，并将差值同步进 Shadbala 总值。
- 在配置无效的诊断文件上，Lord's MAE 由 `34.91` 降至 `33.60 virupa`，Bhava 总值 MAE 由 `39.30` 降至 `38.42 virupa`；最大差只有约 `0.0002 Rupa` 的舍入波动。
- 全量测试为 `280 passed, 18 skipped, 3 xfailed`，无真实失败。

# 2026-07-11 实际生效配置元数据

- 验收标准第 2.2 节要求对照样本固定节点、岁差、宫制、宫位参考点、Dasha 年长和相位等配置。旧输出只有部分内部标志，使用者无法从结果本身证明两份数据是否同配置。
- 新增 `vedic["calculation_config"]`，显式返回实际岁差数值、真/平节点、宫制编号与名称、宫位参考点是否在宫中、Parasara 相位开关以及年长源配置。
- 宫制值同时兼容通用配置解析器的整数和 JHora 专用解析器的 Enum；未知编号会记录警告并显示 `UNKNOWN_n`。
- 全量测试为 `281 passed, 18 skipped, 3 xfailed`，无真实失败。

# 2026-07-12 提交后评审根因

- 当前十份参考与 INI 被声明为配置一致，但完整 Bhava 与扩展 Dasha 通过空严格名单全部 `skip`；强制运行后 Bhava 有 7 个失败，扩展 Dasha 至少有 20 个离散失败，因此应表达为已知失败而非未验收。
- Varnada 对 `50°–70°` 偏差直接 `continue`，实际掩盖 case2 与 case9 约 `60°` 的错误。
- 抽取脚本默认在 `cases/` 生成 `caseN_metrics_extract.txt`，而 `case*.txt` 通配会把侧写文件误认为完整案例。
- `test_replication.py` 删除了非整数时区和配置标志回归；现有十份案例时区均为整数，无法替代该覆盖。
- README 顶部声明十份案例，但多项统计仍沿用七份案例的数量与误差，需要重新计算。

# 2026-07-12 Varnada Lagna 根因

- `charts.varnada_lagna(..., varnada_method=1)` 内部再次调用 PyJHora 自带 `drik.hora_lagna`；该路径没有采用工程中已经按 JHora 配置修正的连续 Hora Lagna。
- case2 中 PyJHora Hora 落 Pisces、JHora/当前工程落 Aries；case9 中分别落 Aquarius、Capricorn。其余八盘两条路径的星座一致。
- 将已经通过正式验收的 `planet_longitudes["Hora Lagna"]` 代入 BV Raman 的同一计数规则，case2 得 Taurus、case9 得 Cancer，与 JHora 参考一致；其余八盘结果不变。
- 因此应修正 Varnada 的输入来源，而不是加入 case2/case9 偏移或切换整套 Varnada 方法。

# 2026-07-12 Bhava DigBala 根因

- `compute_bhava_bala` 当前直接调用 PyJHora `_bhava_dig_bala`；该函数无视项目配置，固定用 `bhaava_madhya(..., bhava_method=2)` 的 Sripati 宫中点。
- 当前 `HouseTypeWanted=1` 已由 JHora 8 静态菜单证据确认是 30° 等宫制；实际宫位参考点应为 `Lagna + n×30°`。
- case3 与 case4 同为 Virgo Lagna，但度数不同：Sripati 路径令 case3 八宫跨入错误的人/兽/水/虫分类，等宫路径则与 JHora 参考完全一致。
- 用当前已验收 Lagna 构造十二个等宫中点，并沿用原方向强度分类，十盘 120 个 DigBala 整数全部精确一致；无需样本偏移或放宽阈值。

# 2026-07-12 Bhava DrigBala 根因

- 当前 `_compute_drigbala` 同样固定使用 Sripati 宫中点；改成等宫中点后总体 MAE 从 `7.432` 降至 `6.003 virupa`，但只有四盘接近精确，说明还有独立的吉凶分类差异。
- 枚举 Moon/Mercury 的四种吉凶组合后，十盘参考呈现唯一统一规则：Mercury 始终为吉星；Moon 仅在日月相位角 `90°–270°` 内为吉星，其余为凶星。
- 该规则对应传统“明月从上弦至下弦为吉”的边界。十盘分别覆盖边界内外，未使用样本名称或个案偏移。
- 结合等宫中点与上述吉凶规则，十盘 120 个 DrigBala 最大差 `0.02 virupa`，全部远低于 `0.03 Rupa` 正式上界。

# 2026-07-12 Shadbala 配置与汇总根因

- 十份案例均直接打印七曜 Shadbala 总分；Lord’s Bala 只是按宫主复用该总分，因此后续诊断改用行星总表，不再从十二宫重复值间接猜测。
- Sthana Bala 的 Sapta Varga 必须使用当前配置的 D2/D3/D7/D9/D12/D30 变体。旧实现调用 PyJHora 默认分盘；用案例直接导出的七类分盘重建后，case1 七曜目标为 `141.04/157.55/192.56/153.45/206.12/185.61/194.51` virupa。
- JHora 汇总只把 Mars 至 Saturn 的 Cheshta Bala 计入 Shadbala；Sun/Moon 的相应值仅参与 Ishta/Kashta。旧实现把 Moon 重复加入总分。
- JHora 8 当前 Yuddha Bala 汇总固定为零；PyJHora 会在近距离行星上产生正负增量，现已从 Kala Bala 和总分中移除。
- Paksha 与行星 Drig 使用和 Bhava Drig 相同的吉凶规则：Mercury 恒吉，Moon 仅在日月相位 `90°–270°` 为吉。该规则显著收敛 case4/case6/case8 等两套分类分歧样本。
- 以上修正均有失败回归或静态汇总证据，没有使用案例编号或固定偏移。Lord’s/总分最大差由 `2.6733/2.6735` 降至 `1.8490/1.8490 Rupa`，MAE 约由 `0.578` 降至 `0.456 Rupa`；十盘排序仍未通过，下一阶段继续诊断 Kala 主星与行星 Drig。

# 2026-07-12 Shadbala Hora 与 Mercury 动态吉凶

- JHora Hora Bala 不是 PyJHora 的 `weekday + 1` 索引。静态流程先把 Sunday–Saturday 映射到 Chaldean Hora 序列的 `3/6/2/5/1/4/0` 起点，再按日出后的完整小时推进。
- 案例标题直接打印 `Hora Lord`；新公式在 case1–10 上 `10/10` 完全一致，覆盖日出后白天、日落后和午夜后出生时间。
- 行星 Shadbala 的 Mercury 不沿用 Bhava Drig 的“恒吉”简化。JHora 会统计水星 ±15° 合相、180°±15° 对冲，并对 Mars/Jupiter/Saturn 的两个特殊相位按 `0.75` 权重计分；孤立或净正为吉，有影响且净分不大于零为凶。
- Moon 仍按日月有向相位 `90°–270°` 判吉。将该动态分类同时用于 Paksha 与行星 Drig 后，多个约 15 virupa 的系统残差消失。
- 本阶段修正后，十盘 Lord’s/总分最大差降至 `0.6672/0.6668 Rupa`，MAE 均约 `0.1268 Rupa`，宫位排序由 `0/10` 提升至 `4/10`；尚未达到 `0.03 Rupa` 正式线。

# 2026-07-12 Shadbala 精确分盘与 Ayana 规则

- JHora 的 Moola Trikona 只在七曜各自的精确黄经区间记 45 virupa；PyJHora 错把整个对应星座记为满分。新实现按 Sun `120°–140°`、Moon `34°–50°`、Mars `0°–12°`、Mercury `166°–170°`、Jupiter `240°–250°`、Venus `180°–195°`、Saturn `300°–320°` 判断。
- JHora Ayana Bala 不直接使用 Swiss Ephemeris 的行星赤纬，而是把恒星黄经固定加 `23°`，再按每 `15°` 的传统赤纬角分表线性插值。该差异解释并消除了 case7 太阳约 `40 virupa` 的系统偏差。
- Mercury 吉凶分类还会统计 Rahu/Ketu 的 ±15° 合相和 180°±15° 对冲；节点按凶星计分，但节点本身不参与行星 DrigBala 汇总。补齐后 case1/case9/case10 的分类与静态流程一致。
- JHora Drekkana Bala 使用当前配置的 D3 落座与 D1 的性别偏移比较；PyJHora 只按 D1 经度所在的 10°区间判断，忽略 `D3Preference`。在当前 D3 方法 5 下，这正是剩余大量 ±15 virupa 偏差的来源。
- 修正均来自 JHora 8 静态流程和十盘交叉验证，没有按案例写偏移。七曜 Shadbala 总分最大差降至 `0.75 virupa`；Lord’s/Bhava 总分最大差为 `0.0125/0.0127 Rupa`，全部数值进入 `0.03 Rupa` 正式线，完整排序 `9/10` 一致。
- 仅 case8 的第 3/9 宫排序仍互换：参考总分只差 `0.32 virupa`，当前 Mars 总分尚低 `0.75 virupa`。缺少可跨样本证明的 Cheshta 细分规则，因此保留 1 个严格 `xfail`，不做个案补偿。

# 2026-07-12 Cheshta 与扩展 Dasha 最终根因

- JHora 的 Cheshta Bala 静态路径使用 1900 纪元平均位置和线性平均速度，不使用 PyJHora 的分段纪元表。切换后 case8 Mars 残差消失，Shadbala 七曜总分最大差降至 `0.26 virupa`。
- 十盘 Lord’s/Bhava 总分最大差均为 `0.0044 Rupa`，五列数值和宫位排序 `10/10` 全部达到正式标准。
- Lagna Kendradi 的主周期按较强 Lagna/七宫、Kendra/Panapara/Apoklima 顺序推进；子周期方向由子期起点奇偶、Saturn/Ketu 所在较强宫和全局起宫共同决定。
- Niryana Shoola 从二宫/八宫较强者起算，主周期按奇偶与 Saturn/Ketu 例外顺逆推进，持续年数按活动/固定/双体宫分别为 7/8/9 年。
- Narayana 年数中 Mercury/Virgo 的擢升只在宫主不自居时加一年；Rahu/Ketu 只采用 Taurus/Scorpio 轴上的尊贵加减。
- Drig/Shoola 的最后四组偏差来自两处错误：Ketu 自居 Scorpio 不应无条件压过对宫，以及 Aquarius 必须用动态 Saturn/Rahu 宫主参与奇偶强弱比较。
- 修正后六类扩展 Dasha 的 `60/60` 个盘×系统组合全部逐行通过，正式验收与全量测试均无 xfail。

# 2026-07-12 Arudha 正式验收根因

- 十份案例完整提供 AL、A2–A11、UL 共 120 个独立 JHora 参考值；旧实现有 17 个值超过 `5′`，最大偏差约 `10730.57′`。
- 第一条统一根因是例外规则按黄道星座判断本宫/对宫。当前配置为以 Lagna 起算的 30° 等宫宫中点，例外也必须在该坐标系判断。
- 第二条统一根因是 Scorpio/Aquarius 共同守护星不能固定选择。比较进入经度决胜时，`HousesFromNodesReversed=1` 要把节点星座内推进度按 `30° - 度数` 处理。
- 修正后 120 个值全部满足正式 `5′` 上界，也全部达到更优 `1′` 目标；最大误差 `0.015439′`（约 `0.926″`），平均误差 `0.000612′`（约 `0.0367″`），星座全部一致。
- `NodesInArudhas` 与 `HousesFromNodesReversed` 已从实际 INI 传入辅助标记计算；缺少键时保持原有默认 `True` 行为。
- MC 与 12 宫头虽已输出，但十份 JHora 文本没有独立打印数值，不能用工程自身推导值代替参考，因此继续标记为未正式验收。

# 2026-07-12 README 单表与验收范围调整

- 用户决定没有独立 JHora 数值参考的 MC/12 宫头不再作为验收指标，因此 README 指标表和验收标准均删除该项目。
- 工程仍会输出 `mc` / `cusps`，所以 README 的 API 字段说明保留；删除的是验收结论，不是功能。
- 原 README 的基线表和本轮表合并为一张 22 项实测表。SL 已包含在 Varnada/Sree/Indu Lagna，PP 已包含在 Pranapada，不再重复列行。
- 当前排盘基准明确标注为 `Calculation Options as recommended by author`；具体可复现设置继续以 `config/jhora.ini` 为准。
- 验收标准仍保留宫位系统和宫位参考点配置一致性要求，因为 Bhava、Arudha 等计算依赖这些配置。
- 合并后的中英文实测表均为 22 行、4 列；指标顺序和状态检查一致，旧双表标题与 MC/宫头验收语境已清除。
- 文档变更后重新运行全量测试，结果为 `501 passed`，说明本轮只改变文档组织和验收范围表述，没有影响代码行为。
