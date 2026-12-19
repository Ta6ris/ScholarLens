# V8.2 单 Agent 配对验证

使用 configs/v82.json。每篇目标只选前 20 名，模型 deepseek-v4.1-flash-1017。筛选在独立目录中进行，输入是 configs/v81.json 对应的两篇固定目标和 V8.1 已冻结的公开题录与原始预览字段。要求本机保留文献缓存与原始快照。读取前比对文件 SHA-256，删除旧评分、旧顺序和理由，再按 ID 排序并用固定种子打乱。不加载旧关系结果、参考标题或正向名单。未重新执行来源检索。

第一步将每目标有锚点的所有候选合并比较，一次生成全局 Top 20 和理由。校验 ID 存在、无重复和名额正确。只有前 20 行有排名，剩余行用于覆盖核验。筛选输出保存至 selection.json，阅读前复核题录和选文指纹。第二步独立阅读，不同论文并行，同一论文由一个 Agent 决策。每关系限制 8 步、12 请求。

在仓库根目录使用新目录运行。下列两条命令会消耗模型额度。

~~~powershell
.venv/Scripts/python -m citationscope.v8 select --config configs/v82.json --out outputs/v82-new
.venv/Scripts/python -m citationscope.v8 read --config configs/v82.json --out outputs/v82-new
~~~

本轮采用 outputs/v82-main-01。离线脚本固定核对此目录，依赖旧归档。只在完成选文且尚未开始阅读时第一次执行 evaluate_v8，写入覆盖率与排序指纹；全部关系执行完再以同样参数执行一次，写入最终结果与冻结文件。审计和对照只读取已完成的数据。不要把离线输出用作实验输入。

~~~powershell
.venv/Scripts/python tools/evaluate_v8.py --v82 --reference "../../Kai_Yu_reference_evidence.md"
.venv/Scripts/python tools/audit_v8.py --v82
.venv/Scripts/python tools/audit_identity_v81.py --v82
.venv/Scripts/python tools/compare_v82.py
~~~

V8.2 使用与 V8.1 相同的身份、独立性、证据等级和终止状态口径。对先前因继承动作或主体未识别而被拒的候选，补查同句显式的当前作者或题名系统、继承谓词、目标名称和引文。方法扩展还需要精确改动原文。保留否定、假设、联合引用、比较对象以及标记冲突限制。首屏仍最多五个锚点，保留原预览并利用剩余位置展示直接涉及目标的优势或方法线索。未读目录不能直接提交，Agent 自主选择继续或停止。

paired.csv 按代表作和相同 PDF 哈希配对，semantic_replay.json 只复核已接纳的方法事实是否通过旧判定，不重跑模型。不能用该复核推断未选样本的真实标签。
