# V9.2 主调查

在项目根目录运行。配置 .env 中的 OPENAI_API_KEY、OPENAI_BASE_URL。configs/v92.json 指定本次模型，默认走完整在线逻辑，旧版 HARNESS_VERSION 显式覆盖时需先取消该覆盖。TAVILY_API_KEY 可选，缺失时仅用可以直接访问的公开来源核验学者身份。

```powershell
.venv/Scripts/python -X utf8 -m citationscope.cli --config configs/v92.json --run-id e2e92 run
```

同一编号只续接未完成阶段，新调查请用新编号。用 discover 运行到候选与身份调查计划，用 analyze 续接，report 仅重建已评分输出。网站通过同一个 CLI 入口启动，网站使用用户所选范围和环境模型。正式调查每篇名额上限为总全文预算除以代表作数，向下取整。试查和预览单独消耗网络预算。快速模式的小预算可能在完成前耗尽。

## 维护约定

- 新版默认主流程从 citationscope.v92.Pipeline.run 接入。保留学者消歧、代表作试查及复核、版本和多来源扩展、V8.5 预览排序、V8.6 身份核验、V9.1 单 Agent 调查及独立评分。新增读者版本只替换调查器。tests/test_v92.py 对默认入口和阶段顺序做回归检查。
- 旧实验脚本 tools/e2e91.py 和冻结材料仅用于历史复现。运行隔离在 outputs/运行编号 下，cache 中含数据库和原始论文，不提交。主调查禁止读取其他运行的结果。离线报告中的 review_notes 只供展示。
- 预览每篇最多 84 条，单次全局选择，重复编号仅填补空位。排序的机构或姓名线索不等于身份核验。V8.6 中人工补充的材料不沿用，官方来源不可得时保留未核验状态。
- results 保存原始预测，turns 保存逐轮提交，identities 保存核验证据，votes 保存同模型分离评分。summary.json 逐篇展示自动档位，REPORT.md 是本轮独立分析。评分不回流到在线流程。
