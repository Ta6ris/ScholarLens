# V8.0 限定范围的引用调查

从仓库根目录运行，使用既有项目环境及模型配置。输入为 configs/v8.json 和其 works 指向的固定目标数组。每个目标含唯一 key、标题及小写 DOI。学者名及机构用于题录核对。本轮仅验证指定目标。sources 列出当前支持的固定组合，不能任意删改。年份、预筛规模、调查量、请求预算和并发在配置中设置。候选图上限 60，完整调查每作品 10–20，整体最多 45 条，单关系 8 步及 12 次模型请求。使用独立新输出目录，保留已冻结的实验。

正式调查只需 select 和 read。select 从公开元数据及缓存检索、预筛和排序。read 按冻结名单逐条阅读，成功结果在同目录断点复用。并发用于不同论文。正式调查不需要历史实验。下列示例会消耗模型额度。

~~~powershell
.venv/Scripts/python -m citationscope.v8 select --out outputs/v8-new
.venv/Scripts/python -m citationscope.v8 read --out outputs/v8-new
~~~

本次研究在默认 outputs/v8-main-01 下进行。离线脚本仅用于研究归档，依赖已保留的历史输出及本地证据库。实际顺序为 select、tools/evaluate_v8.py、read、tools/evaluate_v8.py、tools/audit_v8.py。第一次评测只读取已冻结排名，第二次汇总全池结果。请勿将筛选覆盖表作为模型输入。已冻结后无需再执行实验。

- 代码入口 src/citationscope/v8.py，预筛提示 prompts/v8_screen.md，阅读反馈在 v62.py 中按入口启用。
- selection.json 记录排序和题录指纹。每目标的 ranked.json 包含排序、预览和选入理由。relations 保存独立阅读结果，按论文和文档版本去重。
- 统计表见 outputs/v8-main-01/ScholarLens_V8_Analysis_Handoff.md。仅分享脱敏分析，保留 PDF、未脱敏轨迹和数据库在本机。
