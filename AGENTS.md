# JHora 复刻开发指南

本项目用 Python 3.10+ 复现 Jagannatha Hora 的排盘结果。以下命令均在仓库根目录执行。`generate_chart` 默认从当前工作目录读取 `config/jhora.ini`。

## 定位与开发

- 排盘入口在 `jhora_replication/engine.py`。排查配置时看同目录的 `config.py` 和 `jhora_config.py`，排查结果修正时看 `postprocess.py`。各计算模块见 [中文说明的项目结构](README.zh-CN.md#项目结构)。
- 首次搭建环境按 [安装说明](README.zh-CN.md#安装) 操作。正式验收需要锁定的 DE431 星历，缺失时运行 `python scripts/install_ephemeris.py`，离线可追加 `--source-dir <星历目录>`。
- 遵循 PEP 8，使用 4 空格缩进，优先复用现有实现和依赖。仅格式化本次改动的代码。排查问题时可设置 `JHORA_LOG_LEVEL=DEBUG`。

## 修改计算逻辑

1. 用 `cases/case*.txt` 中的 JHora 导出结果复现差异。先核对出生时间、时区、经纬度、岁差、真／平均交点及分盘设置，再检查算法。
2. 按 [复刻验收标准](docs/JHora复刻验收标准.md) 第 3、9、10 节逐项比较。离散结果必须完全一致，连续误差以**诊断线**为通过上界。角度用环形差值，报告最大误差。正式阈值集中在 `jhora_replication/tests/test_formal_acceptance.py`。
3. 有效样本暴露算法错误时，修复实现并保留回归用例。不得为通过测试改写参考值、放宽阈值或用 `skip`、`xfail` 隐藏差异。参考缺失或无效时说明原因，标为未验收。

## 验证与提交

- 新增功能或修复问题时，在 `jhora_replication/tests/test_*.py` 中补充对应测试，覆盖受影响的边界。可用 `hypothesis` 生成边界输入。
- 核对复刻精度时运行 `python -m pytest -q -ra jhora_replication/tests/test_formal_acceptance.py`。
- 提交前运行全量测试 `python -m pytest -q -ra jhora_replication/tests`，说明失败、跳过或未验证的范围。
- 提交信息建议沿用 `fix:`、`test:`、`docs:` 等前缀。排除本地星历目录 `ephe/`、虚拟环境、缓存和临时输出。
- PR 说明变更目的、影响和测试结果，关联相关 Issue。修改配置、输出结构或参考数据时，说明依据和兼容性影响。
