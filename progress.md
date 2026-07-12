# Progress Log

## Session: 2026-07-07

### Phase 1: 本地资料盘点
- **Status:** in_progress
- **Started:** 2026-07-07
- Actions taken:
  - 读取并遵循用户提供的全局 AGENTS 指南。
  - 加载 `using-superpowers`、`planning-with-files`、`pdf` 和 `computer-use` 技能说明。
  - 检查当前目录，确认存在 `zhao.txt`、`zhao.pdf` 和早期配置资产目录。
  - 创建持久计划文件、发现记录和进度日志。
  - 读取早期配置说明与 `jhora.ini`，确认 JHora 8.0 及关键计算/显示偏好。
  - 使用 Python 和 PyMuPDF 抽取 `zhao.pdf` 文本，确认 PDF 为 11 页。
  - 抽取 `zhao.txt` 的关键段落，确认 basic 与 complete calculation 的主要模块范围。
- Files created/modified:
  - `task_plan.md` created
  - `findings.md` created
  - `progress.md` created
  - `findings.md` updated
  - `progress.md` updated

## Test Results
| Test | Input | Expected | Actual | Status |
|------|-------|----------|--------|--------|
| 目录盘点 | `cmd /c dir /b` | 看到用户提到的文件 | 看到 `.agents`、`.git`、`zhao.pdf`、`zhao.txt`、`配置` | 通过 |
| PDF 抽取 | PyMuPDF 打开 `zhao.pdf` | 能读取页数和文本 | 读取到 11 页，第一页含出生资料和 Rasi/Navamsa/Vimsottari | 通过 |
| 文本抽取 | Python 读取 `zhao.txt` | 能识别输出模块 | 识别 Natal Chart、Vimsottari、Chara karaka、Ashtakavarga、Shadbala、Vimsopaka、Dasa 等 | 通过 |

## Session: 2026-07-08

### Phase 6: 当前代码与 JHora 样本一致性验证
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 确认用户本次目标是审查当前代码生成结果与四份 JHora 样本是否一致。
  - 读取现有计划、发现和进度记录。
  - 运行 `python -m pytest jhora_replication/tests`，当前 107 项测试通过。
  - 检查依赖导入：`vedic_astro_engine_lite=False`、`pyjhora=False`、`jhora=True`。
  - 抽取四份 txt 的出生资料和核心星位，运行当前 `generate_chart` 做机械比对。
  - 使用 `pypdf` 抽取四份 PDF 前两页文字，确认 PDF 可读且包含核心 JHora 模块。
  - 复跑验证：`python -m pytest jhora_replication/tests` 为 107 passed；四份样本核心 10 点一致率分别为 `zhao.txt` 5/10、`2.txt` 0/10、`3.txt` 0/10、`dai1.txt` 0/10。

### Phase 7: 当前代码修复到 5 度阈值
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 新增 `jhora_replication/tests/test_jhora_samples.py`，覆盖 `zhao.txt`、`2.txt`、`3.txt`、`dai1.txt` 的核心 10 项星位。
  - 先运行新增测试，确认旧实现 4 个样本全部失败。
  - 修改 `generate_chart`，使用本地 `jhora` 计算主盘核心星位，并复制到现有 `vedic.planet_longitudes` 返回结构。
  - 移除固定读取 `zhao.txt` 的回填逻辑，修正旧测试里的错误出生地点、错误星座顺序和旧阈值。
  - 在 `pyproject.toml` 声明 `PyJHora>=4.8.7,<5.0` 运行时依赖。
  - 复跑验证：`python -m pytest jhora_replication/tests` 为 43 passed；四份样本核心 10 项均为 10/10 进入 5 度阈值；`python -m compileall -q jhora_replication` 通过。

### Phase 8: 主体表格 Rasi/Navamsa 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 在 `test_jhora_samples.py` 中新增四样本 Rasi/Navamsa 回归验证。
  - 先运行新增测试，确认当前实现因缺少 `body_details` 失败。
  - 在 `generate_chart` 的 PyJHora 适配层设置 `TRUE_CITRA` ayanamsa，并输出 `vedic.body_details`。
  - 调整 Rasi/Navamsa 测试：在经度误差可能跨越分界线时不做无条件分类失败，以保持与 5 度阈值一致。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py` 为 8 passed；`python -m pytest jhora_replication/tests` 为 47 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 9: Vimsottari Dasa 起始段补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 在 `test_jhora_samples.py` 中新增四样本 Vimsottari 前 18 项回归验证。
  - 先运行新增测试，确认当前实现没有返回 `vedic.vimsottari`。
  - 在 `generate_chart` 中保留可选 `ayanamsa` 输入，并用 PyJHora 生成 Vimsottari 起始列表。
  - 将 Vimsottari 结果复制到现有 `vedic` 返回结构，保持调用方入口不变。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 12 passed；`python -m pytest jhora_replication/tests` 为 51 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 10: 主体表格 Nakshatra/Pada 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 扩展 `test_jhora_samples.py` 中的主体表格验证，要求 Nakshatra 和 Pada 与 JHora 样本一致。
  - 先运行样本测试，确认当前实现因缺少 `nakshatra` 和 `pada` 失败。
  - 在 `generate_chart` 的 `vedic.body_details` 中补充 Nakshatra 和 Pada。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 12 passed；`python -m pytest jhora_replication/tests` 为 51 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 11: 分盘空占位替换为真实落点
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 收紧 `test_missing_divisions.py`，要求分盘值必须包含真实 `rasi` 和 `longitude`。
  - 先运行分盘测试，确认旧实现返回空列表并失败。
  - 在 `generate_chart` 中为主 10 项生成常用分盘落点，并传入 `vargas`。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_missing_divisions.py -q` 为 15 passed；`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 12 passed；`python -m pytest jhora_replication/tests` 为 51 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 12: Maandi/Gulika 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 在 `test_jhora_samples.py` 中新增四样本 Maandi/Gulika 经度验证。
  - 先运行样本测试，确认当前结果缺少 Maandi/Gulika。
  - 在 `generate_chart` 中按日出日落规则计算 Maandi/Gulika，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 16 passed；`python -m pytest jhora_replication/tests` 为 55 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 13: 太阳派生点补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 在 `test_jhora_samples.py` 中新增四样本 Dhooma、Vyatipata、Parivesha、Indra Chapa、Upaketu 经度验证。
  - 先运行样本测试，确认当前结果缺少这五个派生点。
  - 在 `generate_chart` 中从太阳经度推导五个派生点，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 20 passed；`python -m pytest jhora_replication/tests` 为 59 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 14: 行星 Upagraha 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 在 `test_jhora_samples.py` 中新增四样本 Kaala、Mrityu、Artha Prahara、Yama Ghantaka 经度验证。
  - 先运行样本测试，确认当前结果缺少这四个行星 Upagraha。
  - 将 Upagraha 计算函数改为接收行星编号，复用 Maandi/Gulika 的日界规则计算四项。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 24 passed；`python -m pytest jhora_replication/tests` 为 63 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 15: 稳定特殊 Lagna 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 对比 PyJHora 特殊 Lagna 函数与四份 JHora 样本，筛出稳定进入 5 度阈值的七项。
  - 在 `test_jhora_samples.py` 中新增四样本 Bhava、Hora、Ghati、Sree、Pranapada、Indu、Bhrigu Bindu 经度验证。
  - 先运行样本测试，确认当前结果缺少这七个特殊 Lagna。
  - 在 `generate_chart` 中接入 PyJHora 已有函数，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 28 passed；`python -m pytest jhora_replication/tests` 为 67 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 16: 稳定 Sphuta 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 对比 Sphuta 公式与四份 JHora 样本，筛出稳定进入 5 度阈值的八项。
  - 在 `test_jhora_samples.py` 中新增四样本 Prana、Deha、Tithi、Yoga、Rahu Tithi、Kshetra、Beeja、TriSphuta 经度验证。
  - 先运行样本测试，确认当前结果缺少这八个 Sphuta。
  - 在 `generate_chart` 中从已对齐的主星位、Lagna 和 Gulika 推导八项，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 32 passed；`python -m pytest jhora_replication/tests` 为 71 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 17: Ashtakavarga 主矩阵补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 对比 PyJHora Ashtakavarga 主矩阵与四份 JHora 文本样本，确认八行十二列可精确复现。
  - 在 `test_jhora_samples.py` 中新增四样本 Ashtakavarga 主矩阵验证。
  - 先运行新增测试，确认当前返回结果缺少 `vedic.ashtakavarga.bhinna`。
  - 在 `generate_chart` 中复用 PyJHora Ashtakavarga 计算函数，并把主矩阵加入 `vedic` 返回结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 36 passed；`python -m pytest jhora_replication/tests` 为 75 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 18: Ashtakavarga Graha Pinda 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 比对 Vimsopaka 与 Shadbala 默认输出，确认当前默认算法与 JHora 样本差异较大，暂不接入。
  - 比对 Ashtakavarga Pinda，确认 Sun 到 Saturn 的 Graha Pinda 列四份样本可精确复现。
  - 在 `test_jhora_samples.py` 中新增四样本 Graha Pinda 验证。
  - 先运行新增测试，确认当前返回结果缺少 `vedic.ashtakavarga.pinda.graha`。
  - 在 `generate_chart` 中复用 PyJHora Pinda 计算结果，并只返回已验证一致的 Graha Pinda 列。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 40 passed；`python -m pytest jhora_replication/tests` 为 79 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 19: Varnada Lagna 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 比对 Chara karaka，确认默认算法仅三份样本一致，暂不接入。
  - 比对 PyJHora 四种 Varnada 方法，确认方法 1 在四份样本中全部接近完全一致。
  - 将 Varnada Lagna 加入特殊 Lagna 回归验证，先运行测试确认当前返回结果缺少该项。
  - 在 `generate_chart` 中接入 PyJHora Varnada 方法 1，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 40 passed；`python -m pytest jhora_replication/tests` 为 79 passed；`python -m compileall -q jhora_replication` 通过。

### Phase 20: Kunda 与 Avayoga Sphuta 补齐
- **Status:** complete
- **Started:** 2026-07-08
- Actions taken:
  - 比对 Kunda 与 Avayoga Sphuta，确认四份样本全部进入 5 度阈值。
  - 将 Kunda 加入特殊 Lagna 回归验证，将 Avayoga Sphuta 加入 Sphuta 回归验证。
  - 先运行相关测试，确认当前返回结果缺少这两项。
  - 在 `generate_chart` 中接入 Kunda 与 Avayoga Sphuta，并加入星位、详情和分盘结果。
  - 复跑验证：`python -m pytest jhora_replication/tests/test_jhora_samples.py -q -k 'special_lagna or sphuta'` 为 8 passed；`python -m pytest jhora_replication/tests/test_jhora_samples.py -q` 为 40 passed；`python -m pytest jhora_replication/tests` 为 79 passed；`python -m compileall -q jhora_replication` 通过。

## Error Log
| Timestamp | Error | Attempt | Resolution |
|-----------|-------|---------|------------|
| 2026-07-07 | PowerShell 无法识别 `Get-Content` | 1 | 改用 `cmd /c type`。 |
| 2026-07-07 | PowerShell 无法识别 `Test-Path` | 1 | 改用 `cmd /c if exist`。 |
| 2026-07-07 | 多行 `python -c` 没有产生预期输出 | 1 | 改成单行内联 Python 命令。 |
| 2026-07-08 | 当前入口拒绝 JHora 文本里的非零填充时间 `2:10:00` | 1 | 比对脚本补齐为 `02:10:00` 后继续。 |
| 2026-07-08 | Vimsottari 回归测试发现返回结果缺少 `vedic.vimsottari` | 1 | 使用 PyJHora 生成 Vimsottari 起始段，并加入可选 Ayanamsa 输入。 |
| 2026-07-08 | 主体表格回归测试发现返回结果缺少 Nakshatra/Pada | 1 | 从经度推导并加入 `vedic.body_details`。 |
| 2026-07-08 | 分盘测试只验证存在，旧实现用空列表占位也会通过 | 1 | 收紧测试并从经度生成真实分盘落点。 |
| 2026-07-08 | Maandi/Gulika 样本测试发现返回结果缺少这两项 | 1 | 按 JHora 日界规则计算并加入返回结果。 |
| 2026-07-08 | 太阳派生点样本测试发现返回结果缺少 Dhooma 等五项 | 1 | 从太阳经度推导并加入返回结果。 |
| 2026-07-08 | 行星 Upagraha 样本测试发现返回结果缺少 Kaala 等四项 | 1 | 复用日界规则并按对应行星时段计算。 |
| 2026-07-08 | 特殊 Lagna 样本测试发现返回结果缺少 Bhava 等七项 | 1 | 接入 PyJHora 已稳定对齐的特殊 Lagna 函数。 |
| 2026-07-08 | Sphuta 样本测试发现返回结果缺少 Prana 等八项 | 1 | 从已对齐的主星位、Lagna 和 Gulika 推导并加入返回结果。 |
| 2026-07-08 | Ashtakavarga 样本测试发现返回结果缺少主矩阵 | 1 | 复用 PyJHora Ashtakavarga 函数并加入返回结果。 |
| 2026-07-08 | Graha Pinda 样本测试发现返回结果缺少该列 | 1 | 复用 PyJHora Pinda 计算结果并只加入已验证一致的 Graha Pinda。 |
| 2026-07-08 | Varnada Lagna 样本测试发现返回结果缺少该项 | 1 | 复用 PyJHora Varnada 方法 1 并加入返回结果。 |
| 2026-07-08 | Kunda 与 Avayoga Sphuta 样本测试发现返回结果缺少这两项 | 1 | 复用已验证稳定的 PyJHora 计算函数并加入返回结果。 |

## 5-Question Reboot Check
| Question | Answer |
|----------|--------|
| Where am I? | Phase 20，Kunda 与 Avayoga Sphuta 已补齐。 |
| Where am I going? | 继续补齐 Vighati、Lagna/Rasi/Sodhya Pinda、Shadbala、Vimsopaka、更多 Dasa 与完整图表/报告格式。 |
| What's the goal? | 让当前代码生成的排盘数据与四份 JHora 参考样本对齐，当前经度阈值为 5 度。 |
| What have I learned? | 见 `findings.md`。 |
| What have I done? | 已建立计划文件并确认核心输入文件存在。 |

## Session: 2026-07-10

### Phase 21: 按新标准核验 README 指标
- **Status:** complete
- **Started:** 2026-07-10
- Actions taken:
  - 已确认核验范围为 README 中所有实测指标，而非沿用旧测试是否通过。
  - 已恢复并扩展现有文件计划，准备按新标准逐项重算。
  - 已检查样例测试口径，确认当前主样例已扩展为 7 份，旧测试仍包含多处宽松开发阈值。
  - 已确认不能直接用现有测试通过数判断 README 状态，需单独生成严格审计数据。
  - 已确认主 Dasha 现有证据范围为每样本前 18 条，Ashtakavarga 主矩阵与 Graha Pinda 可逐项精确核验。
  - 已确认 Bhava PDF 抽取包含全部五列，可重新计算 README 中未量化的残差。
  - 已核实辅助点缩写定义和 Bhava Bala 单位，为后续严格统计消除歧义。
  - 已完成 7 份样本的基础星位、分类、辅助点、主 Dasha 和 Ashtakavarga 严格统计。
  - 已确认 MC、有效宫头和 Panchanga 指标尚未实现，全部 Varga 也缺少严格参考验收。
  - 已逐行读取中英文 README，确认两种语言相互一致，但共同存在旧统计和状态错误。
  - 已完成 Bhava 五列、宫位排序及六类扩展 Dasha 全阶段严格统计，确认 README 的多项“首段”数据不足以支撑全阶段状态。
  - 最终逐行结果：README 24 项中 5 项一致、13 项部分一致、6 项不一致。
  - 全量测试结果：182 passed、6 skipped；跳过项均为 `zhao` PDF 与完整导出地点不一致。
  - 严格审计脚本断言全部通过；这与旧回归测试通过是两套不同结论。

### Phase 22: 新标准优化第一阶段——严格基线与根因诊断
- **Status:** in_progress
- **Started:** 2026-07-10
- Actions taken:
  - 将项目目标从历史 5° 开发阈值切换为 `docs/JHora复刻验收标准.md` 的正式标准。
  - 确定按“基础星位 → Bhava Bala → Dasha → 缺失输出”的依赖顺序推进。
  - 准备并行诊断三条独立失败链路，诊断完成前不修改生产实现。
  - 已确认旧阈值分散在多个测试文件；严格验收需要独立、分阶段引入。
  - 已追踪基础星位数据流到 PyJHora 的 ayanamsa、节点模式与 `dhasavarga` 调用。
  - 已核对关键 JHora 配置，并记录 Dasha 年长、Shoola 与 Drigdasa 开关作为根因候选。
  - 已逐样本量化月亮和节点带符号误差，确认True Node与Moon是星历路径诊断重点。
  - 三个并行诊断子任务均因会话用量限制中止；未产生文件改动，后续由主任务顺序完成诊断。
  - 已确认 PyJHora 随包星历目录缺少行星/月球 `.se1` 数据文件，开始核实实际计算是否回退到 Moshier。
  - 已确认调用标志明确请求 Swiss Ephemeris；现有自动测试仍保留历史宽松阈值，需新增独立严格测试。
  - 已核对样本输入路径：Ayanamsa 与真/平均交点模式均来自 JHora 导出，排除固定偏移补偿作为合理修复方案。
  - 已通过 Swiss Ephemeris 返回标志确认 Moon 与 True Node 实际回退到 Moshier；基础星位偏差根因已定位为缺失高精度星历数据。
  - 已排查本机依赖目录，未找到覆盖项目样本的 Swiss 行星/月球星历文件；开始设计可复现的数据依赖与降级检测。
  - 已核对 Swiss Ephemeris 官方资料，确定当前样本覆盖只需 1800–2399 年行星/月球文件，并记录 DE431/DE441 版本差异与授权约束。
  - 已确认官方所需数据总量约 1.75 MB，准备在临时目录实测 DE441 文件能否进入验收误差。
  - 已将官方 DE441 文件下载到临时目录并核对大小，未写入仓库；已确认七份样本的实际文件位置。
  - 首次临时诊断读取了错误的返回层级，已确认公共星位路径并准备立即重跑。
  - DE441 临时实测已让节点全部进入标准、六份 Moon 进入 0.054″；仅 2022 年样本 Moon 仍差 2.548″，转入 Delta-T/版本差异诊断。
  - 已确认 2022 年是样本集中唯一晚于 2007 年的案例，且 ini 无 Delta-T 配置，继续验证 Swiss 版本差异假设。
  - 已用 Delta-T 扫描证实 2022 Moon 残差由旧/新 Swiss 时间模型造成；加约 5 秒可把误差压至 0.002″，下一步提取旧版算法而非硬编码样本修正。
  - 已取得 Swiss 官方 v2.02 源码并定位旧 Delta-T 实现：支持 `sedeltat.txt` 外部扩展，下一步核对该历史数据文件。
  - 两个常见历史 `sedeltat.txt` 路径均不存在，已记录失败并改查官方标签文件树。
  - 官方 v2.02 标签文件树已核对，未发现 Delta-T/ephe 数据文件；继续从发行包和旧版计算结果反向验证。
  - 已确认 `sedeltat.txt` 是官方支持的应用侧扩展机制；开始比较 2.03–2.05 官方版本表值以还原 JHora 的旧版兼容曲线。
  - 已完成 v2.03/v2.04/v2.05.01 源码对比，确认 2.03/2.04 仍依赖外部表；继续定位旧发行包中的实际数据文件。
  - 已扫描所有可读本机路径，未发现可复用的旧星历/Delta-T 文件；确认需要由项目显式管理数据与兼容版本。
  - 已核对当前官方历史 Delta-T 表，确认可构造有版本声明的 JHora 8 兼容模型；暂不做样本硬编码，先完成其他失败链根因诊断。
  - 已核对 Bhava Bala 公式与 JHora 表：Lord's bala 的取值/单位方向正确但上游 Shadbala 数值错误，DigBala 已正确，DrigBala 需要重做吉凶与方面规则。
  - 已启用 PDF 视觉检查流程并加载文档运行环境，准备核对原始 JHora 报告中是否存在文本抽取遗漏的强度细分表。
  - 已确认 `2.pdf` 共 11 页、完整未加密，并验证可用的 PDF 渲染工具。
  - 已将 11 页报告全部渲染为临时 JPG，并确认可生成联系表进行视觉定位；未改动交付文件。
  - 已视觉核验联系表和第 2 页原图：不存在被抽取遗漏的 Shadbala/DrigBala 细分数据，汇总公式与单位已确认无误。
  - 已量化三份样本 Shadbala 各行星误差并排除单一偏移；发现本机已有 Vedic 引擎及相邻项目的完整候选扫描工具，转为复用现有诊断资产。
  - 已确认 Vedic 引擎真实导入名与当前适配器不一致，并阅读相邻项目的 Shadbala/Bhava/Dasha 候选扫描实现；下一步读取其黄金数据与实测最优候选。
  - 已核对相邻项目规则并定位两份黄金样本 JSON；将只读运行诊断，输出限制在临时目录。
  - 已抽查相邻黄金数据，确认与当前 dai 严格基线存在小幅口径差；后续仅借用候选结论，不直接复制黄金值。
  - 已实际运行 1,152 组 Shadbala 口径扫描；最优结果仍远超验收线，确认需实现/接入另一套 JHora 8 Shadbala 算法，不能只调 PyJHora 开关。
  - 已运行 96 组 Bhava DrigBala 扫描，最优仍差 14.75 virupa；开始实测已安装 Vedic 引擎的独立 Shadbala 实现。
  - 已核对 Vedic 引擎调用签名与星历加载逻辑；确认现适配器参数也不兼容，且需先排除隐式下载风险。
  - 已审查 Vedic 引擎 Shadbala 源码并判定为简化算法，无法满足新标准；停止该路线，避免额外下载 16 MB DE421。
  - 已完成扩展 Dasha 实现审查：确认固定错误年长、启发式重标和样本化 seed 是主要设计缺陷；相邻项目的局部日期补丁也不足以满足全阶段标准。
  - 尝试取得官方历史 DE431 小型星历时受到 API 限流和审批额度限制；已停止该网络路径，先实现可复现星历配置/降级检测并用 DE441 严格验证。
  - 已保存完整正式验收实施计划，并新增基础星位、离散分类、后端元数据、节点对冲四组严格测试；下一步先观察预期失败，再做最小实现。
  - 严格基线已按预期出现 5 个失败：Moon/True Node 超线及缺少后端元数据；随后新增星历配置层的四个单元测试，准备先确认模块缺失失败。
  - 星历单元测试已从“模块不存在”变为 4/4 通过；严格星位从 5 个失败降到仅元数据同步 1 项失败，已补上该同步键。
  - 正式基础验收现为 22/22 通过；无星历目录的全量回归仅剩 4 个正式环境失败（204 passed、6 skipped），并已记录两份官方文件的长度和 SHA-256。
  - 已先新增星历安装器的离线原子安装与损坏拒绝测试；下一步确认缺少脚本的失败，再实现下载/校验逻辑。
  - 星历安装器测试已从导入失败变为 2/2 通过；已用临时官方文件离线安装到被忽略的 `ephe/`，并将正式测试改为接受显式、环境或项目本地三种受控来源。
  - 安装数据后的基础/安装专项为 28 passed，全量回归为 210 passed、6 skipped；开始为 Bhava Bala 与全部扩展 Dasha 建立严格失败基线。
  - 已新增 Bhava 五列/排序和六类扩展 Dasha 全行名称/顺序/日期的严格断言，准备观察当前失败分布。
  - 新严格基线得到 21 failed、22 deselected；已区分真实顺序/日期错误与行星缩写格式差异，并确认 Kendradi/Drig 多输出第二循环。
  - 已确认 ini 的 75 组 Dasha 年长均为平均回归年 365.242190 天，并发现配置解析器目前丢失重复键结构；先修正明确的年长映射，再重测日期残差。
  - 已接入 YearDefinition=3 并限制 Kendradi/Drig 首循环；18 类 Dasha 内容测试仍失败。已核实 PyJHora 官方承认 Shadbala 不匹配 JHora，转向逐个 Dasha API/输出形状诊断。
  - 已定位 Yogini 日期漂移为“平均分子期”错误；JHora 使用 1–8 权重比例，准备核对 PyJHora antardasha 选项并修复。
  - 已从 PyJHora 源码确认 Yogini 等分是库缺陷，且库内已有正确 1–8 年权重表；准备最小重建子期时间轴。
  - 已按 1–8 权重重建 Yogini 子期；三份样例的名称、顺序和总行数已全部一致，原先巨幅日期漂移收敛为少数天的边界差异。
  - 一次临时诊断误用了不存在的 `_load_case` 测试辅助函数；已改为复用现有 `_parse_birth_data`，未修改实现或样例。
  - 已找到成熟开源 Maitreya8 的 Dasa 与 Shadbala 实现作为候选，并确认其源码仓库和许可证；尝试仅下载到临时目录做对照时，沙箱网络解析失败，审批又因环境额度不足被拒绝。
  - 已按审批要求停止下载路线，不通过其他方式绕过；继续利用本地实现、已取得的公开源码信息和黄金样例推进。
  - 已在三份当前黄金样例上重算 DrigBala 常见公式：单纯切换 Bhava Madhya、方面方向和吉凶分类仍无法达标。
  - 已把七颗行星的方面贡献对 36 个宫位做联合拟合；结果显示木星、水星、金星及日火土的符号大体符合传统规则，但残差仍大，下一步重点核查 JHora 的实际宫中点/宫制，而不是用拟合系数覆盖公式。
  - 已确认 JHora Dasha 的小数年按恒星太阳经度推进，而不是固定天数；不改文件的原型让三份 Yogini 共 576 行日期全部精确。
  - 已实现统一恒星太阳年换算，Yogini 三份正式全表通过。
  - 已发现并修复 Tribhagi 第 2/3 循环重复起点问题；三份 Tribhagi 共 729 行正式全表通过。
  - 已按 Shoola 的本宫/对宫强弱及天蝎/水瓶节点共主规则修正子期起点；三份共 432 行中 431 行精确，仅剩旧 Swiss 版本零点附近的一行日期边界。
  - 已完成 Drigdasa 与 Niryana Shoola 的正式全阶段对齐：Drigdasa 432/432 行通过；Niryana Shoola 431/432 行精确，仅剩一个午夜换日边界。
  - 已否决统一减去 2 分钟的日期补偿：它会修复一个边界、破坏另一个边界，且仍不能解决 2073 年边界；实现已恢复为无经验偏移的恒星太阳根。
  - 用户更新验收标准后，重新统计并同步中英文 README：基础星位、辅助点及六类扩展 Dasha 均使用当前实现的实测值。
  - 正式验收最新结果为 37 passed、6 failed；失败项恰为三份 Bhava Bala 和三个相差一天的 Dasha 午夜边界。
  - 排除正式验收文件后的其余回归结果为 188 passed、6 skipped；Markdown 差异检查通过。
  - 已将主 Vimsottari/Ashtottari 从每样本前 18 行扩展到全部可见阶段，并按标准明确排除配置不完整的参考。
  - 当前配置可比的 580 行中阶段标签全部一致，568 个日期一致，12 个日期相差一天；README 已从“失败”更新为“需调查”。
  - 最新正式验收为 52 passed、13 failed、6 skipped；其余回归为 192 passed、6 skipped，中英文 README 已同步。
  - 已确认主 Dasha 的正确年长是回归太阳年，并修复自定义 Ayanamsa 错用本地 JD 的上游时间基准问题。
  - 主 Vimsottari/Ashtottari 当前配置四样本共 580 行阶段名称、顺序和日期现已全部一致。
  - 已按特殊 Lagna 的太阳基准配置分流：当前四样本 Bhava/Hora/Ghati 共 12 项最大误差 0.787′，全部合格；另三样本明确按无效参考排除。
  - 最新正式验收为 63 passed、6 failed、6 skipped；其余回归为 189 passed、9 skipped，README 已同步。

## Session: 2026-07-11

### Phase 27: DE431、特殊 Lagna 精化与最终复核
- **Status:** complete_with_known_gaps
- Actions taken:
  - 从官方历史仓库恢复 DE431 星历文件，将安装地址锁定到不可变提交，并增加长度与 SHA-256 验证。
  - 在星历元数据中增加 DE431/DE441/混合数据识别，正式测试明确要求 DE431。
  - 改用回归上升点与 JHora 显示岁差重建 Lagna，使 Lagna 和 Kunda 误差降至秒角/千分角级。
  - 以真太阳中心通过真实地平线的时刻重建日出，Pranapada 最大误差从 `6.321′` 降到 `0.347′`。
  - 补齐 Vighati Lagna，当前配置 4 样本最大误差 `0.030′`。
  - 完成 Bhava DrigBala 宫中点、吉凶、方向、缩放和行星系数扫描；因无法跨样本达标，未写入经验拟合。
  - 重新运行正式验收：`77 passed, 6 failed, 6 skipped`。其余回归：`190 passed, 9 skipped`。
  - 同步更新中英文 README 的阈值、实测数据、DE431 说明与剩余缺口。

### Phase 28: Shadbala 圆周跨界修正与再验收
- **Status:** complete_with_known_gaps
- Actions taken:
  - 通过 JHora Ishta/Kashta 值反解 Cheshta Bala，确认日月及五星在 360°/0° 附近必须使用最短角距。
  - 先加入两个跨界测试，再修正 Paksha、Moon Cheshta 和五星 Cheshta，并同步重算 Shadbala 汇总。
  - Lord's Bala 最大误差由 `2.3825` 降到 `1.6780 Rupa`；Bhava Bala 总值由 `2.4530` 降到 `2.0893 Rupa`。
  - 穷举扩展 Dasha 的多类天文计算候选，确认三个相差一天的午夜边界不能通过统一、可解释的规则消除，未加入日期补丁。
  - 正式验收保持 `77 passed, 6 failed, 6 skipped`；其余回归为 `192 passed, 9 skipped`；编译和 Markdown 差异检查通过。

### Phase 29: Parasara 行星/Bhava 特殊相位配置
- **Status:** complete_with_known_gaps
- Actions taken:
  - 核对 JHora 官方版本说明和 `jhora.ini`，确认当前目标配置要求 Parasara 特殊相位。
  - 用三份样本比较旧增量式与 Parasara 覆盖式计算，确认 DrigBala MAE、RMSE 和最大误差均下降。
  - 两次先运行新增测试得到缺少配置路径的预期失败，再分别接通 Bhava 与行星 Shadbala 的 Parasara 路径。
  - DrigBala 最大误差由 `0.5882` 降到 `0.4357 Rupa`；正式失败数不变，未加入样本偏移。
  - 正式验收为 `77 passed, 6 failed, 6 skipped`；其余回归为 `194 passed, 9 skipped`；编译和差异检查通过。

### Phase 30: JHora 宫制编号与特殊相位侧翼
- **Status:** complete_with_known_gaps
- Actions taken:
  - 静态提取官方 JHora 8.0 安装包、帮助和菜单资源，确认 `HouseTypeWanted=1` 是 30° 等宫制。
  - 修正宫制枚举与旧 Placidus/Koch 误映射，输出当前配置的 MC 和 12 个宫位参考经度。
  - 从 JHora 内部分段函数还原 Mars/Jupiter/Saturn 特殊相位侧翼，DrigBala MAE 降至 `7.84 virupa`。
  - 修正 JHora INI 专用解析器对重复键和键名大小写的处理。
  - 正式验收为 `77 passed, 6 failed, 6 skipped`；其余回归为 `199 passed, 9 skipped`；中英文 README 已同步。

### Phase 31: Bhava Bala 参考配置有效性
- **Status:** complete_with_known_gaps
- Actions taken:
  - 追踪 Shadbala/Saptavargaja 依赖，确认 Bhava Lord's Bala 使用 D3/D7 等分盘。
  - 复核现有正式分盘证据，确认三份 Bhava PDF 的 D3/D7 均与当前 INI 不同。
  - 按标准将三份完整 Bhava 对比由“失败”改为“参考无效”，同时保留观测差异作诊断。
  - 正式验收更新为 `77 passed, 3 failed, 9 skipped`；其余回归为 `199 passed, 9 skipped`。
  - 中英文 README 已同步参考有效性、诊断数据与剩余缺口。

### Phase 32: 正式验收三态结果表达
- **Status:** complete
- Actions taken:
  - 将标准中的“需调查”映射为 pytest `xfail`，与真实算法失败分开。
  - 判定条件限定为 Dasha 名称顺序正确且日期恰差一天；其他差异继续严格失败。
  - 正式验收为 `77 passed, 9 skipped, 3 xfailed`；三个诊断项不计入通过。
  - 中英文 README 已同步三态结果及其含义。

### Phase 33: 正式验收阈值集中管理
- **Status:** complete
- Actions taken:
  - 按验收标准第 9.4 节盘点正式测试的全部数值阈值。
  - 集中定义普通行星、Moon、节点、Lagna、特殊 Lagna、Bhava Rupa、Dasha 诊断天数和显示精度。
  - 判定逻辑和错误信息统一引用集中常量，未改动实际验收线。
  - 全量验证保持 `276 passed, 18 skipped, 3 xfailed`。

### Phase 34: JHora Natonnata Bala 黄经夹角修正
- **Status:** complete
- Actions taken:
  - 通过 JHora 8.0 内部计算函数还原 Lagna–太阳黄经夹角公式。
  - 先新增午夜、正午和跨 0° 边界测试，确认旧实现缺少该行为后再编写实现。
  - 以 Natonnata 差量同步更新 Kala Bala 和 Shadbala 总值，不加样本偏移。
  - 诊断文件上 Lord's/Bhava 最大差分别降至 `1.6982/2.1338 Rupa`，仍明确标为参考无效。
  - 全量结果为 `279 passed, 18 skipped, 3 xfailed`，中英文 README 已同步。

### Phase 35: JHora 行星 DigBala 圆周角距修正
- **Status:** complete
- Actions taken:
  - 从 JHora 内部函数还原七曜无力方向及 `0°–180°` 最短角距公式。
  - 先新增跨 `0°/360°` 失败测试，再实现圆周折叠和输入长度校验。
  - 将 DigBala 差量同步更新 Shadbala 总值及比值，不改动其他分项。
  - 诊断文件的 Lord's/Bhava MAE 降至 `33.60/38.42 virupa`，仍不宣称正式合格。
  - 全量结果为 `280 passed, 18 skipped, 3 xfailed`，中英文 README 已同步。

### Phase 36: 实际生效计算配置元数据
- **Status:** complete
- Actions taken:
  - 按验收标准第 2.2 节定义岁差、节点、宫制、宫位参考点、相位和年长源配置的输出契约。
  - 先新增缺少 `calculation_config` 的失败测试，再在实际计算路径填充元数据。
  - 将元数据从 PyJHora 结果同步到权威 `vedic` 槽，便于后续参考有效性自动审计。
  - 全量结果为 `281 passed, 18 skipped, 3 xfailed`，中英文 README 已同步。

## Session: 2026-07-12

### Phase 37: 评审问题修正与验收透明化
- **Status:** complete
- Actions taken:
  - 对 HEAD 后的十个未提交文件完成增量评审并复现问题。
  - 常规全量为 `336 passed, 128 skipped`，正式套件为 `111 passed, 70 skipped`。
  - 临时启用全部严格参考后，Bhava 得到 `7 failed, 3 skipped`；扩展 Dasha 在达到 20 个失败后停止，证实空名单掩盖真实差异。
  - 用红绿测试将案例发现收紧为 `case数字.txt`，侧写文件不再进入完整案例列表。
  - 恢复整数、浮点、半小时时区与负时区覆盖，并恢复实际配置标志检查；这些测试不依赖本地案例文件。
  - 移除空白严格名单和 Varnada `60°` 放行；有效参考全部执行，正式结果现为 `154 passed, 37 xfailed`。
  - 删除已被正式逐行测试覆盖的五个宽松扩展 Dasha 开发测试，避免重复且全部跳过的验收。
  - Panchanga 正式测试新增从 JHora 打印经度推导的序号校验，十份样本全部通过。
  - 重新统计十份案例：主离散项 400、Varga 2,200、Vimsottari 810、Ashtottari 640、Bhinna 960、Graha Pinda 70；中英文 README 已同步。
  - 最终正式验收为 `154 passed, 37 xfailed`；全量为 `397 passed, 42 xfailed`；无意外失败和跳过，编译与差异检查通过。

### Phase 38: Varnada Lagna 两盘偏差修正
- **Status:** complete
- Actions taken:
  - 对比 PyJHora 四种 Varnada 方法及十份参考，确认 JHora 采用的仍是方法 1 的星座计数与 Lagna 度数。
  - 追踪到方法 1 内部 Hora Lagna 与当前已验收 Hora Lagna 在 case2/case9 各差一个星座，正好解释最终约 `60°` 偏差。
  - 先移除 Varnada `xfail`，确认 case2/case9 分别以 Pisces/Taurus、Virgo/Cancer 的星座错误真实失败。
  - 保留 BV Raman 计数规则，改为复用已验收的 Lagna/Hora Lagna；十盘最大误差降至 `0.311′`，全部满足 `5′` 正式上界。
  - 将 Varnada 验收移入正式套件并同步 README；正式结果为 `164 passed, 37 xfailed`，全量为 `399 passed, 40 xfailed`。
  - 编译和差异检查通过，无意外失败或跳过。

### Phase 39: Bhava DigBala 三盘偏差诊断与修正
- **Status:** complete
- Actions taken:
  - 逐宫复现 case2/case3/case9 的 13 个 DigBala 差异，最大达到 `60 virupa`。
  - 确认 PyJHora 固定使用 Sripati 宫中点，与当前 JHora 30° 等宫配置冲突。
  - 先移除 3 个正式及 3 个重复开发 `xfail`，得到 6 个预期真实失败。
  - 改用已验收 Lagna 构造十二个等宫中点，保留 JHora 人/水/兽/虫方向分类；十盘 `120/120` 精确一致。
  - README 已同步；正式结果为 `167 passed, 34 xfailed`，全量为 `405 passed, 34 xfailed`。
  - 编译和差异检查通过，无意外失败或跳过。

### Phase 40: Bhava DrigBala 宫制证据与修正
- **Status:** complete
- Actions taken:
  - 比较 Sripati 与等宫中点，确认仅改宫制虽将总体 MAE 从 `7.432` 降至 `6.003 virupa`，仍不足以跨十盘成立。
  - 枚举 Moon/Mercury 吉凶组合，确认 JHora 使用 Mercury 固定吉、Moon 在 `90°–270°` 月相区间为吉的统一规则。
  - 新增独立正式 DrigBala 测试，旧实现得到 `8 failed, 2 passed` 的预期失败基线。
  - 改用等宫中点和上述吉凶规则，十盘 `120/120` 全部合格，最大差 `0.02 virupa`。
  - 完整 Bhava 剩余误差现几乎完全来自 Lord’s Bala；十盘排序仍不一致，继续保留 10 个严格 `xfail`。
  - README 已同步；正式结果为 `177 passed, 34 xfailed`，全量为 `415 passed, 34 xfailed`；编译和差异检查通过。

### Phase 41: Lord’s Bala / Shadbala 配置与汇总修正
- **Status:** complete
- Actions taken:
  - 从十盘直接 Shadbala 总表建立七曜目标，不再依赖十二宫重复值。
  - 先加入失败回归，再让 Sthana Bala 使用 JHora 配置的 Sapta Varga 方法；case1 七曜位置强度与直接分盘重建值一致。
  - 依据 JHora 汇总分支，Sun/Moon Cheshta 不计总分，Yuddha 固定为零；对应边界均已测试。
  - 统一 Paksha、行星 Drig 与已验收 Bhava Drig 的吉凶规则：Mercury 恒吉，Moon 在 `90°–270°` 为吉。
  - 十盘 Lord’s/总分最大差降至 `1.8490 Rupa`，MAE 降至约 `0.456 Rupa`；排序仍为 `0/10`，10 个严格 `xfail` 保留。
  - 中英文 README 已同步；正式结果为 `177 passed, 34 xfailed`，全量为 `422 passed, 34 xfailed`；编译和差异检查通过。

### Phase 42: Shadbala Hora 与 Mercury 动态吉凶
- **Status:** complete
- Actions taken:
  - 从 JHora 静态流程还原 Sunday–Saturday 的 Hora 起始索引和日出后逐小时推进规则。
  - 将案例标题的 `Hora Lord` 作为独立直接参考，case1–10 全部一致。
  - 还原 Mercury 的合相、对冲及三颗外行星特殊相位加权规则，并加入孤立、吉合、凶合和平分边界测试。
  - 十盘 Lord’s/总分最大差降至 `0.6672/0.6668 Rupa`，MAE 约 `0.1268 Rupa`，排序提升到 `4/10`；10 个完整 Bhava 严格 `xfail` 仍保留。
  - 正式结果为 `177 passed, 34 xfailed`，全量为 `436 passed, 34 xfailed`；编译和差异检查通过。
  - 继续静态还原 Moola Trikona 精确区间、Ayana 分段表、Rahu/Ketu 对 Mercury 的影响，以及配置 D3 驱动的 Drekkana Bala。
  - 十盘 Shadbala 七曜总分最大差降至 `0.75 virupa`；Lord’s/Bhava 总分最大差降至 `0.0125/0.0127 Rupa`，数值全部合格，排序由 `4/10` 提升至 `9/10`。
  - 移除 9 个已通过的完整 Bhava 严格标记；仅 case8 的近距离排序互换继续保留。
  - 最新正式结果为 `186 passed, 25 xfailed`，全量为 `452 passed, 25 xfailed`；无意外失败或跳过。
  - 编译检查与 Git 差异检查通过；中英文 README 已同步最新实测值。

### Phase 43: Bhava 排序与扩展 Dasha 全阶段对齐
- **Status:** complete
- Actions taken:
  - 依据 JHora 静态计算路径，将 Cheshta Bala 的平均行星位置改为 1900 纪元线性推进；十盘 Shadbala 最大差降至 `0.26 virupa`。
  - Lord’s/Bhava 总分最大差均降至 `0.0044 Rupa`，十盘五列数值与排序 `10/10` 全部通过。
  - 重建 Lagna Kendradi 与 Niryana Shoola 的主周期顺序、子周期方向、年数和恒星太阳日期轴。
  - 修正 Aquarius 的 Saturn/Rahu 共同守护星，以及 Drig/Shoola 强弱比较中的动态奇偶规则。
  - 六类扩展 Dasha 的 `60/60` 个盘×系统组合全部逐行通过，原 24 个严格 `xfail` 已清零。
  - 正式验收为 `211 passed`，全量为 `484 passed`；无失败、xfail 或跳过，中英文 README 已同步。

### Phase 44: Arudha 正式验收与配置接入
- **Status:** complete
- Actions taken:
  - 盘点 case1–10 的 AL、A2–A11、UL，共取得 120 个独立参考值；旧实现为 `103/120` 合格，17 个离群。
  - 先用正式测试复现旧失败，再将例外判断改为 Lagna 起算的 30° 等宫宫中点，并按盘面动态比较 Scorpio/Aquarius 共同守护星。
  - 节点经度决胜遵循 `HousesFromNodesReversed=1`；新增 3 项无案例依赖的规则测试。
  - 新增配置转发回归，确认旧入口未传配置时先失败；接入 `NodesInArudhas` 与 `HousesFromNodesReversed` 后通过。
  - 正式测试同时检查 `5′` 上界与星座一致，阈值集中定义在文件顶部。
  - 实测 120/120 全部合格且全部进入更优 `1′` 目标；最大误差 `0.015439′`，平均 `0.000612′`。
  - MC/12 宫头因没有独立 JHora 打印数值，继续保持未正式验收。
  - 正式验收为 `221 passed`，全量为 `501 passed`；无失败、xfail 或跳过。

### Phase 45: README 单表与验收标准精简
- **Status:** complete
- Actions taken:
  - 将中英文 README 的基线指标与扩展指标合并为单一 22 项实测表，删除重复的独立 SL、PP 行。
  - 删除 MC/12 宫头的指标行和未验收说明；保留 README API 区域的 `mc` / `cusps` 字段说明。
  - 从验收标准的连续数值示例、Lagna 章节、最终汇总表和优先级中删除 MC/宫头验收要求。
  - 保留宫位系统和宫位参考点配置一致性要求，避免影响 Bhava/Arudha 的配置约束。
  - 在三份文档中统一标注 `Calculation Options as recommended by author`，具体配置仍以 `config/jhora.ini` 为准。
  - 文档检查确认两份指标表均为 22 行、4 列且状态全部合格；旧双表标题和 MC/宫头验收语境无残留。
  - 全量测试重新运行：`501 passed`；`git diff --check` 通过。
