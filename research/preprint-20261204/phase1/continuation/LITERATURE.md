# 阶段 B｜文献与对照基线

状态 `NOVELTY_NOT_ESTABLISHED`。本轮证据来自公开规范、原始论文与草案作者的实施报告。矩阵每行限定一个性质及其观察边界。`SUPPORTED` 表示指定来源在该边界内支持该性质。`NOT_ESTABLISHED` 表示现有证据不足以建立该性质。`OUT_OF_SCOPE` 表示该性质属于另一层职责。`UNKNOWN` 表示版本或实现证据待核。`COUNTEREXAMPLE` 保留给与声明及前提匹配的反例，本轮无此结论。

## AADP Bound Permit

核对了 2026-09-29 发布的 Internet-Draft -00，Datatracker 在本轮查询中展示 -00。§§3–6、§8 将具体动作的摘要、接收方、呈现者密钥与 HTTP 请求绑定到决策。接收方根据收到的请求重算动作，并核对发行者范围和本地策略。存在可评估的 AAE 时，§5.3 要求针对同一请求派生出的交易评估该 AAE 并比对其摘要。不可获取时原则上拒绝，并记录显式批准的 mandate-optional 例外。[草案原文](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-5) [版本记录](https://datatracker.ietf.org/doc/draft-saha-aadp-bound-permit/)

§7 的 time-bounded 模式提供期限，status-checked 在核验时检查 permit、policy_version 与 mandate 状态，可基于状态列表或带时限的签名新鲜度声明，并有显式配置和审计的 fail-open 例外。§17 的 V17 检查被替代的 policy version。§§8、10、12 规定校验顺序、签名确认与原子消费。按这些段落，任意业务依赖全集的独立闭包，以及检查与业务提交共享权威序列的性质仍待建立。基础 AADP 的 PDP/PEP 安全通道与该跨域 recipient 模型属于不同边界。[§§7–8](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-7) [§§10–12](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-10) [§17](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-17)

Appendix B 将 onedoor 固定到 `38acd847372067d74fbc9ae99b8cab3843778406`，报告覆盖 24 项中的 22 项，V17 和 V22 未实现。这是草案作者对冻结参考实现的报告。本轮未独立检查该提交或运行其测试，当前 onedoor 实现状态未核实。[Appendix B](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#appendix-B)

## AP2 v0.2

核查对象为公开上游 main 的 v0.2 规范及配套授权框架，固定上游 Git SHA `e1ea56db72a6385bce3e5c1112b3a56ce60acb43`。Checkout 和 Payment Mandate 关联到具体结账。自主流程由用户签发约束及 agent key 绑定，agent 签发 closed mandate，验证方评估所需约束。商户核对 Checkout JWT 摘要，凭据提供方及适用的网络核验支付许可，收单侧核对支付凭据的结账范围。争议核验包括重算结账摘要及检查回执中的许可摘要。[AP2 Verification](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#verification) [Agent Authorization](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/agent_authorization.md)

AP2 把检查职责分配给不同主体。应用可扩展或集成可信状态、提交事务及领域约束，矩阵只在增强栏讨论这种组合。AP2-02 和 AP2-07 的论文模型、案例适用版本与上游代码对应关系尚待核实。本轮仅核实 Jiang 等人预印本元数据，未复跑原模型。[AP2 Extension Points](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#extension-points) [Jiang 等](https://arxiv.org/abs/2609.00060)

## Zanzibar

选择这一经典对照是因为其主要贡献包含随权限和内容变化的一致性语义。§§2.2–2.4 规定关系元组、userset 重写及按快照求值。zookie 可为后续 ACL 检查提供与内容版本相关的新鲜度下界，§3.2 讨论快照读取方案。客户端负责保存和传递 zookie。论文的 ACL 查询及内容变更协议给出了扎实的排序先例，跨域签名许可和业务效果提交由使用方的架构决定。[Pang 等，USENIX ATC 2019](https://www.usenix.org/system/files/atc19-pang.pdf)

## 候选差异与证伪条件

候选命题限于拥有共享权威状态的接受域。在该域中，如果验证方独立派生必需业务依赖，认证的直接或传递引用完整覆盖这些依赖，且最终检查与接受记录共享线性化点，接受记录即可把动作、依赖覆盖和该时点的当前性绑定起来。还需验证直接重复完整依赖与通过认证根传递承诺的等价条件。现有实验为有限模型。依赖规则的业务完备性属于前提。

强对照可以把 Zanzibar 一致性查询与应用自己的事务化状态和接受记录组合，也可为 AADP status-checked 接入同一权威序列及完整依赖推导。如果强对照在相同信息、信任和故障语义下得到相同保证，本轮差异就收敛为工程组合。下文进一步核对 Macaroons、授权证明和线性化的原始论文。AAE、ACP 与认证数据结构仍待独立追溯。没有外部实现安全结论。[Proof-Carrying Authentication](https://collaborate.princeton.edu/en/publications/proof-carrying-authentication/)

## 经典先例与新颖性边界

- **Macaroons，NDSS 2014。** §III-A 与 §IV 给出链式 MAC、上下文谓词和第三方 discharge。论文明确把短期凭证、新鲜度约束、外部权威状态和即时获取的凭证组合纳入撤销策略。由此可见，多来源证据、递归约束与显式新鲜度已有成熟构造。直接对照还需为 Macaroons 加入应用依赖的独立推导与同一权威事务内的提交判定，并评估这些新增前提的成本。[原论文](https://www.ndss-symposium.org/wp-content/uploads/2017/09/04_3_1.pdf)
- **Proof-Carrying Authentication，CCS 1999。** §3–§4 与 §8 阐明请求携带可机械检查的授权推导，应用规则及其证明可由接收方验证。它是检验有类型认证关系以及间接授权的强基线。该对照若要评价接受点当前性，还须明确状态断言的可信来源和与提交事件的绑定。[原论文](https://www.cs.princeton.edu/~appel/papers/says.pdf)
- **Linearizability，TOPLAS 1990。** §2.2 给出与真实调用顺序一致的抽象串行语义。把检查与提交归入同一个原子操作已有明确正确性框架。形式化增量若成立，需要体现在认证关系、独立业务依赖和证据冻结三者的组合，或者在同等保证下的可测成本差异。此判断是基于原论文范围的推论。[原论文](https://www.cs.columbia.edu/~wing/publications/HerlihyWing90.pdf)
