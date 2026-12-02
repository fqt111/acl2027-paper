# 论文叙事与选型的作者阅读索引

主会组取 ACL 2025 七篇、ACL 2026 九篇长文；机制与对照组二十篇，含其他同行评议场合及作者预印本。两组按标题和原文去重，共三十六篇。主表比较 NoWait、SEAL、Lin-adaptive，以及三个有发布向量的检查点上的 ReBalance。

[本轮逐项改稿与 Figure 1 取舍](NARRATIVE_REVISION.md)列出首页三项贡献、针对反例和对照的修改，以及盲读后改动的图标签。

## 采纳到稿件的修改

| 稿件位置 | 引出的科学问题 | 具体写法 |
|---|---|---|
| 引言 | 一个 Wait 可以纠错，也可以重复检查，控制词被选中的时刻后还能改变什么？ | 用同一个已给出正确答案的轨迹引出采样与后续读取的区别；加入 DTSR 的充分性检查作为最近邻。 |
| 初步研究 | 插句后变短，是否因此就能选出位置？ | 保留普通词在 Q8 也能省更多 token 的观察，再用相同次数与相同后缀比较词汇响应。 |
| 方法 | 候选词的排序、触发数和单次施加强度分别控制什么？ | 次序来自匹配基线的频率，保留前 k 个 ID；保留词的方向、层与每头算子不因宽度更换。 |
| 正式评测 | 学习地址改变与减少编辑机会能否区分？ | 六词对六词比较 G/D；对定宽 D 单列与匹配 B 的完整长度和正确率。 |
| 消融与附录 | 哪些数据影响了共同宽度，哪些设置只用于后续评价？ | 给出五格四档、共同排序、固定规则时已见的结果、五格复用与十五个补跑设置的样本量。 |

## ACL 2025 与 2026 主会

- [CoT-Valve: Length-Compressible Chain-of-Thought Tuning](https://aclanthology.org/2025.acl-long.300/)，2025.acl-long.300，页 6025–6035。
- [Unlocking General Long Chain-of-Thought Reasoning Capabilities of Large Language Models via Representation Engineering](https://aclanthology.org/2025.acl-long.339/)，2025.acl-long.339，页 6832–6849。
- [SoftCoT: Soft Chain-of-Thought for Efficient Reasoning with LLMs](https://aclanthology.org/2025.acl-long.1137/)，2025.acl-long.1137，页 23336–23351。
- [Can Large Language Models Detect Errors in Long Chain-of-Thought Reasoning?](https://aclanthology.org/2025.acl-long.905/)，2025.acl-long.905，页 18468–18489。
- [Fine-Tuning on Diverse Reasoning Chains Drives Within-Inference CoT Refinement in LLMs](https://aclanthology.org/2025.acl-long.191/)，2025.acl-long.191，页 3789–3808。
- [DAC: A Dynamic Attention-aware Approach for Task-Agnostic Prompt Compression](https://aclanthology.org/2025.acl-long.952/)，2025.acl-long.952，页 19395–19407。
- [500xCompressor: Generalized Prompt Compression for Large Language Models](https://aclanthology.org/2025.acl-long.1219/)，2025.acl-long.1219，页 25081–25091。
- [Merlin’s Whisper: Enabling Efficient Reasoning in Large Language Models via Black-box Persuasive Prompting](https://aclanthology.org/2026.acl-long.917/)，2026.acl-long.917，页 20021–20039。
- [Less is More: Improving LLM Reasoning with Minimal Test-Time Intervention](https://aclanthology.org/2026.acl-long.921/)，2026.acl-long.921，页 20124–20137。
- [Stop When Enough: Adaptive Early-Stopping for Chain-of-Thought Reasoning](https://aclanthology.org/2026.acl-long.1256/)，2026.acl-long.1256，页 27250–27268。
- [Too Long, Do Re-weighting for Efficient LLM Reasoning Compression](https://aclanthology.org/2026.acl-long.1856/)，2026.acl-long.1856，页 39943–39962。
- [Chain-of-Thought Compression Should Not Be Blind: V-Skip for Efficient Multimodal Reasoning via Dual-Path Anchoring](https://aclanthology.org/2026.acl-long.887/)，2026.acl-long.887，页 19402–19415。
- [When Is Thinking Enough? Early Exit via Sufficiency Assessment for Efficient Reasoning](https://aclanthology.org/2026.acl-long.1080/)，2026.acl-long.1080，页 23541–23556。
- [ReEfBench: Quantifying the Reasoning Efficiency of LLMs](https://aclanthology.org/2026.acl-long.931/)，2026.acl-long.931，页 20325–20346。
- [Think How to Think: Mitigating Overthinking with Autonomous Difficulty Cognition in Large Reasoning Models](https://aclanthology.org/2026.acl-long.1766/)，2026.acl-long.1766，页 38105–38126。
- [ETR: Entropy Trend Reward for Efficient Chain-of-Thought Reasoning](https://aclanthology.org/2026.acl-long.799/)，2026.acl-long.799，页 17576–17594。

## 机制与实验口径相近的工作

- [Probing and Controlling Self-Reflection in Language Models](https://arxiv.org/pdf/2506.12217)，TMLR 2026。
- [KV Cache Steering for Controlling Frozen LLMs](https://arxiv.org/pdf/2507.08799)，arXiv 2025。
- [Reflection Steering: Disentangling Reflection from Reasoning in Activation Space for Token-Efficient Inference](https://arxiv.org/pdf/2608.25542)，arXiv 2026。
- [Inference-Time Intervention: Eliciting Truthful Answers from a Language Model](https://arxiv.org/pdf/2306.03341)，NeurIPS 2023。
- [Can We Break LLMs Out of Self-Loops? Fine-Grained Reasoning Control with Activation Steering](https://arxiv.org/pdf/2607.18100)，arXiv 2026。
- [Do NOT Think That Much for 2+3=? On the Overthinking of Long Reasoning Models](https://raw.githubusercontent.com/mlresearch/v267/main/assets/chen25bx/chen25bx.pdf)，ICML 2025。
- [s1: Simple test-time scaling](https://arxiv.org/pdf/2501.19393)，EMNLP 2025。
- [Wait, We Don’t Need to “Wait”! Removing Thinking Tokens Improves Reasoning Efficiency](https://arxiv.org/pdf/2506.08343)，Findings of EMNLP 2025。
- [CyclicReflex: Improving Reasoning Models via Cyclical Reflection Token Scheduling](https://arxiv.org/pdf/2506.11077)，ICLR 2026。
- [SEAL: Steerable Reasoning Calibration of Large Language Models for Free](https://arxiv.org/pdf/2504.07986)，COLM 2025。
- [Controlling Thinking Speed in Reasoning Models](https://arxiv.org/pdf/2507.03704)，NeurIPS 2025。
- [Efficient Reasoning with Balanced Thinking](https://arxiv.org/pdf/2603.12372)，ICLR 2026。
- [Internal states before wait modulate reasoning patterns](https://aclanthology.org/2025.findings-emnlp.1012.pdf)，Findings of EMNLP 2025。
- [Wait, Wait, Wait… Why Do Reasoning Models Loop?](https://raw.githubusercontent.com/mlresearch/v306/main/assets/pipis26a/pipis26a.pdf)，ICML 2026。
- [Thought Anchors: Which LLM Reasoning Steps Matter?](https://arxiv.org/pdf/2506.19143)，arXiv version。
- [Dynamic Thinking-Token Selection for Efficient Reasoning in Large Reasoning Models](https://raw.githubusercontent.com/mlresearch/v306/main/assets/guo26b/guo26b.pdf)，ICML 2026。
- [Think Less, Locally: Local Preference Learning for Reasoning Compression](https://arxiv.org/pdf/2611.04814)，arXiv 2026。
- [Prune to Probe: Causal Decision-Stability Probes for Efficient Reasoning](https://arxiv.org/pdf/2611.11034)，arXiv 2026。
- [Adaptive Entropy-Sparing for Efficient Reasoning](https://arxiv.org/pdf/2611.11901)，arXiv 2026。
- [Fewer Tokens, Smaller Cache: Reward-Coordinated Efficient Reasoning](https://arxiv.org/pdf/2608.04771)，arXiv 2026。

## 这轮复读具体改变了什么

本轮回到六篇 ACL 主会正文及附表（CoT-Valve、TLDR、MTI、DTSR、ETR、Whisper），以及 Lin-adaptive、ReBalance、SEAL 和 NoWait 的原始实验协议。以下三处改动直接影响论文所能支持的结论。

1. **引言先区分采样和读取。** DTSR 用反思表达触发“是否已经能作答”的判断。我们的额外自由度发生在词已选定之后：前一缓存仍可改变当前查询的读取。这个差异落实到 Figure 1、预备研究与方法中的同一个解码时刻。[DTSR，第 3 页](https://aclanthology.org/2026.acl-long.1080.pdf#page=3)
2. **用同强度反例检验机制。** CoT-Valve 的实验把“最佳准确率”和“最短输出”分开；TLDR 在相近压缩水平下给出对照。这促使我们比较每头旋转角匹配的随机切向方向，并保留其精度和输出长度。如果随机方向也压缩，自然生成比较必须说明学习方向在哪些读数上还能提供额外收益。[CoT-Valve，表 7–8](https://aclanthology.org/2025.acl-long.300.pdf#page=8) · [TLDR，表 2](https://aclanthology.org/2026.acl-long.1856.pdf#page=7)
3. **让比较方法拥有自己的适用条件。** SEAL 的采样附表比其贪心主表更接近本文的生成条件。ReBalance 按三个有发布方向的评测检查点报告，并给 D4 在同一范围上的读数。正文比较的是当前工作点的 token 和正确率；端到端延迟以及等压缩预算的比较是不同的问题。[SEAL，附表 10](https://arxiv.org/html/2504.07986) · [ReBalance 作者仓库](https://github.com/yu-lin-li/ReBalance)

[全量插句复验和原始基线的覆盖](CONFIRMATION_FULL8.md) · [prefill 缓存消融待办](ABLATION_DESIGN_FOR_REVIEW.md)

[梯度目标审计与配对实验](OBJECTIVE_ABLATION.md) · [Related Work 的分类与最近邻事实检查](RELATED_WORK_READING.md)

[ACL 2027 版式、原件与整稿叙事核验](MANUSCRIPT_REVIEW_20261203.md)
