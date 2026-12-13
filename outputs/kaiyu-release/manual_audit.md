# 正式运行抽查记录

本记录由 Codex 使用本地 PDF 页面渲染和参考文献索引完成，待课程小组成员签核。检查了五篇后续论文。系统原始分类、报告和覆盖率继续以本运行的 `evidence.json` 与 `coverage.json` 为准，复核建议见 `revisions.jsonl`。渲染与页级文本索引保存在本地 `data/audit/`。

| 证据及原文位置 | 抽查结果 |
| --- | --- |
| E-eeded59dee7e，Qwen2.5-Omni Technical Report，PDF 第 13 页表 9、第 15 页参考文献 | 表 9 两处 F5-TTS 结果分别处于内容一致性和说话人相似度对照。第 15 页将 Chen et al., 2024c 与 F5-TTS 的 arXiv:2410.06885 对应。MinMo 的 Chen et al., 2025 是另一条参考文献。原分类「基线比较」得到支持。[公开 PDF](https://arxiv.org/pdf/2503.20215#page=13) |
| E-8b892f75cdb6，Qwen3-Omni Technical Report，PDF 第 13 页第 5.2.1 节及表 13 | 该节声明与零样本 TTS 系统比较，表 13 报告 F5-TTS 在 SEED test-zh 和 test-en 上的结果。原规则处理合并表格时弃权，复核建议为「基线比较」。[公开 PDF](https://arxiv.org/pdf/2509.17765#page=13) |
| E-934af4fff9c7，CosyVoice 3，PDF 第 9 页第 4.3 节 | 文中将 F5-TTS [25] 列为非自回归对照。该页另在采用 DiT 骨干时并列引用 [25, 44]，目前可归属到单篇作品的证据为基线比较。对于 F5-TTS 专属方法选用，保留人工复核。[公开 PDF](https://arxiv.org/pdf/2505.17589#page=9) |
| E-bedc5cd988ff，A Survey on the Memory Mechanism of Large Language Model-based Agents，PDF 第 26 页第 7.6 节、第 38 页参考文献 | 第 26 页 Science 段介绍化学模型用微调引入领域知识，第 38 页 [160] 链接 arXiv:2401.14818。背景引用分类得到支持，实际章节是 7.6 Expert System in Specific Domains，系统原始章节继承自前页。[公开 PDF](https://arxiv.org/pdf/2404.13501#page=26) |
| E-1706e8959d63，Deep Reinforcement Learning for Dialogue Generation，PDF 第 3 页 Related Work | POMDP 段将 Young et al., 2010 与同一组的其他论文作为既有系统方法的代表。该组引支持背景提及，具体方法采用仍缺少可回查原文。作者表独立记录 Alan Ritter 在 ORCID 可回查的公开任职。[公开 PDF](https://aclanthology.org/D16-1127.pdf#page=3) · [ORCID](https://pub.orcid.org/v3.0/0009-0001-4602-138X/employments) |
