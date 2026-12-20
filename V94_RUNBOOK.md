# ScholarLens V9.4

## 在线主流程

在项目根目录用本地配置提供模型服务地址与凭证。新运行使用新编号，续跑保留原编号和配置。

```powershell
.venv/Scripts/python -X utf8 -m citationscope.cli --config configs/v94.json --run-id live94 run
```

默认没有指定代表作。完整流程包含学者消歧、发表记录获取、代表作初筛、试调查与组合复核、多来源检索、版本去重、每篇最多 84 条预览、Top20 排序、身份核验、正文调查、自动盲评与报告。需要约束选文时，在单独的配置中加入 representative_titles 并同步调整 representatives 和 fulltext_limit。旧实验使用显式版本配置续接。

单 Agent 根据贡献、正文锚点和未读命中片段判断是否追加阅读。片段只用于导航。页码与原句必须匹配已读材料。跟踪未解问题，按事实编号纠错，撤回需要理由。结果中的 trace 包含问题、阅读页、校验错误、撤回及停止状态。complete 表示 Agent 声明完成且没有待处理问题，exhausted 也涵盖重复动作、纠错机会用尽等停止情况，budget_exhausted 表示到达轮数限制且仍有未完成项。均不代表人工确认。

## 复用历史材料的配对实验

```powershell
.venv/Scripts/python -X utf8 tools/paired94.py outputs/e2e93 outputs/paired94 2 3 --prompt-key
.venv/Scripts/python -X utf8 tools/compare94.py outputs/e2e93 outputs/paired94
```

数字为原代表作在历史记录中的序号。实验目录只接收冻结上游材料，复用同一调查与盲评代码。--prompt-key 用于在交互终端临时输入密钥，省略时读取环境设置。保留历史缓存，以便按首轮输入哈希对照原始上下文。配对目录不用于在线选文。首次复现应更换输出目录，原目录会复用已完成的结果与盲评。
