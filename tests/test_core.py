# -*- coding: utf-8 -*-
"""核心解析函数的单元测试：ELF 长度推断、ABI 表、目录扫描。"""

import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import epicso_unpack as ep


def make_elf(machine=0xB7, bits=64, shnum=3, shentsize=64):
  """造一个只有 ELF 头和 section 表的最小 ELF，长度精确可控。"""
  hdr = 64 if bits == 64 else 52
  shoff = hdr
  total = shoff + shentsize * shnum
  b = bytearray(total)
  b[0:8] = b'\x7fELF' + bytes([2 if bits == 64 else 1, 1, 1, 0])
  struct.pack_into('<H', b, 16, 3)             # e_type = ET_DYN
  struct.pack_into('<H', b, 18, machine)       # e_machine
  if bits == 64:
    struct.pack_into('<Q', b, 40, shoff)       # e_shoff
    struct.pack_into('<HH', b, 58, shentsize, shnum)
  else:
    struct.pack_into('<I', b, 32, shoff)
    struct.pack_into('<HH', b, 46, shentsize, shnum)
  return bytes(b)


class TestElfLen(unittest.TestCase):
  def test_arm64_length(self):
    b = make_elf()
    self.assertEqual(ep.elflen(b), len(b))

  def test_any_machine(self):
    b = make_elf(machine=0x28)
    self.assertEqual(ep.elflen(b), 0)            # 默认只认 arm64
    self.assertEqual(ep.elflen(b, True), len(b))  # anym=True 放行

  def test_truncated_returns_zero(self):
    b = make_elf()[:-1]
    self.assertEqual(ep.elflen(b, True), 0)

  def test_not_elf(self):
    self.assertEqual(ep.elflen(b'MZ' + b'\x00' * 60, True), 0)

  def test_elf32(self):
    b = make_elf(machine=3, bits=32, shnum=2, shentsize=40)
    self.assertEqual(ep.elflen(b, True), len(b))


class TestTables(unittest.TestCase):
  def test_abi(self):
    self.assertEqual(ep.ABI[0xB7], 'arm64-v8a')
    self.assertEqual(ep.ABI[0x28], 'armeabi-v7a')
    self.assertEqual(ep.ABI[0x03], 'x86')
    self.assertEqual(ep.ABI[0x3E], 'x86_64')

  def test_opcode_widths_default(self):
    self.assertTrue(all(isinstance(w, int) and w >= 1 for w in ep.W))

  def test_collect_skips_missing(self):
    self.assertEqual(ep.collect(['/definitely/not/here.apk']), [])


class TestRunSafety(unittest.TestCase):
  def test_missing_file(self):
    self.assertEqual(ep.run('/definitely/not/here.apk'), 0)

  def test_plain_file_is_skipped(self):
    import tempfile
    with tempfile.NamedTemporaryFile('wb', suffix='.apk', delete=False) as f:
      f.write(b'not a zip at all')
      p = f.name
    try:
      self.assertEqual(ep.run(p), 0)
    finally:
      os.unlink(p)


class TestI18n(unittest.TestCase):
  def test_three_sets_complete(self):
    keys = set(ep.MSG['zh'])
    for lang in ('zh-TW', 'en'):
      self.assertEqual(keys, set(ep.MSG[lang]), lang)

  def test_detect(self):
    import os as _os
    cases = {'': 'zh', 'zh_CN.UTF-8': 'zh', 'zh_TW.UTF-8': 'zh-TW',
             'zh_HK.UTF-8': 'zh-TW', 'en_US.UTF-8': 'en', 'C.UTF-8': 'zh'}
    keep = {k: _os.environ.get(k) for k in ('LANG', 'LC_ALL', 'LC_MESSAGES')}
    try:
      _os.environ.pop('LC_ALL', None)
      _os.environ.pop('LC_MESSAGES', None)
      for env, expect in cases.items():
        _os.environ['LANG'] = env
        self.assertEqual(ep.detect_lang(), expect, env)
    finally:
      for k, v in keep.items():
        if v is None:
          _os.environ.pop(k, None)
        else:
          _os.environ[k] = v

  def test_t_fallback_and_format(self):
    saved = ep.LANG
    try:
      ep.LANG = 'en'
      self.assertEqual(ep.t('mode', m='lib'), 'storage mode: lib')
      ep.LANG = 'zh-TW'
      self.assertEqual(ep.t('summary', n=1, d='/tmp'), '共匯出 1 個檔案，目錄: /tmp')
      ep.LANG = 'zh'
      self.assertIn('存储模式', ep.t('mode', m='lib'))
    finally:
      ep.LANG = saved


if __name__ == '__main__':
  unittest.main()
