# 更新记录

## 1.2.1

- 存储模式目录名改为 ASCII（`dex-tail` / `dex-class` / `lib`），模式名称只作显示文案并按语言翻译，英文环境下不再出现中文目录。
- 修正语言表里模式名错位（zh-TW 曾显示英文、en 曾显示繁体）。
- 同步更新三语 README 与效果图。

## 1.2.0

- 界面支持简体中文 / 繁體中文 / English 三套文案，`-l/--lang` 指定，`auto` 按 `LC_ALL` / `LC_MESSAGES` / `LANG` 推断；`-h` 的帮助正文也跟着语言切换。
- README 三语化（`README.md` / `README.zh-TW.md` / `README.en.md`），补英文原理文档 `docs/principle.en.md`。
- 补 `docs/images/` 效果图：DEX 尾部模式、DEX 常量池模式（含 `readelf` 校验）、混语言输出对照、英文输出。
- 补三语相关单测，用例总数 13。
- 用两个真实 Epic Protect 样本（尾部拼包 / 常量池）实测通过：前者导出 4 个 ABI 共 6 个 `.so`，后者导出 `libEpicD2C.so`。

## 1.1.0

- 改为 `argparse` 命令行：支持多路径、目录递归、`-o/--out`、`-q/--quiet`、`-V/--version`。
- 输出目录默认改为当前工作目录下的 `epicso-out`，不再写死 Android 上的绝对路径，桌面端可直接用。
- 支持直接把单个 `.so` 当输入（按 ELF 头自动判定 ABI）。
- 普通 APK 的 `lib/` 原生库写入 `<out>/lib/`，不再误标为 DEX 存储模式。
- 修掉读取文件时的句柄泄漏（改用 `with open`）。
- 补 `pyproject.toml`、单元测试、文档。

## 1.0.0

- 初版单文件脚本：DEX 尾部 / DEX 字符串常量两种存储模式的静态提取、按 ABI 归类命名。
