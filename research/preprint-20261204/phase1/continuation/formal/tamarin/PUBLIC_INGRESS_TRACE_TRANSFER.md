# 双分支公开提交的迹迁移

比较 `ProtectedChainCommonW` 与 `ProtectedChainCommonWPublicIngress`。以下论证只针对两者共有的受保护双分支模型。两者的上游签发、挑战发放及待接受状态由私有事实传递，最后的持有者签名声明在公开版本中通过 `Out/In` 提交。权威状态固定，完整公开网络签发链仍待验证。

## 保留的观察

对每个协议事件保留事件参数及相对先后。删除新增的被动观察 `HolderClaimOutput`、`AcceptedSignedClaim` 和公开信道的消息推导步骤。比较的四条公式都只使用保留的协议事件、参数相等以及严格先后。公式中的迹时间变量均由这些事件守卫，且没有邻接、步数或全局时钟条件。网络步骤的插入或删除保持这些公式的真值。[私有模型](protected_chain_common_w.spthy) · [公开模型](protected_chain_common_w_public_ingress.spthy) · [带观察的公开模型](protected_chain_common_w_public_ingress_origin.spthy)

静态对照确认，忽略理论名称和范围注释后，两个原模型的差异恰好是签署规则产出的 `HolderAcceptanceProof` 改为 `Out(<claim,sig>)`，以及接受规则消费的同一私有证明改为 `In(<claim,sig>)`。公开模型给签署和接受各加一个观察事件即可得到来源诊断模型。新增观察事件没有被规则前提或限制引用。一般相等限制 `Eq(x,y)@i ==> x=y` 仍适用于相同的验签项。

## 从私有迹构造公开迹

保留私有迹的注册、签发、准备、挑战和签署顺序。每次私有接受所消费的证明由较早的持有者规则产生。签署规则从私有挑战取得声明和注册密钥，并在公开模型中输出原样的声明与签名对。公开信道已经获知这对值，应答时可将原样消息送到 `In`。接受位置重建的声明与签署时的声明匹配：其操作、Profile、scope 来自私有待接受上下文；票据在 Prepare 新生，并在发放接受挑战时产生唯一 nonce；签署前提与待接受事实由同一次挑战规则产出。输入及验签使用私有迹中相同的值。重复应用可为私有迹的两条存在见证分别构造公开迹。该构造只需要诚实转发，允许其余网络行为留在公开模型的迹空间。

## 从公开迹恢复私有迹

先将公开迹补上两个不改变规则前后件的观察。在来源投影的人工迹包含映射下，已证明的 `accepted_signed_claim_origin` 对公开迹中的每次接受提供更早的 `HolderClaimOutput(claim,sig,pub)`。声明相等逐字段固定同一票据及接受 nonce。发放挑战的规则使用新鲜 nonce，每次挑战恰好生成一份私有签署前提和一份私有待接受事实。两者携带相同完整上下文及公钥。因此，来源事件中的完整上下文等于当前接受的待接受上下文。此步骤依赖的是挑战状态的来源和新鲜性，声明自身只携带五个字段。

在对应持有者步骤产出私有 `HolderAcceptanceProof(ctx,ticket,nonce,sig)`，并在接受位置消费它。线性待接受事实只允许同一挑战走一次接受，故不同接受步骤不会争用同一替换出的证明。未使用的私有证明可停留在状态中，模型没有终态清空限制。删去公开信道步骤后，所有协议规则的其余前提、后件、相等检查与保留事件仍可按原顺序执行。这给出到私有迹的投影，因而两条在私有模型上验证的全轨迹性质适用于公开模型的保留观察。[来源投影的迹包含与证明](G4_ATTEMPTS.md#公开声明来源的上游投影) · [私有模型四条引理](../../evidence/g4/protected-chain-common-w-no-precomp.log)

## 四条公式的结果层次

| 公式 | 私有模型工具结果 | 公开模型上的迁移依据 |
| --- | --- | --- |
| `no_review_fresh_accept_exists` | 已验证 | 原样转发无复核分支的签名声明。 |
| `required_review_fresh_accept_exists` | 已验证 | 原样转发必需复核分支的签名声明。 |
| `fresh_accept_has_ordered_checked_objects` | 已验证 | 每条公开迹投影到同参数、同相对顺序的私有迹。 |
| `fresh_accept_has_prepared_holder_proof_and_freeze` | 已验证 | 来源引理与新鲜票据、nonce 将持有者事件绑定至同一私有挑战，恢复私有证明前提。 |

这些是结合模型检查结果的人工迹迁移。公开版本的直接 Tamarin 搜索仍按实际终止状态登记。更强的公开见证公式独立检查具体上下文、准备、挑战、签署与接受顺序，其证据与上述构造分别记录。模型无需复核和必需复核两条签发路径均维持私有交接，因此结论仅覆盖最终持有者声明的公开入口。

## 动态权威与公开最终提交

`ProtectedChainCurrentAuthorityPublicIngress` 对动态私有模型采用相同的信道替换，并加入两个被动观察。初始发布、后续发布、撤销、不可用、两个签发分支、准备、挑战及回执规则保持一致。接受仍原子消费 `Current(authority,revision,record,'active')`，其中三个字段来自待接受包的签名依赖。模型允许一个依赖身份至多经过一次发布或撤回转换。完整上游签发依然由私有事实传递。[动态私有模型](protected_chain_current_authority.spthy) · [动态公开模型](protected_chain_current_authority_public_ingress.spthy)

### 共享 scope 的来源投影

从任一动态公开迹构造 `AcceptanceClaimOriginSharedScope` 的迹。每次角色注册映射到保留同一 H 密钥的新鲜注册，每次 `InitializeAuthority` 映射到保留同一新鲜 Profile 和 scope 的 `InitializeScope`。两种签发分支的启动都映射到 `Start`，保留 H 公钥、操作、动作和执行者。 两个 Guard 都比较上下文的 H key ID 和经同一域标签散列的登记公钥。散列在模型内是自由构造子，因此此处传给 CheckedPacket 的公钥等于启动时的公钥。启用后续版本时，`IssueCandidate` 带来同一 Profile 和 scope 下的新操作。投影中的持久 `Scope` 允许原样映射这次启动。丢弃上游签发阶段后，`Prepare` 消费同一操作的投影启动状态并保留原新鲜票据，`Challenge` 保留原新鲜 nonce 和唯一的两条线性后件。两个分支均以线性事实把启动传递到至多一次准备。

签署、提交、验签限制及两个来源观察保留原值和次序。模型的协议网络输出只来自最终签署，且两者使用相同签名和散列等式，因此公开消息的推导步骤可原样保留。权威转换和接受时的权威条件仅约束整合模型中的可达性，来源投影省去这些前提后仍能接收同一迹。投影验证的全轨迹来源公式遂适用于整合模型的来源观察。投影的两个存在见证只在投影内解释，其中同 scope 的双操作见证显示投影确实容纳 scope 共享。[来源投影](acceptance_claim_origin_shared_scope.spthy) · [复验日志](../../evidence/g4/dynamic-public-scope-projection.log)

### 保持权威事件和原公式真值

私有到公开的构造保留全部协议规则的实例与顺序，在被消费的私有证明位置送达已公开的同一声明和签名。公开到私有的构造使用已投影得到的来源结论。来源签名和待接受声明共享同一由挑战规则新生的 nonce 及票据，该挑战同时生成唯一持有者签署前提和唯一待接受事实。由此恢复同上下文的私有证明，在来源签署处产生并在相应接受处消费。接受线性消费待接受事实，故无需为两个接受步骤重复分配同一证明。撤销、不可用、后继发布和接受均消费原规则指定的权威事实，二者的构造未调整这些步骤的顺序，也没有引入任何权威恢复或重复消费。

两边的迹关联保留原有协议事件、事件参数、同一步事件的共现及严格先后。原公式的时间量化均由保留事件约束。以下十二条公式保留原文。左侧是两份使用同一私有模型 SHA 的 Tamarin 日志中逐条提取的结果。公开侧结论来自上述手工迹论证。

| 私有模型公式 | Tamarin 步数 | 公开侧迁移方向 |
| --- | ---: | --- |
| `no_review_fresh_accept_exists` | 10 | 私有到公开 |
| `required_review_fresh_accept_exists` | 10 | 私有到公开 |
| `fresh_accept_has_ordered_checked_objects` | 10 | 公开到私有 |
| `fresh_accept_has_prepared_holder_proof_and_freeze` | 4 | 公开到私有 |
| `accept_after_preparation_and_successor_publication_exists` | 15 | 私有到公开 |
| `fresh_accept_uses_current_signed_dependency` | 20 | 公开到私有 |
| `unavailable_authority_precludes_fresh_accept` | 5 | 公开到私有 |
| `revoked_authority_precludes_fresh_accept` | 5 | 公开到私有 |
| `no_review_accept_has_issued_prefix` | 8 | 公开到私有 |
| `reviewed_accept_has_issued_prefix` | 8 | 公开到私有 |
| `prepared_then_authority_revoked_exists` | 12 | 私有到公开 |
| `prepared_then_authority_unavailable_exists` | 12 | 私有到公开 |

后继发布见证保留旧操作的准备和新操作的接受，适用的是重新签发路径。旧操作续期、多依赖快照、恢复后的重复发布和完整公开网络签发链需要独立证据。[第一批私有结果](../../evidence/g4/protected-chain-current-authority-prefix.log) · [第二批私有结果](../../evidence/g4/protected-chain-current-authority-current-sha.log) · [公开复验元数据](../../evidence/g4/dynamic-public-scope-runs.json)
