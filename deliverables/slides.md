---
title: CitationScope
subtitle: 俞凯学术影响力调研
lang: zh-CN
---

## 调查问题

- 上海交通大学俞凯教授
- 从代表作出发，追踪发表后的论文引用
- 用 PDF 原文支撑引用类型，公开档案用于独立核验作者身份

## 从主页到证据

- 主页与 OpenAlex 消歧，Crossref 补充 DOI
- 代表作排序、跨源去重、固定种子抽样
- PDF 校验、参考文献匹配、正文定位、必要时补查

## 三篇代表作

- F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching（2025）
- Developing ChemDFM as a large language foundation model for chemistry（2025）
- The Hidden Information State model: A practical framework for POMDP-based spoken dialogue management（2009）

## 真实核查案例

**E-eeded59dee7e · Qwen2.5-Omni Technical Report**

目标论文为《F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching》。PDF 第 13 页，位置为 Table 9: Zero-Shot Speech Generation。

> F5-TTS (Chen et al., 2024c) 1.56 | 1.83 | 8.67

该论文在模型性能对照表中列出目标模型及对应测量值。 作者身份另由作者表独立记录。

## 实际覆盖

- 候选关系 45 条
- 尝试 20 条，取得全文 20 条
- 定位正文 11 条，确认分类 2 条
- 保存 38 条决策记录

## 现场演示与限制

- 打开 report.html，并从证据编号回查 PDF 页码、版本和短引
- 展示 agent_decisions.jsonl 中的扩读或换源动作
- 规则与样本覆盖有限，待复核条目保留在复核表
