# G7 外部公开案例的语义映射

本节对照公开规范和作者报告的证据等级。下方分别记录文献中的案例映射和本机执行的参考实现测试。各机制的验证角色、权威状态和时间边界分别保留。

| 案例 | 参照来源与证据等级 | 可比性质 | 公平对照与适用边界 |
| --- | --- | --- | --- |
| AADP Bound Permit V17 | Internet-Draft -00 的符合性向量，核对状态检查模式的政策版本。Appendix B 作者报告的 onedoor 冻结提交为 `38acd847372067d74fbc9ae99b8cab3843778406`，该提交未实现 V17 所需状态机制。 | S4 接受点当前性。两侧都需要来自信任域的有效政策版本。 | 规范中的 status-checked 模式纳入强对照。跨域接收者对外部状态的新鲜度检查，与 CommonW 在共享权威事务域重验状态分别记载。跨域缺少共同提交点时，S6 的同事务比较不适用。[草案 §§7、17、Appendix B](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-7) |
| AP2-02 | Jiang 等 v1 §VI-C 报告 SDK 层证据。 | S1 和 S2 的同一结账语义与精确对象绑定。CommonW 对冻结合成 Action、上下文与实际签名消息的关联是同类检查义务。 | AP2 固定版本规范明确要求 Checkout JWT 的加密摘要绑定。对照以完整规范要求为准。作者 SDK 证据不能用于断言规范版本或当前部署存在相同问题。[论文 §VI-C](https://arxiv.org/html/2609.00060v1#S6.SS3) · [固定 AP2 规范](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#payment-mandate) |
| ACP-15 | Jiang 等 v1 §VI-C 报告 schema/contract 层证据。 | S1 的认证与权威交易上下文一致，外加 S2 的精确引用。 | 增强对照须包含验证者对原认证会话及其权威结账上下文的查验。CommonW 没有同义的 3DS 网络验证角色，因此生产支付及处理方行为的比较为 N/A。[论文 §VI-C](https://arxiv.org/html/2609.00060v1#S6.SS3) |

## 固定版本的原生测试

两份源码以固定提交检出到隔离目录，使用各自的 Python 3.13.16 虚拟环境。执行的是选定的原生本地测试，未修改其源码。这些测试使用样例密钥与对象。

| 参考实现 | 实际运行 | 对应范围 |
| --- | --- | --- |
| AADP onedoor `38acd847372067d74fbc9ae99b8cab3843778406` | 3 项通过。有效许可首次验签成功，同内容再次出示返回保存结果，缺少状态机制时返回不可核验。 | 前两项是有效请求绑定与 V07 重复请求对照，可分别对应本协议 S2 与 S7 的局部义务。第三项与 V18 有相同的不可核验结果，但触发条件是未配置状态机制而非端点不可达。固定版本尚无 V17 所需的过时政策识别，S4 的跨域对照仍缺运行证据。 |
| AP2 SDK `e1ea56db72a6385bce3e5c1112b3a56ce60acb43` | 4 项通过。正常 Checkout 与 Payment 委托链分别完成校验，未裁剪披露的多跳签发摘要链通过，匹配的条件支付引用通过。 | 支持正常链与匹配条件的局部对照。原生 Checkout 用例使用占位的 checkout hash；所选原生测试未把真实 Checkout JWT 的计算摘要与同一 Payment Mandate 的交易标识端到端对照。 |

onedoor 有一条关于 pytest-asyncio 选项未加载的配置警告。选中测试均为同步测试。运行日志包含具体用例、源提交、Python 版本和实装依赖。[AADP 日志](../evidence/g7/external-onedoor-native.log) · [AP2 日志](../evidence/g7/external-ap2-native.log) · [onedoor 作者实现说明](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#appendix-B) · [AP2 固定源码](https://github.com/google-agentic-commerce/AP2/tree/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/code/sdk/python/ap2)

ACP-15 的原论文案例仍为来源映射，固定版样例对照见下。外部实测均使用本地样例，三类原始案例的完整复验仍未完成。三类映射尚无匹配的权威事务边界和成本证据，H3 继续为 `NOT_ESTABLISHED`。G6 的有限集合结果不足以满足 G7 配对性能实验的安全前置条件。

## AP2 精确 Checkout 引用的正向对照

使用同一固定 SDK 和临时 P-256 测试密钥。先签发并用商户公钥校验 ES256 Checkout JWT。对完整紧凑 JWT 的 UTF-8 字节计算 SHA-256 base64url，作为 Checkout Mandate 的 `checkout_hash`、闭合 Payment Mandate 的 `transaction_id` 和支付出示的 nonce。对已签 Open Checkout Mandate 另用 SDK 的 SD-JWT 哈希计算条件支付引用。两种引用已分别核对且互不相同。

Checkout 与 Payment 的持有者绑定均用预期受众和 nonce 验证。SDK 在两条链上的检查均返回空违例列表。这提供了 AP2-02 所涉精确对象绑定的正常执行对照，范围限于固定 SDK 和本地重建流程。论文报告的案例与部署行为仍未复验。样例只生成和验证凭证，支付处理方、网络及资金效果不在实验范围。[重建结果](../evidence/g7/external-ap2-checkout-positive.json) · [固定 AP2 Checkout 与 Payment 规范](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#payment-mandate) · [固定条件支付引用规范](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/payment_mandate.md#payment-reference)

## ACP 委托认证样例与固定 schema

将 ACP 固定为 `7fdd78df677a94dce04c770644b0fbbb1401272b`，选用 `2026-04-17` 的委托认证 JSON Schema 和同版本公开样例。使用 Python jsonschema 4.26.0 的 Draft 2020-12 验证器。原生一致性脚本仅为 agentic_checkout 和 delegate_payment 分派样例定义，委托认证采用这里显式选择的定义。

创建请求、待处理响应、认证请求和认证成功响应均通过。三个响应样例中的认证会话 ID 一致，创建样例带有 checkout 会话标识。公开的成功检索样例与 schema 自带的成功检索样例均未通过。二者都在 `allOf[0].additionalProperties` 被拒绝，原因是基础响应定义禁止 `authentication_result` 字段，而扩展定义在另一分支声明它。取出的认证结果对象可单独通过 `AuthenticationResult` 定义。固定 schema 与样例均未改动，失败是发布产物内部的符合性观察。

实验只读取公开规范和示例，不涉及处理方、真实支付或 3DS 结果验证。它未复验 ACP-15 的原案例，也未建立 CommonW 与支付处理方的等价边界。H3 仍为 `NOT_ESTABLISHED`。[运行结果](../evidence/g7/external-acp-authentication-examples.json) · [固定 ACP schema](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol/blob/7fdd78df677a94dce04c770644b0fbbb1401272b/spec/2026-04-17/json-schema/schema.delegate_authentication.json) · [固定样例](https://github.com/agentic-commerce-protocol/agentic-commerce-protocol/blob/7fdd78df677a94dce04c770644b0fbbb1401272b/examples/2026-04-17/examples.delegate_authentication.json)

## AP2 原生回执与归档引用对照

从固定提交 `e1ea56db72a6385bce3e5c1112b3a56ce60acb43` 的干净 Git 归档运行六项原生测试。三个创建和两个验签正例通过。另一个测试对真实签名的合成 Payment Receipt 提供返回缺失的存储查询回调，SDK 返回 `receipt_reference_not_found_in_store`，符合测试预期。这里的存储是原生测试中的回调，尚未核验完整 Checkout 与 Payment 争议证据包。[六项测试日志](../evidence/g7/external-ap2-receipt-native.log) · [固定 SDK 回执验证](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/code/sdk/python/ap2/sdk/receipt_wrapper.py#L100-L160)

AP2 的争议规范要求验证原 Checkout JWT、闭合 Checkout 与 Payment Mandate 及对应回执。SDK 的 `verify_receipt` 核验回执签名和结构，将查找交给调用者的回调。回调命中只支持引用可定位，不能替代对原许可和完整绑定的重算。对照 CommonW 的阶段故障观察时，应区分未参与历史核验的实时数据不可用和历史核验所依赖的原件不可取得。AP2 与 CommonW 的部署可用性、信任代价及结构优势尚无配对结论。[AP2 争议核验](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#dispute) · [CommonW 阶段故障证据](../evidence/discovery/audit-claim-availability.json)

### 回执引用的字节边界

固定 AP2 授权规范描述按 `sd_hash` 的方式哈希末端 SD-JWT。RFC 9901 §4.3.1 的输入包括签发 JWT、披露及分隔符。固定版本中，两个样例角色的回执构造另外调用 `get_closed_mandate_jwt`，只取闭合叶 JWT。该 SDK 方法说明采用叶 JWT 单独计算回执引用。这里分别记录这两个输入约定，避免把样例测试通过解释为完整规范争议流程通过。[AP2 授权规范](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/agent_authorization.md#receipts) · [RFC 9901 §4.3.1](https://www.rfc-editor.org/rfc/rfc9901.html#section-4.3.1) · [固定 SDK 方法](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/code/sdk/python/ap2/sdk/mandate.py#L402-L417)

取现有正向 Checkout 和 Payment 合成链，两条链的原生核验均通过。闭合 SD-JWT 分别有两个和一个披露。对两条链分别复算，SDK 的 `sd_hash` 与完整 SD-JWT 字节摘要相等，与单独叶 JWT 摘要不同。这是对同一份正常材料的编码观测，尚无基于该实验的安全结论。[摘要与复验输入](../evidence/g7/external-ap2-receipt-reference-inputs.log)

### 合成争议证据包实跑

沿用正常签发夹具，验证原 Checkout JWT、两条闭合许可及其持有者绑定、结账摘要和条件许可引用。另按完整末端 SD-JWT 的摘要约定，用独立的合成商户与处理方密钥签署 Checkout、Payment 回执。SDK 的回执验证回调从内存归档读取原闭合许可并重算摘要。完整材料下两份回执通过；隐藏 Payment 原许可返回 `receipt_reference_not_found_in_store`；恢复相同原许可后同一回执再次通过。独立复跑输出逐字节一致。Payment 样本没有 PISP，回执的 issuer 字段为空，处理方信任在运行中以预置公钥表达。试验覆盖本地许可和回执证据，实际支付凭据发行、网络处理、争议存储服务和原论文案例仍待独立验证。[结果](../evidence/g7/external-ap2-dispute-evidence.json) · [脚本](ap2_dispute_evidence.py)
