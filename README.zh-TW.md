# epicso-unpack

[简体中文](README.md) · **繁體中文** · [English](README.en.md)

靜態擷取 **Epic Protect（epicso）** 加固 APK 裡被藏起來的原生函式庫（`.so`）：直接解析 DEX 與 ELF 結構，把 base64 載荷重組成可用的 `.so`，並依 `arm64-v8a / armeabi-v7a / x86 / x86_64` 自動分類命名。

純標準函式庫、單一檔案、不需要 frida。介面支援簡體中文 / 繁體中文 / English 三種語言。

![DEX 尾部模式輸出](docs/images/run-dex-tail.png)

## ⬇ 下載腳本（先做這一步）

| 入口 | 位址 |
|---|---|
| 國內鏡像（免翻牆，推薦） | <https://aka.doubaocdn.com/s/jpkcAkvjyP> |
| GitHub 原版（raw） | <https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py> |
| 備用線路（jsDelivr） | <https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py> |
| 整包 zip（含文件與效果圖） | <https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip> |
| 線上說明頁（大圖可直接看） | <https://xuejiy666-ai.github.io/epicso-unpack/> |

下載後在你自己的電腦上執行，APK 不會上傳到任何伺服器：

```bash
python3 epicso_unpack.py app.apk -o out
```

三個入口下到的檔案一致，SHA-256 校驗值：`1d14576f9ca765ed96af7a4b97d04cbad3e08471372b1fb1ba3f307eeee5feb3`

## 直連

- 腳本（右鍵另存）：<https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py>
- 備用 CDN：<https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py>
- 整包下載：<https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip>

## 實測結果

兩個 Epic Protect 樣本（DEX 尾部拼接 / DEX 常數池），本工具的實際輸出：

| 樣本 | 識別模式 | 匯出 | 驗證 |
|---|---|---|---|
| 尾部樣本 2.0 MB | `dex-tail` | 6 個 `.so`，涵蓋 arm64-v8a / armeabi-v7a / x86 / x86_64 | `file` 均判定為有效 ELF，ABI 正確 |
| DEX 類樣本 620 KB | `dex-class` | 1 個 `libEpicD2C.so`（arm64-v8a，590 KB） | `readelf -d` SONAME 正確、BuildID 完整 |

樣本本身不隨倉庫散佈（`.gitignore` 已排除 `*.apk`），下面只有執行結果：

![DEX 常數池模式輸出與驗證](docs/images/run-dex-class.png)


<details>
<summary>圖片打不開？（raw.githubusercontent 在部分網路下不可達，展開看鏡像）</summary>

- DEX 尾部模式：<https://aka.doubaocdn.com/s/C9XWZdi7Py>
- DEX 常數池模式：<https://aka.doubaocdn.com/s/AmNDYLUQIB>
- 三語對照：<https://aka.doubaocdn.com/s/8eCxGhd2i2>
- English 輸出：<https://aka.doubaocdn.com/s/eyQQ286hfc>

檔案本身都在本倉庫 `docs/images/` 目錄裡：<https://github.com/xuejiy666-ai/epicso-unpack/tree/main/docs/images>
</details>

## 三語支援

命令列文案內建簡體中文、繁體中文、English 三套；用 `-l / --lang` 指定，`auto`（預設）跟隨系統 `LANG`：

```bash
python3 epicso_unpack.py app.apk -l zh       # 简体中文
python3 epicso_unpack.py app.apk -l zh-TW    # 繁體中文
python3 epicso_unpack.py app.apk -l en       # English
```

![三語輸出對照](docs/images/run-lang-tri.png)

> `-h` 的說明正文會跟著 `-l` 切換；`usage:`、`options:` 這類 argparse 內建標籤仍是英文。

## 能做什麼

| 項目 | 說明 |
|---|---|
| 輸入 | 加固過的 `.apk`、單一 `.dex`、單一 `.so`，或裝著它們的目錄（遞迴掃描） |
| 儲存模式 | DEX 尾部拼接、DEX 字串常數（base64 大字串）、一般 `lib/` 目錄 |
| 輸出 | `<out>/<儲存模式>/<套件名>/<abi>/<so 名>.so` |
| 命名 | `DT_SONAME` → JNI 符號 → 名稱裡出現的 `libX.so` → 候選清單順序，重名自動加 `_2`、`_3` |
| 平台 | Windows / Linux / macOS / Termux，Python 3.8+ |

## 用法

```bash
python3 epicso_unpack.py app.apk              # 輸出到 ./epicso-out
python3 epicso_unpack.py app.apk -o out       # 指定目錄
python3 epicso_unpack.py apks/                # 目錄遞迴
python3 epicso_unpack.py                      # 互動模式，貼上路徑，空行結束
```

Windows 可雙擊 `run.bat`（會先檢查 PATH 內的 python）。也能裝成指令：

```bash
pip install -e .
epicso-unpack app.apk -o out
```

| 參數 | 作用 |
|---|---|
| `paths` | 一個或多個 APK / DEX / SO / 目錄 |
| `-o, --out` | 輸出根目錄，預設 `./epicso-out` |
| `-q, --quiet` | 只保留最終彙總 |
| `-l, --lang` | `auto` / `zh` / `zh-TW` / `en` |
| `-V, --version` | 版本號 |

## 原理（一句話版）

DEX 裡沒有真正的「加密」，只有 **base64 + 位置隱藏**：載荷要塞在 DEX 資料區尾部，要當成超長字串常數放進常數池，執行時再還原 `dlopen`。本工具做三件事：判斷加固形態 → 解析 `class_defs / code_item` 並依 opcode 寬度走位元碼定位 `ProtectSo(...)` 的字串參數 → 拼接 base64、驗證 ELF 標頭與 section 表、依 ABI 與 so 名稱歸檔。

細節見 [docs/原理说明.md](docs/原理说明.md)（中文）/ [docs/principle.en.md](docs/principle.en.md)（English）。

## 目錄結構

```
epicso-unpack/
├── epicso_unpack.py      # 全部邏輯（單一檔案）
├── run.bat / run.sh      # Windows / Unix 啟動腳本
├── pyproject.toml        # pip install -e . 後可得 epicso-unpack 指令
├── tests/                # 單元測試，完全離線
├── docs/                 # 原理說明 + 效果圖
└── LICENSE
```

```bash
python3 -m unittest discover -s tests
```

## 適用範圍

- 適合：自己打包 / 自己持有的樣本、安全稽核、加固方案評估、樣本靜態分析。
- 不適合：需要對抗執行時完整性檢查、記憶體 dump、動態 `dlopen` 的場景——那類需求要用 frida 之類的動態方案。
- 以 `_Epic.so` 結尾的佔位庫會自動跳過；`lepic/` 套件下的呼叫點不參與命名。

## 授權與免責

程式碼 MIT。僅限對自己擁有或已獲授權的應用進行分析；請遵守當地法律與目標應用的授權條款，不要用於破解他人付費軟體或散布他人私有資源。
