# Swiss Ephemeris 本地数据

正式角秒级验收需要 `sepl_18.se1` 与 `semo_18.se1`。运行：

```bash
python scripts/install_ephemeris.py
```

程序会从 Swiss Ephemeris 官方仓库的固定版本下载文件，同时校验长度与
SHA-256。二进制文件被 `.gitignore` 排除，不随本仓库提交。

安装脚本固定到 Swiss Ephemeris 官方仓库的不可变提交
`b51a083390bf3cdc93a6ba466cbc83b846c4cfc4`，其中行星和月球文件头均为
DE431。下载和离线安装都会同时校验文件长度与 SHA-256，避免标签指向的
资产后来被替换而误装 DE441。

JHora 8 使用的 Swiss Ephemeris 程序版本为 2.02.01；本项目当前 Python
运行库仍是较新的 2.10 系列，因此“数据文件已对齐 DE431”不等于运行库也已
达到字节级同版。

Swiss Ephemeris 使用 AGPL/商业双重授权；分发或商用前请核对适用许可。
