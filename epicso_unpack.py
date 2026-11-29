#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""epicso-unpack — 静态提取 Epic Protect（epicso）加固 APK 中隐藏的原生库。

纯标准库实现，不依赖 frida / jadx / 任何第三方包。流程分三步：

1. 解析 DEX：读常量池、类型表、方法表、code_item 的字节码流，跟出调用点；
2. 定位载荷：找 ProtectSo 调用点里传入的字符串名，以及长度 >1000 且能被 4 整除的
   超长字符串常量（这些是 base64 后的 ELF），必要时扫 DEX 尾部；
3. 重组写盘：把 base64 拼接、校验 ELF 头与 section 表长度，按 ABI 归类、按 so 名命名。

输出目录结构：<out>/<存储模式>/<包名>/<abi>/<so 名>.so

用法：
    python3 epicso_unpack.py app.apk
    python3 epicso_unpack.py apks/ -o out
    python3 epicso_unpack.py            # 交互模式，逐行粘贴路径
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import struct
import sys
import zipfile

__version__ = '1.2.1'

M = b'\x7fELF\x02\x01\x01\x00'
SIGS = (b'\x03\x00\xb7\x00\x01\x00\x00\x00', b'\x03\x00\x28\x00\x01\x00\x00\x00',
        b'\x03\x00\x03\x00\x01\x00\x00\x00', b'\x03\x00\x3e\x00\x01\x00\x00\x00')
ABI = {0xB7: 'arm64-v8a', 0x28: 'armeabi-v7a', 0x03: 'x86', 0x3E: 'x86_64'}
DEFAULT_OUT = os.path.join(os.getcwd(), 'epicso-out')
QUIET = False


def log(*a):
  """普通进度输出，-q 时静默。"""
  if not QUIET:
    print(*a)

# ---------------------------------------------------------------- 多语言
LANGS = ('zh', 'zh-TW', 'en')

MSG = {
  'zh': {
    'desc': '静态提取 Epic Protect（epicso）加固 APK 中隐藏的原生库（.so）',
    'paths': 'APK / DEX / SO 文件或目录，目录会递归扫描',
    'out': '输出根目录（默认 ./epicso-out）',
    'quiet': '只输出最终结果路径，静默逐文件输出',
    'lang': '输出语言：auto 跟随系统，或 zh / zh-TW / en',
    'epilog': '示例: python3 epicso_unpack.py app.apk -o out',
    'no_file': '文件不存在: {p}',
    'not_payload': '不是 epicso 隐藏载荷，跳过: {p}',
    'mode': '存储模式: {m}',
    'summary': '共导出 {n} 个文件，目录: {d}',
    'path_missing': '路径不存在，跳过: {p}',
    'prompt_in': '请输入安装包路径（回车执行，输入空行退出）:',
    'prompt_ask': '> ',
    'mode_tail': 'DEX 尾部',
    'mode_class': 'DEX 常量池',
    'mode_lib': '普通 lib',
  },
  'zh-TW': {
    'desc': '靜態擷取 Epic Protect（epicso）加固 APK 中藏起來的原生函式庫（.so）',
    'paths': 'APK / DEX / SO 檔案或目錄，目錄會遞迴掃描',
    'out': '輸出根目錄（預設 ./epicso-out）',
    'quiet': '只輸出最終結果路徑，逐檔訊息靜音',
    'lang': '輸出語言：auto 跟隨系統，或 zh / zh-TW / en',
    'epilog': '範例: python3 epicso_unpack.py app.apk -o out',
    'no_file': '檔案不存在: {p}',
    'not_payload': '不是 epicso 隱藏載荷，跳過: {p}',
    'mode': '儲存模式: {m}',
    'summary': '共匯出 {n} 個檔案，目錄: {d}',
    'path_missing': '路徑不存在，跳過: {p}',
    'prompt_in': '請輸入安裝包路徑（Enter 執行，空行結束）:',
    'prompt_ask': '> ',
    'mode_tail': 'DEX 尾端',
    'mode_class': 'DEX 常數池',
    'mode_lib': '一般 lib',
  },
  'en': {
    'desc': 'Statically extract native libraries (.so) hidden in Epic Protect (epicso) hardened APKs',
    'paths': 'APK / DEX / SO files, or a directory (scanned recursively)',
    'out': 'output root directory (default ./epicso-out)',
    'quiet': 'print only the final result, silence per-file messages',
    'lang': 'output language: auto (system locale), zh, zh-TW or en',
    'epilog': 'example: python3 epicso_unpack.py app.apk -o out',
    'no_file': 'no such file: {p}',
    'not_payload': 'not an epicso payload, skipped: {p}',
    'mode': 'storage mode: {m}',
    'summary': 'exported {n} file(s) to: {d}',
    'path_missing': 'path does not exist, skipped: {p}',
    'prompt_in': 'Enter APK path (Enter to run, blank line to quit):',
    'prompt_ask': '> ',
    'mode_tail': 'DEX tail',
    'mode_class': 'DEX string pool',
    'mode_lib': 'plain lib',
  },
}

LANG = 'zh'


def detect_lang():
  """按环境变量推断界面语言，认不出来就用简体中文。"""
  v = (os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES')
       or os.environ.get('LANG') or '').lower()
  if not v or v.startswith(('zh_cn', 'zh-hans', 'zh_cn')):
    return 'zh'
  if v.startswith('zh'):
    return 'zh-TW'
  if v.startswith('en'):
    return 'en'
  return 'zh'


def t(key, **kw):
  """取当前语言的文案，缺失时回退简体中文。"""
  s = MSG.get(LANG, MSG['zh']).get(key) or MSG['zh'][key]
  return s.format(**kw) if kw else s
W = [1] * 256
for _i, _w in {0x02:2,0x03:3,0x05:2,0x06:3,0x08:2,0x09:3,0x13:2,0x14:3,0x15:2,
               0x16:2,0x17:3,0x18:5,0x19:2,0x1a:2,0x1b:3,0x1c:2,0x1f:2,0x20:2,
               0x22:2,0x23:2,0x24:3,0x25:3,0x26:3,0x29:2,0x2a:3,0x2b:3,0x2c:3,
               0xfa:4,0xfb:4,0xfc:3,0xfd:3,0xfe:2,0xff:2}.items():
  W[_i] = _w
for _a, _b in [(0x2d,0x31),(0x32,0x3d),(0x44,0x51),(0x52,0x5f),(0x60,0x6d),(0x90,0xaf),(0xd0,0xe2)]:
  for _i in range(_a, _b + 1):
    W[_i] = 2
for _a, _b in [(0x6e,0x72),(0x74,0x78)]:
  for _i in range(_a, _b + 1):
    W[_i] = 3

def elflen(b, anym=False):
  if len(b) < 52 or b[:4] != b'\x7fELF':
    return 0
  if not anym and struct.unpack_from('<H', b, 18)[0] != 0xB7:
    return 0
  c = b[4]
  if c == 2 and len(b) >= 64:
    sh, sz, n = struct.unpack_from('<Q', b, 40)[0], *struct.unpack_from('<HH', b, 58)
  elif c == 1:
    sh, sz, n = struct.unpack_from('<I', b, 32)[0], *struct.unpack_from('<HH', b, 46)
  else:
    return 0
  L = sh + sz * n
  return L if 0 < L <= len(b) else 0

def soname(b):
  try:
    if b[4] == 2:
      ph, pe, pn = struct.unpack_from('<Q', b, 32)[0], *struct.unpack_from('<HH', b, 54)
      fmt, tfmt = '<IIQQQQQQ', '<qQ'
    else:
      ph, pe, pn = struct.unpack_from('<I', b, 28)[0], *struct.unpack_from('<HH', b, 42)
      fmt, tfmt = '<IIIIIIII', '<iI'
    lo, dy = [], None
    for i in range(pn):
      v = struct.unpack_from(fmt, b, ph + i * pe)
      t, off, va, fs = (v[0], v[2], v[3], v[5]) if b[4] == 2 else (v[0], v[1], v[2], v[4])
      if t == 1:
        lo.append((va, off, fs))
      elif t == 2:
        dy = (off, fs)
    if not dy:
      return None
    st = nm = 0
    step = 16 if b[4] == 2 else 8
    for o in range(dy[0], dy[0] + dy[1], step):
      g, v = struct.unpack_from(tfmt, b, o)
      if g == 5:
        st = v
      elif g == 14:
        nm = v
      elif g == 0:
        break
    for va, off, fs in lo:
      if va <= st < va + fs:
        k = off + st - va + nm
        return b[k:b.find(b'\x00', k)].decode()
  except Exception:
    pass
  return None

def parse(b):
  U = lambda o: struct.unpack_from('<I', b, o)[0]
  so, to, mo, nc, co = U(60), U(68), U(92), U(96), U(100)
  def sv(i):
    p = U(so + 4 * i); r = sh = 0
    while True:
      c = b[p]; p += 1; r |= (c & 0x7f) << sh; sh += 7
      if not c & 0x80:
        break
    return b[p:b.index(0, p)].decode('utf-8', 'replace')
  po = U(76)
  def mid(i):
    c = struct.unpack_from('<H', b, mo + 8 * i)[0]
    return sv(U(to + 4 * c)), sv(U(mo + 8 * i + 4)), struct.unpack_from('<H', b, mo + 8 * i + 2)[0]
  def p1(pi):
    o = U(po + 12 * pi + 8)
    return sv(U(to + 4 * struct.unpack_from('<H', b, o + 4)[0])) if o and U(o) else None
  mc = {}
  def mg(k):
    if k not in mc:
      try:
        mc[k] = mid(k)
      except Exception:
        mc[k] = None
    return mc[k]
  defs = []
  for k in range(nc):
    d = co + 32 * k; o = U(d + 24)
    if not o:
      continue
    cn = sv(U(to + 4 * U(d))); p = o
    def ul():
      nonlocal p
      r = sh = 0
      while True:
        c = b[p]; p += 1; r |= (c & 0x7f) << sh; sh += 7
        if not c & 0x80:
          return r
    sf, inf, dm, vm = ul(), ul(), ul(), ul()
    for _ in range(sf + inf):
      ul(); ul()
    for cnt in (dm, vm):
      idx = 0
      for _ in range(cnt):
        idx += ul(); ul(); off = ul()
        if off:
          n = U(off + 12)
          defs.append((cn, mid(idx)[1], struct.unpack_from('<%dH' % n, b, off + 16)))
  return sv, mg, defs, p1

def names(ds, P):
  out = []
  for i, (_, _x) in enumerate(ds):
    if P[i] is None:
      continue
    sv, mg, defs, p1 = P[i]
    for cn, mn, ins in defs:
      reg, j = {}, 0
      while j < len(ins):
        u = ins[j]; op = u & 255
        if op == 0x1a and j + 1 < len(ins):
          try:
            reg[(u >> 8) & 255] = sv(ins[j + 1])
          except Exception:
            pass
          j += 2; continue
        if op == 0x1b and j + 2 < len(ins):
          try:
            reg[(u >> 8) & 255] = sv(ins[j + 1] | ins[j + 2] << 16)
          except Exception:
            pass
          j += 3; continue
        if op == 0x07 and j + 1 < len(ins):
          d, r = (u >> 8) & 255, ins[j + 1]
          if r in reg:
            reg[d] = reg[r]
          else:
            reg.pop(d, None)
          j += 2; continue
        if op in (0x71, 0x74) and j + 2 < len(ins):
          k = mg(ins[j + 1])
          if k and 'ProtectSo' in k[0] and p1(k[2]) == 'Ljava/lang/String;' and not cn.lower().startswith('lepic/'):
            if op == 0x71:
              a = (u >> 12) & 15; g = (u >> 8) & 15; w = ins[j + 2]
              ar = [w & 15, (w >> 4) & 15, (w >> 8) & 15, (w >> 12) & 15, g][:a]
            else:
              a = (u >> 8) & 255; ar = list(range(ins[j + 2], ins[j + 2] + a))
            n = next((reg[r] for r in ar if r in reg), None)
            if n and re.fullmatch(r'[A-Za-z0-9_.\-]+', n) and not n.endswith('_Epic'):
              out.append((n, cn))
          j += 3; continue
        j += W[op]
  return list(dict.fromkeys(out))

def region(d):
  o = struct.unpack_from('<I', d, 52)[0]
  return d[o + 4 + struct.unpack_from('<I', d, o)[0] * 12:]

def tail(d):
  p = region(d); cs = []
  for pat in SIGS:
    i = p.find(pat, 16)
    while i >= 0:
      cs.append(i - 16); i = p.find(pat, i + 1)
  i = p.find(b'\x7fELF')
  while i >= 0:
    cs.append(i); i = p.find(b'\x7fELF', i + 1)
  out, pos = [], 0
  for c in sorted(cs):
    if c < pos or c < 0:
      continue
    s = bytearray(p[c:]); m = struct.unpack_from('<H', s, 18)[0]
    if m not in ABI:
      continue
    s[:16] = (b'\x7fELF\x01\x01\x01\x00' if m in (0x28, 3) else M) + b'\x00' * 8
    L = elflen(s, True)
    if L:
      out.append(bytes(s[:L])); pos = c + L
  return out

def th(d):
  try:
    w = region(d)[:4096]
    return b'\x7fELF' in w or any(x in w for x in SIGS)
  except Exception:
    return False

def cls(ds, P):
  T, SRC, M = {}, {}, []
  for i, (n, _x) in enumerate(ds):
    if P[i] is None:
      continue
    sv, mg, defs, _ = P[i]
    M += [(cn, mn, ins, i) for cn, mn, ins in defs]
    for cn, mn, ins in defs:
      if ins and ins[0] & 255 in (0x1a, 0x1b):
        op = ins[0] & 255
        try:
          s = sv(ins[1] if op == 0x1a else ins[1] | ins[2] << 16)
        except Exception:
          continue
        if len(s) > 1000 and len(s) % 4 == 0:
          T[(cn, mn)] = s; SRC[(cn, mn)] = n
  if not T:
    return []
  def mk(ks):
    b = b''.join(base64.b64decode(T[k] + '=' * (-len(T[k]) % 4)) for k in ks)
    L = elflen(b, True)
    if not L or struct.unpack_from('<H', b, 18)[0] not in ABI:
      return None
    return b[:L] if L == len(b) or b[L:].startswith(b'Epic Protect') else None
  out = []
  for cn, mn, ins, i in M:
    ref, j = [], 0
    while j < len(ins):
      op = ins[j] & 255
      if op in (0x71, 0x74) and j + 1 < len(ins):
        k = P[i][1](ins[j + 1])
        if k and k[:2] in T and k[:2] not in ref:
          ref.append(k[:2])
      if op in (0x0e, 0x0f, 0x10, 0x11):
        break
      j += W[op]
    if len(ref) > 1:
      b = mk(ref)
      if b and all(b != x for x, _ in out):
        out.append((b, sorted({SRC[k] for k in ref})))
  if out:
    return out
  b = mk(sorted(T, key=lambda k: (k[0], int(re.sub(r'\D', '', k[1] or '') or 0))))
  return [(b, [])] if b else []

def pkg(z):
  try:
    b = z.read('AndroidManifest.xml'); p = 8; S = []
    while p + 8 <= len(b):
      t, _h, sz = struct.unpack_from('<HHI', b, p)
      if t == 1:
        n, _sc, fl, so = struct.unpack_from('<IIII', b, p + 8)
        u = fl & 0x100; base = p + so
        for i in range(n):
          q = base + struct.unpack_from('<I', b, p + 28 + 4 * i)[0]
          if u:
            q += 1 + (1 if b[q - 1] & 0x80 else 0)
            l = b[q]; q += 1
            if l & 0x80:
              l = ((l & 0x7f) << 8) | b[q]; q += 1
            S.append(b[q:q + l].decode('utf-8', 'replace'))
          else:
            l = struct.unpack_from('<H', b, q)[0]; q += 2
            if l & 0x8000:
              l = ((l & 0x7fff) << 16) | struct.unpack_from('<H', b, q)[0]; q += 2
            S.append(b[q:q + 2 * l].decode('utf-16le', 'replace'))
        break
      p += sz or 4
    p = 8
    while p + 8 <= len(b):
      t, _h, sz = struct.unpack_from('<HHI', b, p)
      if t == 0x102:
        nm = struct.unpack_from('<I', b, p + 20)[0]
        if nm < len(S) and S[nm] == 'manifest':
          ast, asz, cnt = struct.unpack_from('<HHH', b, p + 24)
          for k in range(cnt):
            o = p + 16 + ast + k * asz
            an = struct.unpack_from('<I', b, o + 4)[0]
            if an < len(S) and S[an] == 'package':
              v = struct.unpack_from('<I', b, o + 16)[0]
              if v < len(S):
                return S[v]
      p += sz or 4
  except Exception:
    pass
  return None

def load(p):
  if not zipfile.is_zipfile(p):
    with open(p, 'rb') as f:
      return [('', f.read())]
  with zipfile.ZipFile(p) as z:
    return [(n, z.read(n)) for n in z.namelist() if n.startswith('classes') and n.endswith('.dex')]

def run(p, out=None):
  out = out or DEFAULT_OUT
  if not os.path.isfile(p):
    log(t('no_file', p=p)); return 0
  ds, stem = load(p), os.path.splitext(os.path.basename(p))[0]
  pn, libs = stem, []
  if zipfile.is_zipfile(p):
    with zipfile.ZipFile(p) as z:
      pn = pkg(z) or stem
      libs = [(n, z.read(n)) for n in z.namelist()
              if n.startswith('lib/') and '.so' in n and not n.endswith('_Epic.so')]
  elif elflen(ds[0][1], True):
    d = ds[0][1]
    abi = ABI.get(struct.unpack_from('<H', d, 18)[0], 'unknown')
    libs = [('lib/%s/%s' % (abi, os.path.basename(p)), d)]
  hid = any(th(d) for _, d in ds) or any(b'f0VMRg' in d for _, d in ds)
  ev, cand, pays = [], [], []
  if hid:
    P = []
    for _, x in ds:
      try:
        P.append(parse(x))
      except Exception:
        P.append(None)
    ev = names(ds, P); cand = list(dict.fromkeys(n for n, _ in ev))
    for n, d in ds:
      for b in tail(d):
        pays.append([b, 'dex-tail', ABI[struct.unpack_from('<H', b, 18)[0]], True, None])
    for b, _src in cls(ds, P):
      pays.append([b, 'dex-class', ABI[struct.unpack_from('<H', b, 18)[0]], True, None])
  for n, b in libs:
    if elflen(b, True):
      pays.append([b, None, n.split('/')[1] if n.count('/') > 1 else 'unknown', False, n.split('/')[-1]])
  if not pays:
    log(t('not_payload', p=p)); return 0
  libd = 'dex-tail' if any(x[1] == 'dex-tail' for x in pays) else ('dex-class' if any(x[1] == 'dex-class' for x in pays) else 'lib')
  md_ids = [x for x in ('dex-tail', 'dex-class') if any(y[1] == x for y in pays)]
  log(t('mode', m='+'.join(t('mode_' + x.split('-')[-1]) for x in md_ids) or t('mode_lib')))
  used, rows = set(), []
  for b, mdir, abi, h, hint in pays:
    sn = soname(b) or ''
    base = sn[3:-3] if sn.startswith('lib') and sn.endswith('.so') else ''
    if not h:
      nm = hint
    else:
      jni = [n for n, c in ev if ('Java_' + c[1:-1].replace('/', '_')).encode() in b]
      inb = [n for n in cand if ('lib' + n + '.so').encode() in b]
      rand = bool(base) and len(base) < 8 and not any(c in base for c in '-._')
      if base and base in cand:
        nm = 'lib' + base + '.so'
      elif jni:
        nm = 'lib' + jni[0] + '.so'
      elif base and not rand:
        nm = sn
      elif inb:
        nm = 'lib' + inb[0] + '.so'
      elif any(x not in used for x in cand):
        nm = 'lib' + next(x for x in cand if x not in used) + '.so'
        used.add(nm[3:-3])
      else:
        nm = sn or stem + '.so'
    md = mdir or libd
    k, i = nm, 1
    if any(r[0] == k and r[1] == md and r[2] == abi and r[3] == b for r in rows):
      continue
    while any(r[0] == k and r[1] == md and r[2] == abi for r in rows):
      i += 1
      k = nm[:-3] + f'_{i}.so'
    rows.append((k, md, abi, b))
  order = {'arm64-v8a': 0, 'armeabi-v7a': 1, 'x86': 2, 'x86_64': 3}
  rows.sort(key=lambda r: (r[1], order.get(r[2], 9), r[0]))
  for k, md, abi, b in rows:
    d = os.path.join(out, md, pn, abi)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, k); j = 1
    while os.path.exists(f):
      with open(f, 'rb') as r:
        if r.read() == b:
          break
      j += 1; f = os.path.join(d, k[:-3] + f'_{j}.so')
    if not os.path.exists(f):
      with open(f, 'wb') as w:
        w.write(b)
    log(f)
  return len(rows)

def collect(paths):
  ap = []
  for f in paths:
    if os.path.isdir(f):
      for root, _dirs, files in os.walk(f):
        ap += [os.path.join(root, x) for x in sorted(files)
               if x.lower().endswith(('.apk', '.dex', '.so'))]
    elif os.path.isfile(f):
      ap.append(f)
    else:
      print(t('path_missing', p=f))
  return ap


def scan_lang(argv):
  """解析前先扫一遍 --lang，好让 -h 的帮助文本也是对应语言。"""
  args = list(sys.argv[1:] if argv is None else argv)
  for i, x in enumerate(args):
    if x in ('-l', '--lang') and i + 1 < len(args):
      return args[i + 1]
    if x.startswith('--lang='):
      return x.split('=', 1)[1]
  return 'auto'


def main(argv=None):
  global LANG
  LANG = scan_lang(argv)
  LANG = detect_lang() if LANG in ('auto', '', None) else LANG
  if LANG not in LANGS:
    LANG = 'zh'

  ap_ = argparse.ArgumentParser(
    prog='epicso-unpack',
    description=t('desc'),
    epilog=t('epilog'),
    formatter_class=argparse.RawDescriptionHelpFormatter)
  ap_.add_argument('paths', nargs='*', help=t('paths'))
  ap_.add_argument('-o', '--out', default=DEFAULT_OUT, metavar='DIR', help=t('out'))
  ap_.add_argument('-q', '--quiet', action='store_true', help=t('quiet'))
  ap_.add_argument('-l', '--lang', default=LANG, choices=('auto',) + LANGS,
                   help=t('lang'))
  ap_.add_argument('-V', '--version', action='version',
                   version='epicso-unpack ' + __version__)
  a = ap_.parse_args(argv)

  global QUIET
  QUIET = a.quiet

  if a.paths:
    total = 0
    for p in collect(a.paths):
      total += run(p, a.out)
    print(t('summary', n=total, d=os.path.abspath(a.out)))
    return 0 if total else 1

  print(t('prompt_in'))
  while True:
    try:
      s = input(t('prompt_ask')).strip().strip('"\'')
    except (EOFError, KeyboardInterrupt):
      break
    if not s:
      break
    run(s, a.out)
  return 0


if __name__ == '__main__':
  sys.exit(main())
