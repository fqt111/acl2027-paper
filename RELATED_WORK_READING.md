# Related Work 的分类依据

| 分类 | 原论文怎样组织相邻方法 | 在本稿中用来回答的问题 |
|---|---|---|
| 长度控制与反思词 | DTSR §5 区分从输入、模型到输出来控制推理的不同环节，NoWait §5 将推理期干预与训练方法分开。 | 同样是 Wait，补写这个词、抑制它、把它当退出检查时机、保留它并改变后续读取，分别改变哪一次决定？ |
| cue 之前的内部表示 | Troitskii 等 §4 将文本行为与可干预特征对照，Zhu 等 §5 分别讨论激活方向和反思行为。 | 学到让 Wait 出现的残差方向，与学到让已采样的 Wait 读到不同信息的缓存方向，究竟在哪一步分开？ |
| 如何构造、何时应用方向 | SEAL 附录 A 串起思维模式、推理效率与表示编辑，Lin 等 §5 比较预算、路由及搜索。 | 快慢轨迹的均值差、潜特征归因和参考轨迹上的前驱缓存导数各自学习什么，在线又依据信号调哪一个量？ |
| 缓存编辑的时机与地址 | Belitsky 等 §2 将激活 steering 和 cache manipulation 分开，Think Clearly §2 同时覆盖推理和剪枝。 | 编辑的是原始 prompt 还是已生成的历史？地址由什么事件选定？方向在哪里学？后续 query 还能怎样读取？ |

最接近的梯度工作值得点名。PPLM 在采样期间对历史 K/V 施加属性梯度。SelfControl 用后缀自评分数对输入前缀缓存求导，并学习可复用的前缀控制器。Troitskii 等也利用 Wait logit 归因选择并操纵特征。本文的区别是采样到 cue 后选定前驱地址、离线对该地址以参考后续预测为目标求导、在线在同一相对地址只旋转 V，并保留 Key 供后续 query 使用。

对应原文：[DTSR §5](https://aclanthology.org/2026.acl-long.1080.pdf#page=8) · [NoWait §5](https://aclanthology.org/2025.findings-emnlp.394.pdf#page=8) · [Troitskii 等 §4](https://aclanthology.org/2025.findings-emnlp.1012.pdf#page=4) · [Zhu 等 §5](https://arxiv.org/html/2506.12217#S5) · [SEAL 附 A](https://arxiv.org/html/2504.07986#A1) · [Lin 等 §5](https://arxiv.org/html/2507.03704#S5) · [KV Cache Steering §2](https://arxiv.org/html/2507.08799#S2) · [Think Clearly §2](https://aclanthology.org/2025.findings-emnlp.1169.pdf#page=2) · [PPLM](https://arxiv.org/pdf/1912.02164#page=5) · [SelfControl](https://arxiv.org/pdf/2406.02721#page=5)。
