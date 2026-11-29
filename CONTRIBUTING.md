# 参与贡献

1. Fork 后新建分支，改动尽量小而聚焦。
2. 保持“零第三方依赖”：新增逻辑只用标准库。
3. 新增解析能力时补 `tests/` 里的用例，确保 `python3 -m unittest discover -s tests` 全绿。
4. 提交前跑一遍 `python3 epicso_unpack.py --help` 和 `python3 epicso_unpack.py 某个样本.apk -o /tmp/out`。
5. 不要在仓库里提交真实 APK、真实 `.so` 或任何客户样本；测试用合成数据。
6. PR 描述里写清动机、改动点、验证方式。
