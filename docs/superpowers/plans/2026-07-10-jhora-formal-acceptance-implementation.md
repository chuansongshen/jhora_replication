# JHora 正式验收优化实施计划

> **执行要求：** 每项功能先写失败测试，再做最小实现；每完成一项都运行相关测试，最终运行严格审计与全量回归。

**目标：** 让当前工程按 `docs/JHora复刻验收标准.md` 的正文细则验收，并使两个 README 只陈述严格实测能够证明的结果。

**总体设计：** 先建立独立的正式验收测试层，再从上游到下游修复。基础星历通过显式数据目录、后端校验和 JHora 8 兼容时间模型保证可复现；Bhava Bala 与 Dasha 删除启发式修正，改为有出处、可全阶段验证的算法；最后补齐 MC/宫头、Panchanga 与全部 Varga 的结构化输出。

**技术范围：** Python 3.10+、PyJHora 4.8.7、pyswisseph、pytest；本地 JHora 文本/PDF 样本是唯一黄金基线。

---

## 任务 1：建立正式验收测试入口

**文件：**
- 新建：`jhora_replication/tests/test_formal_acceptance.py`
- 修改：`jhora_replication/tests/test_jhora_samples.py`
- 修改：`jhora_replication/tests/test_bhava_bala_dasa_extensions.py`

1. 为普通行星、Moon、Lagna、节点写角秒级断言，并验证星座、Nakshatra、Pada、Navamsa 精确一致。
2. 为特殊 Lagna、BB、Arudha、Sree Lagna、Pranapada 写正文阈值断言。
3. 为 Bhava Bala 五列、两位 Rupa 和 12 宫排序写严格断言。
4. 为全部 Dasha 行写连续逐行的层级、顺序和日期精确断言，禁止只抽首段或跨循环收集同名主期。
5. 先运行严格测试并保存失败清单，证明测试确实捕获当前已知偏差。

验证：`python -m pytest jhora_replication/tests/test_formal_acceptance.py -q`

## 任务 2：建立可复现的 Swiss Ephemeris 配置层

**文件：**
- 新建：`jhora_replication/ephemeris.py`
- 新建：`scripts/install_ephemeris.py`
- 修改：`jhora_replication/engine.py`
- 修改：`.gitignore`
- 新建：`配置/ephe/README.md`
- 测试：`jhora_replication/tests/test_ephemeris.py`

1. 先测试数据目录优先级、缺文件错误、后端回退检测、全局 Delta-T 状态恢复。
2. 支持显式参数、`JHORA_EPHE_PATH`、仓库本地忽略目录三种数据来源。
3. 调用后检查 `swe.calc_ut` 实际返回标志；严格模式禁止 Moon/True Node 静默回退 Moshier。
4. 安装脚本下载固定版本的 `sepl_18.se1` 与 `semo_18.se1`，校验大小和 SHA-256；二进制不提交仓库。
5. 结果元数据记录数据路径、实际后端、Swiss 版本和兼容模型。

验证：`python -m pytest jhora_replication/tests/test_ephemeris.py -q`

## 任务 3：修复 Moon、节点与离散边界

**文件：**
- 修改：`jhora_replication/ephemeris.py`
- 修改：`jhora_replication/engine.py`
- 测试：`jhora_replication/tests/test_formal_acceptance.py`

1. 用高精度 `.se1` 文件运行七份样本，确认节点和六份 Moon 进入合格线。
2. 实现明确命名的 JHora 8 / Swiss 2.02 兼容 Delta-T 路径，并在调用结束后恢复自动模式。
3. 禁止任何按样本名或输出值反向校正的逻辑。
4. 复验所有分类边界，确保数值修复不会造成离散类别回归。

验证：`JHORA_EPHE_PATH=配置/ephe python -m pytest jhora_replication/tests/test_formal_acceptance.py -k 'position or category' -q`

## 任务 4：重建 Shadbala 与 Bhava DrigBala

**文件：**
- 新建：`jhora_replication/shadbala.py`
- 修改：`jhora_replication/bala.py`
- 修改：`jhora_replication/engine.py`
- 测试：`jhora_replication/tests/test_formal_acceptance.py`

1. 为三份同地点 PDF 样本写 7 颗行星 Shadbala 总 virupa 黄金测试。
2. 按 JHora 8 口径逐分项实现或修正 Sthana、Kala、Dig、Cheshta、Naisargika、Drig；每个分项保留可诊断输出。
3. DrigBala 使用动态 Moon/Mercury 吉凶、正确 Bhava Madhya、相位方向和缩放，不再调用当前启发式实现。
4. 保留已精确的 Bhava DigBala；Lord's bala 直接引用修复后的宫主 Shadbala。
5. 严格验证五列、两位 Rupa 与排序。

验证：`python -m pytest jhora_replication/tests/test_formal_acceptance.py -k 'shadbala or bhava' -q`

## 任务 5：重建完整 Dasha 时间轴

**文件：**
- 修改：`jhora_replication/dasa_ext.py`
- 修改：`jhora_replication/engine.py`
- 测试：`jhora_replication/tests/test_formal_acceptance.py`

1. 将 `YearDefinition=3` 映射为 PyJHora `MEAN_TROPICAL_YEAR`，并验证 365.242190 天年长。
2. 删除 Kendradi/Drig 的启发式重贴标签；逐类核对正确入口、seed、chart method、antardasha option。
3. Niryana Shoola 使用专用算法，不再伪装成 house 8 的普通 Shoola。
4. Vimsottari、Ashtottari、Kendradi、Shoola、Drig、Niryana、Yogini、Tribhagi 全部按连续时间轴逐行验证。
5. 任一阶段无法证明时返回明确“不支持/不合格”状态，不输出看似完整的错误数据。

验证：`python -m pytest jhora_replication/tests/test_formal_acceptance.py -k 'dasha' -q`

## 任务 6：补齐 MC、有效宫头与 Panchanga

**文件：**
- 新建：`jhora_replication/panchanga.py`
- 修改：`jhora_replication/engine.py`
- 测试：`jhora_replication/tests/test_formal_acceptance.py`

1. 输出 MC 与 12 个有效宫头，禁止 `None` 占位。
2. 输出 Tithi、Nakshatra、Yoga、Karana、Vara 的名称、序号、进度和下一交界时刻。
3. 逐项验证类别精确一致、交界时刻误差不超过 1 分钟。

验证：`python -m pytest jhora_replication/tests/test_formal_acceptance.py -k 'cusp or panchanga' -q`

## 任务 7：补齐全部 Varga 验收

**文件：**
- 修改：`jhora_replication/engine.py`
- 测试：`jhora_replication/tests/test_formal_acceptance.py`

1. 对标准要求的全部 D2-D150 分盘输出 Lagna 与各星体落座。
2. 将每个分盘的方法号、节点处理和边界规则写入元数据。
3. 从现有 JHora 文本/PDF 可见表建立黄金断言；缺少黄金数据的分盘不得标成“已验收”。

验证：`python -m pytest jhora_replication/tests/test_formal_acceptance.py -k 'varga' -q`

## 任务 8：全量验收与文档收口

**文件：**
- 修改：`README.md`
- 修改：`README.zh-CN.md`
- 修改：`progress.md`
- 修改：`findings.md`

1. 运行正式验收测试，生成每项最大误差、失败样本与状态。
2. 运行全部回归、格式、静态检查；修复本次变更引入的问题。
3. 两个 README 只写当前严格实测，并区分“合格、诊断、失败、缺少基线”。
4. 对照验收标准逐项审计，只有全部要求都有直接证据时才宣告完成。

验证：
- `python -m pytest jhora_replication/tests -q`
- `python -m flake8 jhora_replication`
- `python -m mypy jhora_replication`

