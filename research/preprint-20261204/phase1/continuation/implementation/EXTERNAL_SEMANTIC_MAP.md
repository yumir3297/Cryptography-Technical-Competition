# G7 外部公开案例的语义映射

本节对照公开规范和作者报告的证据等级。各机制的验证角色、权威状态和时间边界分别保留。此次记录为 `SOURCE_MAPPING_ONLY`。

| 案例 | 参照来源与证据等级 | 可比性质 | 公平对照与适用边界 |
| --- | --- | --- | --- |
| AADP Bound Permit V17 | Internet-Draft -00 的符合性向量，核对状态检查模式的政策版本。Appendix B 作者报告的 onedoor 冻结提交为 `38acd847372067d74fbc9ae99b8cab3843778406`，该提交未实现 V17 所需状态机制。 | S4 接受点当前性。两侧都需要来自信任域的有效政策版本。 | 规范中的 status-checked 模式纳入强对照。跨域接收者对外部状态的新鲜度检查，与 CommonW 在共享权威事务域重验状态分别记载。跨域缺少共同提交点时，S6 的同事务比较不适用。[草案 §§7、17、Appendix B](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-7) |
| AP2-02 | Jiang 等 v1 §VI-C 报告 SDK 层证据。 | S1 和 S2 的同一结账语义与精确对象绑定。CommonW 对冻结合成 Action、上下文与实际签名消息的关联是同类检查义务。 | AP2 固定版本规范明确要求 Checkout JWT 的加密摘要绑定。对照以完整规范要求为准。作者 SDK 证据不能用于断言规范版本或当前部署存在相同问题。[论文 §VI-C](https://arxiv.org/html/2609.00060v1#S6.SS3) · [固定 AP2 规范](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#payment-mandate) |
| ACP-15 | Jiang 等 v1 §VI-C 报告 schema/contract 层证据。 | S1 的认证与权威交易上下文一致，外加 S2 的精确引用。 | 增强对照须包含验证者对原认证会话及其权威结账上下文的查验。CommonW 没有同义的 3DS 网络验证角色，因此生产支付及处理方行为的比较为 N/A。[论文 §VI-C](https://arxiv.org/html/2609.00060v1#S6.SS3) |

未运行外部 SDK、第三方服务或案例复现，外部复验验收保持未完成。上述三类映射均未提供同等观察输入、权威事务边界以及匹配的成本证据，H3 继续为 `NOT_ESTABLISHED`。G6 的有限集合结果不足以满足 G7 配对性能实验的安全前置条件。
