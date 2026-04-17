# Asymmetric Lateral Field-of-View Restriction

## 元数据
- 作者: 
- 年份: 2022
- DOI: 
- 来源: 
- 原始文件: 素材箱/层1_VR 晕动症是一个具有实际影响的持续性问题/C_现有主流缓解方案的固有局限/Fei Wu - Asymmetric Lateral Field-of-View Restriction to Mitigate Cybersickness During Virtual Turns [2022].pdf

## 摘要
Field-of-view (FOV) restriction is a common technique to reduce
cybersickness in commercial virtual reality (VR) applications. How-
ever, the majority of existing FOV restriction techniques are imple-
mented as symmetric imagery, which occludes users’ views during
virtual rotation. In this paper, we proposed and evaluated a novel
variant of FOV restriction, referred to as a side restrictor. Side re-
striction uses an asymmetric mask to obscure only one side region
of the periphery during virtual rotation and laterally shifts the center
of restriction towards the direction of the turn. We conducted a study
using a between-subjects design that compared the side restrictor,
a traditional symmetric restrictor, and a control condition without
FOV restriction. Participants were required to navigate through a
complex maze-like environment using a controller using one of three
restrictors. Compared to the control condition, the side restrictor was
effective in mitigating cybersickness, reducing discomfort, improv-
ing subjective visibility, and enabling users to remain immersed for a
longer period of time. Additionally, we found no empirical evidence
of negative drawbacks when compared to the symmetric restrictor,
which suggests that side restriction is an effective cybersickness
mitigation technique for virtual environments with frequent turns.
Index Terms:
Human-centered computing—Human computer
interaction (HCI)—Interaction paradigms—Virtual reality; Human-
centered computing—Human computer interaction (HCI)—HCI
design and evaluation methods—User studies;
1

## 证据提取结果
### 对 层1 的支持情况

#### 方面 A: VR 晕动症的发生率与诱发条件
- **待证命题**: 在包含被动运动的 VR 任务中，晕动症的发生率足以对实验或应用场景构成系统性干扰
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 文献明确指出虚拟移动（特别是转向）会引发严重的晕动症，并指出其是商业VR游戏的重要组成部分，暗示这是一个普遍且严重到足以影响应用的问题。但文献未直接提供具体的发生率统计数据，因此为间接支持。
**原文引用**:
  - "Virtual locomotion is an important component in commercial VR games, but it can induce severe cybersickness." [Introduction]
  - "In particular, virtual turns can cause significant discomfort; during rotation, vection and optokinetic nystagmus are believed to be the main triggers of cybersickness [33]." [Introduction]

#### 方面 B: 对任务表现与用户体验的负面影响
- **待证命题**: VR 晕动症会显著降低用户的任务完成质量和主观体验评分，且两者的受损程度存在可量化的相关关系
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 文献通过实证研究量化了晕动症（SSQ评分）、不适感与任务表现（完成试验次数、沉浸时间）之间的关系。结果显示，未使用缓解技术（None条件）的组别晕动症评分更高，且任务完成数量更少，直接支持了晕动症对任务表现和主观体验的负面影响及其相关性。
**原文引用**:
  - "Compared to the control condition, the side restrictor was effective in mitigating cybersickness, reducing discomfort, improving subjective visibility, and enabling users to remain immersed for a longer period of time." [Abstract]
  - "Participants using the Side restrictor persisted significantly longer in the virtual environment and completed a greater number of trials compared to the None condition." [Results]
  - "Post-hoc comparisons revealed that the Side restrictor (Mdn = 18.70, IQR = 69.19) had significantly lower SSQ score compared to the None condition (Mdn = 86.02, IQR = 91.63), p = .006." [Results]

#### 方面 C: 现有主流缓解方案的固有局限
- **待证命题**: 视场角限制等现有方案在降低晕动症的同时，会显著损害空间感知能力或任务沉浸感，存在不可忽视的效能代价
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 文献直接引用了研究，指出FOV限制会损害距离估计、姿态平衡和方向控制等空间感知能力。同时，用户研究结果也表明，传统的对称性FOV限制器会遮挡视线，导致用户需要频繁停顿，破坏了任务流畅性和沉浸感，这证实了现有主流方案存在显著的效能代价。
**原文引用**:
  - "FOV restriction is not without its potential drawbacks. Research has shown that a limited FOV can negatively impact distance estimation [53], postural equilibrium [49], and the user’s control of orientation [38]." [Introduction]
  - "Some participants reported that when making a turn, the symmetric restrictor occluded their view of the maze in the turning direction. To avoid hitting the maze wall and to correctly follow the path, they had to stop frequently and wait for the restrictor to disappear before continuing." [Discussion]
  - "Visibility when using the side restrictor was rated significantly higher than when using the symmetric restrictor." [Discussion]

### 对 层2 的支持情况

#### 方面 A: 感觉冲突理论对预期性线索的预测
- **待证命题**: 根据感觉冲突理论，在运动发生前提供与预期运动一致的感觉线索，可降低前庭信号与视觉信号之间的不匹配程度
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 文献在相关工作中明确引用了感觉冲突理论，指出晕动症是由当前感觉输入与基于先前经验的预期感觉输入之间的不匹配引起的。这为“提供与预期一致的感觉线索可以降低不匹配”这一逻辑提供了理论基础。然而，文献本身并未直接讨论或验证在运动发生前提供预期性线索的具体效果，因此是间接支持。
**原文引用**:
  - "Sensory-conflict theory claims that motion sickness is caused by a mismatch between current sensory input patterns about self-motion and expected sensory input patterns based on previous experiences." [Related Work]

#### 方面 B: 预期性视觉线索的缓解效果证据
- **待证命题**: 在 VR 运动任务中，提供与即将发生的运动方向或幅度相对应的视觉参考信息，可有效降低晕动症症状评分
- **判定**: direct_support
- **证据强度**: 6
- **理由**: 文献的核心研究是评估一种不对称的侧边视野限制器（side restrictor）。该技术在虚拟转弯时，通过不对称地遮蔽视野一侧（即转弯方向的对侧），从而在转弯方向上保留了清晰的视觉路径信息。研究结果表明，与无限制的控制条件相比，该技术能显著降低晕动症（SSQ）评分和不适感，这直接证明了在虚拟旋转（一种VR运动）中提供与运动方向相对应的视觉参考信息（即保持转弯方向的视野清晰）具有缓解效果。
**原文引用**:
  - "Compared to the control condition, the side restrictor was effective in mitigating cybersickness, reducing discomfort, improving subjective visibility, and enabling users to remain immersed for a longer period of time." [Abstract]
  - "The side restrictor was the only technique that significantly reduced the level of cybersickness compared to the unrestricted condition." [Discussion]
  - "Post-hoc comparisons revealed that the Side restrictor (Mdn = 18.70, IQR = 69.19) had significantly lower SSQ score compared to the None condition (Mdn = 86.02, IQR = 91.63), p = .006." [Results]

#### 方面 C: 预期性听觉线索的缓解效果证据
- **待证命题**: 提供与 VR 运动参数相对应的空间化音频线索，可为感觉预期提供补偿信号，从而降低晕动症发生程度
- **判定**: not_addressed
- **证据强度**: 2
- **理由**: 整篇文献的研究焦点是完全基于视觉的视野限制（FOV restriction）技术，特别是对称和不对称的视觉遮蔽方法。文中没有提及任何关于听觉线索、空间化音频或利用声音来缓解晕动症的内容。因此，该方面在本文献中未被涉及。
**原文引用**:
  （无原文引用）

### 对 层4 的支持情况

#### 方面 A: 两类策略均在独立研究中被分别验证，但从未被置于同一实验框架内
- **待证命题**: 现有文献中不存在在受控条件下对预期性视觉与听觉缓解策略进行直接组间比较的实验研究
- **判定**: indirect_support
- **证据强度**: 4
- **理由**: 该文献明确指出，在本文研究之前，没有研究评估过虚拟转向期间非对称侧边限制器的有效性。这间接支持了“两类策略（此处指对称与非对称FOV限制）未被置于同一实验框架内比较”的命题，因为文献承认了此前比较研究的缺失。然而，该文献本身是一项直接比较研究，因此其证据是间接的，它通过指出研究空白来支持命题，而非直接证明命题。
**原文引用**:
  - "However, to the best of our knowledge, no studies have been conducted to evaluate the effectiveness of asymmetric side restriction during virtual turns." [Introduction]

#### 方面 B: 缺乏比较数据导致策略选择缺乏实证依据
- **待证命题**: 在无法直接比较两种策略的晕动症缓解效果与任务表现代价的情况下，针对特定 VR 应用场景的策略选择无法基于实证依据做出
- **判定**: not_addressed
- **证据强度**: 2
- **理由**: 该文献专注于提出并评估一种新的非对称FOV限制技术，并将其与对称限制器及无限制条件进行比较。文献并未讨论或提及由于缺乏比较数据而导致策略选择缺乏实证依据这一更广泛的元问题。其结论是基于自身实验结果推荐新技术，而非论证因以往数据缺失而无法做出选择。
**原文引用**:
  （无原文引用）
