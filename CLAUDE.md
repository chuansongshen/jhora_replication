# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目目标

本仓库用 Python 复刻 Jagannatha Hora（JHora）8.0 的占星计算输出。验收基准是 `cases/case1.txt` … `cases/caseN.txt` 的本地 JHora 参考文本（从 JHora 的 `Edit > Copy calculations` 导出）。工作方式是：以 PyJHora 为底层计算引擎，逐项对齐 JHora 文本中的星位、分盘、Dasa、Ashtakavarga 等数据，直到落入容差阈值。

## 常用命令

本项目依赖以可编辑方式安装，测试用 pytest。注意 `pyproject.toml` 声明了依赖，但 CI（`.github/workflows/ci.yml`）引用的 `requirements.txt` 当前不存在，因此本地开发应使用 `pip install -e`。

```bash
# 创建并激活虚拟环境
python -m venv .venv && source .venv/bin/activate

# 安装项目及测试、开发依赖
python -m pip install -e ".[test,dev]"

# 运行全部测试
python -m pytest jhora_replication/tests

# 运行单个测试文件
python -m pytest jhora_replication/tests/test_jhora_samples.py

# 运行单个测试（含参数化样本）
python -m pytest "jhora_replication/tests/test_jhora_samples.py::test_generate_chart_matches_jhora_sample_vimsottari[case1.txt]"

# 打开 DEBUG 日志运行测试
JHORA_LOG_LEVEL=DEBUG python -m pytest jhora_replication/tests

# 代码格式化与检查
python -m black jhora_replication && python -m isort jhora_replication
python -m flake8 jhora_replication
python -m mypy jhora_replication
```

## 架构

单一公开入口是 `jhora_replication.generate_chart(birth_data, config_path=None)`（见 `engine.py`）。数据流水线为：

1. **校验输入** (`_validate_birth_data`)：`birth_data` 必须含 `date`、`time`、`timezone`、`lat`、`lon`；可选 `altitude`、`ayanamsa`、`true_nodes`。`timezone` 接受 IANA 字符串或数字小时偏移。
2. **加载配置** (`config.load_config`)：读取 `config/jhora.ini`，返回 `ConfigResult`（`bools`/`enums`/`numeric`/`strings` 四类字典）。默认路径为项目根的 `config/jhora.ini`。
3. **调用两套引擎**：
   - `_call_vedic_engine` 尝试导入 `vedic_astro_engine_lite`；当前环境通常没有此包，会返回空 dict。
   - `_call_pyjhora` 是核心，使用已安装的 `jhora` 包（PyJHora，导入名是 `jhora` 而非 `pyjhora`）计算全部占星数据。
4. **合并** 两套结果：PyJHora 的数据被回填到 `vedic` 槽位，保持历史调用方兼容。
5. **后处理** (`postprocess.apply_postprocess`)：按配置布尔标记附加 tajaka、分盘占位、flags 等。
6. 返回的 dict 至少含 `vedic`、`pyjhora`、`_applied_flags`；测试主要读取 `chart["vedic"]["planet_longitudes"]`、`["body_details"]`、`["vimsottari"]`、`["ashtakavarga"]` 等。

### 关键约定

- **PyJHora 返回“星座+座内经度”**，本项目统一转换为绝对黄道经度（`sign * 30 + longitude`）。所有星体、Upagraha、特殊 Lagna、Sphuta 都以绝对经度存入 `planet_longitudes`。
- **Ayanamsa**：`birth_data` 未提供 `ayanamsa` 时默认用 `TRUE_CITRA`；提供时用 `SIDM_USER`。
- **真/平交点**：`true_nodes` 控制 Rahu/Ketu 用真交点还是平交点，回退到配置的 `TrueNodes`。
- **日界规则**（Upagraha 与日出基准 Lagna）：日出前出生按前一日夜晚时段处理，日落后按当日夜晚处理。Maandi/Gulika/Kaala/Mrityu 等都复用 `_upagraha_longitude` 的这套逻辑。
- 有两个配置模块：`config.py` 是引擎实际使用的（返回原始值），`jhora_config.py` 提供额外的 `Enum` 类型映射（如 `HouseTypeWanted`），当前是并行的另一套接口。

## 测试策略

`test_jhora_samples.py` 是主回归套件：解析 JHora 参考文本，与 `generate_chart` 输出逐项比对。阈值按项目分类：

- 主星位、Upagraha、Sphuta、特殊 Lagna：**5°**（用户明确放宽的阈值）
- Rahu/Ketu：**0.01°**
- Upagraha 精确断言：**0.05°**
- 日出基准 Lagna：**0.75°**；Pranapada：**0.5°**
- Rasi/Navamsa 分类：仅当经度误差不足以跨越分界线时才断言分类一致（避免边界抖动误报）
- Vimsottari/Ashtottari Dasa：星主一致 + 起始日期误差 ≤ 4 天
- Ashtakavarga bhinna 矩阵、Graha Pinda：精确整数匹配

新增功能时，先确认该项能在多个样本上稳定进入阈值再接入。`findings.md` 记录了每项功能的接入状态与暂缓原因（如 Vighati Lagna、Chara karaka 因默认算法偏差过大暂未接入）——修改前应先读它，避免重复已知踩坑。

## 进度与决策记录

- `findings.md`：逐条记录已实现功能、验证结果、技术决策及其理由。这是理解“为什么某项这样实现/为什么某项暂缺”的首要参考。
- `progress.md`、`task_plan.md`：任务进度与计划。
- `docs/superpowers/specs/`、`docs/superpowers/plans/`：设计文档与实现计划，含 P1–P10 缺失功能优先级清单。

## 注意事项

- 默认配置位于 `config/jhora.ini`。
- `de421.bsp`（16MB 星历文件）是计算数据；`cases/case数字.txt` 是随仓库提交的参考基准。当前 **case1–case10**（真交点，与 `config/jhora.ini` 对齐）；DigBala 十盘 120 个宫位值全部精确一致。
- 日志级别通过环境变量 `JHORA_LOG_LEVEL` 调整；各模块配置独立 logger 并设 `propagate=False`，不污染 root logger。
