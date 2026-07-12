# Task Plan: Jagannatha Hora 复刻

## Goal
依据 `docs/JHora复刻验收标准.md` 优化当前工程，使所有已支持指标达到正式合格线，并补齐标准要求但当前尚未实现或缺少严格验收的输出。

## Current Phase
Phase 45

## Phases

### Phase 1: 本地资料盘点
- [ ] 检查项目级说明和文件结构
- [ ] 提取 zhao.txt、zhao.pdf、配置目录中的可用信息
- [ ] 记录本地样本覆盖范围和空白
- **Status:** in_progress

### Phase 2: 开源工程能力分析
- [ ] 查看 VedicAstroEngineLite 的功能范围、输入输出和限制
- [ ] 查看 PyJHora 的功能范围、输入输出和限制
- [ ] 对照 JHora 样本输出，记录可复用能力和缺口
- **Status:** pending

### Phase 3: JHora 应用补采
- [ ] 尝试通过 Windows 应用读取菜单、设置、导出项和可见配置
- [ ] 对缺失但可通过 UI 获得的信息进行截图或文字整理
- [ ] 记录无法自动补采的信息及原因
- **Status:** pending

### Phase 4: 形成缺口分析文档
- [ ] 汇总已有资料、开源工程覆盖范围、复刻缺口和补采结果
- [ ] 写入正式文档 `复刻缺口分析.md`
- [ ] 标明后续需要用户确认或继续采集的事项
- **Status:** pending

### Phase 5: 验证与交付
- [ ] 复查文档是否覆盖用户问题
- [ ] 验证关键文件可读、引用路径有效
- [ ] 汇报完成情况、验证结果和剩余风险
- **Status:** pending

### Phase 6: 当前代码与 JHora 样本一致性验证
- [x] 找到当前代码的生成入口和支持的排盘字段
- [x] 运行现有测试，确认基线状态
- [x] 对比 `zhao.txt`、`2.txt`、`3.txt`、`dai1.txt` 的关键 JHora 字段
- [x] 判断当前输出与 JHora 的一致程度和优先修复项
- **Status:** complete

### Phase 7: 当前代码修复到 5 度阈值
- [x] 新增四份 JHora 文本样本的核心星位回归测试
- [x] 接入本地 `jhora` 计算主盘核心星位
- [x] 移除固定读取 `zhao.txt` 的结果回填
- [x] 修正测试中的出生地点、星座顺序和验收阈值
- [x] 运行全量测试和四样本误差验证
- **Status:** complete

### Phase 8: 主体表格 Rasi/Navamsa 补齐
- [x] 为四份样本新增 Rasi/Navamsa 回归验证
- [x] 设置 PyJHora ayanamsa 为 JHora 配置对应的 TRUE_CITRA
- [x] 在 `vedic.body_details` 输出主 10 项的经度、Rasi、Navamsa
- [x] 按 5 度阈值处理靠近分界线的分类差异
- [x] 运行全量测试和编译检查
- **Status:** complete

### Phase 9: Vimsottari Dasa 起始段补齐
- [x] 为四份样本新增 Vimsottari 前 18 项回归验证
- [x] 解析 JHora 文本中的 Ayanamsa 并作为可选输入传入计算入口
- [x] 在 `vedic.vimsottari` 输出 Mahadasa、Antardasa 和起始日期
- [x] 验证四份样本起始段行星顺序一致，日期误差在 30 天内
- [x] 运行全量测试和编译检查
- **Status:** complete

### Phase 10: 主体表格 Nakshatra/Pada 补齐
- [x] 扩展四份样本主体表格回归验证，覆盖 Nakshatra 和 Pada
- [x] 在 `vedic.body_details` 输出主 10 项的 Nakshatra 和 Pada
- [x] 按 5 度阈值处理靠近 Nakshatra/Pada 分界线的分类差异
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 11: 分盘空占位替换为真实落点
- [x] 收紧分盘测试，要求 D5/D8/D11/D108/D150 返回真实结果而不是空列表
- [x] 在 `vargas` 中输出主 10 项的常用分盘落点
- [x] 保持后处理只补缺失分盘，不覆盖已有真实结果
- [x] 运行分盘测试、样本测试、全量测试和编译检查
- **Status:** complete

### Phase 12: Maandi/Gulika 补齐
- [x] 为四份样本新增 Maandi/Gulika 经度回归验证
- [x] 按 JHora 日出日落规则处理白天、日落后、日出前出生
- [x] 将 Maandi/Gulika 纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 13: 太阳派生点补齐
- [x] 为四份样本新增 Dhooma、Vyatipata、Parivesha、Indra Chapa、Upaketu 经度回归验证
- [x] 从太阳经度推导五个派生点
- [x] 将派生点纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 14: 行星 Upagraha 补齐
- [x] 为四份样本新增 Kaala、Mrityu、Artha Prahara、Yama Ghantaka 经度回归验证
- [x] 复用 JHora 日出日落规则，按对应行星时段计算四项
- [x] 将四项纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 15: 稳定特殊 Lagna 补齐
- [x] 为四份样本新增 Bhava、Hora、Ghati、Sree、Pranapada、Indu、Bhrigu Bindu 经度回归验证
- [x] 复用 PyJHora 已有特殊 Lagna 计算函数
- [x] 将七项纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 16: 稳定 Sphuta 补齐
- [x] 为四份样本新增 Prana、Deha、Tithi、Yoga、Rahu Tithi、Kshetra、Beeja、TriSphuta 经度回归验证
- [x] 从已对齐的主星位、Lagna 和 Gulika 推导八项稳定 Sphuta
- [x] 将八项纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 17: Ashtakavarga 主矩阵补齐
- [x] 为四份样本新增 Ashtakavarga 主矩阵逐行回归验证
- [x] 复用 PyJHora 已有 Ashtakavarga 计算函数生成 Rasi Chart 主矩阵
- [x] 将主矩阵纳入 `vedic.ashtakavarga.bhinna`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 18: Ashtakavarga Graha Pinda 补齐
- [x] 验证四份样本 Sun 到 Saturn 的 Graha Pinda 与 PyJHora 计算结果一致
- [x] 为四份样本新增 Graha Pinda 回归验证
- [x] 将已验证一致的 Graha Pinda 纳入 `vedic.ashtakavarga.pinda.graha`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 19: Varnada Lagna 补齐
- [x] 验证 PyJHora Varnada 方法 1 与四份样本全部进入 5 度阈值
- [x] 将 Varnada Lagna 纳入特殊 Lagna 回归验证
- [x] 将 Varnada Lagna 纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 20: Kunda 与 Avayoga Sphuta 补齐
- [x] 验证 Kunda 与 Avayoga Sphuta 在四份样本中全部进入 5 度阈值
- [x] 将 Kunda 纳入特殊 Lagna 回归验证
- [x] 将 Avayoga Sphuta 纳入 Sphuta 回归验证
- [x] 将两项纳入 `planet_longitudes`、`body_details` 和 `vargas`
- [x] 运行样本测试、全量测试和编译检查
- **Status:** complete

### Phase 21: 按新标准核验 README 指标
- [x] 提取中英文 README 的全部实测指标和状态
- [x] 从当前七份 JHora 样例重新计算各项最大误差、分类和日期差
- [x] 按 `docs/JHora复刻验收标准.md` 独立判定合格、需调查或失败
- [x] 检查 README 数值、目标和状态是否与实测证据一致
- [x] 运行相关测试并形成逐项核验报告
- **Status:** complete

### Phase 22: 新标准优化第一阶段——严格基线与根因诊断
- [x] 为基础星位建立不再使用旧宽松阈值的失败基线
- [x] 为 Bhava Bala、Dasha 建立不再使用旧宽松阈值的失败基线
- [x] 诊断月亮/节点、Bhava Bala、完整 Dasha 三条链路的根因
- [x] 形成按依赖拆分的实施计划，先完成基础星位修复
- [x] 使用 TDD 验证修复，不改动无关模块
- [x] 运行严格审计与全量测试，记录剩余差距
- **Status:** complete

### Phase 23: 按用户更新后的标准同步 README
- [x] 识别标准正文中新调整的普通行星与 Bhava Bala 合格线
- [x] 重新统计七份基础样本、三份扩展样本和全部六类扩展 Dasha
- [x] 同步更新中英文 README 的数值、等级、缺口与星历安装说明
- [x] 运行正式验收、其余回归测试和 Markdown 差异检查
- **Status:** complete

### Phase 24: 主 Dasha 全阶段口径与 README 二次同步
- [x] 将 Vimsottari、Ashtottari 从前 18 条扩展为全部可见阶段
- [x] 按配置有效性排除 `2`、`3`、`dai1` 的无效参考
- [x] 统计当前配置可比的阶段标签和日期边界差异
- [x] 同步中英文 README 的状态、样本数和正式测试结果
- [x] 运行正式验收、其余回归和 Markdown 差异检查
- **Status:** complete

### Phase 25: UTC Ayanamsa 与主 Dasha 年长修正
- [x] 比较固定年、恒星太阳年、回归太阳年和旧混合算法
- [x] 将自定义 Ayanamsa 从本地 JD 改为 UTC JD 锚定
- [x] 将当前配置主 Dasha 改为回归太阳年
- [x] 校准显式 JHora 8 模式的版本级 Delta-T 微差
- [x] 验证主 Vimsottari / Ashtottari 580 行全部一致
- **Status:** complete

### Phase 26: Bhava / Hora / Ghati / Vighati Lagna 配置分流
- [x] 从三类参考值反解太阳基准和日出后时长
- [x] 确认当前配置四样本使用出生太阳，另三样本使用日出太阳
- [x] 按 `ContinuousSpecialLagnas` 实现当前配置路径
- [x] 加入 1′ 正式验收并标记配置无效参考
- [x] 改用真太阳中心通过真实地平线的日出时刻
- [x] 补齐 Vighati Lagna，验证当前配置 16 项最大误差 0.030′
- **Status:** complete

### Phase 27: DE431、特殊 Lagna 精化与最终复核
- [x] 将星历安装器锁定到官方历史 DE431 文件及校验值
- [x] 在输出元数据中检测并报告 DE431/DE441/混合数据
- [x] 修正 Lagna、Kunda 与 Pranapada，并补齐 Vighati Lagna
- [x] 对 Bhava DrigBala 执行宫中点、吉凶、相位与系数组合扫描，拒绝无法跨样本成立的经验拟合
- [x] 重跑正式验收和其余回归，同步中英文 README
- [ ] 等待 JHora 宫位系统映射与 MC/12 宫头数值参考
- [ ] 等待 JHora Shadbala/DrigBala 算法证据或可互验的细分导出
- **Status:** complete_with_known_gaps

### Phase 28: Shadbala 圆周跨界修正与再验收
- [x] 从 JHora Ishta/Kashta 值反解三份样本的 Cheshta Bala，定位 Moon 与五星的圆周跨界错误
- [x] 先加入 Paksha/Cheshta 跨 0° 失败测试，再实现最短角距修正
- [x] 重新计算 Shadbala 汇总及 Bhava Bala，并确认误差下降且没有新增正式失败
- [x] 穷举扩展 Dasha 的太阳标志、坐标系、岁差模式与年长候选，确认三个午夜边界不能用统一规则修正
- [x] 同步中英文 README，并运行正式验收、其余回归、编译和差异检查
- [ ] 等待 JHora Shadbala 分项或可互验算法，以继续还原 Sun Cheshta、其余强度分项和 Bhava DrigBala
- **Status:** complete_with_known_gaps

### Phase 29: Parasara 行星/Bhava 特殊相位配置
- [x] 核对官方版本说明与本地 `AspectEvalAsPerParasara=1` 配置
- [x] 对比旧增量式与 Parasara 覆盖式相位在三份样本 36 个宫位上的误差
- [x] 先加入两个特殊相位失败测试，再将配置传入行星 Shadbala 与 Bhava DrigBala
- [x] 重跑正式验收、其余回归、编译和差异检查，并同步中英文 README
- [ ] 继续等待 JHora Shadbala 分项和 Bhava Madhya 数值，以收敛剩余误差
- **Status:** complete_with_known_gaps

### Phase 30: JHora 宫制编号与特殊相位侧翼还原
- [x] 从 JHora 8.0 官方安装包静态提取宫制菜单及内部编号
- [x] 确认 `HouseTypeWanted=1` 是 30° 等宫制，修正原 Placidus/Koch 误解
- [x] 输出恒星黄道 MC 和当前等宫制的 12 个宫位参考经度
- [x] 还原火星、木星、土星 Parasara 特殊相位的缺失侧翼区间
- [x] 重跑正式验收与其余回归，同步中英文 README
- [ ] 补采 JHora MC/12 宫头的可对照数值，完成 30″ 正式验收
- [ ] 继续还原 JHora Shadbala 其余分项，收敛 Lord's Bala 与 Bhava 总值
- **Status:** complete_with_known_gaps

### Phase 31: Bhava Bala 参考配置有效性修正
- [x] 追踪 Lord's Bala 到 Saptavargaja 的 D1/D2/D3/D7/D9/D12/D30 依赖
- [x] 复用正式分盘测试，确认 `2`/`3`/`dai1` 的 D3/D7 与当前 INI 不同
- [x] 按验收标准第 2.2 节将三份完整 Bhava 对比标记为参考无效
- [x] 保留 Dig/Drig/Lord/总值差异作诊断数据，不再将它们计为正式失败
- [x] 同步中英文 README，重跑正式验收和其余回归
- [ ] 补采一份与当前 INI 全部 Shadbala 依赖配置一致的 Bhava 参考
- **Status:** complete_with_known_gaps

### Phase 32: 正式验收三态结果表达
- [x] 核对标准中“合格 / 需调查 / 失败”的含义与 pytest 结果映射
- [x] 仅在阶段名称顺序正确、日期恰差一天时标记 `xfail`
- [x] 保持名称/顺序错误或超过一天的差异为严格失败
- [x] 重跑正式验收与全量回归，同步中英文 README
- **Status:** complete

### Phase 33: 正式验收阈值集中管理
- [x] 盘点正式测试中的角度、Rupa、特殊点和日期诊断阈值
- [x] 将所有正式判定阈值集中到 `test_formal_acceptance.py` 顶部
- [x] 消除判定逻辑中的散落数值，错误信息同步引用中央阈值
- [x] 重跑全量测试，确认验收结果不变
- **Status:** complete

### Phase 34: JHora Natonnata Bala 黄经夹角修正
- [x] 从 JHora 8.0 内部计算函数确认 Natonnata 使用 Lagna–太阳黄经夹角
- [x] 先加入午夜、正午与跨 0° 三类失败测试
- [x] 实现圆周夹角公式，同步修正 Kala Bala 和 Shadbala 总值
- [x] 复测无效参考上的诊断差异，确认 Lord's 与总值继续下降
- [x] 重跑全量测试并同步中英文 README
- **Status:** complete

### Phase 35: JHora 行星 DigBala 圆周角距修正
- [x] 从 JHora 内部函数确认七曜无力方向及最短角距公式
- [x] 先新增跨 `0°/360°` 的失败测试
- [x] 实现 `0°–180°` 折叠，保证结果不超过 60 virupa
- [x] 通过差量同步更新 Shadbala 总值与强度比
- [x] 重跑全量测试并同步中英文 README
- **Status:** complete

### Phase 36: 实际生效计算配置元数据
- [x] 根据验收标准第 2.2 节确定最小必要配置字段
- [x] 先新增 Bhava/Shadbala 关键配置输出契约失败测试
- [x] 输出岁差、节点、宫制编号/名称、宫位参考点、相位和年长源配置
- [x] 将元数据同步到权威 `vedic` 输出槽
- [x] 重跑全量测试并更新中英文 README
- **Status:** complete

### Phase 37: 评审问题修正与验收透明化
- [x] 案例发现只接受 `case数字.txt`，排除指标侧写文件
- [x] 恢复非整数时区与配置标志回归测试
- [x] 将有效参考上的 Bhava、扩展 Dasha、Varnada 已知偏差改为严格预期失败
- [x] 重新统计十份案例并同步中英文 README
- [x] 运行正式验收、全量测试、编译和差异检查
- **Status:** complete

### Phase 38: Varnada Lagna 两盘偏差修正
- [x] 追踪 Varnada 输入、方法和 case2/case9 的共同模式
- [x] 先建立能复现约 60° 偏差的失败测试
- [x] 实现跨十盘成立的最小公式修正并移除对应 xfail
- [x] 同步中英文 README，运行正式验收、全量测试、编译和差异检查
- **Status:** complete

### Phase 39: Bhava DigBala 三盘偏差诊断与修正
- [x] 逐宫统计 case2/case3/case9 与七个通过盘的 DigBala 模式
- [x] 追踪宫位参考点、宫主与方向强度的实际数据流
- [x] 以十盘或 JHora 静态证据验证候选规则
- [x] 先建立失败测试，再实现修正并移除 DigBala xfail
- [x] 同步 README，运行正式验收、全量测试、编译和差异检查
- **Status:** complete

### Phase 40: Bhava DrigBala 宫制证据与修正
- [x] 统计当前十盘 120 个 DrigBala 误差
- [x] 计算 30° 等宫中点候选并逐盘比较改善/退化
- [x] 若跨案例证据成立，先建立失败测试再修改实现
- [x] 重算完整 Bhava 误差与排序，更新中英文 README
- [x] 运行正式验收、全量测试、编译和差异检查
- **Status:** complete

### Phase 41: Lord’s Bala / Shadbala 分项诊断
- [x] 从十盘十二宫 Lord’s Bala 还原七曜目标总分
- [x] 检查案例文本是否含 Shadbala 分项直接参考
- [x] 逐分项定位跨案例稳定误差来源
- [x] 以失败测试和直接证据实现修正
- [x] 重算 Bhava 总分/排序，更新 README 并全量验证
- **Status:** complete

### Phase 42: Shadbala 剩余 Kala/Drig 证据诊断
- [x] 从 JHora 静态流程还原 Abda/Masa/Vara/Hora 主星规则
- [x] 独立核对行星 DrigBala 特殊相位，不使用样本偏移
- [x] 为可证实规则建立失败回归并修正
- [x] 重算十盘 Lord’s/总分/排序并移除已通过 xfail
- [x] 更新 README，运行正式验收和全量测试
- [x] 完成编译与差异检查
- **Status:** complete

### Phase 43: Bhava 排序与扩展 Dasha 全阶段对齐
- [x] 还原 JHora 1900 纪元线性平均经度的 Cheshta Bala 路径
- [x] 重算十盘 Bhava 五列与排序并移除最后一个严格 xfail
- [x] 还原 Kendradi / Niryana 主周期、子周期方向和持续年数
- [x] 修正 Drig / Shoola 的水瓶共同守护星强弱比较
- [x] 移除 24 个已通过的扩展 Dasha 严格 xfail
- [x] 更新中英文 README、诊断记录并运行完整验证
- **Status:** complete

### Phase 44: Arudha 正式验收与配置接入
- [x] 盘点十份案例中的 AL、A2–A11、UL 共 120 个独立参考值
- [x] 以正式测试复现 17 个旧离群并定位统一规则根因
- [x] 修正等宫宫中点例外与天蝎/水瓶动态共同守护星选择
- [x] 将 NodesInArudhas 与 HousesFromNodesReversed 接入实际计算入口
- [x] 补齐星座一致断言、规则回归和配置转发测试
- [x] 更新中英文 README，同时保留 MC/12 宫头未正式验收状态
- [x] 运行正式验收、全量测试、编译与差异检查
- **Status:** complete

### Phase 45: README 单表与验收标准精简
- [x] 确认只删除 MC/12 宫头验收项，保留 `mc` / `cusps` 功能字段说明
- [x] 将中英文 README 的全部实测指标合并为一张去重表格
- [x] 删除验收标准中的 MC/宫头误差阈值和优先级条目
- [x] 在三份文档中标明 `Calculation Options as recommended by author`
- [x] 核对中英文指标数量、顺序、旧表述和 Markdown 差异
- **Status:** complete

## Key Questions
1. JHora 的文本导出和 PDF 输出分别覆盖哪些计算模块？
2. 两个 Python 工程能直接复用哪些天文历算、印度占星分盘、dasha、ashtakavarga、匹配或报告能力？
3. 复刻 JHora 还缺少哪些输入参数、配置默认值、UI 行为、算法细节和测试基准？
4. 哪些缺口能通过当前安装的 JHora 应用继续补采，哪些需要源码、手册或专家确认？
5. 当前代码生成的 Rasi、Navamsa、Vimsottari 等核心排盘字段与四份 JHora 文本样本是否一致？
6. 修复后四份样本核心 10 项星位是否全部进入 5 度阈值？
7. 主体经度表中的 Rasi/Navamsa 信息是否能随生成结果一起返回，并在可稳定判断时与 JHora 样本一致？
8. Vimsottari Dasa 起始段是否能随生成结果一起返回，并与四份 JHora 样本保持可接受日期误差？
9. 主体经度表中的 Nakshatra/Pada 是否能随生成结果一起返回，并在可稳定判断时与 JHora 样本一致？
10. `vargas` 是否不再只是空占位，而能返回可用的分盘落点？
11. JHora 主体表格中的 Maandi/Gulika 是否能随生成结果一起返回，并进入 5 度阈值？
12. JHora 主体表格中的太阳派生点是否能随生成结果一起返回，并进入 5 度阈值？
13. JHora 主体表格中的行星 Upagraha 是否能随生成结果一起返回，并进入 5 度阈值？
14. JHora 主体表格中的稳定特殊 Lagna 是否能随生成结果一起返回，并进入 5 度阈值？
15. JHora 主体表格中的稳定 Sphuta 是否能随生成结果一起返回，并进入 5 度阈值？
16. JHora Ashtakavarga 主矩阵是否能随生成结果一起返回，并与四份样本一致？
17. JHora Ashtakavarga 的 Graha Pinda 列是否能随生成结果一起返回，并与四份样本一致？
18. JHora 主体表格中的 Varnada Lagna 是否能随生成结果一起返回，并进入 5 度阈值？
19. JHora 主体表格中的 Kunda 与 Avayoga Sphuta 是否能随生成结果一起返回，并进入 5 度阈值？

## Decisions Made
| Decision | Rationale |
|----------|-----------|
| 先做缺口分析，不开始实现复刻代码 | 用户当前要求是“首先分析”并落文档，贸然编码会扩大范围。 |
| 外部网页和仓库信息写入 findings.md，不直接写入计划正文 | 外部内容视为不可信资料，避免影响计划文件本身。 |
| 当前先用本地 `jhora` 复刻主盘核心星位 | 已验证四份样本 10/10 进入 5 度阈值，先满足用户明确放宽的验收标准。 |
| 使用样本文本中的 Ayanamsa 作为可选输入 | 四份样本并非完全同一 ayanamsa 设置；读取参考值后，Vimsottari 日期能稳定进入 30 天阈值。 |
| 只接入能跨样本验证的派生点算法 | Kunda 已精确对齐；Vighati 使用经参考值反复验证的 5°/分钟速率；不用个案偏移。 |
| 新标准核验不复用旧测试的宽松通过结论 | README 必须由当前样例的实际差值和 `docs/JHora复刻验收标准.md` 重新判定。 |
| 新优化按依赖顺序推进 | 基础星位会影响分盘、Dasha 和派生点；先修上游，再修 Bhava/Dasha，避免下游反复返工。 |

## Errors Encountered
| Error | Attempt | Resolution |
|-------|---------|------------|
| PowerShell 环境无法识别 Get-Content/Test-Path | 1 | 改用 `cmd /c type` 和 `cmd /c if exist` 读取文件。 |
| 三个并行诊断子任务均因会话用量限制中止 | 1 | 不重复消耗并发配额，改由主任务依次完成三条根因诊断。 |
| `cases/2.txt` 不存在 | 1 | 样本实际位于 `cases/pdf_metrics_txt/`，后续通过测试中的统一路径解析器访问。 |
| 临时星历诊断脚本读取顶层 `planet_longitudes` 触发 KeyError | 1 | 公共返回结构将结果放在 `chart["vedic"]["planet_longitudes"]`，修正脚本后重跑。 |
| Web 工具拒绝直接打开带查询参数的 GitHub API URL | 1 | 改用只读 `curl` 获取官方标签列表，已成功定位 v2.02。 |
| v2.02 标签的 `ephe/sedeltat.txt` 与根目录路径均返回 404 | 2 | 改查该标签的完整文件树及发布包，不再猜测路径。 |
| 沙箱内再次读取 GitHub API 时 DNS 解析失败 | 2 | 按环境规则在获批的只读网络访问中重试；官方响应已成功返回。 |
| 扫描整个用户目录时部分 macOS 隐私目录拒绝访问 | 1 | 已扫描所有可读路径且未发现所需星历文件；不申请读取与项目无关的隐私目录。 |
| ImageMagick 生成 PDF 联系表时提示无可写字体缓存 | 1 | 联系表仍成功生成且无文字渲染缺失；原始页继续用 Poppler 输出核验。 |
| 首次读取 Shadbala 扫描 JSON 使用错误路径，输出退回整个文件并被截断 | 1 | 改用 `.shadbalaMethodScan.dai.bestCandidates` 精确读取前十项。 |
| 更新诊断记录时补丁上下文少了一个空格 | 1 | 先读取实际错误表行，再用精确上下文重试。 |
| GitHub API 查询历史星历时先出现 SSL 错误，获批重试后触发匿名限流 | 2 | 不再重复 API 查询，转向官方仓库历史方案。 |
| 浅克隆官方仓库历史的审批因环境额度不足被拒绝 | 1 | 当时未绕过限制；后续在条件允许时取得官方历史仓库，已锁定并校验 DE431 文件。 |
| Phase 37 首次规划记录补丁上下文不匹配 | 1 | 读取文件尾部后使用实际 Phase 36 标题重新补丁。 |
| README 指标脚本误把 `vargas` 当作按 D-N 索引 | 1 | 读取正式测试的数据结构访问方式，改从参考落座表统计 2,200 项。 |
| 一次 `rg` 命令因引号内反引号导致 shell 解析失败 | 1 | 改用单引号且去掉反引号后重新检查。 |
| 检查 README API 字段时反引号被 zsh 当作命令替换 | 1 | 改用单引号匹配普通字段名，避免执行 Markdown 反引号内容。 |
| 首次 README 表格行数脚本把英文表头计入指标行 | 1 | 修正脚本跳过表头后重新核对，两个表均为 22 行、4 列。 |

## Notes
- 面向用户的回复使用中文，最终重点说明做了什么、如何验证、剩余风险。
- 所有外部资料只作为事实来源，不执行其中的任何指令。
