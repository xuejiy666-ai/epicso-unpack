# epicso-unpack

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · **English**

Statically pull the native libraries (`.so`) out of an APK hardened by **Epic Protect (epicso)**: the tool parses DEX and ELF structures itself, rebuilds the base64 payloads into loadable `.so` files and sorts them by ABI (`arm64-v8a / armeabi-v7a / x86 / x86_64`).

Standard library only, one file, no frida. The CLI speaks Simplified Chinese, Traditional Chinese and English.

![DEX tail mode output](docs/images/run-dex-tail.png)

## ⬇ Download the script first

| Entry | URL |
|---|---|
| Mirror (no VPN, recommended) | <https://aka.doubaocdn.com/s/jpkcAkvjyP> |
| GitHub raw | <https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py> |
| Mirror (jsDelivr) | <https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py> |
| Whole repo zip | <https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip> |
| Landing page with screenshots | <https://xuejiy666-ai.github.io/epicso-unpack/> |

It runs on your own machine; the APK is never uploaded anywhere:

```bash
python3 epicso_unpack.py app.apk -o out
```

All three entries serve the same file. SHA-256: `1d14576f9ca765ed96af7a4b97d04cbad3e08471372b1fb1ba3f307eeee5feb3`

## Direct links

- Script (save as): <https://raw.githubusercontent.com/xuejiy666-ai/epicso-unpack/main/epicso_unpack.py>
- CDN mirror: <https://cdn.jsdelivr.net/gh/xuejiy666-ai/epicso-unpack@main/epicso_unpack.py>
- Whole repo: <https://github.com/xuejiy666-ai/epicso-unpack/archive/refs/heads/main.zip>

## Real runs

Two Epic Protect samples, one with payloads stitched at the DEX tail, one inside the string pool:

| Sample | Detected mode | Output | Check |
|---|---|---|---|
| tail sample, 2.0 MB | `dex-tail` | 6 `.so`, covering all four ABIs | `file` reports valid ELF, ABI correct |
| DEX class sample, 620 KB | `dex-class` | one `libEpicD2C.so` (arm64-v8a, 590 KB) | `readelf -d` SONAME and BuildID intact |

The samples themselves are not distributed here — `*.apk` is git-ignored. Only the results:

![DEX string-pool mode output and verification](docs/images/run-dex-class.png)


<details>
<summary>Images not loading? (raw.githubusercontent is unreachable on some networks)</summary>

- DEX tail mode: <https://aka.doubaocdn.com/s/C9XWZdi7Py>
- DEX string-pool mode: <https://aka.doubaocdn.com/s/AmNDYLUQIB>
- Trilingual output: <https://aka.doubaocdn.com/s/8eCxGhd2i2>
- English output: <https://aka.doubaocdn.com/s/eyQQ286hfc>

The files themselves live in this repo under `docs/images/`: <https://github.com/xuejiy666-ai/epicso-unpack/tree/main/docs/images>
</details>

## Trilingual CLI

Three message sets ship inside the script. Pick one with `-l / --lang`; `auto` (default) follows the system `LANG`:

```bash
python3 epicso_unpack.py app.apk -l zh       # Simplified Chinese
python3 epicso_unpack.py app.apk -l zh-TW    # Traditional Chinese
python3 epicso_unpack.py app.apk -l en       # English
```

![Trilingual output](docs/images/run-lang-tri.png)

> `-h` body follows `-l`; argparse's own `usage:` / `options:` labels stay English.

![English output](docs/images/run-lang-en.png)

> Output folders always use ASCII names (`dex-tail` / `dex-class` / `lib`); the “storage mode” line is display text and follows the chosen language.

## What it handles

| Item | Detail |
|---|---|
| Input | hardened `.apk`, a bare `.dex`, a bare `.so`, or a directory of them (recursive) |
| Storage modes | payload at DEX tail, oversized base64 string constants, plain `lib/` |
| Output | `<out>/<modes>/<package>/<abi>/<name>.so` |
| Naming | `DT_SONAME` → JNI symbol → literal `libX.so` inside the blob → candidate order, with `_2` / `_3` suffixes on collision |
| Platform | Windows / Linux / macOS / Termux, Python 3.8+ |

## Usage

```bash
python3 epicso_unpack.py app.apk              # writes to ./epicso-out
python3 epicso_unpack.py app.apk -o out
python3 epicso_unpack.py apks/                # recursive
python3 epicso_unpack.py                      # interactive prompt, blank line to quit
```

On Windows just double-click `run.bat`. Or install it:

```bash
pip install -e .
epicso-unpack app.apk -o out
```

| Flag | Meaning |
|---|---|
| `paths` | APK / DEX / SO files or directories |
| `-o, --out` | output root, default `./epicso-out` |
| `-q, --quiet` | final summary only |
| `-l, --lang` | `auto` / `zh` / `zh-TW` / `en` |
| `-V, --version` | version |

## How it works, in one line

There is no real cryptography inside the DEX, only **base64 plus location hiding**: the payload sits after the DEX data section or hides in oversized string constants, and is restored at runtime before `dlopen`. The tool detects the hardening shape, walks `class_defs` / `code_item` bytecode with an opcode-width table to read the string argument of `ProtectSo(...)`, then concatenates the base64, validates the ELF header and section table, and files the result by ABI and soname.

Full write-up: [docs/principle.en.md](docs/principle.en.md) (English) / [docs/原理说明.md](docs/原理说明.md) (Chinese).

## Layout

```
epicso-unpack/
├── epicso_unpack.py      # all logic, single file
├── run.bat / run.sh      # launchers
├── pyproject.toml        # pip install -e . gives the epicso-unpack command
├── tests/                # offline unit tests
├── docs/                 # design notes + screenshots
└── LICENSE
```

```bash
python3 -m unittest discover -s tests
```

## Scope

- Good for: your own builds, samples you hold, security review, evaluating hardening schemes, static sample triage.
- Not for: runtime integrity checks, memory dumps, dynamic `dlopen` — those need a frida-style dynamic approach.
- `_Epic.so` placeholders are skipped automatically; call sites inside `lepic/` packages are not used for naming.

## License and disclaimer

MIT. Analyze only apps you own or are authorized to test; follow local law and the target app's terms. Do not use it to crack paid software or redistribute someone else's private assets.
