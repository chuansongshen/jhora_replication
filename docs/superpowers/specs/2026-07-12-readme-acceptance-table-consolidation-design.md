# README 与验收标准指标合并设计

## 目标

统一整理 `README.md`、`README.zh-CN.md` 和 `docs/JHora复刻验收标准.md`：移除没有独立 JHora 数值参考的 MC/12 宫头验收项，将 README 中全部实测指标合并为一张表，并明确当前排盘使用 `Calculation Options as recommended by author`。

## 修改范围

### README

- 删除“基线指标”和“本轮指标”的双表结构，改为一张完整实测指标表。
- 删除 MC/12 宫头的验收行和“尚未正式验收”说明。
- 相同指标只出现一次：
  - `SL` 归入 Varnada/Sree/Indu Lagna 行；
  - `PP` 归入 Pranapada 行；
  - 其余 Bhava Bala、扩展 Dasa、Arudha、BB 等指标保留独立行。
- 保留 API 区域的 `mc` / `cusps` 字段说明，因为工程仍然输出这些字段。
- 在实测范围说明中写明当前排盘使用 `Calculation Options as recommended by author`，并由 `config/jhora.ini` 固化当前设置。
- 中英文 README 的指标顺序、数值、状态和测试数量保持一致。

### 验收标准

- 删除 MC 和 12 宫头的连续数值验收阈值、汇总行和验收优先级条目。
- `4.2` 节只保留 Lagna 验收要求。
- 保留“宫位系统、宫位参考点位于宫首或宫中”等配置一致性要求，因为它们仍影响 Bhava、Arudha 和其他计算。
- 在配置前提中写明当前工程基准采用 `Calculation Options as recommended by author`；实际可复现值以 `config/jhora.ini` 为准。

## 指标表结构

统一表使用四列：

| 列 | 内容 |
| --- | --- |
| 指标 | 验收对象或同一验收口径下的指标组 |
| 当前实测 | 十份 JHora 参考的数量、最大/平均误差或完全一致数量 |
| 正式标准 | 正式通过上界及必须完全一致的离散结果 |
| 状态 | 当前统一为合格；不再列出没有参考值的项目 |

表格按基础位置、离散分类、分盘/辅助点、Dasha、Ashtakavarga、Bhava Bala、Arudha 的顺序排列。合并只改变文档组织，不改变测试阈值或计算结果。

## 数据核对

- 合并前核对重复指标，避免 SL、PP 重复出现或使用两套统计值。
- README 中正式测试和全量测试数量继续以实际运行结果为准。
- 删除后全局搜索 `MC`、`宫头`、`cusps`：验收指标语境不得残留；API 与配置说明中的功能性引用允许保留。
- 检查 Markdown 表格列数、中英文行数和指标顺序一致。

## 非目标

- 不删除或修改工程中的 MC/12 宫头计算与输出。
- 不修改 Python 代码、测试逻辑、误差阈值或 JHora 配置文件。
- 不重新定义已有指标的验收结论。
