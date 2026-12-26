# JHora 原版补样记录

[索引](索引.csv)按输入与配置列出文件、精确时间、坐标及同组关系。先前的 case1～20 保持原样。本批使用虚构资料，统一按公历、24 小时制、海拔 0 米、固定 UTC 偏移和无夏令时录入。地点名只用于识别，历史日期的偏移不代表当地当年的法定时区。

| 存放位置 | 编号 | 用途 |
| --- | --- | --- |
| [默认](默认/) | 21～30 | 清单首批 10 盘。前八盘统一使用东经 116°23′、北纬 39°54′，每对只改时刻 |
| [默认](默认/) | 41、42 | 同一北京坐标下，上升点从双鱼座进入白羊座的前后时刻 |
| [盲测](盲测/) | 31～40 | 独立选取的 10 盘。31～34 是同一分钟的 00、01、30、59 秒，须整组保留。未用这 10 盘推断参数 |
| [平均交点](平均交点/) | 21、22、27、28、30 | 与默认组同编号输入完全相同，只有交点模式不同。按同一输入的对照组统计 |

共 22 个新输入、27 组导出结果。全部留在待验收目录，不参与顶层案例自动发现。盲测使用默认组同一份 INI。

## 文件与核对方式

- `caseN.txt` 是 Edit → Copy complete calculations 的英文原文，按 UTF-8 保存。含出生秒数、日出日落、Janma Ghatis、岁差、星位、D60、D144 和大运。保留软件原有换行和空格，未拼接 PDF 内容。
- `caseN.pdf` 由同盘通过 Microsoft Print to PDF 打印，11 页。保留原版框线及可能压线的缩写。辨认盘图可对照同编号 TXT，力量表及其他大运见 PDF。
- `caseN-D150.txt` 来自 Basics → Amsa rulers → Nadyamsa (D-150)。JHora 8 的专用表给出星体、Division、Index 和分段名称，未列独立的 Rasi 星座列。该列未验收，未将 Index 当作星座，也未用自定义等分盘替代。
- `caseN-Shadbala.txt` 来自 Strengths → Other strengths → Shadbala Break-up，包含七曜的 Sthana、Kala、Dig、Cheshta、Drig 和 Naisargika 六项。
- `caseN-Vimsottari.txt` 来自 Dasas → Nakshatra dasas → Vimsottari dasa 的完整复制。保留九段 Maha Dasa 的起止时刻，精确到秒。原表不重复打印时区，须配合同盘出生资料和索引中的固定 UTC 偏移使用。

## 默认组边界观察

以下是原版输出，未用于修改项目的计算结果或阈值。

- 21、22 跨过 06:22:37 日出。21 的日出日落栏标注 3 月 19 日，22 改为当日。Janma Ghatis 从 59.9324 变为 0.0010。
- 23、24 跨过 18:21:56 日落。Maandi 和 Gulika 均从金牛座切换到射手座。
- 25、26 的上升点从双子座 14°59′59.14″ 变为 15°00′12.22″。D150 的 Division 从 75 变为 76，Index 从 150 变为 1。
- 27、28 的月亮从天蝎座 29°59′59.74″ 变为射手座 0°00′00.25″，星宿从 Jye 第 4 足变为 Mool 第 1 足，D9 从双鱼座变为白羊座。
- 29 的 UTC 为 2000-02-29 18:15:17，30 的 UTC 为 2000-01-01 03:29:43。
- 41、42 采用 2025-03-20 07:18:31 和 07:18:32。上升点从双鱼座 29°59′53.42″ 变为白羊座 0°00′17.67″，D150 的 Division 从 150 回到 1。

## 软件和计算口径

Windows 11 下的 Jagannatha Hora 8.0.0.0。由软件导出的[默认 INI](默认/jhora.ini)和[项目 INI](../../config/jhora.ini)逐行相同。[对照组 INI](平均交点/jhora.ini)只有 `TrueNodes` 由 1 改为 0。以下截图来自本批使用的设置窗口。

- [岁差](岁差设置.png)为 Pushya-paksha（项目 True Pushya，编号 21），零偏移。[默认组使用真交点](行星设置.png)，[对照组使用平均交点](平均交点/行星设置.png)。
- [日出](日出设置.png)按太阳中心到达东方真地平线计算。等宫制，宫头居中，`BhavaChartRef=2`。年长参数为 `YearDefinition=3`、`YearLength=365.242190`，按各序号记录。
- [分盘设置](分盘设置.png)中 D30 使用不等分法，D60 为 Trd，D144 为 Dwadasa-Dwadasamsa。D150 算法原名为 Non-uniform 150 division based on Chandra Kala Nadi，名称表为 Names in Deva Keralam (Chandra Kala Nadi)。附表保留原版分段名称，未新增星座推算。
- 安装目录中 `semo_18.se1` 和 `sepl_18.se1` 的文件头均为 SWISSEPH 1、JPL DE431（2014），SHA-256 与项目本地星历一致。随附的 `swedll32.dll` 没有文件版本字段，SHA-256 为 `d56ba3a6158fcec3921774b5c9fcc533374413d7b77cdbc6b83ffa082d260a69`。

本次核对范围包括时空输入、TXT 与 PDF 的主要星位、报告章节、每页渲染、力量附表的七曜 Rupa、九段大运的起日与阶段名及相邻起止时刻的连续性。未进行复刻引擎精度验收。
