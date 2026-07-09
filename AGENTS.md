# Repository Guidelines

## 项目结构与模块组织

本仓库是一个 Python 包，用于复现 Jagannatha Hora 的占星计算逻辑。核心代码位于 `jhora_replication/`：`engine.py` 提供主要入口与校验流程，`config.py`、`jhora_config.py` 负责配置读取，`postprocess.py` 处理结果修正。测试放在 `jhora_replication/tests/`，命名为 `test_*.py`。默认配置与参考图片在 `配置/`，其中 `配置/jhora.ini` 是主要运行配置。JHora 案例样本统一放在 `cases/`，该目录已加入 `.gitignore`，不随代码提交。

## 构建、测试与本地开发命令

- `python -m venv .venv && source .venv/bin/activate`：创建并启用本地虚拟环境。
- `python -m pip install -e ".[test,dev]"`：以可编辑方式安装项目及测试、开发工具。
- `python -m pytest jhora_replication/tests`：运行全部测试。
- `python -m black jhora_replication && python -m isort jhora_replication`：格式化源码。
- `python -m flake8 jhora_replication`：检查常见代码风格问题。
- `python -m mypy jhora_replication`：运行类型检查。

## 编码风格与命名约定

使用 Python 3.10+。遵循 PEP 8，缩进使用 4 个空格。模块、函数、变量使用 `snake_case`，类使用 `PascalCase`，常量使用 `UPPER_CASE`。优先使用标准库和 `pyproject.toml` 中已有依赖。新增逻辑应包含清晰错误处理、必要日志，并保持注释简短，解释“为什么”而不是重复代码。

## 测试指南

测试框架为 `pytest`，可结合 `hypothesis` 编写边界输入测试。新增功能或修复问题时，应在 `jhora_replication/tests/` 添加对应 `test_*.py` 或扩展现有测试。涉及计算结果时，优先使用 `cases/` 中的本地参考文本或 `配置/jhora.ini` 构造可复现用例；缺少本地案例时，案例对照测试会自动跳过。提交前至少运行 `python -m pytest jhora_replication/tests`。

## 提交与 Pull Request 指南

当前工作目录没有可读取的 Git 历史，无法归纳既有提交格式。建议使用简短祈使句或 Conventional Commits，例如 `fix: validate numeric timezone`、`test: add tajaka regression case`。Pull Request 应说明变更目的、主要影响、测试结果；若修改配置、输出结构或参考数据，请列出兼容性影响并关联相关 Issue。

## 安全与配置提示

不要提交本地虚拟环境、缓存或临时输出。配置路径包含中文目录名，示例中保持 `配置/jhora.ini`。运行时日志级别可通过 `JHORA_LOG_LEVEL` 调整，例如 `JHORA_LOG_LEVEL=DEBUG python -m pytest`。
