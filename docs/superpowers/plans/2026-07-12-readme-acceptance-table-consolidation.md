# README 与验收标准指标合并实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将中英文 README 的全部实测指标合并为一张去重表格，删除 MC/12 宫头验收项，并让验收标准与当前 `Calculation Options as recommended by author` 基准一致。

**Architecture:** 仅重排和修订文档，不修改计算代码、测试和配置。README 保留功能/API 说明中的 `mc` / `cusps`，但验收指标表不再出现无独立参考的数据；验收标准保留宫位配置一致性前提，删除 MC/宫头数值验收要求。

**Tech Stack:** Markdown、现有 pytest 验收结果、`rg`、Git 差异检查。

## Global Constraints

- 当前排盘设置必须原样标注为 `Calculation Options as recommended by author`。
- `config/jhora.ini` 是当前设置的可复现配置文件。
- README 只能保留一张实测指标表，相同指标不得重复。
- 删除 MC/12 宫头验收项，但保留 API 区域的 `mc` / `cusps` 输出说明。
- 验收标准保留宫位系统和宫位参考点配置要求，不保留 MC/宫头误差阈值。
- 不修改 Python 代码、测试逻辑、误差阈值或配置文件。
- 不自动提交 README、验收标准及工作记录，因为当前文件包含用户和前序未提交修改。

---

### Task 1: 合并中英文 README 指标表

**Files:**
- Modify: `README.md`
- Modify: `README.zh-CN.md`

**Interfaces:**
- Consumes: 两份 README 现有基线表、本轮表、说明段落和测试数量。
- Produces: 两份 README 各一张、顺序和内容一致的完整实测指标表。

- [x] **Step 1: 重写准确度章节的范围说明**

  删除“基线/本轮”双轨叙述，保留统一验收规则、十份案例范围、`221 passed` 正式验收和 `501 passed` 全量验证；新增当前排盘采用 `Calculation Options as recommended by author` 的声明。

- [x] **Step 2: 建立单一指标表**

  将原两张表合并为四列：指标、当前实测、正式标准、状态。删除 MC/12 宫头行；保留基础星位、离散分类、Panchanga、Varga、Upagraha、特殊 Lagna、Sphuta、Dasha、Ashtakavarga、Bhava Bala、Arudha 和 BB。

- [x] **Step 3: 去除重复指标**

  `SL` 只在 Varnada/Sree/Indu Lagna 行出现，`PP` 只在 Pranapada 行出现；不再保留独立 SL、PP 行。保留 API 表中的 `mc` / `cusps` 输出说明。

- [x] **Step 4: 清理旧章节和说明**

  删除本轮范围表、第二张结果表、“不要混入基线”的说明及 MC/宫头未验收条目；把开启扩展指标、API 字段和剩余参考限制保留为单表后的辅助说明。

- [x] **Step 5: 检查中英文对应关系**

  运行：

  ```bash
  rg -n "Baseline metrics|This-round metrics|原有基线指标|本轮新增/改动指标|Not formally accepted|未正式验收" README.md README.zh-CN.md
  ```

  预期：无输出。

### Task 2: 删除验收标准中的 MC/宫头指标

**Files:**
- Modify: `docs/JHora复刻验收标准.md`

**Interfaces:**
- Consumes: 当前第 1、2、4、10、11 节中的 MC/宫头验收表述。
- Produces: 只验收 Lagna、但仍要求宫位相关配置一致的标准。

- [x] **Step 1: 明确当前基准配置**

  在配置一致性章节加入：当前工程基准采用 `Calculation Options as recommended by author`，实际设置以 `config/jhora.ini` 为准。

- [x] **Step 2: 删除 MC/宫头数值标准**

  从连续数值示例中删除宫头；将 `4.2 Lagna、MC 和宫头` 改为 `4.2 Lagna`，只保留 Lagna 行和说明；第 10 节汇总表只保留 Lagna；第 11 节优先级删除宫头。

- [x] **Step 3: 保留配置前提**

  保留“宫位系统和宫位参考点位于宫首或宫中”等配置一致性要求，因为 Bhava 和 Arudha 仍依赖该设置。

- [x] **Step 4: 检查验收语境残留**

  运行：

  ```bash
  rg -n "MC|12 个宫头|Lagna、MC|宫头和 Bhava Bala" docs/JHora复刻验收标准.md
  ```

  预期：无输出。

### Task 3: 更新记录并验证文档

**Files:**
- Modify: `task_plan.md`
- Modify: `progress.md`
- Modify: `findings.md`

**Interfaces:**
- Consumes: Task 1、Task 2 的最终文档状态。
- Produces: 可恢复的 Phase 45 工作记录和验证证据。

- [x] **Step 1: 记录 Phase 45**

  在计划、进度和发现记录中写明单表合并、MC/宫头验收项删除、API 说明保留以及推荐配置声明。

- [x] **Step 2: 验证 Markdown 和指标一致性**

  运行：

  ```bash
  git diff --check
  rg -n "Calculation Options as recommended by author" README.md README.zh-CN.md docs/JHora复刻验收标准.md
  rg -n "501 passed|221 passed" README.md README.zh-CN.md
  ```

  预期：差异检查无输出；配置短语在三份文档中出现；两份 README 均保留正确测试数量。

- [x] **Step 3: 核对单表行数和顺序**

  使用结构化 Markdown 表格行检查，确认两份 README 的实测指标表具有相同指标数量和顺序，且不存在 MC/宫头、独立 SL 或独立 PP 行。
