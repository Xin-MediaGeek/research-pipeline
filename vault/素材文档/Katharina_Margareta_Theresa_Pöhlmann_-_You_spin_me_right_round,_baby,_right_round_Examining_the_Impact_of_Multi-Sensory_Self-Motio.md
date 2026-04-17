#  You Spin Me Right Round, Baby, Right Round: Examining the Impact of Multi-Sensory

## 元数据
- 作者: Pöhlmann, K., Li, G., McGill, M., Markoff, R. and Brewster, S. (2023)
- 年份: None
- DOI: 
- 来源: 
- 原始文件: 素材箱/层4_直接比较两种策略的研究在文献中缺失/B_缺乏比较数据导致策略选择缺乏实证依据/Katharina Margareta Theresa Pöhlmann - You spin me right round, baby, right round Examining the Impact of Multi-Sensory Self-Motio.pdf

## 摘要
Motion sickness is a problem for many in everyday travel and will
become more prevalent with the rise of automated vehicles. Virtual
Reality (VR) headsets have shown significant promise in-transit,
enabling passengers to engage in immersive entertainment and pro-
ductivity experiences. In a controlled multi-session motion sickness
study using an actuated rotating chair, we examine the potential of
multi-sensory visual and auditory motion cues, presented during
a VR reading task, for mitigating motion sickness. We found that
visual cues are most efficient in reducing symptoms, with audi-
tory cues showing some beneficial effects when combined with the
Permission to make digital or hard copies of all or part of this work for personal or
classroom use is granted without fee provided that copies are not made or distributed
for profit or commercial advantage and that copies bear this notice and the full citation
on the first page. Copyrights for components of this work owned by others than the
author(s) must be honored. Abstracting with credit is permitted. To copy otherwise, or
republish, to post on servers or to redistribute to lists, requires prior specific permission
and/or a fee. Request permissions from permissions@acm.org.
CHI ’23, April 23–28, 2023, Hamburg, Germany
© 2023 Copyright held by the owner/author(s). Publication rights licensed to ACM.
ACM ISBN 978-1-4503-9421-5/23/04...$15.00
https://doi.org/10.1145/3544548.3580966
visual. Motion sickness had negative effects on presence as well
as task performance, and despite the cognitive demand and multi-
sensory cues, motion sickness still reached problematic levels. Our
work emphasises the need for effective mitigations and the design
of stronger multi-sensory motion cues if VR is to fulfil its potential
for passengers.
CCS CONCEPTS
• Human-centered computing →Human computer interac-
tion (HCI).
KEYWORDS
motion sickness; virtual reality; rotation; automated vehicles
ACM Reference Format:
Katharina Pöhlmann, Gang

## 证据提取结果
### 对 层1 的支持情况

#### 方面 A: VR 晕动症的发生率与诱发条件
- **待证命题**: 在包含被动运动的 VR 任务中，晕动症的发生率足以对实验或应用场景构成系统性干扰
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 摘要明确指出晕动症达到了“有问题的水平”，结果部分提供了具体数据：在19名完成实验的参与者中，有9人（近一半）因晕动症评分达到最高值（7分）而提前退出至少一个实验条件。这直接证明了在包含物理旋转（被动运动）的VR阅读任务中，晕动症的发生率和严重程度足以中断实验进程，构成系统性干扰。
**原文引用**:
  - "Motion sickness had negative effects on presence as well as task performance, and despite the cognitive demand and multi-sensory cues, motion sickness still reached problematic levels." [Abstract]
  - "Nine of the 19 participants that completed the experiment dropped out of at least one of the five condition before the 15 minute session was completed due to reaching a MISC score of 7." [Results]

#### 方面 B: 对任务表现与用户体验的负面影响
- **待证命题**: VR 晕动症会显著降低用户的任务完成质量和主观体验评分，且两者的受损程度存在可量化的相关关系
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 摘要和讨论部分均明确陈述了晕动症对任务表现（task performance）和临场感（presence，一种核心的主观体验指标）的负面影响。讨论部分进一步指出，更强的晕动症“导致”（resulted in）更低的临场感和任务表现，这直接表明了晕动症严重程度与这两项指标受损之间存在可量化的相关关系。
**原文引用**:
  - "Motion sickness had negative effects on presence as well as task performance, and despite the cognitive demand and multi-sensory cues, motion sickness still reached problematic levels." [Abstract]
  - "Experiencing stronger motion sickness also resulted in lower experienced presence and task performance." [Discussion]

#### 方面 C: 现有主流缓解方案的固有局限
- **待证命题**: 视场角限制等现有方案在降低晕动症的同时，会显著损害空间感知能力或任务沉浸感，存在不可忽视的效能代价
- **判定**: not_addressed
- **证据强度**: 2
- **理由**: 本文主要研究多感官（视觉、听觉）运动线索对晕动症的缓解效果，并未讨论或评估“视场角限制”（Field of View Restriction）这一特定主流缓解方案。文献中未提及任何关于在降低晕动症的同时会损害空间感知或沉浸感的方案及其效能代价。因此，该命题在本文中未被涉及。
**原文引用**:
  （无原文引用）

### 对 层2 的支持情况

#### 方面 A: 感觉冲突理论对预期性线索的预测
- **待证命题**: 根据感觉冲突理论，在运动发生前提供与预期运动一致的感觉线索，可降低前庭信号与视觉信号之间的不匹配程度
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 文献明确引用了感觉冲突理论作为晕动症的主要原因，并基于此理论提出，提供与物理运动一致的感觉线索（如视觉）可以减少感觉冲突。这间接支持了命题，但文献未直接讨论“运动发生前”的预期性线索，而是讨论与当前运动一致的线索。
**原文引用**:
  - "The primary cause of motion sickness is believed to be the mismatch between sensory systems giving information about the self-motion of the passenger [89, 90]." [Introduction]
  - "When the visually presented motion pattern eliciting vection provides self-motion information that is congruent with the perceived physical motion, it should reduce the conflict between the visual and vestibular system and thereby reduce or eliminate motion sickness." [Related Work]

#### 方面 B: 预期性视觉线索的缓解效果证据
- **待证命题**: 在 VR 运动任务中，提供与即将发生的运动方向或幅度相对应的视觉参考信息，可有效降低晕动症症状评分
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 文献通过实验直接验证了视觉线索的缓解效果。研究结果表明，与物理旋转一致的视觉背景运动（即预期性视觉线索）能有效降低晕动症症状评分（MISC和SSQ），这为命题提供了实证支持。
**原文引用**:
  - "Our results demonstrate for the first time the potential of semantic uni- and multi-sensory vection cues in reducing motion sickness elicited by physical rotations... Conditions with visual vection cues also resulted in lowest perceived mental demand." [Discussion]
  - "The MISC and SSQ results showed support for Hypothesis H1; conditions in which the visual background moved congruently with physical rotations (C3-V, C4-AV) reduced the motion sickness symptoms experienced while performing the reading task and after exposure to physical rotations and virtual environment." [Discussion]

#### 方面 C: 预期性听觉线索的缓解效果证据
- **待证命题**: 提供与 VR 运动参数相对应的空间化音频线索，可为感觉预期提供补偿信号，从而降低晕动症发生程度
- **判定**: contradictory
- **证据强度**: 1
- **理由**: 文献的实验结果明确反驳了命题。研究发现，单独的听觉运动线索（C2-A）对缓解晕动症没有显示出有益效果，其症状评分与无缓解措施的对照组（C5-NC）相似，因此直接与命题的预期效果相矛盾。
**原文引用**:
  - "Auditory motion cues on their own showed no beneficial effects with condition C2-A resulting in similar MISC and SSQ scores as condition C5-NC." [Discussion]
  - "Our data were not able to support Hypothesis H2, which predicted that conditions with auditory vection cues providing the same information about self-motion as physically perceived motion should reduce motion sickness symptoms." [Discussion]

### 对 层3 的支持情况

#### 方面 A: 视觉与听觉系统在运动感知中的功能分工不同
- **待证命题**: 视觉与听觉系统在空间运动信息的编码方式、时间精度及与前庭系统的整合权重上存在系统性差异
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 文献间接支持该命题。引言部分指出晕动症源于感觉系统（如前庭与视觉）之间的信息不匹配，暗示了不同模态在运动信息编码和整合上的差异。讨论部分明确指出听觉线索引发的运动感知（vection）比视觉线索更弱，这间接支持了两种模态在运动信息处理效能和与前庭系统整合权重上存在差异的观点。
**原文引用**:
  - "The primary cause of motion sickness is believed to be the mismatch between sensory systems giving information about the self-motion of the passenger [89, 90]. When travelling in a vehicle, the vestibular system receives information about passive self-motion while the visual system often does not receive matching information." [Introduction]
  - "These results could be explained by the weaker nature of auditory vection cues compared to visual ones (e.g.[96]). Auditory vection cues elicit a weaker sensation of vection which could have been insufficient to elicit enough self-motion in the participants to counter the strong physical motions perceived from the chair rotations." [Discussion]

#### 方面 B: 两种模态对任务表现的干扰程度预计不同
- **待证命题**: 视觉预期线索与听觉预期线索对同一 VR 任务中的认知资源占用程度不同，因而对任务表现的潜在干扰不等
- **判定**: neutral
- **证据强度**: 3
- **理由**: 文献内容与该命题关系为中性。讨论部分提到更强的晕动症会导致任务表现下降，但明确指出多感官线索组合（包括视觉和听觉）并未影响任务表现。这并未直接比较视觉与听觉线索各自对认知资源占用或任务干扰的差异，而是报告了组合线索的总体效果，因此无法直接支持或反对该命题。
**原文引用**:
  - "Experiencing stronger motion sickness also resulted in lower experienced presence and task performance. Contrary to predictions, neither performance nor presence were affected by the multi-sensory cue combinations." [Discussion]

#### 方面 C: 多感官整合理论对模态特异性效应的预测
- **待证命题**: 多感官整合理论预测，不同模态的预期线索通过不同的整合通路发挥作用，其效能受任务类型和个体差异的调节方式不同
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 文献间接支持该命题。讨论部分明确显示了视觉与听觉运动线索在缓解晕动症效能上的显著差异，并推测听觉线索可能在不同运动条件下（如更慢、更温和的运动）更有效，这暗示了线索效能受任务/刺激类型调节。结果部分提到个体VR经验差异可能影响对视觉诱发晕动症的抵抗力，这支持了效能受个体差异调节的观点。这些发现与多感官整合理论关于模态特异性效应受任务和个体因素调节的预测相符。
**原文引用**:
  - "Visual vection cues effectively mitigate motion sickness... Auditory vection cues did not effectively mitigate motion sickness... These results could be explained by the weaker nature of auditory vection cues compared to visual ones." [Discussion]
  - "We suspect that auditory vection cues on their own might be more effective in mitigating motion sickness elicited by slower and gentler physical movements." [Discussion]
  - "Individuals with VR experience could be more resilient to solely visually induced motion sickness but not to motion sickness induced by physical motion in combination with VR." [Results]
