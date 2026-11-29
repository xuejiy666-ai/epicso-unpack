# epicso-unpack

静态提取 **Epic Protect（epicso）** 加固 APK 里被藏起来的原生库（`.so`）：直接解析 DEX 与 ELF 结构，把 base64 载荷重组成可用的 `.so`，并按 `arm64-v8a / armeabi-v7a / x86 / x86_64` 自动归类命名。

**纯标准库，一个文件就能跑**：不需要 frida、jadx、apktool，不需要联网，也不需要 root。整套逻辑只有约 440 行 Python。

- 单文件直链（右键另存即可）：<https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py>
- 备用 CDN 直链：<https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py>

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
# 直接跑，不装也行
python3 epicso_unpack.py app.apk
python3 epicso_unpack.py app.apk -o out
python3 epicso_unpack.py apks/            # 目录递归
python3 epicso_unpack.py                 # 交互模式，逐行粘贴路径，空行退出
```

Windows 下双击 `run.bat` 即可（会先查 python 在不在 PATH 里）。

也可以当命令行工具装：

```bash
pip install -e .
epicso-unpack app.apk -o out
```

参数：

| 参数 | 作用 |
|---|---|
| `paths` | 一个或多个 APK / DEX / SO / 目录 |
| `-o, --out` | 输出根目录，默认 `./epicso-out` |
| `-q, --quiet` | 只保留最终结果，静默逐文件输出 |
| `-V, --version` | 版本号 |

典型输出：

```
存储模式: dex尾部+DEX类
/root/epicso-out/dex尾部/com.example.app/arm64-v8a/libnative.so
/root/epicso-out/DEX类/com.example.app/armeabi-v7a/libnative.so
共导出 2 个文件，目录: /root/epicso-out
```

## 原理（一句话版）

DEX 里没有真正的“加密”，只有 **base64 + 位置隐藏**：载荷要么被塞在 DEX 数据区尾部，要么当成超长字符串常量放进常量池，运行时由 native 侧或 Java 侧还原后 `dlopen`。本工具做三件事：

1. **判断加固形态** —— 扫 DEX 数据区前 4 KB，找 ELF 魔数或 ARM/Thumb 段的特征字节；再看常量池里有没有 base64 编码的 ELF 前缀 `f0VMRg`。
2. **定位载荷** —— 解析 `string_ids / type_ids / method_ids / class_defs / code_item`，按 opcode 宽度表线性走字节码，跟踪 `const-string` 到寄存器，在 `invoke-*` 调用点识别 `ProtectSo(...)` 的字符串参数；同时收集长度 >1000 且能被 4 整除的常量（那是 base64 后的 ELF）。
3. **重组写盘** —— 按方法内引用顺序拼接、`b64decode`、校验 ELF 头与 section 表长度，命中 ABI 后截断，再按 so 名归档。

细节（DEX 结构、ELF 头改写、命名策略、边界情况）见 [docs/原理说明.md](docs/原理说明.md)。

## 目录结构

```
epicso-unpack/
├── epicso_unpack.py      # 全部逻辑（单文件）
├── run.bat / run.sh      # Windows / Unix 启动脚本
├── pyproject.toml        # pip install -e . 后得到 epicso-unpack 命令
├── requirements.txt      # 空依赖
├── tests/test_core.py    # 10 个单元测试，纯离线
├── docs/原理说明.md
└── LICENSE
```

跑测试：

```bash
python3 -m unittest discover -s tests
```

## 适用范围

- 适合：自己打包 / 自己持有的样本、安全审计、加固方案评估、样本静态分析。
- 不适合：需要对抗运行时完整性校验、内存 dump、动态 `dlopen` 的场景——那类需求要用 frida 一类的动态方案，本工具只做静态重组。
- 遇到 `_Epic.so` 结尾的占位库会被自动跳过；`lepic/` 包下的调用点不参与命名。

## 许可与免责

代码 MIT。仅限对自己拥有或已获授权的应用做分析；请遵守当地法律与目标应用的许可条款，不要用于破解他人付费软件或分发他人私有资源。
