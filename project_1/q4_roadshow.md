# Q4 融资路演调研与报告建议

## 题目与交付物

题目第 10–11 页要求用 LLM 辅助构思一个有盈利可能的教育业务，制作对投资人路演的 PPT，并与两个主要竞品比较。另列的 Project Presentation 要用十分钟介绍项目各项任务。十分钟对应整个项目。题面没有单独规定 Q4 的时长，也没有明确两份材料能否合并。这里先整理商业判断和报告草稿，幻灯片与讲稿留待决定。

## 融资路演通常要回答的事

投资人需要判断客户的需求是否真实、为什么这个团队有机会解决、资金能验证哪些尚不明确的判断。题面给的[融资路演指南](https://zhuanlan.zhihu.com/p/24545659)建议先用需求证据和演示建立可信度，再解释市场、获客、团队和资金需求。[剑桥商学院商业计划指南](https://www.jbs.cam.ac.uk/wp-content/uploads/2020/08/how-to-write-a-business-plan.pdf)强调从目标客户的选择推导份额和收入，并说明竞争者复制产品的难度。

| 投资人关心的问题 | 折页可以提供的证据 | 还需验证的部分 |
|---|---|---|
| 谁在什么情况下遇到困难 | 用条件概率错题展示学生如何把调查总人数误当成条件分母 | 访谈统计课助教，统计真实作业中这种错误的频率和批改时间 |
| 现有方法和产品差异 | 演示一次错答、提示、订正和变式再练，解释为什么要看下一题首次作答 | 与学生当前的工具做对照，测一周后能否独立迁移 |
| 为什么现在做 | 项目已经跑通自动出题、独立复核和按学习记录调整难度 | 记录每次完整练习的成本、等待时间和错误反馈率 |
| 谁付钱，如何接触 | 先以一门大学统计课为单位，经任课教师和助教招募试点班 | 确认采购主体、审批周期、教学数据使用条件、价格与续约意向 |
| 收入能否覆盖成本 | 以每学期的付费席位、单价、可变成本和固定成本建模 | 小规模 API 记录不足以推算全部审核、支持和获客成本 |
| 资金换来什么 | 给出一学期试点的资源预算、成功标准和停止条件 | 说明现有工程工作、还缺的教学审核和校内合作能力，避免虚构合作方 |

[Sequoia 的商业计划提纲](https://sequoiacap.com/article/writing-a-business-plan)还强调时机、替代品和长期方向。[YC 种子融资指南](https://www.ycombinator.com/library/4A-a-guide-to-seed-fundraising)建议从下一阶段可验证的进展倒推资金需求。

## 推荐产品方向

折页面向大学基础数学课。学生在看懂一道例题后，常常还不知道换个条件能否自己做对。以统计课为切入点，让学生先独立作答，再根据错因练一道变化了情境的题。第一道题答错后改对，保留“首次答错”的记录。这样可以区分提示下的订正和独立掌握。

**现有证据**　Q3 的模拟课堂中，学生把两个社团的交集人数除以调查总人数。老师提示应先限定摄影社成员，学生随后给出正确结果。程序保留了首次错答，并按这个学习目标生成下一题。学生和订正过程由脚本模拟，答案来自系统题解。这只能验证程序流程。两道题的数值比例碰巧相同，严谨的迁移测试还应更换数值比例、语境和条件方向。

**拟验证的价值**　学生能否隔一周在新情境中独立答对同一知识点，助教能否减少重复讲解，同时维持数学准确性。未来可让教师看到经过汇总的错因分布。教师看板、学校接入和按周安排复测尚未实现。

## 两个直接竞品

| 产品 | 已公开的能力 | 用户为什么会选择它 | 折页需要证明的差异 |
|---|---|---|---|
| [ChatGPT Study Mode](https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt) | 通过提问、分步讲解和理解检查开展辅导，可结合上传材料与记忆 | 学生用现有聊天工具就能追问不同学科 | 固定记录首次作答、需要的帮助和订正结果，能否提高下一次独立作答的表现 |
| [Quizlet Learn](https://help.quizlet.com/hc/en-us/articles/360030841732-Studying-on-Quizlet) | 根据学习者对学习集的熟悉程度提供个性化、逐步加难的练习 | 已有学习集便于反复复习，练习路径清楚 | 针对自由书写的数学推理定位第一处错误，再据此出变式题，能否降低同一误区的复发率 |

不能把“有 AI”“有记忆”当作独有卖点。试点应让三种产品使用相同的知识点、学习时间和独立后测，由不了解分组的助教按同一标准判分。需要单独报告首答正确率、错误反馈率和每位学生所需的人工支持时间。

## 一个可核算的商业假设

以下是课堂讨论用的假设，未取得付费订单、校方承诺或真实用户留存数据。优先访谈的人是任课教师，假设预算由课程或院系支付。

- **试点**　争取两班约 120 名学生，先覆盖条件概率和抽样分布。练习一周后换题复测。将复测首次正确率提高 10 个百分点、错误反馈率低于 3%、至少一位课程负责人愿意付费续用设为目标。小样本先判断试点是否值得扩大，报告各组人数和不确定性。
- **收入**　假设每个付费席位每学期 30 元，变动成本 6 元，包含推理、托管和按量审核。每席位贡献 24 元。若每学期固定成本为 60,000 元，收支平衡需要 2,500 个付费席位。按每班 125 个付费席位计算，需要 20 个班。若变动成本涨到 12 元，需要至少 3,334 个付费席位。这是门槛测算，市场容量需根据可接触的课程数与实际转化率另行估计。
- **资金请求**　建议以一学期 60,000 元试点经费为例，工程与课程接入 30,000 元，助教审核和独立后测 18,000 元，服务部署及数据保护 8,000 元，试点招募 4,000 元。试点经费与上文的稳态固定成本假设分开核算。若出现持续误判，先停用相关题型，优先修订评分标准。若课程没有预算或续用意愿，先重新验证付费方。

## 推荐放进报告的英文短稿

*Zheye* is a math practice tool for university courses. The prototype records a student's first attempt separately from a correction made after a hint. It uses the student's recent mistakes to generate a follow-up exercise. A simulated conditional probability session demonstrated this workflow. Its effect on learning still needs a classroom trial.

ChatGPT Study Mode offers guided conversation and comprehension checks. Quizlet Learn adapts practice to a student's familiarity with a study set. Our proposed trial would test whether follow-up problems targeting a specific mathematical error improve unaided performance one week later. Teaching assistants would grade new problems without knowing which tool each student used.

We propose a one-semester pilot in two statistics classes with a funding request of RMB 60,000 for engineering, teaching review, deployment and recruitment. Under an illustrative course license of RMB 30 per seat per semester and a variable cost of RMB 6, each paid seat would contribute RMB 24. Covering RMB 60,000 in recurring fixed costs would require 2,500 paid seats per semester. The pilot would test learning outcomes, feedback accuracy and instructors' willingness to renew before expanding.
