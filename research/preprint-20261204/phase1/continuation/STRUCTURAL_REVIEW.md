# H2 结构审查

源码基线为 `57ce184`。当前对照提交 `b61ab8e` 的 `competition/` 与其一致。结论为 **INCONCLUSIVE**。源码支持区分具体对象身份、业务授权语义以及签名者对依赖的承诺。传递绑定是否可以承担全部职责仍需验证。

## 对象身份与业务授权

`msgref` 对规范化的 protected 和 body 求域分离摘要，`rec_ref` 对记录的版本、Profile、类型、scope 与 value 求独立摘要。消息引用标识受签名保护的内容。签名字节不参与消息引用，签名仍由消息验证入口另行验证。Authorization 固定批准的操作语义和具体 Review 引用，Permit 固定 Authorization 与这些 Review 引用。ChallengeRequest、Challenge 与 CommitProof 保留各自有类型的引用和用途约束。COMMIT 保存接受时使用的对象引用，供回执关联与审计。

应分别判定两种观察结果。一是已冻结记录能否追踪至验证时的具体审批内容。二是变更具体审批内容的身份是否同时改变授权决定所依据的主体资格、用途、范围、时窗、否决覆盖或签名者判断。若两份真实可达审批在明确观察范围内具有相同业务语义，引用仍可提供证据归属；仅凭引用不同无法判定业务越权。同一 Guard 权威视图内已验证四组各自完整的合法签发对。业务观察相同，审批与审计链引用不同。覆盖 PAY 两种复核、IND 检查和 MED 临床复核。[实验结果](evidence/g6/exact-review-reference.json)源码见 `competition/support/wire.py:97`–`:99`、`competition/core/authorization.py:55`–`:80`、`competition/core/common_w.py:320`–`:329`。

## 签名者同意与依赖投影

现有消息签名覆盖各自 body 中的依赖集合及引用。Guard 从业务规则独立推导必要集合，再要求相关输入的声明匹配。将重复表示收敛到有类型的传递承诺，须有依据说明每个签名者在签发时可取得、核对并承诺相同依赖语义，且接受者依旧能够读取并验证这些对象。承诺字节可达、签发时知悉对象、承认用途与许可范围，是三个可分别验证的条件。

当前 PAY 适配器返回完整消息依赖与 Basis 依赖两种投影。Basis 选取 POLICY、TASK、ORDER、EXPERIENCE、BEHAVIOR 及 H/E 的相应资格，再同认证来源依赖合并。完整消息集合也包括按规则推导的其他适用资格。因而仅追踪到 Basis 不能直接推出 PAY 消息原先承诺的完整集合。场景适配器当前返回相同的两种投影，签发语义和引用解释仍须独立核对。PAY 的来源依赖检查是受限的当前图检查，嵌套来源处理有具体限制，不能推广为任意认证图的历史闭包。COMMIT 的 `checked_deps` 是接受时冻结的见证，X 的回执关联 COMMIT 引用。源码见 `competition/profiles/authorization_pay.py:111`–`:146`、`competition/profiles/authorization_scene.py:120`–`:125`、`competition/core/authorization.py:49`–`:72`、`competition/core/common_w.py:320`–`:329`。

## 当前性与实验判定

内容承诺可以在权威更新后继续支持历史取证。FreshAccept 的当前性还需要在同一权威事务视图中独立计算必要依赖，核对身份、有效版本、active、用途和时窗，并区分 C 发布与接受过程中 W 自己推进的状态。可用性也属于对比条件。依赖对象需要额外检索时，应单独衡量对象缺失或暂不可用时的结果。源码见 `competition/core/trusted_state.py:67`、`:119`–`:152`、`:164`–`:179`、`competition/core/w_state.py:11`–`:30`、`competition/core/common_w.py:284`–`:343`。

可以开展离线规格比较。使用无真实证书的有限合成关系图，预先固定一组业务观察和一组审计观察。以同一套独立的签发事件与权威状态记录为判定依据，分别评价直接承诺表示与明确约定了签发者同意语义的有类型承诺表示。样本覆盖诚实审批、按限定条件具有相同业务意义的不同审批标识、合法权威更新后重新授权、以及来源暂不可用。逐项比较业务决定、具体审批可追溯性、签发者同意范围、依赖覆盖和接受点当前性。各项结论以样本边界和信任条件为限。已有有限规格实验与上面的真实 Guard 对照，包含最小性和全局最小性均未得到验证。
