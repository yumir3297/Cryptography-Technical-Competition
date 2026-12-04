# 字段、关系与判定点

范围为冻结 SHA 的比赛 CommonW 新接受路径。下列谓词是源码对应的研究语义。图为语义映射，实际字段以相应 Schema 和源码为准。[关系图](typed_graph.json) · [规格](PROPERTY_SPEC.md)

| 字段或状态 | 边 | 判定谓词 | 真实校验点 |
| --- | --- | --- | --- |
| protected.proto/profile/type/issuer/kid、body.scope、签名及受众 | 角色 → 授权消息 | 登记角色与消息类型、协议、签名域和范围一致，凭据在事件时窗内有效 | `competition/core/authorization.py:16–25,77–78` |
| Action、action_hash、policy_ref、basis_ref 与主体字段 | ctx → Action、Policy、Basis | 从权威派生与完整动作独立重算 ctx，核对主体及精确引用 | `competition/core/authorization.py:36–54` |
| Basis.value、assessment_ref、required_reviews | Basis → Assessment、必要复核用途 | Assessment 与派生值相等，Basis 仅接受规定字段和正确引用，期限受 Assessment 约束 | `competition/core/authorization.py:47–58` |
| Review.payload.purpose/ctx/verdict、Authorization 与 Permit 的 review_refs、authorization_ref | 授权与许可 → 具体 Review / Authorization | 复核用途与派生集合相同，相应判定为批准；下游引用为实际通过校验的消息摘要 | `competition/core/authorization.py:55–72` |
| permit_ref、request_ref、challenge_ref、nonce、session_id、attempt_id | ChallengeRequest、Challenge、CommitProof → 精确上游对象 | 引用、COMMIT 用途、操作、动作摘要以及适用会话和时窗吻合 | `competition/core/authorization.py:73–78` |
| body.deps 与各 Profile 派生集合 | 签名输入 → 必要业务依赖 | 每条适用输入的声明等于独立派生的完整消息集合，Basis 依赖按自身投影判定 | `competition/core/authorization.py:40–54,69–72` |
| namespace、key、revision、ref、active | 权威活动行 → 当前依赖 | 权威行可用、活动且证书链与记录身份一致，版本与精确引用当前 | `competition/core/trusted_state.py:119–170` |
| 否决覆盖与 refs | ctx 与必要复核用途 → 否决覆盖见证 | 覆盖可核对且不存在适用否决 | `competition/core/trusted_state.py:218–250`；`competition/core/authorization.py:79–81` |
| prepare ticket、接受入口 proof、accept_seq 与 checked_deps | Prepare → FreshAccept → COMMIT | 身份、请求及 ticket 绑定正确；新接受时在同一事务重验、记序和冻结 | `competition/core/common_w.py:257–344` |
| X Acceptance 的 commit_record_ref | Acceptance → COMMIT | 回执依据已持久化的接受 core 签署，认证原冻结记录准确引用 | `competition/core/common_w.py:320–363`；`competition/core/common_receipt.py:61–113` |
