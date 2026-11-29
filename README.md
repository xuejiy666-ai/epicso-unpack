# epicso-unpack

**简体中文** · [繁體中文](README.zh-TW.md) · [English](README.en.md)

静态提取 **Epic Protect（epicso）** 加固 APK 里被藏起来的原生库（`.so`）：直接解析 DEX 与 ELF 结构，把 base64 载荷重组成可用的 `.so`，并按 `arm64-v8a / armeabi-v7a / x86 / x86_64` 自动归类命名。

纯标准库、单文件、无 frida 依赖。界面支持简体中文 / 繁體中文 / English 三种语言。

![DEX 尾部模式输出](docs/images/run-dex-tail.png)

## ⬇ 下载脚本（先做这一步）

| 入口 | 地址 |
|---|---|
| 国内镜像（免梯子，推荐） | <https://aka.doubaocdn.com/s/jpkcAkvjyP> |
| GitHub 原版（raw） | <https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py> |
| 备用线路（jsDelivr） | <https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py> |
| 整包 zip（含文档与效果图） | <https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip> |
| 在线说明页（大图能直接看） | <https://xuejiy666-ai.github.io/epicso-unpack/> |

下载后在你自己的电脑上跑，APK 不会被上传到任何服务器：

```bash
python3 epicso_unpack.py app.apk -o out
```

三个入口下到的文件一致，SHA-256 校验值：`1d14576f9ca765ed96af7a4b97d04cbad3e08471372b1fb1ba3f307eeee5feb3`

## 直链

- 脚本（右键另存为）：<https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py>
- 备用 CDN：<https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py>
- 整包：<https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip>

## 实测效果

两个 Epic Protect 样本（DEX 尾部拼包 / DEX 常量池），本工具的实际输出：

| 样本 | 识别模式 | 导出 | 校验 |
|---|---|---|---|
| 尾部样本 2.0 MB | `dex-tail` | 6 个 `.so`，覆盖 arm64-v8a / armeabi-v7a / x86 / x86_64 | `file` 均识别为有效 ELF，ABI 正确 |
| DEX 类样本 620 KB | `dex-class` | 1 个 `libEpicD2C.so`（arm64-v8a，590 KB） | `readelf -d` SONAME 正确，BuildID 完整 |

样本本身不随仓库分发（`.gitignore` 里已排除 `*.apk`），下面只有运行结果：

![DEX 常量池模式输出与校验](docs/images/run-dex-class.png)


<details>
<summary>图片打不开？（raw.githubusercontent 在部分网络下不可达，点开看国内镜像）</summary>

- DEX 尾部模式：<https://aka.doubaocdn.com/s/C9XWZdi7Py>
- DEX 常量池模式：<https://aka.doubaocdn.com/s/AmNDYLUQIB>
- 三语对照：<https://aka.doubaocdn.com/s/8eCxGhd2i2>
- English 输出：<https://aka.doubaocdn.com/s/eyQQ286hfc>

文件本身都在本仓库 `docs/images/` 目录里：<https://github.com/xuejiy666-ai/epicso-unpack/tree/main/docs/images>
</details>

## 三语支持

命令行文案内置简体中文、繁體中文、English 三套；`-l / --lang` 指定，`auto`（默认）跟随系统 `LANG`：

```bash
python3 epicso_unpack.py app.apk -l zh       # 简体
python3 epicso_unpack.py app.apk -l zh-TW    # 繁體
python3 epicso_unpack.py app.apk -l en       # English
```

![三语输出对照](docs/images/run-lang-tri.png)

> `-h` 的帮助正文跟着 `-l` 走；`usage:`、`options:` 这类 argparse 自带标签仍是英文。

英文输出示例：

![English output](docs/images/run-lang-en.png)

> 输出目录统一用 ASCII 名（`dex-tail` / `dex-class` / `lib`），“存储模式”这行只是显示文案，随语言切换。

## 能做什么

| 项 | 说明 |
|---|---|
| 输入 | 加固过的 `.apk`、单个 `.dex`、单个 `.so`，或装着它们的目录（递归扫描） |
| 存储模式 | DEX 尾部拼接、DEX 字符串常量（base64 大字符串）、普通 `lib/` 目录 |
| 输出 | `<out>/<存储模式>/<包名>/<abi>/<so 名>.so` |
| 命名 | `DT_SONAME` → JNI 符号 → 名字里出现的 `libX.so` → 候选表顺序，重名自动加 `_2`、`_3` |
| 平台 | Windows / Linux / macOS / Termux，Python 3.8+ |

## 用法

```bash
python3 epicso_unpack.py app.apk              # 输出到 ./epicso-out
python3 epicso_unpack.py app.apk -o out       # 指定目录
python3 epicso_unpack.py apks/                # 目录递归
python3 epicso_unpack.py                      # 交互模式，粘贴路径，空行退出
```

Windows 双击 `run.bat`（先检测 PATH 里的 python）。装成命令也行：

```bash
pip install -e .
epicso-unpack app.apk -o out
```

| 参数 | 作用 |
|---|---|
| `paths` | 一个或多个 APK / DEX / SO / 目录 |
| `-o, --out` | 输出根目录，默认 `./epicso-out` |
| `-q, --quiet` | 只保留最终汇总 |
| `-l, --lang` | `auto` / `zh` / `zh-TW` / `en` |
| `-V, --version` | 版本号 |

## 原理（一句话版）

DEX 里没有真正的“加密”，只有 **base64 + 位置隐藏**：载荷要么塞在 DEX 数据区尾部，要么当成超长字符串常量放进常量池，运行时再还原 `dlopen`。本工具做三件事：判断加固形态 → 解析 `class_defs / code_item` 并按 opcode 宽度走字节码定位 `ProtectSo(...)` 的字符串参数 → 拼接 base64、校验 ELF 头与 section 表、按 ABI 与 so 名归档。

细节见 [docs/原理说明.md](docs/原理说明.md)（中文）/ [docs/principle.en.md](docs/principle.en.md)（English）。

## 目录结构

```
epicso-unpack/
├── epicso_unpack.py      # 全部逻辑（单文件）
├── run.bat / run.sh      # Windows / Unix 启动脚本
├── pyproject.toml        # pip install -e . 后得到 epicso-unpack 命令
├── tests/                # 单元测试，纯离线
├── docs/                 # 原理说明 + 效果图
└── LICENSE
```

```bash
python3 -m unittest discover -s tests
```

## 适用范围

- 适合：自己打包 / 自己持有的样本、安全审计、加固方案评估、样本静态分析。
- 不适合：需要对抗运行时完整性校验、内存 dump、动态 `dlopen` 的场景——那类需求要用 frida 一类的动态方案。
- `_Epic.so` 结尾的占位库会被自动跳过；`lepic/` 包下的调用点不参与命名。

## 许可与免责

代码 MIT。仅限对自己拥有或已获授权的应用做分析；请遵守当地法律与目标应用的许可条款，不要用于破解他人付费软件或分发他人私有资源。
