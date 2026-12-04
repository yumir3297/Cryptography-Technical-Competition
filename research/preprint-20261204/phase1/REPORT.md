# Phase 1.1 — 动态认证关系：有限模型初探（2026-12-04）

状态：ABSTRACT_MODEL_EXECUTED；真实代码只做静态映射，未复跑；Tamarin / TLA+ 尚未运行。研究基线 main b2b30dd5ed31389a0fb78f80005daaaa8ffa131b。无生产代码变更。

## 研究问题
签名验证只能保证被签内容来源于某个已认证主体；在动态状态下，接受是否还需要 (i) 共同动作上下文，(ii) 精确授权引用，(iii) 独立推导的完整依赖集合，(iv) 接受线性化点上的依赖当前性及未知阻断？

令 A 为冻结动作，s 为 W 权威状态，D*(s,A) 为受信业务规则推导出的必要依赖（含 namespace、key、revision、ref），G 为提交的认证对象图。拟定义：
- ContextAgreement：相关认证对象约束同一冻结动作及上下文。
- ExactEdges：要求的引用与被引用对象的规范承诺一致。
- DependencyClosure：被检验的有效依赖与 D*(s,A) 精确一致；缺失、冲突、未知不能视为成功。
- AcceptanceCurrentness：以上约束在新接受的逻辑线性化点满足，而不是只在 prepare 时满足。
- AcceptanceEvidence：COMMIT 冻结实际核验依据，X Acceptance 签名绑定；本轮未建模。

这些是分层性质定义，不宣称已经给出密码学定理。特别是 D* 的业务完备性取决于可信规则；形式化模型不可能自动证明规则覆盖现实风险。

## 实验
`node relation_model.js`（Node.js，无第三方依赖）。本轮使用同一 JavaScript explore 函数直接执行并保存实际结果，原始输出 results.json。枚举 4 个任务/动作上下文、3 类依赖、2 个单调 revision、8 个声明依赖子集、2 种证据可用状态、2 个 Approval ID。签名认证用“对象真实签发”的符号假设表示；Approval/Permit 为缩减投影，未建模两者各自完整依赖字段、密钥、哈希或 C 的精确 wire 对象。部分签名依赖子集假设存在真实签发但不满足目标授权条件的对象，用于检查 W guard 的防御职责；不表示实际诚实签名端一定可产生这些对象。历史状态变化只抽象 prepare 到 accept 的两快照，不是完整并发状态机。

独立规格 oracle 重新构造当前依赖集合及版本，并检查上下文和引用，比较不同 guard 的决策。oracle 和完整 guard 实现结构不同但共享同一抽象规格，因此本实验是模型内的消融/规格一致性检查，不是独立的真实实现 oracle。

| 模式 | 接受 | 违反模型规格的接受 | 合法拒绝 |
|---|---:|---:|---:|
| 仅签名 | 55296 | 55248 | 0 |
| 完整 | 48 | 0 | 0 |
| 去上下文 | 192 | 144 | 0 |
| 去精确授权引用 | 96 | 48 | 0 |
| 去依赖覆盖 | 520 | 472 | 0 |
| 去当前版本检查 | 126 | 78 | 0 |
| 只在准备时检查 | 216 | 168 | 0 |

共 55,296 个组合，48 个合法正例、55,248 个非法组合。数值为有限组合计数，不是攻击成功概率、真实签名测试、协议执行轨迹数量或竞品结果。

典型反例：
- context：候选 T0/A0，提交 T0/A1 的认证对象；签名和原许可引用有效，但用于另一动作。
- exact_ref：替换为同上下文的另一真实 Approval；违反精确引用性质。此最小例尚不证明业务安全损失（两份批准可能语义等价），需在下一轮加入不同审批条件、身份或用途，避免把多余绑定误当成安全创新。
- coverage：缺少 TASK/POLICY，认证声明为空仍获接受；这是弱签发/不完备声明假设下的反例，不是现有签名端漏洞。
- currentness：TASK v1 已更新至 v2，旧签名仍合法。
- prepare_only：准备时需要的 EVIDENCE 在接受时不可用；只复用旧判断会放行。

## 源码映射（仅静态）
- competition/core/authorization.py:36–81：derive 独立重算 required_reviews/deps；46–54 重建 ctx/Basis；60–76 审批、Permit、挑战和 proof 引用；68–72 每个新输入消息 deps==derived deps；79–80 DENY coverage。
- competition/profiles/authorization_pay.py:111–146：required_pay_deps 与来源依赖队列展开，检查当前对象，合并同 key 冲突；competition/profiles/authorization_scene.py:73–122 对场景使用受信 reader/derive。
- competition/core/trusted_state.py:67–69、100–152、164–170：BEGIN IMMEDIATE，控制发布单调 revision，current 核对签名、active、namespace/key、revision、ref。
- competition/core/common_w.py:284–344：accept 内同一事务重复 guard.verify 后冻结 checked_deps 与 COMMIT，写入资源、意图及接受；395–421 新领取重验含自引起状态的受控 overlay。领取后的撤销不等于效果提交前撤销。
- competition/tests/test_common_authorization.py：已有 test_signed_permit_cannot_omit_independently_required_dependency、test_authenticated_current_source_revision_invalidates_frozen_basis、test_current_role_revoke_and_regrant_cannot_revalidate_old_deps、test_omitted_review_with_other_legitimate_signatures_is_rejected。未本轮执行。

## 最有价值的下一步：研究最小必要关系，而非增加字段
重复在每条消息中列出全量 deps 未必是必要的。如果某一消息通过不可变哈希引用传递承诺了完整依赖，验证器对引用路径完全验证并独立重算 D*，则直接重复 deps 可能只是冗余。拟比较三种结构：
A. 单对象签名 + 当前权限（弱基线）
B. 每条消息直接携带完整依赖（现有实现）
C. 通过已认证根和传递引用承诺完整依赖，避免重复传输（待验证）
不得假设 C 已成立；需分别测试缺失路径、跨作用域、引用替换、不同审批含义、同 revision 不同 ref、撤销再授予、状态更新竞争以及未知覆盖。若 B/C 等价且 C 更简洁，则提炼最小承重关系而不扩张协议。

拟证明的条件命题：若签名不可伪造、承诺抗碰撞、规范编码无歧义、所有必需角色/业务语义与依赖由可信规则完整推导、引用路径完整且验证与 commit 共享同一权威序列，则 accepted 的投影认证图满足 ContextAgreement ∧ ExactEdges ∧ DependencyClosure ∧ AcceptanceCurrentness。该命题还需 Tamarin 规则/事件与真实实现对应；不能以本轮有限枚举代替。对比 AADP/AP2/AAE 时按其真实信息边界，不能把模型弱基线冒充竞品。

## 验收及后续
本轮 PASS 仅限有限抽象模型：正例非空、完整模式无规格违规、五种单独消融有反例。下一轮先建模诚实签发过程、撤销及更新、精确 ref、跨阶段引用、原子排序，验证可执行性及最小关系；之后 Tamarin 无界符号验证与 TLA+ 状态迁移验证；真实 CommonW 回归并补足反例。没有宣称新密码学原语、无界安全证明、正式 39 项通过、外部竞品优势或真实攻击复现。
