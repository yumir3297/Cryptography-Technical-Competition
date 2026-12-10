# G4 候选模型运行证据

既有 `honest_min.spthy` 的两个结果保持原适用范围。本轮另行建立直接认证链与权威状态子模型，二者没有组成同一安全定理。

| 候选模型 | 实际执行 | 结果 |
| --- | --- | --- |
| `direct_full.spthy` | `tamarin-prover --prove --quit-on-warning +RTS -N2 -RTS formal/tamarin/direct_full.spthy`。初稿提示有未绑定的 nonce，修订后重跑。 | 修订版加载、翻译和闭合，推导检查超过工具默认预算，严格模式退出 1。无 S1–S3 新结论。需独立完善无 V 签名的可选复核分支、权威依赖推导和逐条引用见证。 |
| `authority_currentness.spthy` | 使用 `--stop-on-trace=BFS`，分别尝试三条 exists-trace 和单条 `fresh_accept_exists`，外层预算 45 秒和 30 秒。 | 通过模型加载和推导检查，完成 sources saturation，在外层时限退出 142，无完整引理摘要。S0、S4 的新候选结果为 `INCONCLUSIVE`。 |

日志位于 [evidence/g4](../../evidence/g4/)。当前性子模型使用权威实例标识、线性版本状态、独立发布事件和分离的签发、prepare、accept 步骤。该抽象省略规范依赖身份、业务派生、认证主体与事务实现。在证实正常接受、更新后再授权、恢复后的可执行性之前，禁止用该候选提升 S0、S4 或 H1 状态。

## 权威状态搜索诊断

在原权威状态模型上单独选取 `fresh_accept_exists`，将 proof-method ranking 改为 `i`（`--heuristic=i --lemma=fresh_accept_exists --prove=fresh_accept_exists`）。40 秒外层时限内只完成加载、推导检查与 sources saturation，退出 142，无已验证引理。模型 SHA-256 为 `b24c9b1921516ad32558fba2f74a059a7e2a9a31db0ab5cd43988272e57efbb4`。[运行日志](../../evidence/g4/authority-injective.log)

独立源码审查发现，签发、再签发、准备和接受四条规则原样返回线性 `Auth` 令牌。即使限制更新与中断次数，逆向搜索仍可多次经过这些状态读规则。恢复也使用 `AuthorityPublished`，使发布事件兼有两个含义。后续模型应把新版本发布与可用性恢复区分开，分别验证版本来源和更新后不可重新成为当前状态。若以线性阶段令牌限定某些可执行性轨迹，必须保留原模型与结论边界。此次审查给出解释搜索开销的候选原因，尚无单一因素的实测归因。[Tamarin 手册](https://tamarin-prover.com/manual/master/tex/tamarin-manual.pdf#page=137)

## 线性阶段模型和签名链前缀

对 `authority_currentness_finite.spthy` 使用 `tamarin-prover --quiet --quit-on-warning --prove +RTS -N1 -RTS formal/tamarin/authority_currentness_finite.spthy`。中间版本虽去掉了 `Current` 的原样返回规则，初次与重签准备复用同一状态事实，仍允许再次更新并构成循环。外层 40 秒后退出 142。保留[原始日志散列和循环片段](../../evidence/g4/authority-phase-cycle-excerpt.log)。

拆开两种准备状态后，工具完成模型检查。首次运行报告准备后更新见证不可达，公式要求重签复用初次工单标识，但签发模型创建新工单。修正见证后，严格运行退出 0，模型 SHA-256 为 `06ab9d0efa34173eae00adfd9d48e91f14c7a1352a08078c38f12ad2daa43826`。[初次结果](../../evidence/g4/authority-phase-acyclic-initial.log) [复跑完整日志](../../evidence/g4/authority-phase-acyclic.log)

| 引理 | 结果 |
| --- | --- |
| 首次接受 | 可达，6 步 |
| 权威更新后重新签发并接受 | 可达，10 步 |
| 准备后更新，再签发和接受 | 可达，12 步 |
| 恢复后再签发并接受 | 可达，10 步 |
| 接受对应最近一次权威发布 | 已验证，18 步 |
| 失效的准备工单无法以原版本接受 | 已验证，2 步 |
| 恢复前存在不可用事件 | 已验证，3 步 |

图限定每个权威实例至多一次更新或一次不可用恢复，按选定路径串行处理，工单身份与逻辑业务操作身份未同时建模。有限轨迹上的最后一次发布和工单结论不外推至多次更新、多依赖、真实签名认证或 SQLite 实现，也不构成完整 S0、S4 或 S5 验收。

`direct_full_candidate.spthy` 是 V/U/H/G 签名链前缀，区分必要复核和不需复核两条路径。在 W 用独立权威事实校对声明依赖，并验证该前缀的签名和引用。它省略 X/挑战/提交证明与权威状态更新。以 `--quit-on-warning --prove=required_witness --lemma=required_witness +RTS -N1 -RTS` 对 SHA-256 `7025ccf57d4da2a889dd6495d772e60eea836fa69702bda06bb9780d1135836e` 执行，推导检查通过，出现 open-chain 上限提示后饱和完成，在 40 秒外层时限退出 142。此签名前缀不计作全链 S1–S3 结果。[运行日志](../../evidence/g4/direct-prefix-required.log)

## 诚实全链签发路径候选

`honest_chain_witness.spthy` 走 V/U/H/G/H/X/H 到 W，分开必需复核与无需复核。两条路径设置独立的 Basis 和消息依赖占位，并在 W 验证签名及引用。阶段之间由私有线性令牌传递，权威规则选择由起始阶段给定。消息引用用带类型的 body 哈希，省略 protected header，并且候选 Permit 含有 IssueRequest 摘要这一附加约束。该候选只用于诚实路径的可执行性实验；不能替代带公开网络和实际 wire 约束的 S1–S3 验证。

对模型 SHA-256 `ce919852e29ff55a7c14c5426b58f85fa60fa5fc4ba6464849d40b0429daa96d` 执行 `tamarin-prover --quiet --quit-on-warning --prove --stop-on-trace=BFS +RTS -N1 -RTS formal/tamarin/honest_chain_witness.spthy`。默认推导检查超时，退出 1。增大 `--derivcheck-timeout=45` 后完成推导检查并进入 source saturation，80 秒外层时限终止，退出 142。两个复核分支仍无已完成的存在见证，状态 `INCONCLUSIVE`。[默认预算日志](../../evidence/g4/honest-chain-strict-default.log) · [延长预算日志](../../evidence/g4/honest-chain-strict-extended.log)

## 单条可达引理的加长复跑

对同一模型 SHA-256 `ce919852e29ff55a7c14c5426b58f85fa60fa5fc4ba6464849d40b0429daa96d` 分开运行两个存在引理。每次外层限时 600 秒，推导检查预算 180 秒，BFS，2 个 RTS 执行线程，严格警告模式。两个运行均退出 0，且选中的引理明确报告 `verified`。

| 选中引理 | 证明步数 | 实际耗时 |
| --- | ---: | ---: |
| `required_review_accept_exists` | 8 | 75.38 s |
| `no_review_accept_exists` | 7 | 45.92 s |

工具同时标记未选引理为 `analysis incomplete`，属于本次调用未执行的项目。日志收录所选引理的证明段及工具摘要，并记录完整 stdout 的 SHA-256。模型使用私有状态交接、给定业务依赖、抽象受保护头部，并在 Permit 加入 IssueRequest 引用。结论限于两个诚实签名路径的存在性。与权威更新相结合的可达性与公开网络对手下的完整 S1–S5 仍需在同等语义中验证。[有复核](../../evidence/g4/honest-chain-required-witness.log) · [无复核](../../evidence/g4/honest-chain-no-review-witness.log)

同一模型另行选取两条全轨迹引理，以相同的外层预算和推导检查预算运行，退出 0，耗时 34.97 秒。无需复核的终止事件有此前同上下文的诚实起点；需要复核的终止事件有此前对应的 V 复核事件。两条各 3 步。两条存在见证的独立成功排除了此模型中终止事件不可达所致的空真。模型终止点对应抽象 guard 成功，与 W 的 ticket、接受 nonce、提交事务和回执并不完全对应。Challenge 的会话号、nonce、attempt_id 和精确保护头部仍缺，且没有公开网络重组语义。故两条 correspondence 仅覆盖诚实阶段交接。[证明日志](../../evidence/g4/honest-chain-correspondence.log)

## 公开网络草案的延长预算

在未修改的 `direct_full.spthy` 上运行 `tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 --lemma=required_witness --prove=required_witness --stop-on-trace=BFS +RTS -N2 -RTS formal/tamarin/direct_full.spthy`。外层设定 600 秒，工具实际记录 756.24 秒并因外层信号退出 142。会话在运行期间曾中断，本次没有证据将实际墙钟与配置上限的差异归因于具体组件。推导检查和 sources saturation 完成，搜索到深度 17，结束前没有引理摘要，状态仍为 `INCONCLUSIVE`。

草案的可选分支仍签发 V Review，接收规则的依赖来自输入，且应用的版本、时间和数据库边界未纳入。即使必需分支找到见证，也仅能说明该草案语义中的可达路径。[原始运行日志](../../evidence/g4/direct-network-required-budget.log)

## 报文引用修订后的诚实路径

`honest_chain_wire_witness.spthy` 保留 IssueRequest 的签名校验，并依照实现去掉 Permit 对 IssueRequest 的直接引用。Challenge 绑定 Permit、QR、会话和 nonce，CommitProof 绑定 Permit、Challenge、attempt、会话和 nonce。两个存在引理分别运行，单次外层时限 600 秒，使用 `--quiet --quit-on-warning --derivcheck-timeout=180 --lemma=<引理> --prove=<引理> --stop-on-trace=BFS +RTS -N2 -RTS`。推导和良构检查均通过。必需复核和无需复核两条路径分别在 8 步和 7 步得到见证，墙钟时间为 51.73 秒和 35.08 秒，两次都退出 0。

模型终点是抽象的 `AUTHORIZED_GUARD`，阶段以私有状态交接，哈希引用省略实际保护头部，业务依赖由模型给定。两个见证仅建立该模型的诚实路径可达性。公开网络、真实 CommonW 事务与 S1–S5 仍待验证。本轮只选取了两个存在引理。[有复核](../../evidence/g4/honest-chain-wire-required_review_accept_exists.log) · [无复核](../../evidence/g4/honest-chain-wire-no_review_accept_exists.log)

使用同一模型分别选取两条全轨迹引理并在同一进程求解。两条均显式报告 `verified (3 steps)`，良构检查通过，退出 0，实际耗时 28.99 秒。无需复核的 guard 事件要求同一模型上下文的诚实起点先发生。必需复核的 guard 事件要求同一模型上下文的诚实起点和 V 复核先发生。此前两个存在见证排除了这两条蕴含仅因终点不可达而成立。证明范围限于此模型的私有交接与抽象 guard。公开网络重组、真实 CommonW 提交及完整 S1、S2 仍待验证。[证明片段](../../evidence/g4/honest-chain-wire-correspondence.log) · [完整日志](../../evidence/g4/honest-chain-wire-correspondence.raw.log.gz)

两个存在引理的完整输出也已保留。[有复核](../../evidence/g4/honest-chain-wire-required_review_accept_exists.raw.log.gz) · [无复核](../../evidence/g4/honest-chain-wire-no_review_accept_exists.raw.log.gz)

## 精确消息体与签发顺序

`honest_chain_exact_provenance.spthy` 在私有诚实交接模型加入签发与 guard 观察事件，保留原有事实流、签名校验与引用等式。两条路径各自验证同一 guard 所用的 Permit、ChallengeRequest、Challenge 和 CommitProof 消息体来自此前按序发生的签发事件。ChallengeRequest、Challenge 和 CommitProof 的 attempt 对应一致，Challenge 和 CommitProof 的 session、nonce 对应一致。attempt 对 Challenge 签发事件的关联来自其请求上下文，Challenge 消息体通过请求引用关联 attempt。

同一次执行中，无复核及有复核路径的存在见证分别为 7 步、8 步，消息体溯源的全轨迹引理分别为 8 步、9 步。严格良构检查通过，退出 0，Tamarin 报告 80.13 秒。两条未选中的旧引理在本次显示为 `analysis incomplete`。[复验命令](../../REPRODUCE.md) · [引理摘要](../../evidence/g4/honest-chain-exact-provenance.log) · [原始工具输出](../../evidence/g4/honest-chain-exact-provenance.raw.log.gz)

实际实现由 `competition/support/wire.py:97` 从域标签、保护头和消息体计算引用，`competition/core/authorization.py:73–78` 还校验用途、时窗和受众。模型限于有类型的符号消息体及预设诚实交接，终点为抽象的 `AUTHORIZED_GUARD`。完整 S2 还需覆盖实际信封、用途、角色与事务接受中的精确引用，以及公开网络假设。

## 保护头与消息引用的源码边界

比赛版注册协议标识为 `ZJJ-CORE-COMP-1`。保护头包括协议、版本、Profile、算法、消息类型、签发者和密钥标识。实现使用 `ZJJ-SIG-v1` 对保护头及消息体签名，使用 `ZJJ-OBJ-v1` 对同一对对象计算消息引用。签名字节不参与消息引用。密钥标识使用独立的 `ZJJ-KEY-v1` 域。Guard 另外查验受信登记身份、角色凭据、用途、受众与时钟窗口。引用匹配只覆盖其中一项义务。来源为 `competition/support/wire.py:96–99,161–186`、`competition/support/schema.py:7` 和 `competition/core/authorization.py:16–25,61–78`。

保护头草稿 SHA-256 为 `247d8e88be88dbb76589974176fcf358b1b056369f90b804bd66c69eed38fdbd`。用固定 Tamarin 1.12.0 和 Maude 3.5.1 执行 `tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=30 honest_chain_protected_refs.spthy`，退出 1。工具报告 `G_PermitsNoReview` 的 `permit` 未绑定，推导检查达到 30 秒预算。源码审查另发现，guard 观察事件记录消息体，部分签发观察事件记录对象摘要，尚需统一。草稿副本保存在本地研究工具目录 `evidence/g4-protected-header-draft/`。本次未取得保护头模型的引理结果，完整 S2 仍为 `INCONCLUSIVE`。[严格检查输出](../../evidence/g4/protected-header-draft-strict.log)

另用冻结实现复跑 `CommonAuthorizationTests.test_three_complete_signed_chains_use_the_common_gate` 和 `SharedWTests.test_three_profiles_share_real_acceptance_and_pending_outbox_transaction`，两项通过。运行覆盖三个 Profile 的正常签名链和接受事务。此项实测与既有符号消息体证明分别保留。[实现回归输出](../../evidence/g4/protected-header-positive-controls.log)

将同一 SHA-256 的草稿复制到新目录，使用 Tamarin 1.12.0 和 Maude 3.5.1 将推导检查预算提高到 180 秒，外层上限 220 秒。推导检查结束并报告 `G_PermitsNoReview` 无法从前提导出 `permit`，良构检查也报告该变量未绑定。命令退出 1，未启动引理证明。可解压归档草稿，用日志中的命令复查该版本。[运行日志](../../evidence/g4/protected-header-draft-extended.log) · [草稿快照](../../evidence/g4/protected-header-draft.spthy.gz)

冻结实现的两项外部签名端正向对照通过。三个 Profile 的样本中，Review、Authorization、IssueRequest、Permit 和 Challenge 的客户端签名与核心侧签名逐字节一致。MED 新建链覆盖直至 CommitProof 的各类报文，逐份按注册密钥验证保护头和消息体的签名，并断言各角色的外部调用者证明走过签名代理。这些对照验证了协议实现的签名输入及注册密钥映射。该测试没有执行 CommonW 接受事务，也没有运行 Tamarin 引理。[测试命令和输出](../../evidence/g4/protected-header-external-signer-controls.log)

## 公开网络见证的顺序深度优先复查

对同一 `direct_full.spthy` 单独运行必需复核存在引理，改用顺序深度优先搜索，最大搜索深度设为 32。推导检查和 sources saturation 完成。预计算触及 10 条开放链约束的工具上限。240 秒外层时限内没有返回引理判定，故仍为 `INCONCLUSIVE`。数值 32 是配置上限，本次没有证据确认搜索实际抵达该深度。[命令与摘要](../../evidence/g4/direct-network-required-seqdfs.log) · [工具及超时输出](../../evidence/g4/direct-network-required-seqdfs.raw.log.gz)

## 保护头与消息体联合溯源

修订模型使用上下文中的同一 Profile 字段构造保护头。两条 guard 路径都比较期望保护头，并校验全部交接引用等于相应保护头与消息体的 `ZJJ-OBJ-v1` 摘要。Permit 签发事件记录 Permit 自身的摘要。两条存在引理要求各自的 guard 事件携带受保护对象摘要，两条全轨迹引理要求 guard 使用的 Permit、ChallengeRequest、Challenge、CommitProof 摘要来自按序发生的签发事件，同时保持 attempt、session 和 nonce 对应。

严格检查通过，Tamarin 报告 262.29 秒，退出 0。无复核的存在见证和溯源分别为 8 步和 8 步，有复核分别为 9 步和 9 步。原有消息体和起点引理保留，未在本次选中。模型终点是抽象 guard，采用诚实角色、注册密钥和私有交接。规范编码、业务用途、受众、权威依赖推导、公开网络和事务接受仍待覆盖。完整 S2 维持 `INCONCLUSIVE`。[复验命令](../../REPRODUCE.md) · [引理摘要](../../evidence/g4/honest-chain-protected-refs.log) · [原始输出](../../evidence/g4/honest-chain-protected-refs.raw.log.gz)

## CommonW 接受事务的单依赖边界

`common_w_acceptance_boundary.spthy` 将受信权威的发布、准备和新接受建模为同一线性状态上的有序变更。准备生成绑定请求的票据。独立的接受 nonce 绑定票据，持有者签名使用 `COMP-APP-ACCEPT-v1`。接受规则检查当前有效版本和签名，在该步骤冻结已检查的版本及请求，并产生待回执状态。实现映射见 `competition/core/common_w.py:257–283,284–341`，事务序列及回滚见 `competition/core/trusted_state.py:67–74`。

严格良构检查通过，退出 0，四条存在引理和五条全轨迹引理均获验证。正例覆盖初始接受、先准备再发布后用新操作重新签发并接受、准备后撤销，以及准备后不可用。全轨迹结果覆盖匹配的签发、票据、nonce 和持有者证明，接受所用版本存在此前发布且其间未被替代，撤销及不可用后不会新接受。冻结与待回执共现是接受规则的显式编码，验证只确认该规则记录匹配的投影。[结果摘要](../../evidence/g4/common-w-acceptance-boundary.log) · [工具原始输出](../../evidence/g4/common-w-acceptance-boundary.raw.log.gz)

该模型每个权威实例只含一个依赖、一次状态变更、每版本一个候选和至多一次成功接受。上游签名链是私有输入抽象。公开网络、业务依赖闭包、时钟、撤销或不可用后的恢复、重复票据和数据库耐久性仍需独立证据。更新后采用新操作 ID，不覆盖同一操作的短链续期。此边界不建立完整 S1–S5，也不与私有签名链证明拼接为整体安全结论。

初版 SHA-256 为 `7ab903b8336eb1979bfedd3fe37a508ecbdeebe6a21d92726a664343df811a8c`。它在同一操作标识内重新签发，且 Prepare 没有读取线性权威状态。八条引理通过，保留作模型收紧前的证据。复验初版可解压归档，以相同命令运行。[初版模型](../../evidence/g4/common-w-acceptance-boundary-initial.spthy.gz) · [初版原始输出](../../evidence/g4/common-w-acceptance-boundary-initial.raw.log.gz)

## 受保护签名链与 CommonW 接受的联合尝试

联合模型从两条已核验的诚实签名链直接产生准备票据，保留保护对象引用。接受挑战独立于短链 Challenge。模型将 Profile、scope、操作标识、票据和接受 nonce 放入 `COMP-APP-ACCEPT-v1` 签名输入，由链中同一 H 密钥签名。新接受冻结 Authorization、Review、Permit、CommitProof 引用与依赖投影，并建立待回执状态。它使用固定权威视图，Guard 只核验一次。真实 CommonW 接受事务内的再次核验、时钟和业务规则没有进入本版本。请求摘要也仅承诺已检查的抽象投影。源码对应 `competition/core/common_w.py:257–283,313–331`。

单独的严格良构执行退出 0，全部检查通过。独立证明执行在推导检查后进入来源分析，在 560 秒外层时限内未完成第一轮来源饱和。四条选中引理均未返回判定，标为 `INCONCLUSIVE`。因此现有两个已验证的子模型仍不能支持联合结论。[命令与摘要](../../evidence/g4/protected-chain-common-w.log) · [良构输出](../../evidence/g4/protected-chain-common-w.strict.raw.log.gz) · [证明尝试输出](../../evidence/g4/protected-chain-common-w.proof.raw.log.gz)

在同一联合模型的两个 Guard 输入和三个私有事务交接前提添加 Tamarin 的 `no_precomp` 注记，由求解阶段解析这些事实的来源。删除五处注记后，模型与超时版本逐字节相同。严格良构检查通过，来源饱和完成，总处理时间为 184.76 秒。两条新接受存在引理均为 5 个证明步骤，有序签发与 Guard 溯源为 6 步，准备票据、接受 nonce、持有者签名与冻结引用归属为 4 步。步数来自工具证明摘要。其余八条引理在本轮未选中。固定权威视图、私有交接和单次 Guard 校验仍是本模型的假设，公开网络和完整 S1–S5 仍为 `INCONCLUSIVE`。[原版模型归档](../../evidence/g4/protected-chain-common-w-original.spthy.gz) · [复跑摘要](../../evidence/g4/protected-chain-common-w-no-precomp.log) · [原始工具输出](../../evidence/g4/protected-chain-common-w-no-precomp.raw.log.gz)

## 动态权威与受保护的签名链

`protected_chain_current_authority.spthy` 将单个依赖的身份、版本和记录引用纳入签名链的依赖承诺。新接受消费匹配的有效权威事实，并冻结同一依赖。发布、替代、撤销、不可用分别记录轨迹事件。旧候选可以保留，当前性在新接受发生时判定。与实现的对应点为权威事务与发布 `competition/core/trusted_state.py:67–74,100–153`，Guard 的依赖核对和 CommonW 的事务内冻结 `competition/core/authorization.py:43–72`、`competition/core/common_w.py:313–341`。

首轮严格检查通过，六条选中引理均为 `verified`，耗时 259.38 秒。两条新接受路径各为 10 个证明步骤。旧票据准备后发布新版本，再以新操作重新签发并接受的见证为 15 步。接受冻结的已签依赖对应更早发布且接受前未被替代的版本，证明为 20 步。不可用和撤销后无新接受的证明各为 5 步。撤销及不可用的准备后可达见证已在相邻的单依赖边界模型中验证，本次未单独选取对应的存在引理。[摘要](../../evidence/g4/protected-chain-current-authority.log) · [原始输出](../../evidence/g4/protected-chain-current-authority.raw.log.gz)

模型限于每个权威身份一次状态变更、每版本一个候选和至多一次新接受，采用预设诚实角色和私有交接。它检查单个由权威选择的对象，业务闭包、复核用途、重复票据、恢复、时钟和公开网络交付仍在模型之外。完整 S1–S5 在任务书要求的范围内仍为 `INCONCLUSIVE`。

同一 SHA 的第二轮选取新接受的报文顺序溯源，以及准备票据、nonce、持有者证明和冻结记录的对应引理。严格检查通过，两条分别获验证 10 步和 4 步，处理耗时 148.51 秒。两轮的未选中引理保留为各自运行的 `analysis incomplete`。[摘要](../../evidence/g4/protected-chain-current-authority-provenance.log) · [原始输出](../../evidence/g4/protected-chain-current-authority-provenance.raw.log.gz)

### 上游签发引用及撤销、不可用的可达性

当前模型添加五个签发观察和四条新引理。移除这些添加项后与上一版逐字节相同。新引理对有复核和无复核分别检查同次接受中的 Authorization、IssueRequest 和 Permit 引用，要求对应签发按序发生，并核对冻结的 Review 引用或无复核标记。IssueRequest 是接受核验对象，模型的 COMMIT 不单独冻结它的引用。

本轮严格检查通过，八条选中引理均为 `verified`，处理时间 224.77 秒。两条上游溯源各 8 步。准备后撤销和准备后不可用的存在见证各 12 步。两条新接受见证各 10 步，撤销和不可用后的安全引理各 5 步。在同一模型版本上，状态进入路径与新接受排除均有直接运行证据。时间窗口、用途、受众、多复核集合和公开网络仍超出该模型范围。[摘要](../../evidence/g4/protected-chain-current-authority-prefix.log) · [原始输出](../../evidence/g4/protected-chain-current-authority-prefix.raw.log.gz)

## IND 和 MED 的静态依赖投影与复核用途

投影以适用的 POLICY、TASK、UNIT 或 ENCOUNTER、BEHAVIOR 及参与方的 KEY 和 ROLE 为输入。READER 作为独立资格。IND 的 INSPECT 增加 V 及其资格并要求 QUALITY_REVIEW。RELEASE 和 QUARANTINE 不需要复核。MED 的两个模板都要求临床复核并增加 V 的资格。路线、模板和角色来自 `competition/support/scene_contract.py:11–30`，派生和去重见 `competition/profiles/scene_bindings.py:47–77` 和 `competition/support/scene_base.py:30–38`，签名链声明与权威结果的比较见 `competition/core/authorization.py:48–73`。

五条正常路径均可达。签名 Permit 的依赖及复核用途声明与较早的派生事件一致，也等于冻结投影。两条路线和用途约束引理均通过。模型采用预置、有效且已经认证的权威快照，签发和核验读取同一份投影。每个资格分量抽象一条完整依赖，别名的密钥和主体互异，排序与去重由符号项结构代表。模型只表示 Permit 的签名，复核用途作为独立的投影标签，与实际校验 Review 报文用途相对应。证据、身份和决策包的传递校验、PAY 规则、动态撤销、真实 CommonW 事务和公开网络仍需覆盖。结论保留为 S3 的局部符号证据。[摘要](../../evidence/g4/scene-dependency-projection.log) · [原始输出](../../evidence/g4/scene-dependency-projection.raw.log.gz)

## PAY 报文与 Basis 依赖投影

PAY 模型把 POLICY、TASK、ORDER、EXPERIENCE、BEHAVIOR 与 H、E 资格归入基础投影。在报文投影中加入 G、X、U 的资格，FLAG 和 INSUFFICIENT 还加入 V 的资格。两种投影都纳入同一份已核验的来源依赖贡献。三种风险结果映射到无复核、ANOMALY 和 LOW_EVIDENCE。模型分别验证 Review 签名及 Permit 签名，并将 Permit 的依赖声明与 Basis 投影分别对照权威投影。依据是 `competition/support/pay_records.py:153–172`、`competition/support/pay_dependencies.py:97–139` 和 `competition/profiles/authorization_pay.py:111–147`。

严格良构通过，四条可达性引理和三条全轨迹引理获验证。可达性包含三种模式和非空来源贡献进入两个投影。全轨迹检查匹配的已签报文投影、Basis 摘要与冻结的报文投影，检查复核用途与风险结果一致，并要求需复核的路径具有较早签发的对应 Review 引用。既有 CommonW 正向对照重跑成功，输出逐字节等于归档结果。CLEAR 的实际依赖数为 15，FLAG 和 INSUFFICIENT 各为 17。[引理摘要](../../evidence/g4/pay-dependency-projection.log) · [原始工具输出](../../evidence/g4/pay-dependency-projection.raw.log.gz) · [实现对照](../../evidence/g7/pay-dependency-oracle.json)

风险分类作为权威输入，未在符号模型中展开历史过滤、整数阈值和排序。来源依赖抽象为已经校验、当前且 disjoint 的规范化贡献。依赖重合、冲突和传递闭包、动态状态、完整签名链及公开网络不在此模型内。故完整 S3 仍为 `INCONCLUSIVE`。初稿有一个存在量词的时间变量未受事件守卫，严格检查退出 1。修订将事件移到析取外，并加强了已签 Review 事件与实际引用的对应。[初稿](../../evidence/g4/pay-dependency-projection-initial.spthy.gz) · [初稿诊断](../../evidence/g4/pay-dependency-projection-initial.raw.log.gz)

### PAY 历史分类的实现对照

独立脚本直接调用冻结实现的 `history_int_v2`，以显式阈值表计算预期分类，以手工指定的顺序和资格计算应选记录。对照特征值、记录及排序、支持数、差异数、分类和复核用途。1,302 个确定性合成用例均匹配，覆盖支持数 0 至 5 的 63 种 PAY/HOLD 排列、截取五条时的 720 种输入顺序、9 种应排除记录的 512 个组合，以及时间截点和整数特征边界。阈值表在支持数 3、4、5 时分别要求至少 3、4、4 个 HOLD。来源为 `competition/support/pay_records.py:154–172`。

实验只调用分类函数。部分资格筛选样本用于直接覆盖函数分支，包括上游 schema 会拒绝的币种。证据覆盖所列有限样本，不建立任意历史记录上的等价性、发布校验或 S3 的联合符号证明。[对照脚本](../../implementation/pay_history_oracle.py) · [结果](../../evidence/g4/pay-history-oracle.json)

## 公开网络见证的 DFS 排序复查

原 `direct_full.spthy` 使用 DFS、引理深度上限 40 和 `i` 排序单独查找必需复核见证。推导检查与来源饱和完成，预计算多次触及 10 条开放链约束的上限。300 秒外层时限内无引理摘要。未证实搜索实际抵达深度 40，也未建立见证不可达。该模型仍使用早期报文抽象和预设依赖，`required_witness` 维持 `INCONCLUSIVE`。[摘要](../../evidence/g4/direct-network-required-dfs-injective.log) · [原始输出](../../evidence/g4/direct-network-required-dfs-injective.raw.log.gz)

## 当前 SHA 的动态私有链复验

从 Git 提取当前版本的动态单权威模型，核对 SHA-256 为 `5889b8cd8d3fc65434c636443c93a322242acb697de1bc4941f78b6b5232068b`。在严格模式下补跑现版此前未选中的四条接受相关引理。签发和核验顺序、票据与持有者证明同冻结记录的对应、准备后发布并重新签发、接受依赖当前性分别通过 10、4、15、20 个步骤。工具耗时 245.02 秒。与同 SHA 的上游签发实验证据合计，十二条新接受相关引理都有直接证据。模型仍使用私有交接、单个权威依赖和单次状态变更。公开网络与完整 S1–S5 继续为 `INCONCLUSIVE`。[摘要](../../evidence/g4/protected-chain-current-authority-current-sha.log) · [原始输出](../../evidence/g4/protected-chain-current-authority-current-sha.raw.log.gz)

## CommonW 最终接受证明的公开输入

在固定单依赖、一次权威变化的事务边界模型中，把 H 的接受声明和签名从私有事实改为公开 `Out/In`。事务仍消费对应的私有待接受状态，核对声明绑定及注册 H 密钥的 `COMP-APP-ACCEPT-v1` 签名。九条原引理及全局限制保持一致。严格检查通过，两次运行均验证了四条可达性引理和五条全轨迹引理。独立复跑耗时 7.97 秒，其中正常接受、发布后重新签发接受及匹配持有者证明的步数分别为 16、23、6。模型 SHA-256、完整命令及逐条结果见日志。[模型](common_w_acceptance_public_ingress.spthy) · [摘要](../../evidence/g4/common-w-acceptance-public-ingress.log) · [原始日志](../../evidence/g4/common-w-acceptance-public-ingress.raw.log.gz)

源码在 `competition/core/common_w.py` 的 `challenge_accept` 与 `_accept_auth` 绑定 profile、scope、operation ID、ticket 和 nonce，并在接受事务中核验身份签名和消费 nonce。模型以含权威标识的抽象上下文表示该绑定。生产实现三个 Profile 的正常接受及本机 HTTP 续期后接受均通过现有正向回归。模型覆盖签名接受证明的网络提交以及单依赖当前性，范围仍受私有上游签发、私有挑战和单次状态变化限制。真实解析、期限、重新执行 Guard 和提交后的恢复仍待统一覆盖。[实现回归](../../evidence/g4/public-ingress-positive-controls.log)

## 双分支签名链的公开接受入口

以 `protected_chain_common_w.spthy` 为基线，仅把最终持有者提交的声明与签名改为 `Out/In`。有复核和无复核的上游签名链、私有待接受状态、签名验证、全局限制及全部引理均经语义差异检查。相对独立单依赖实验，这一变体保留完整的两条私有上游签名路径及受保护对象溯源。接受规则使用准备时保留的 H 公钥和待接受状态重建声明。实现另在接受事务中检查有效期、现行资格和完整 Guard。

严格运行完成推导及来源饱和。四引理广度优先搜索最后报告深度 4，未输出引理判定。预定 600 秒，实际 639.25 秒时由 SIGINT 结束，退出 130。两条可达性和两条溯源引理均记为 `INCONCLUSIVE`。原私有版的四条已验证结果及单依赖公开入口的九条已验证结果各自保留。真实实现的执行、查询与单次结算，以及认证查询无执行回归均通过。[模型](protected_chain_common_w_public_ingress.spthy) · [摘要](../../evidence/g4/integrated-public-ingress-bfs.log) · [原始输出](../../evidence/g4/integrated-public-ingress-bfs.raw.log.gz) · [实现回归](../../evidence/g4/integrated-public-ingress-positive-controls.log)

对同一模型 SHA 单独选择有复核的存在引理，使用顺序深度优先搜索并将证明深度上限设为 32。严格推导与来源饱和完成，240 秒外层时限导致该进程组收到 SIGTERM。日志没有引理摘要，也没有证据表明达到了配置深度。该引理仍为 `INCONCLUSIVE`。[退出与命令](../../evidence/g4/integrated-public-ingress-seqdfs.json) · [原始输出](../../evidence/g4/integrated-public-ingress-seqdfs.raw.log.gz)

## 整合模型的签名来源诊断

在双分支公开接受入口中记录持有者的公开输出以及 W 验证通过的声明、签名和公钥。删去两个观察事件、诊断引理并还原理论名称即可逐字节恢复原模型，已有规则前后件、限制和引理均继续使用。新公式只要求接受的相同声明、签名与公钥有较早持有者输出。签署声明不含完整业务上下文。Tamarin 的普通签名理论只在匹配的消息及公私钥关系下使验签化简成功。等式限制与原模型相同。[签名理论](https://tamarin-prover.com/manual/master/book/004_cryptographic-messages.html#sec:equational-theories)

独立选择该全轨迹引理运行严格 DFS。良构检查进入后续阶段，推导完成，来源饱和结束。360 秒外层时限由 SIGTERM 终止，未输出引理摘要，记为 `INCONCLUSIVE`。这次未将新公式作为 `sources` 或后续证明前提，也未重新判定原四条引理。[诊断模型](protected_chain_common_w_public_ingress_origin.spthy) · [命令和结果](../../evidence/g4/integrated-public-claim-origin-dfs.json)

### 公开声明来源的上游投影

投影保留同一声明 `<profile,scope,operation,ticket,nonce>`、验签域、线性待接受状态、公开 `Out/In`、相等约束及两个原样的观察事件。Tamarin 1.12.0 与 Maude 3.5.1 严格复跑通过。来源公式与投影可达性分别为 4 步和 9 步，耗时 1.25 秒。首次独立复跑的工具引理摘要相同，`time -l` 随后因沙箱禁止读取内核时钟参数而退出 1，因此改用 `time -p` 并复验退出 0。[模型](acceptance_claim_origin_projection.spthy) · [复验元数据](../../evidence/g4/acceptance-claim-origin-projection.json)

人工迹映射逐项核对如下。保留每次完整注册的 H 密钥和对应公钥。两条原起始规则都分配新鲜操作、动作、Profile、scope 与执行者，并以同一域分离哈希绑定 H 公钥。两个 Guard 都使用登记的 H 公钥，检查其 key ID 与起始上下文一致。在自由哈希符号理论中，这固定同一公钥。抽象 Start 可按原顺序建立各上下文。抹去除接受入口外的上游步骤，由投影 Prepare、Challenge 分别分配原票据和原 nonce，并保留原私有挑战与待接受状态。签署及最终验签使用同一消息、同一公钥和同一签名。上游没有其他 `In/Out`，投影保留所有相关网络事件和先后关系，省略的私有检查只会缩小完整模型可达行为。

该映射支持从投影的全轨迹结论推论完整模型中出现的同名观察事件满足签名来源，依据是人工核对的迹包含。存在见证不能反向迁移。原整合模型的工具判定仍为未决，原四条引理、完整上下文溯源及上游公开网络验证分别继续追踪。

### 双分支见证加强与迹迁移

在公开来源诊断模型末尾新增两个存在公式。它们显式要求对应分支的起始、Guard、准备、挑战、持有者签署及接受事件按顺序出现，两端观察共享声明、签名和公钥。严格 DFS 独立批次完成推导检查和来源饱和，在 480 秒外层时限收到 SIGTERM，尚无引理级输出。这两个更强见证保留 `INCONCLUSIVE`。[命令与输出](../../evidence/g4/public-ingress-guided-dfs.json)

另核对了私有与最终公开提交模型间的双向迹迁移。私有见证可由原样网络转发延伸。公开迹中，投影已证的签名来源引理与唯一挑战把接受位置匹配到同一持有者签署，从而恢复私有证明事实。原四条公式的人工迁移及其前提见独立记录。[迹迁移](PUBLIC_INGRESS_TRACE_TRANSFER.md) · [模型摘要和前提证据](../../evidence/g4/public-ingress-trace-transfer.json)

### 动态权威下的公开最终提交

共享 scope 的投影在 Tamarin 1.12.0、Maude 3.5.1 下通过严格检查。来源、普通接受见证及共享 scope 的不同操作见证分别为 5、9、14 步。整合模型保留私有动态模型的 20 条原公式。静态比较只有签署及最终接受两条规则发生变化，线性现行状态前提保持原文。解析成功后，首轮整合模型直接来源证明在 45 秒推导检查预算处退出 1，尚未进入引理搜索。没有得到反例。[投影摘要](../../evidence/g4/dynamic-public-scope-projection.log) · [投影原始日志](../../evidence/g4/dynamic-public-scope-projection.raw.log.gz) · [直接尝试](../../evidence/g4/dynamic-public-scope-integrated-direct.log) · [命令及摘要](../../evidence/g4/dynamic-public-scope-runs.json)

从共享 scope 投影的来源证明及两批同 SHA 的私有结果，手工迁移十二条公式，含五条可达性公式及七条全轨迹公式。此结论限于私有上游签发、公开最终提交、单依赖及至多一次权威转换。[逐条迁移](PUBLIC_INGRESS_TRACE_TRANSFER.md#动态权威与公开最终提交)

第二轮以严格模式把推导检查预算增至 240 秒并改用 DFS。推导检查与来源饱和均完成，后续搜索在 310 秒外层时限收到 SIGTERM，结束前无引理摘要。整合模型的直接来源证明保留 `INCONCLUSIVE`。[原始输出](../../evidence/g4/dynamic-public-scope-integrated-extended.raw.log.gz)

## Guard 公开输入的单报文来源

本实验验证 `CommonGuard.message` 所核验的单个信封。网络可以收到、保存和提交任意可推导消息。模型按受保护头部固定协议标识、版本、Profile、算法、类型、签发者和登记公钥标识。签名绑定受保护头与完整 body；模型单列 scope，其余规范 body 作为不透明项。摘要绑定相同头部和 body。签发规则允许任意可提供的 body 内容，使结论不依赖签发角色已执行上游业务规则。登记可重复使用诚实密钥，网络仍无法读取秘密密钥。没有限制网络时序的全局假设，唯一的全局限制要求验签等式成立。[模型](public_guard_envelope_origin.spthy)

从实际 `CommonGuard._verify` 静态提取七组角色与类型，逐项与模型的 Guard 类型表核对。H 的 StatusQuery、X 的 Acceptance 和 Result 在签发侧单列，且未纳入 Guard 的七类对象检查。模型分别在新鲜登记密钥、允许复用密钥、允许配置内其余信封类型三种范围运行。最终严格运行的结果如下。[逐运行记录](../../evidence/g4/public-guard-envelope-origin.json)

| 公式 | 工具判定 |
| --- | --- |
| `checked_envelope_has_exact_broker_origin` | 全迹，24 步。Guard 核验的对象、角色、类型、公钥、引用及签名均来自较早的同一签发事件。 |
| `matching_guard_references_have_identical_protected_objects` | 全迹，2 步。自由散列模型下，相等引用标识相同受保护对象。 |
| `holder_types_share_one_registered_key` | 可达，13 步。同一登记 H 密钥可有三种 Guard 类型的正向见证。 |
| `executor_challenge_can_be_checked` | 可达，7 步。X 的 Challenge 核验可达。 |

投影把每个成功验签的实现步骤对应到单个核验事件。将规范 body 的 scope 之外内容编码为对应的符号项，保留同一受保护对象的结构相等。假设数字签名在符号签名等式下解释，登记键身份可信，规范字节与散列的理想化解释成立。真实签名调用仍需满足身份、权限、schema 和可信时钟的限制。该实验仅建立单报文签名来源和摘要身份。完整接受的多个报文之间的引用等式、各角色的审批意图和签发顺序仍需要整合证据。7 个真实正常接受的 46 个签名报文复跑字节级结果一致。[真实回归](../../evidence/g7/accepted-projection-matrix.json)

## 公开 Guard 的精确联接与报文来源

`PublicGuardBundle` 将公开验签事件与整包联接条件放入同一模型。逐报文验签保留原来源模型的角色、类型、密钥、签名域及受保护引用。零或一个复核用途按所给预期分支检查，目的为 `EXECUTE` 的 Authorization 及适用的 Review 必须是 `APPROVE`。IssueRequest 和 Permit 各自引用同一 Authorization 及复核集合。Permit 与 ChallengeRequest、Challenge、CommitProof 之间按真实线格式联接，检查操作、动作承诺、持有者密钥、attempt、session 和 nonce，并在六种必需报文与任选 Review 中对齐所给依赖和接收人。受保护时间等剩余字段继续参与引用承诺；时间、凭据、否决和依赖重算有各自的实现前提。[整合模型](public_guard_bundle.spthy) · [Guard 源码](../../../../../../competition/core/authorization.py#L55-L82)

整合模型的严格 Tamarin 运行完成推导检查和来源饱和，在 120 秒外层预算收到 SIGTERM，尚无引理摘要。采用联接投影避开独立验签与联接的重复搜索。初版投影在 30 秒推导预算退出；后续版本仅为联接前提添加 `no_precomp` 搜索注记，并把推导检查预算扩展至 90 秒。

### 联接投影结果的适用条件

整合迹中的每个成功验签在同一步记录 `GuardChecked`、`CheckedReference` 并写入精确 `CheckedEnvelope`。删除新增的 `CheckedReference` 观察与联接规则后，保留验签观察的迹可限制为已验证的单报文来源模型。签署规则、登记、验签前提与限制均一致，联接规则也从未产生可使网络得知新报文的输出。因此，原签名来源引理适用于每个联接所用的验签结果。

把整合验签映射为联接投影的 `ImportCheckedEnvelope`。对整合迹先取消息正规形。保留固定的公开常量，对配对及散列递归保留构造。每个其余规范原子或非投影构造项（如公钥、body 内的不透明签名）一致映射为不同的公开原子。有限迹可用网络新鲜名提供这些原子。这样投影可构造全部登记和导入所需的表示项，且不会依赖已删去的签名输出。映射对配对与自由散列项保持相等和不等，并将各处的同一受保护引用映射成同一新项。保留局部检查与两次联接的同一步观察和严格先后。两者联接规则及引理在去除搜索注记后完全一致，三条全迹公式只用这些可保留的观察与关系，故可通过人工迹映射迁移。[联接投影](public_guard_bundle_linkage.spthy) · [单报文来源记录](../../evidence/g4/public-guard-envelope-origin.json)

| 公式 | 联接投影的严格工具结果 |
| --- | --- |
| `prefix_references_were_checked` | 10 步。Authorization、IssueRequest、Permit 的精确引用均对应先前核验。 |
| `required_prefix_uses_checked_review` | 3 步。选定的 Review 先通过核验，再按同一上下文、依赖和用途中加入前缀。 |
| `bundle_uses_same_prefix_and_checked_tail` | 6 步。完整联接保留同一前缀，ChallengeRequest、Challenge、CommitProof 的引用均对应较早核验。 |

整合模型的正向路径也可手工构造。登记各角色的诚实键后，选定适用分支与共享上下文。必要时公开一份精确的 V Review，再顺次让 U 签署 Authorization、H 签署 IssueRequest、G 签署 Permit，按已知对象摘要组装后续三份报文。原样提交各签名信封，单报文验签记录供两次联接消费。该构造给出两条分支的人工可达性论证。它与投影的工具见证分别记录。全迹结论保证签发先于对应报文核验，从而先于联接；报文之间的签发先后和签发者内部审批语义仍需独立证明。

对七个真实正常包独立复核所有受保护引用、payload 引用及 46 个签名，再对照真实 Guard 返回的 `chain_refs`。共核对 61 条边，其中三例零复核各 7 条，四例一份复核各 10 条。两次运行输出逐字节一致。[真实引用核对](../../evidence/g7/guard-bundle-edges.json) · [脚本](../../implementation/guard_bundle_edges.py)

同一联接投影 SHA 的第二批严格运行专查两个存在见证，分别得到零复核 17 步、必需一份 Review 19 步的结果。投影允许从公共输入导入待联接材料，故见证的验签含义仍由整合迹构造及真实签名样本提供。五条投影引理均有原始工具摘要。[命令与日志索引](../../evidence/g4/public-guard-bundle.json)

## 从公开整包联接到现行权威下的新接受

`PublicGuardBundleAcceptance` 保留公开验签及联接规则。尾段联接同时产生一份带 H 公钥的完整包事实，后续准备将同一包绑定至新票据和摘要。H 使用登记密钥签署接受挑战，最终签名经公开信道提交。新接受需要相同包、票据、nonce 与同一线性现行权威事实，冻结 ctx、Authorization、Review、Permit、CommitProof 和依赖投影，并产生待回执观察。IssueRequest、ChallengeRequest 和 Challenge 留在核验包中，与实际 COMMIT 的选择性引用相符。[整合模型](public_guard_bundle_acceptance.spthy)

接受投影容许导入任意符合接口的公共包，并保留相同的接受规则、现行权威转换及九条原公式。它也容许以 `ZJJ-SIG-v1` 域签署任意公共内容，以覆盖公共信道上原协议的签名输出。密钥只从诚实登记规则产生。新增的被动验签观察检查该域的签名来源。它和接受签名来源公式同时在同一模型中通过，包含共用 H 密钥的情形。[接受投影](public_guard_bundle_acceptance_projection.spthy)

| 操作或性质 | 接受投影结果 |
| --- | --- |
| Wire 验签及接受签名分别来自同一域的较早输出 | 已验证，5 和 15 步 |
| 已接受完整包来自相同联接、准备和挑战；COMMIT 冻结相同投影 | 已验证，3 和 2 步 |
| 接受依赖对应更早、且尚未被取代的发布 | 已验证，18 步 |
| 撤销或不可用后禁止同一权威实例的新接受 | 各 16 步 |
| 初始零复核接受；更新后单复核接受 | 可达，13 和 15 步 |
| 旧上下文准备、发布后继版本、不同上下文联接并接受 | 可达，19 步 |

### 组合依据与边界

登记映射保留相同生成公钥与相同签名密钥。整合模型中公开的签名信封可用投影的宽松 wire 域签发步骤原样输出。其受保护头由已公开的登记参数、公钥以及类型等常量构造，完整 body 内容由该签发步骤的公共网络输入给出。逐报文 Guard 核验映射到同签名、同受保护头和 body 的被动核验观察。由此得到较早的精确 wire 签名输出。原整合模型中产生这条输出的报文类型在 Guard 类型表内，因此签发步骤只能对应同一角色的 Guard 类型签署。其他 broker 类型以及应用接受域的输出有不同签名项。

每次尾段联接映射为一次投影导入。组成包的字段可由公开报文及关联上下文恢复。原 join 新鲜名最初产生于前缀规则，在尾段之前只用于联接内部状态，因此可在投影导入时分配同一名字，并保留后续的完整包观察。接受投影的权威、准备、挑战、验签与冻结规则逐条保留，故接受侧的六条共有全迹公式可以手工迁移。此前联接投影的精确边与核验来源也适用于此模型，联接规则只增加后件，额外公开输入中的不透明项可按此前的联接迹映射处理。三条存在见证是投影工具结果；如需整合见证，可按签发次序逐份生成合法签名信封、联接、准备并提交，后继路径先保存旧候选的准备再发布新版本。

此模型一次只校对一个权威依赖，同一实例至多转换一次，接受消费其当前槽。依赖集合的独立推导、实际事务的资源与并发、回执完成和时钟窗口仍各有验收前提。准备摘要承诺模型包，实际请求摘要还覆盖提交的完整操作。模型的待回执事件表示冻结时的边界，实测另有真实 X 签回执。[CommonW 准备及接受](../../../../../../competition/core/common_w.py#L258-L335)

未加额外搜索注记的整合模型完成推导检查，在来源饱和阶段达到 135 秒外层时限。为既有联接前提追加 `no_precomp` 后，逐字节对照表明其余规则和公式保持一致。整合模型直接证明精确联接与准备对应（3 步）及冻结授权投影一致（2 步）。该次调用仅选择这两条公式，工具对其余公式显示的未完成状态表示本批未选。[两个整合批次](../../evidence/g4/public-guard-bundle-acceptance.json)

同一带注记模型随后分别严格运行当前性与持有者来源批次，以及三个存在性见证批次。两批均完成推导检查和来源饱和，分别在 130 秒及 120 秒外层预算由 SIGTERM 结束。两批都没有引理摘要，七条直接引理继续按未决记录。接受投影的十条同 SHA 证明及前述人工迹包含的证据范围独立保留。[专项命令及完整输出](../../evidence/g4/public-guard-bundle-acceptance.json)

## 两项独立变化的权威依赖

公开整包的接受后缀扩展为同一 scope 的 POLICY 和 ROLE 两项。初始化规则在读取公开报文前确定两个不同的有类型身份。每项可独立发布后继版本、撤销或进入不可用，转移原样保留另一项。两个同时有效的精确版本及引用是准备和接受的前提。准备占用当前槽，接受消费该槽，发布为新版本重开槽。范围为每项一次转换及一个并发准备槽。模型固定两项的类型与身份，尚未覆盖按动作实际计算的完整必要集合，也未把 POLICY 的上下文字段单独约束为当前发布引用。[整合模型](public_guard_paired_authority.spthy) · [公开接受投影](public_guard_paired_authority_projection.spthy)

状态投影保留初始化、发布、撤销、不可用及全部权威元组。对任一整合迹，将准备映射为 `PreparePair`，保存相同的 join 与两个版本引用。原 join 只会被准备一次：包中的依赖对固定，发布只向新版本推进，且同一版本对的准备槽只消费一次。故可在投影准备处分配同一新鲜标识。随后将实际接受映射至 `AcceptPair`，同时拷贝两条 `AuthorityAtBundleAccept` 和 `AcceptedPair`。其余签发与信道步骤删去。状态模型额外允许没有签名的抽象准备和接受，因此可用它的全迹性质约束真实的模型接受事件。它不能单独决定签名来源或真实依赖规则的正确性。

状态投影九条严格工具结果如下。

| 结果 | 步数 |
| --- | ---: |
| 接受依赖身份来自独立初始化 | 31 |
| 两项各来自仍未被取代的发布 | 1,879 |
| 撤销或不可用后禁止涉及该身份的新接受 | 各 396 |
| 初始版本对可接受 | 6 |
| 准备后只发布 POLICY 或只发布 ROLE，新包可接受 | 各 10 |
| 独立发布两项后，新包可接受 | 11 |
| ROLE 不可用后 POLICY 仍可发布 | 10 |

以上存在见证只由状态投影直接验证。用公开模型构造正向路径时，已发布的版本对可用于组装完整包，之后才签署新的接受挑战。真实 IND 的两个单独账本分别通过 POLICY→ROLE、ROLE→POLICY 的正常 C 发布及完整重签，在 COMMIT 中核对两项均为版本 2、引用匹配各自当前行，并验证了 X 回执。两次运行输出逐字节一致。具体实测 ROLE 项是 G 的签发资格；完整实现签名包还带其他必要依赖。[真实结果](../../evidence/g7/paired-policy-role-acceptance.json)

整合模型的三条直接证明在 120 秒结束。公开接受投影的全部引理运行和三条精选引理运行分别达到 120 秒和 90 秒。三次都通过推导检查和来源饱和，结束前未输出引理摘要。各次保留模型摘要、命令和 SIGTERM 状态。两项当前性与关闭性质的工具结论来自状态投影，适用于整合模型的依据为上述手工迹映射。[逐运行记录](../../evidence/g4/paired-authority.json)

## S3 的独立依赖覆盖与冻结

此前 PAY 和场景模型分别验证了静态 Permit 层的依赖投影。本轮在同一接受模型中区分权威侧的期望、公共输入的申请包、持有者对接受挑战的签名，以及接受原子步冻结的消息依赖投影。准备阶段可接收任意提交项。接受规则独立读取与同一 Profile 和操作绑定的期望，比较 Basis 依赖、消息依赖及复核用途，并在相同事件中冻结消息依赖和已准备包的引用。

PAY 的 Basis 保留业务项、H/E 凭据组及已归并来源项。消息投影另外包含 G/X/U，FLAG 或 INSUFFICIENT 还包含 V。三条 IND 路径和两个 MED 模板采用场景规则表，其中仅 IND 的 INSPECT 加入 QUALITY_REVIEW，MED 两个模板均要求 CLINICAL_REVIEW。场景 Basis 与消息依赖采用同一投影。模型中的项表示已规范化的依赖组，使用符号项等式核对。PAY 的风险结果、已认证来源闭包及场景可执行路径都是上游输入。

Tamarin 1.12.0 严格运行验证四条全轨迹引理，包括冻结投影与独立推导的一致性、同一准备包、PAY 复核用途及场景复核用途。八条正常可达见证覆盖三种 PAY 风险结果、三条 IND 路径和两个 MED 模板。申请包的报文引用是抽象输入。模型省略逐报文实际验签与复核签名、动态权威、时钟、提交资源及具体规范编码，故目前是 S3 的组成证据。七组真实正常接受回归复跑得到此前完全相同的 JSON，独立核对 Basis、签名消息声明和冻结投影。MED 两个模板的符号见证只有默认模板获得该矩阵的真实接受证据。现有 PAY 合法来源依赖用例也通过，其范围为适配器推导。[模型](acceptance_dependency_coverage.spthy) · [运行记录](../../evidence/g4/acceptance-dependency-coverage.json)

## PAY 认证来源的重叠依赖

对来源声明与固定角色依赖的交集建立模型。E 与 G 的 KEY 身份及当前行由可信初始化分别确定。来源签名绑定四种规范化声明形状之一，发布保存受保护内容引用。投影核对来源签名、该引用及两项的精确行值，再导出 Basis 和消息依赖。模型验证两项全轨迹性质及双边可达见证。初稿的工具诊断为未绑定的 let 变量和无守卫量词，修订后严格运行通过。[模型](pay_source_overlap.spthy) · [证明记录](../../evidence/g4/pay-source-overlap.json)

实现路径会在现行授权快照中校验来源声明，按命名空间和键归并。对正常 PAY 的 CLEAR、FLAG、INSUFFICIENT 各执行四种有效 ORDER 发布，来源声明分别为空、E、G、E 和 G。发布前后逐项比较非 ORDER 行。E 的 KEY 已在原 Basis 与消息依赖中，G 的 KEY 已在消息依赖中。包含 G 的六个样本均在 Basis 新增精确的 G KEY 行。12 个样本的消息投影均无非 ORDER 行变化，复核用途保持一致。核对独立投影、所有角色签名、最终 Guard、COMMIT 和 X 回执。ORDER 自身的合法发布会变更其版本与引用，报告中的去重结论单独观察其余行。[适配器](../../../../../../competition/profiles/authorization_pay.py#L118-L147) · [真实回归](../../evidence/g7/pay-source-projection-acceptance.json)

模型只覆盖两个指定的静态 KEY 坐标，省略嵌套来源、动态 KEY 状态、来源时窗和完整接受。真实样本覆盖诚实来源发布、正常重签和新接受。完整 S3 仍未闭合。

## PAY 来源队列的可达集合与计数边界

检查面对的是已由 E 签名且经校验的来源清单。适配器读取该清单的每个权威坐标，要求精确版本与引用。当前行若携带来源信封，只有它与根信封整体相等才允许继续。此时追加的仍是原始清单。归纳得出队列中每个元素始终来自根清单。若队列正常清空，原始项均已弹出，成功输出恰好覆盖原清单按坐标归并后的集合。冲突、失效及不同嵌套信封的拒绝由实现条件另行处理。[实现](../../../../../../competition/profiles/authorization_pay.py#L118-L145)

在坐标互异、每条都匹配当前行、所有允许的嵌套都重放根清单的抽象下，设原始大小为 N、上限为 L。若 N 小于 L，每个坐标至多触发一次重放，队列有限且可清空。若 N 大于 L，处理完 L 个坐标时仍有未访问项。若 N 等于 L 且无重放，处理最后一项后队列清空。若 N 等于 L 且存在重放，首次重放发生在原始队列清空之前时，LIFO 保留原始队列的剩余项，直到重放副本访问全部坐标。首次重放发生在最后一项时，也会留下待处理副本。上限在去重前检查，因此这两种重放路径均停止。抽象运行独立比较该判定与队列执行，覆盖 4,599 个小规模组合及 66 个边界组合。嵌套重放的抽象路径只说明队列语义，尚无对应的可达签名 ORDER 实例。

真实正例分别由 C 发布 63、64 个辅助 BEHAVIOR 记录，E 签署这些精确坐标及版本，随后运行正常 PAY CLEAR 组装和接受。独立推导、六份签名声明、最终 Guard 和 COMMIT 匹配，X 回执验证通过。两例冻结 78、79 项，说明 64 项检查作用于来源队列。未对高于上限的真实事务端点运行测试。全 S3 状态继续为未决。[复验脚本](../../implementation/pay_source_worklist_boundary.py) · [机器结果](../../evidence/g7/pay-source-worklist-boundary.json)

## 同一嵌套来源的记录引用

针对上一批抽象队列结果，重新检查哪些现行行可携带来源信封。静态审计交叉读取 legacy 允许的命名空间、PAY 适配器的行类型映射及实际载入的 PAY 模式。交集中的 KEY、ROLE、TASK、EXPERIENCE 的 value 为闭合对象，BEHAVIOR 在适配器另有精确字段检查。只有 ORDER 的 PAY_EVIDENCE value 可携带 `source_envelope`。legacy CONFIG 在该映射中缺少对应类型。审计读取代码与模式，不修改生产输入。[审计脚本](../../implementation/pay_nested_source_schema_audit.py) · [类型结果](../../evidence/g4/pay-nested-source-schema.json)

设 D 是根信封中的某一个 ORDER 条目，r 是其声明引用。通过适配器的精确行校验要求 `r = rec_ref(ORDER)`。若又通过 `nested == root`，ORDER 的完整 value 中就包含根信封，而该信封已包含引用 r。Tamarin 把记录引用建模为自由散列构造子，保留选中条目及嵌套信封的位置，令其余字段任意。两个等式要求 r 等于以 r 为真子项的有限项。该模型验证匹配的嵌套事件不可达，同时找到平坦引用检查的可达见证。证明不依赖控制发布或来源签名的细节，因为任意候选均可进入投影。初稿的否定公式不符合守卫语法，修订为否定存在后通过严格检查。[模型](pay_nested_source_reference.spthy) · [运行记录](../../evidence/g4/pay-nested-source-reference.json)

此结果把上一批抽象重放路径的适用范围进一步限定为队列模型。对相同序列化和 SHA-256 的具体实现，等式是一个自引用的散列固定点约束。自由项的不可达性未证明具体散列不存在固定点，普通抗碰撞本身也不足以推出固定点不存在。模型与真实 63、64 项平坦来源正例相容。动态授权和完整 S3 状态继续为未决。[计算引用](../../../../../../competition/support/wire.py#L95-L98) · [真实边界结果](../../evidence/g7/pay-source-worklist-boundary.json)

## PAY 平坦来源依赖更新与重新接受

在一条平坦来源依赖与一个 ORDER 的符号模型中，C 可先更新权威行，再独立发布更新后由 E 签署的来源信封。接受规则比较准确的当前行和当前 ORDER 受保护引用，再冻结从权威输入得出的两个投影。每个依赖版本最多一次来源发布的模型验证了全轨迹当前性与冻结一致性（7 步）。正向见证明确要求初次来源发布、旧票据准备、权威更新、新来源发布和不同票据接受（30 步）。初轮见证仅要求旧票据准备，已保留。允许对同版本反复发布来源的另一个模型完成良构检查及来源饱和，但搜索在 115.52 秒后人工终止，未得到引理摘要。该模型仍为未决。[分阶段模型](pay_source_dynamic_phased.spthy) · [全部运行记录](../../evidence/g4/pay-source-dynamic.json)

对真实 PAY 的三个风险分支分别由 C 发布辅助 BEHAVIOR 行，E 将它列入 ORDER 的来源声明。该行仅由来源声明引入，与操作主体的原生 BEHAVIOR 行不同。正常准备完成后，C 在原坐标发布版本 2。提交旧票据得到预期的 `STALE`，业务行和 nonce 未变化。E 更新来源声明并由 C 发布新的 ORDER 后，完整重签、新票据接受、最终 Guard、COMMIT 和 X 回执均通过。比较两次推导的精确集合，排除正常更新的 ORDER 行后，两类投影都只替换该辅助行的版本和引用。三个复核用途保持各自原值。[真实回归](../../evidence/g7/pay-source-dynamic-acceptance.json)

模型只展开来源认证与单行版本变化，保留了对完整角色签名链、接受挑战、风险和时钟的抽象。真实用例覆盖指定辅助行、一次更新及顺序执行。完整 S3、S4 仍未决。

## 同一依赖版本的 ORDER 反复发布

将先前未决整合模型中的 ORDER 上架槽和来源依赖行投影为状态模型。两个状态各有独立的权威更新，ORDER 可反复发布，辅助依赖最多更新一次。Tamarin 验证接受使用尚未被替代的 ORDER（26 步），并同时使用现行依赖（7 步）。在同一个依赖版本下，先准备首个来源版本、再连续发布两次并接受第三个版本的路径可达（17 步）。初轮模型未把新鲜依赖坐标和版本暴露到公网上，存在性引理不可达。修订按原模型公开必要元组，并将投影的准备重新对齐到原有公共输入，最终接受仍核对来源发布元组及两个当前槽。初轮模型与运行输出已保留。[状态模型](pay_source_republication_state.spthy) · [逐引理运行记录](../../evidence/g4/pay-source-republication.json)

在原模型到状态投影的人工迹映射中，每个确实发布的 ORDER 引用映射为该次发布的新鲜 edition。原引用含有本次来源的新鲜 edition，自由散列下同一 ORDER 的不同发布引用互异。该引用在发布前含尚未公开的本次新鲜 edition，因此可在同一发布步骤公开对应投影标识。其他准备输入可以保留同一等值关系并将无对应发布的引用映射为不同公开名称。准备仍是对公共输入发票据；若发生接受，原 OrderSlot 精确匹配该次发布。原发布对依赖槽的读取映射为投影中对依赖槽不作修改的步骤。原接受消耗两条精确当前事实，投影保留相同步骤。签名和冻结字段的符号对应仍由原规则定义。本轮的新自动证明只覆盖两个状态当前性性质，映射为人工论证。原整合模型的联合引理仍无完成的工具结果。

真实回归覆盖三个 PAY 风险分支。E 在权威依赖不变的情况下签发三版来源，C 依次发布 ORDER 版本 2、3、4。版本 2 准备的旧票据返回 `ASSESSMENT_MISMATCH`，业务行及 nonce 保持原值。依据版本 4 重签后完成真实接受，独立核对 COMMIT 中的新 ORDER、其他依赖原值及签回执。结果区分了来源行的当前性与来源信封所属 ORDER 的当前性。[回归数据](../../evidence/g7/pay-source-republication-acceptance.json)

## 反复发布的直接签名与冻结证明

对前一版未决的整合模型，保留权威更新、反复 ORDER 发布、来源签名、公共准备和接受规则的全部前件及状态后件。仅标注三项接受前件的预计算策略，并在上架步骤记录被替换的旧引用。移除注记、被动观察与新增引理后，原模型逐字节一致。Tamarin 直接验证接受的票据来自相同准备、同一步冻结相同投影（3 步），以及接受的精确签名来源曾发布且其 ORDER 引用在接受前未被替换（25 步）。模型仍允许同一依赖版本反复发布。[整合模型](pay_source_republication_integrated.spthy) · [逐引理记录](../../evidence/g4/pay-source-republication-integrated.json)

这一结果将 ORDER 当前性从上轮状态投影的人工迁移提升为带签名与冻结的模型内自动证明。它适用于一个 ORDER 和一个来源依赖的抽象。原模型省略完整角色签发链、实际事务、时钟与其余 PAY 业务依赖。

第三次发布后的整合路径也可手工构造。初始化后发布首份签名，公共输出提供准备所需的 edition、ORDER 引用和依赖元组，基础值已由初始化公开。两次相同依赖下的发布逐次替换 ORDER 槽而保留依赖行。用第三份来源构造对应的新票据，并原样递交公开签名；此时该版本仍在 ORDER 槽中，两项投影按接受规则构造。注意该项是手工可达性论证，工具状态单列。

整合模型的全部引理批次在 55 秒终止。第三次发布的存在性专项 DFS 与 BFS 分别在 45 秒和 35 秒终止。三次搜索均未输出引理摘要。已验证的两条全轨迹结论来自精选批次，其余直接引理保留未决。

## 已签 PAY 来源的不可读与恢复

在单平坦依赖的分阶段签名模型中加入两条独立可读状态，分别代表 ORDER 及其声明的辅助依赖。每条状态可经历一次不可读和恢复。新接受需要两条都可读，并仍检查来源签名、当前 ORDER 引用及辅助行的准确版本和引用。暂时不可读不消耗准备票据，也不推进权威版本。Tamarin 证明任何不可读事件后的同 scope 接受都要求此前有该对象的恢复（23 步），并得到原票据在单行恢复（24 步）和两行先后恢复（26 步）后成功接受的见证。初版单状态与最终双状态的运行均保留。[模型](pay_source_availability.spthy) · [逐引理证明和运行](../../evidence/g4/pay-source-availability.json)

对真实 CLEAR、FLAG、INSUFFICIENT 各复验两次独立故障，分别暂时移除有签出版记录的 ORDER 行或仅由来源声明引入的辅助 BEHAVIOR 行。两类故障均发生于正常准备后，第一次接受返回 `STATE_UNAVAILABLE`，九张业务表及 ACCEPT nonce 保持原状态。恢复相同原行后提交完全相同的票据和持有者证明，nonce 只在成功时消费；最终 Guard、COMMIT 独立依赖投影和 X 回执核验一致，且无工具派发。六例均按预期完成。[复验结果](../../evidence/g7/pay-source-recovery-acceptance.json)

模型的恢复表示可读性变化。实测恢复相同签名行，未覆盖不可读期间的版本替换、过期、并发及重复故障。真实试验每次只移除一行，两行同时不可读的见证属于模型。完整 S5 需要结合时钟、全部资格、否决覆盖与事务分支，仍为未决。

## PAY 来源不可读期间换版

在已有双读取状态模型中增加 C 在辅助行不可读时推进其版本的转换。该转换保留 W 的不可读状态，并记录旧版本被替代。随后恢复仅重新开放读取。模型对旧版本验证全轨迹排除（114 步），找到旧票据准备、不可读、换版、恢复、新来源发布和不同票据接受的见证（38 步）。此前三条关于不可读边界及原行恢复的公式在同一个扩展模型中也验证通过（119、24、26 步）。[模型](pay_source_replacement_during_outage.spthy) · [运行记录](../../evidence/g4/pay-source-outage-replacement.json)

真实回归在 W 的读取入口对指定辅助 BEHAVIOR 行注入故障，同时保留 C 的正常签名发布。三个风险分支均用同一票据和持有者证明尝试三次。C 发布前、后但仍不可读的两次返回 `STATE_UNAVAILABLE`，读取恢复后的尝试返回 `STALE`。三次拒绝均保留全部业务行和该 nonce。随后由 E 重签来源，C 发布 ORDER，正常重签整包并新接受，独立核对签名依赖、COMMIT 新版本与签回执。[真实用例](../../evidence/g7/pay-source-outage-replacement.json)

模型覆盖一个可变化的源依赖及有限可读状态，实测通过本地读取故障钩子隔离 W 路径，未模拟分布式副本、时钟及任意并发。完整 S3–S5 保持未决。
