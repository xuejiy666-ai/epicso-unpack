# How it works

`epicso-unpack` contains no keys and no decryption routine. It rebuilds, in the exact order Android would read them, the ELF blobs that an Epic Protect–hardened APK hides inside its DEX files.

## 1. Input triage

`load()` checks `zipfile.is_zipfile()`. A ZIP is treated as an APK: only `classes*.dex` members are read. Anything else is read raw, and if it carries an ELF header it goes straight down the `lib/` path.

## 2. Hardening detection

`th(dex)` looks at the first 4 KB after `data_off` (that window is `region()`):

- `\x7fELF` magic → payload stitched at the DEX tail;
- the segment prologue signatures in `SIGS` (ARM64 / ARM / Thumb entry bytes) → same tail layout;
- `f0VMRg`, the base64 prefix of `\x7fELF`, inside the string pool → payload in string constants.

If none match, the file is not a target and is skipped with a message.

## 3. DEX parsing

`parse()` implements a minimal-but-sufficient DEX reader:

| Structure | Used for |
|---|---|
| `string_ids → string_data` | `sv(i)`, MUTF-8 string read |
| `type_ids` | building signatures, spotting `Ljava/lang/String;` |
| `proto_ids` | parameter lists, `p1(i)` = first parameter type |
| `method_ids` | `mg(i)` → `(declaring class, name, proto index)` |
| `class_defs → class_data` | expanding direct / virtual methods to `code_off` |
| `code_item` | instruction array (`u16`) right after `insns_size` |

Bytecode is not fully decoded. The walk steps by the opcode width table `W`: `W[op]` defaults to 1, and variable-length instructions (`invoke-*`, `iget/iput`, `const-*`, `const-wide` = 5) get explicit widths. That keeps the walk robust without implementing the whole Dalvik ISA.

## 4. Finding the names

`names()` tracks a `register → string` map along each method:

- `0x1a const-string` / `0x1b const-string/jumbo` → record the string in that register;
- `0x07 move-object` → propagate or drop the mapping;
- `0x71 invoke-virtual` / `0x74 invoke-interface` → resolve the callee; if its name contains `ProtectSo` and its first parameter is `String`, and the caller is not inside a `lepic/` package, the register's string is treated as a candidate soname.

Candidates are filtered to `[A-Za-z0-9_.\-]+`, must not end with `_Epic`, and are de-duplicated.

## 5. Tail payloads

`tail()` scans the data region for two kinds of anchors: the `SIGS` segment signatures (rewinding 16 bytes to the ELF header) and any later `\x7fELF`. For each anchor:

1. read `e_machine`, accept only `0xB7 / 0x28 / 0x03 / 0x3E`;
2. rewrite `e_ident` per machine class (ELF32 header for v7a / x86, ELF64 for arm64 / x86_64);
3. `elflen()` computes `e_shoff + e_shentsize * e_shnum`, rejecting anything longer than the remaining bytes;
4. truncate to that length and advance the cursor so slices never overlap.

## 6. String-pool payloads

`cls()` treats string constants longer than 1000 characters whose length is divisible by 4 as base64 payloads, grouped by `(class, method)`. For each method the referenced constants are concatenated in instruction order, decoded, padded, and validated against the ELF header and ABI. If the tail after truncation starts with `Epic Protect`, that also counts. When a method references several constants, the method-local combination is tried first and a per-class ordering is the fallback.

## 7. Naming and writing

Priority order:

1. `DT_SONAME`, at least 8 chars, no `-._` → taken as the real name;
2. a `Java_<class path>` JNI export found inside the blob → that name;
3. `DT_SONAME` but suspiciously short/random → discarded;
4. `lib<candidate>.so` appearing inside the blob;
5. next unused candidate;
6. fall back to `DT_SONAME` or the input file name.

Files land in `<out>/<StorageMode>/<package>/<abi>/<name>.so`. The package name comes from the binary `AndroidManifest.xml` (`pkg()` implements a minimal AXML string-pool and attribute read). Collisions with different content get `_2`, `_3` suffixes.

## Known limits

- Only the three layouts above are handled. Payloads behind real cryptography are not guessed at.
- The opcode table covers common instructions; exotic ones step by one byte, so naming may degrade on unusual samples — tail reassembly is unaffected.
- The output is a statically reassembled ELF; whether relocation fix-ups are needed depends on the original scheme.
