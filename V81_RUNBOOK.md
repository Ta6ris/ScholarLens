# V8.1 两目标调查与核验

入口沿用 citationscope.v8。配置 configs/v81.json 的 version 启用 v81.py。沿用 V8 的目标约束和单关系阅读器，保持每关系最多 8 步和 12 次请求，独立关系并行。模型只收到本轮预筛或深读材料。旧实验、外部参考、评测表和对照结果均不作为调查输入。

## 新建一次运行

安装项目并配置环境后在仓库根目录执行。下列两条会访问公开数据和模型。新目录需与历史实验隔离。已完成的实验不需重新运行。

~~~powershell
.venv/Scripts/python -m citationscope.v8 select --config configs/v81.json --out outputs/v81-new
.venv/Scripts/python -m citationscope.v8 read --config configs/v81.json --out outputs/v81-new
~~~

select 复用原始公开响应缓存，补充 OpenAlex 被引图的早期、最新及高被引切片，合并 arXiv 近期提及。每目标最多预筛 84 篇，优先收集直接提及，再从早期、机构与名录、影响力、技术相关及综述渠道轮换补位。每批至多 6 篇，按模型分数、独立正文、机构匹配、证据类型及批内位置排序。每目标前 20 冻结后全部调查。目录引导优先核对未读片段，但允许 Agent 决定结束。

ACL 与 ISCA 名录保留来源、快照和当选年份。姓名只能用作初筛提示。正式确认要求有稳定标识、名录机构与题录机构对齐、PDF 首页姓名及机构、无同名冲突、快照哈希匹配。ISCA 名录未提供机构的记录只保留线索。评价归于署名作者集体。A 是 B 中满足重要作者证据和无作者重合线索的子集。是否当时已获称号另行报告。

## 本轮离线复盘

以下脚本针对 outputs/v81-main-01，依赖本地原始公开响应、证据库、历史输出与指定参考文件。冻结选文后第一次运行 evaluate_v8 只输出覆盖；深读后再次运行生成最终表与冻结指纹。其余审计均在完整调查结束后进行。

~~~powershell
.venv/Scripts/python tools/evaluate_v8.py --v81 --reference "../../Kai_Yu_reference_evidence.md"
.venv/Scripts/python tools/audit_v8.py --v81
.venv/Scripts/python tools/audit_identity_v81.py
~~~

审计结果包括按文档 SHA 配对、正式作者身份记录、名录线索流失、覆盖与严格正向分列统计。不要把名录中的同名线索或事后获得的称号写成发表时已获头衔。
