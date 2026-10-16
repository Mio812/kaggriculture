# Code / Discussion 学习 0925(USER「多去看看 code 和 discussion 区域学习」)

覆盖:讨论区 09-15 之后有活动 52 帖(新建 37),**全文含评论读 13 帖**(弃读线:≤1 票的新手问答/题外帖 39 帖)· Code 区 09-24/25 列表 30 个,**分析型笔记本读 2 个**(leoprovorov god's mode、destbreso island GA),agent 底盘提取并实测 5 个(见 RUNS 0925)。未读清单在文末。

## 一、改变做法的(按重要性)

1. **终评只算「仍在役的提交之间」打过的局**(742856 引 Kaggle 员工 Addison Howard 09-22):对手换掉后那些局作废 ⇒ **好 agent 越早交越占便宜;反复替换会丢掉积累的局**;每次新提交会退役在役两张里较早的那张 ⇒ 想留的那张要**最后交**。直接关系到我们与队友互相挤。
2. **「要能爬上去」**(742856 §5):新提交从 ~600 起步必须打赢低分段;有人的候选在 2250+ 本地联赛 82-84%, 天梯卡在 1,800(对 <2000 对手只赢 56.5%)⇒ **我们的闸门只测强公开 agent 和金牌区录带, 从没测低分段**。
3. **两人博弈里搜索该最大化什么**(destbreso island GA §7.1):不是钱, 也不是胜局计数(阶梯函数, 无梯度), 而是**按对手分开的 Φ(μ/σ)**(对同一对手 32 种子配对的钱差均值/标准差);**跨对手混在一起算 σ 会高估数倍、把目标压平**。可作为闸门的次级预注册统计量(比 McNemar 功效高, 口径仍是胜率);⚠️ 顶端钱差分布是刀锋、非正态, 只作诊断不替代真实胜率。
4. **超时 = 判负**(742341):钱多却被判负的帖子, 评论指向 60 s 溢出池超时;有人加了推理期搜索后开始出现 ⇒ 我们每局 rollout 用 ~32 s, 要用 `kaggle competitions logs` 查 h18c/h20 真实局的逐步耗时。
5. **唯一测出来有效的机制修复**(742856 §9):修复被阻塞的动作(排队、清掉阻塞、重放)**+$4,373 钱差, CI [+3,345, +5,339]**;其余 13 项(提前卖 −80k、拆单 −60~80k、低价囤货 −2.3k、终局在线控制器 −7k、移植的守卫 $0)全无效或有害。原笔记本「Your Local Evaluator Is Probably Measuring a Different Game」未找到 ref, 待浏览器查。

## 二、印证我们判断的(外部第二条路径)

- **赢家形状 = 固定底座 + 薄的自适应层**(destbreso):分数 >~950 的天梯是「一个脚本大陆」, 计划偏离中位 0.2%;最顶端有少数**整局重规划**的活体, 最强的那个最不固定。= 我们的「底盘 + 判断层」架构。
- **走位编排占路线价值的一半**:同一条公开录带照放 147.3k, 同一计划用重新推导的派工器执行只有 72.8k(0.49)⇒ 与我们本体真局 −20.7k 同一个现象;他自己的执行层让同一基因 27k → 54k。
- **对空市场优化的卖单微调在真实对手面前反噬**:24 条卖单 delta 对空市场 +13.2k、对两个真实对手 −13.9k ⇒ 与我们市场层 DP 车道关闭同一机制。
- **RL**:银牌区有人做到了(Snorlax, BC 预热 + PPO, **宏观动作**, ~30 万局);神经符号 RL 长帖:PPO 打不过固定向量 CEM, 克隆 99.5% 一致率却失败, 自对弈会收敛到「什么都不做」;destbreso:「顶端没有人在用 RL」。与我们「学的那一半没带来提升, 规划那一半是全部优势」一致。
- **开店可被因果改变**(god's mode):开店抽签 = f(种子, 天, 双方空格数之和), 挖一格 76.6% 改变下一家店;但定向需知 31 位隐藏种子, 推种子 d15 0/98 ⇒ 5 天内不碰。
- **公开笔记本 09-23 23:59 UTC 锁定**, 但已有笔记本仍可更新(743009)⇒ 公开底盘还可能变, 但不会有新作者的新底盘。
- 评分:BT 最终会正确计入并发结束的对局(742165 员工回复);1 块钱的负局照样全额扣分(742083)。

## 三、明天的阅读清单(kernels pull 预算重置后)
destbreso:a-dna-test-for-agents · a-week-four-x-ray-of-the-top-twelve · everyone-is-playing-the-same-opening · mutants-at-the-top-genetic-potential-of-a-replay · six-checks-before-you-waste-a-submission · kagsim-the-engine-at-2000-episodes-per-second;nekkon:the-top-agent-is-a-720-turn-replay-not-a-strategy;georgymamarin:kaggriculture-what-2600-farms-do-differently;Avineesh Arora:Your Local Evaluator Is Probably Measuring a Different Game(含阻塞修复实现)。
