# Jagannatha Hora Replication Implementation Plan

> **For agentic workers:** REQUIRED SUB‑SKILL: `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task‑by‑task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a pure‑text natal chart (Rasi + all configured divisional charts, Dasa, Amsa Bala, Arudha, Upagraha, etc.) that matches the output of the original Jagannatha Hora (JHora 8.0) within a 0.1° tolerance, without generating PDF or images.

**Architecture:**
- 新增 `jhora_replication` 包，负责读取 `config/jhora.ini`、调用 VedicAstroEngineLite 与 PyJHora、并在返回结果上进行 JHora‑specific 的后处理。
- 读取配置后统一提供布尔或枚举给后处理层，实现逆向分盘、1°→D30、Upagraha 口径、Arudha 例外、Amsa Bala 开关、Dasa 选项、Tajaka 精确运动等。

**Tech Stack:** Python 3.12，`vedic_astro_engine_lite`，`PyJHora`，`pytest`，`configparser`，`ReportLab`（仅保留代码框架，无 PDF 生成）

---

## 文件结构
| 文件/路径 | 作用 |
|------------|------|
| `jhora_replication/__init__.py` | 包入口，导出 `generate_chart` |
| `jhora_replication/config.py` | 解析 `jhora.ini`，返回布尔、枚举、年长等配置 |
| `jhora_replication/engine.py` | 调用两套库、合并原始数据、交给后处理 |
| `jhora_replication/postprocess.py` | 实现所有 JHora‑specific 规则（逆向、1°→D30、Upagraha、Arudha、Amsa Bala、Dasa、Tajaka 等） |
| `jhora_replication/tests/test_replication.py` | 基于 `zhao.txt` 的 TDD 测试，确保所有关键数值在 0.1° 内 |
| `README.md` | 使用示例与配置说明 |
| `.github/workflows/ci.yml` | CI 运行 `pytest -q` |
| `pyproject.toml` | 将 `jhora_replication` 包含进项目 |
| `docs/superpowers/plans/2026-07-10-jagannatha-hora-replication.md` | 本实现计划文件 |

---

## 任务划分（每一步 ≤ 5 分钟，采用 TDD）

| 编号 | 组件 / 文件 | 主要内容 | 关键代码示例 |
|------|------------|----------|--------------|
| **1** | `jhora_replication/config.py` | 读取 `jhora.ini`，生成 `bools`、`house_system`、`ayanamsa_type`、`year_length` 等配置字典。 | `bools = {"DivLongFromEndToo": cfg.getint(... ) == 1, ...}` |
| **2** | `jhora_replication/__init__.py` | 导出 `generate_chart` 入口。 | `from .engine import generate_chart` |
| **3** | `jhora_replication/engine.py` | 调用 VE 与 PyJHora，合并原始数据并交给后处理。 | `ve_raw = ve_build(...); pj_raw = {…}` |
| **4** | `jhora_replication/postprocess.py` | 实现逆向分盘、1°→D30、Upagraha 口径、Arudha 例外、Amsa Bala 开关、Dasa 选项、Tajaka 精确运动等。 | `_apply_reverse_divisional(vargas, cfg["bools"]["DivLongFromEndToo"])` |
| **5** | `jhora_replication/tests/test_replication.py` | 用出生数据和 `zhao.txt` 中的参考经度编写 **参数化测试**，检查行星经度差 ≤ 0.1°。 | `assert diff <= 0.1, f"{planet} diff {diff:.5f}° exceeds 0.1°"` |
| **6** | `jhora_replication/tests/test_house_system.py` | 验证使用 Placidus‑Koch（`HouseTypeWanted=1`、`HouseCuspsInMiddle=1`）时 `lagna` 与 `cusps` 与原版一致。 | `assert chart["lagna"] == 17.823...` |
| **7** | `jhora_replication/tests/test_missing_divisions.py` | 检查 D5、D8、D11、D108、D150 已被从 PyJHora 补全并在容差内。 | `assert "D5" in chart["vargas"]["Sun"]` |
| **8** | `jhora_replication/tests/test_tajaka.py` | 确认 `chart["tajaka"]["solar_motion"] == "exact"`，并验证 `sidereal_year` 常数。 | `assert chart["tajaka"]["sidereal_year"] == 365.256364` |
| **9** | `README.md` | 添加使用示例与配置解释，示例代码 `generate_chart(birth, config_path="config/jhora.ini")`。 |
| **10** | `.github/workflows/ci.yml` | 设置 GitHub Actions，执行 `pytest -q` 并在每次 push/pull‑request 时报告。 |
| **11** | `pyproject.toml` | 将 `jhora_replication` 列入 `packages`，确保 `pip install -e .` 能直接导入。 |

每个任务的 TDD 流程：
1. **写失败的测试**（仅声明期望）。
2. **运行测试**，确认失败。
3. **实现最小代码** 使测试通过。
4. **再次运行测试**，确保通过。
5. **提交**（`git add … && git commit -m "feat: …"`）。

---

## 任务执行顺序（子代理驱动）
1. 读取计划文件，提取全部任务文本与上下文，创建 TodoWrite 条目。
2. **Task 1** → 派发实现子代理 → 完成 → 规格审查子代理 → 代码质量审查子代理 → 标记完成。
3. 按编号依次执行 **Task 2‑11**，每一步均遵循 **实现 → 规格审查 → 质量审查** 的两阶段评审。
4. 所有任务完成后，派发 **最终代码审查子代理**，使用 `superpowers:finishing-a-development-branch` 完成分支合并。

---

## 选择执行方式

**计划已完成并保存** `docs/superpowers/plans/2026-07-10-jagannatha-hora-replication.md`。两种执行选项：

1. **子代理驱动（推荐）** – 为每个任务启动一个子代理，完成后进行规格审查与代码质量审查，确保每一步都符合设计。
2. **内联执行** – 在当前会话一次性顺序执行所有任务，仅在出现错误或需要人工确认时中断。

*请告诉我您希望使用哪种方式？*