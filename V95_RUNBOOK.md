# ScholarLens V9.5

在项目根目录运行。模型服务地址和凭证来自本地设置。在线入口默认自主选文，保留试调查、组合复核、跨来源取证、84 条预览、Top20 排序及身份核验。

```powershell
.venv/Scripts/python -X utf8 -m citationscope.cli --config configs/v95.json --run-id live95 run
```

冻结实验使用原始 V9.3 上游缓存的第 2、3 项，与 V9.4 相同。历史判断仅供离线对照。使用新的目录名可重新实验，同名目录续跑。临时凭证通过终端隐藏输入。

```powershell
.venv/Scripts/python -X utf8 tools/paired94.py outputs/e2e93 outputs/paired95 2 3 --version V9.5 --prompt-key
.venv/Scripts/python -X utf8 tools/compare94.py outputs/paired94 outputs/paired95
```

对照程序检查相同预览、首轮基础材料、身份与贡献信息，并核对新增可引用短片段来自旧版导航提示。盲评器与分级规则沿用旧版。自动通过不代表人工确认。
