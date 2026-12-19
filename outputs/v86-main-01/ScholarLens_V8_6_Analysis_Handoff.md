# ScholarLens V8.6 身份核验与完整调查

## 实验范围与判读

沿用 V8.5 已冻结的 StateNet、F5-TTS、META-GUI 各 20 篇，按原序执行。未重排、未边界复选。参考调研与旧实验只用于离线计分。deepseek-v4.1-flash-1017 单 Agent，10 个独立任务并发。正文调查保留原有阅读、提交与停止机制。结果按引用论文计，同篇多项证据只计一次。

- B 表示至少一个通过原有校验的实质性正向案例，包括方法采用、扩展或明确正向评价。普通比较、背景提及与数据复用单独记录。
- A 是 B 的子集，要求存在通过核验的知名作者且未发现作者重合线索。UNKNOWN 仍可能满足该条件，因此另报确认独立的数量。署名只说明参与该论文，评价归于论文作者集体。头衔采用调查时状态，例如 Jianfeng Gao 的 ACL Fellow 时间晚于 StateNet 对应综述发表时间。
- FINISHED 为正常收尾，PARTIAL 保留通过验证的事实，但还有未解决的提交问题。REJECTED 为提交过但无事实通过。完成运行与证据完整是两个指标。

## 身份核验

V8.5 的 3 篇、3 人均保留，现覆盖 10 篇、11 人、13 处署名。新增 10 处，其中含既有学者在另一篇论文中的署名。407 个署名位置排除 5 个目标作者位置，余下 402 个中 13 个通过、1 个仅姓名匹配、388 个未知。未知不能视为没有荣誉。

模型每篇代表作提出一批线索，同时全量比对可用名录。新增首页署名区切分、数字与符号上标、多机构映射、重复引用块排除和书目作者标识交叉核验。模型提名没有直接写入已核验状态。正文按关系标识加载已冻结身份，校验 PDF 哈希。源码和提示词无针对特定人或论文的规则。

**人工辅助范围** 本机未配置通用在线搜索后端。部分机构官网和名录由本轮辅助检索补充为独立快照，Dong Yu 的 DBLP 书目链接也经人工辅助核对。身份结果可以离线重放，不能据此推断全自动发现率。ACM 等名录访问不全，姓名变体和缺少唯一标识仍可能造成漏检。

|重点作者|目标与排名|核验依据|正文结论|
|---|---|---|---|
|[Ido Dagan](https://ellis.eu/person/ido-dagan)|META-GUI #1|ELLIS Fellow，多机构行与署名区重新绑定|仅背景|
|[Jianfeng Gao](https://www.aclweb.org/aclwiki/ACL_Fellows)|META-GUI #2|ACL Fellow，署名标记 5 对应 Microsoft|仅背景|
|[Mark Hasegawa-Johnson](https://ece.illinois.edu/news/54579)|F5-TTS #2|ISCA Fellow，伊利诺伊大学公告与署名标记 2|A，独立性未知|
|[Dong Yu](https://www.apsipa.org/asc_web/apsipa2022/index.html_10657.html)|F5-TTS #17|ISCA Fellow，腾讯机构、[DBLP 论文](https://dblp.org/rec/journals/corr/abs-2508-03543.html)及[作者标识](https://dblp.org/pid/71/4598-1.html)|未通过。多模型联合结果及代词 it 无法单独归给 F5-TTS|

另外新增 [Hang Li](https://www.aclweb.org/portal/node/4322)、[Bo An](https://personal.ntu.edu.sg/boan/index.html)、[Yunxin Liu](https://air.tsinghua.edu.cn/en/info/1046/1193.htm)、[Yunhao Liu](https://people.gix.tsinghua.edu.cn/yunhao/en.html)、[Ya-Qin Zhang](https://air.tsinghua.edu.cn/en/info/1044/1172.htm)。逐项见 [署名表](verified-authors.csv) 和 [全部待核记录](identity.csv)。

## 正文结果

|代表作|知名作者署名论文|B|其中 A|独立 B|有非背景事实|正常结束|部分完成|拒绝|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|StateNet|4|3|2|2|4|13|5|2|
|F5-TTS|2|11|1|0|16|3|15|2|
|META-GUI|4|0|0|0|3|13|7|0|
|合计|10|14|3|2|23|29|27|4|

60 篇全部运行，53 篇完成引用分类，7 篇仅定位。14 篇 B 中 10 篇仍为部分完成。F5-TTS 的 11 篇 B 有 8 篇独立性未知、2 篇存在合作关系、1 篇疑似重合。C338 仅笼统称方法简洁有效，虽被算法计入 B，展示时优先使用 RTFree-F5、DEFINE 和 F5R-TTS。

## 参考调研中的八篇

冻结排序在 Top10、15、20 分别覆盖 6、7、8 篇。八篇用于核对引用工作的覆盖和证据内容，不能假定每篇均满足 B 标准。

- **StateNet**　#1 Domain Transfer 明确基于 StateNet 构建模型，#2 Neural Approaches 肯定其可扩展性。两篇都是已确认独立的 A。#5 Hang Li 署名论文仅作比较，#9 Pascale Fung 署名论文仅作背景。
- **F5-TTS**　#1 DEFINE 以 LoRA 和样例编码器扩展原模型，#8 F5R-TTS 以其为骨干改造流匹配，两篇均为 B。#11 DiTReducio 通过评测数据复用，联合实验不能拆分归功，轨迹中提及的单模型表格结果没有可提交的独立锚点。参考集之外，#2 RTFree-F5 替换文本条件并明确肯定原模型的对齐改进，适合作为展示案例。
- **META-GUI**　#6 CoCo-Agent 沿用数据划分，#8 OS-Kairos 联合使用 META-GUI 和 AITZ 评测。 #18 AutoDroid 在 MoTiF 上训练 META-GUI 基线。三篇均保留使用事实，未形成单独正向评价或方法扩展。

## 同一 PDF 对比

StateNet 对 V8.2 共 16 篇相同 PDF，原 3 篇 B 均保留。F5-TTS 对 V8.3 共 13 篇，原 9 篇 B 均保留，但旧版另外 6 篇 B 未在本轮配对，当前新增 2 篇来自非配对部分，总量从 15 降至 11。META-GUI 对 V8.3 共 12 篇，两轮均为 0。合计 41 篇同 PDF 的 B 判定全部一致，没有观察到正文召回提升。

V8.5 没有完整正文基线。旧版候选集合不同，配对表只统计相同代表作、相同 PDF 哈希，未入选与正文未恢复分开看。这是单次观察，不能把所有差异归因于身份核验。

## 瓶颈与下一步

共 252 次模型调用，身份提名 3 次、阅读 249 次，全部解析，2,079,228 tokens。30 篇触发收尾复查，9 篇随后新增事实。高频校验问题包括主体不明 32 次、联合行为未解 12 次。以下建议不改变本轮评分。

1. 优先支持可追溯的表头、行名、数值与相邻解释绑定，允许提交已查看的具体结果。联合指标仍不能拆分，典型案例为 DiTReducio 与 Dong Yu 署名论文。
2. 分开记录已验证结论与剩余缺口。允许 Agent 明确说明某个被拒主张已撤回，并保留未解决原因，避免在收尾时反复提交同一证据。
3. 先补齐 F5-TTS 的作者标识与合作史，再考虑扩大荣誉名录。META-GUI 单列数据集和基线复用，不把复用自动升级为正向评价。

## 可复核材料

- [60 篇明细](outcomes.csv) · [逐篇引用链](chains.md) · [历史同 PDF 配对](paired.csv) · [离线覆盖](final-detail.csv) · [执行轨迹](relations/)
- 实现入口为 [身份模块](../../src/citationscope/v86.py)、[身份工具](../../tools/identity_v86.py)、[审计](../../tools/audit_v86.py)、[配置](../../configs/v86.json) 和 [测试](../../tests/test_v86.py)。身份冻结后离线重放一致。[测试记录](tests.txt) 共 275 项通过，含新增 10 项，排除因旧接口 build_profile 缺失而无法收集的 tests/test_recall.py。
