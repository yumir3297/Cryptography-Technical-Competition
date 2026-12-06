# G7 实现对应与覆盖矩阵

冻结实现为 `57ce184544a5e4f721bf6c716ad99826da548012`。W 在 prepare 阶段检查真实签名链及当前提交绑定，在新接受阶段于共享 SQLite 事务中再次核验并冻结 COMMIT。对应关系见[字段与判定点](../GRAPH_PREDICATES.md)及[事务边界](../formal/tla/SOURCE_BOUNDARIES.md)。

## 三条正向历史

| TLC 可达历史 | CommonW 对应 | 证据缺口 |
| --- | --- | --- |
| `PolicyThenAccept`：发布、准备、接受 | C 发布当前视图，fixture 重新签发合法链，W prepare/accept 冻结当前依赖。第二个独立 corpus 实际提交，COMMIT 的 21 条依赖与权威当前视图一致。 | 更新为 U 的 ROLE，而模型更新 POLICY。实际历史另有重新签发步骤。 |
| `AcceptThenPolicy`：准备、接受、发布 | 第一个 corpus 先提交，再由 C 合法发布 U 的 ROLE，revision 由 1 升至 2，既有冻结记录保持完全相等。 | 对应发布/接受时序及冻结边界，POLICY 专属行为仍待验证。 |
| `TwoAcceptsAcrossPolicy`：同一个依赖在两次接受间更新 | 同一 IND 账本和同一 POLICY 键下，两个不同单位的操作先后提交，分别冻结 revision 1、2 及精确引用。第二次提交后首条冻结记录内容一致。 | 实测还包含单位登记、TASK 发布和重新签发。此路径为串行观测。 |

前两条来自[ROLE 正向夹具](../evidence/g5-common-w-positive-schedules.json)，第三条见[共享 POLICY 正向夹具](../evidence/g5-shared-policy-positive.json)及[抽象见证](../evidence/g5-witness-TwoAcceptsAcrossPolicy.log)。这些记录中的工具执行调用数均为零。

## 既有回归能力矩阵

| 类别 | 源码判定及已报告回归 | 尚缺证据 |
| --- | --- | --- |
| 跨对象关系 | `authorization.py` 核验完整动作、主体、scope、用途及审批/许可/挑战的精确引用；37 项基线含三 Profile 正常链、payload 绑定、主体及 broker/core scope 和用途断言。 | 跨 Task 及同用途有效引用的差分覆盖仍待建立。 |
| 依赖覆盖 | `authorization.py` 比较签名声明与派生集合；基线有必需依赖及复核完整性断言。 | 额外、冲突和不可用依赖仍需独立的预期及持久化状态证据。 |
| 动态版本 | `trusted_state.py` 校验权威记录及精确版本/引用；基线含来源修订及角色撤销再授予；正向夹具有 ROLE 更新后新签链成功。 | Task/Policy 版本转换和同 revision 不同 ref 的适用性未穷尽。 |
| 竞争 | `common_w.py` 将重验、接受和写入放入一个事务；基线有同 intent 一次接受和共享资源竞争。两项另行记录的 renewal 测试检查当前提交替换与接受竞争，以及接受后冻结。 | 当前提交替换与 C 权威发布是两条路径。缺少共享 POLICY 更新前后两种确定排序的实测和重复样本。 |
| 未知与否决 | `trusted_state.py` 核验否决覆盖；基线有已发布 DENY、缺失覆盖和后续批准场景。 | 权威来源不可用及时间不确定缺少统一的 F/U 与业务状态记录。 |
| 接受证据 | `common_w.py` 写入冻结 COMMIT，`common_receipt.py` 签署回执；五项专项记录覆盖三 Profile 真实接受和 outbox、模拟执行/结算、丢 ACK 查询、提交后崩溃恢复，以及跨进程回执签名。 | 各拒绝场景的无新增接受、预留、意图和 dispatch/attempt 证据缺少统一快照。 |

现有命令及运行范围见[复验说明](../REPRODUCE.md)、[37 项基线摘要](../evidence/baseline-unittest-summary.txt)、[两项竞争与恢复记录](../evidence/g5-existing-renewal-race.log)及[五项生命周期记录](../evidence/g7/normal-recovery.log)。上述映射复核了既有源码和日志。独立冻结实验已在下文补充，覆盖全矩阵的逐案差分及外部复验仍缺证据，G7 保持 `PARTIAL`。

## 普通故障边界复跑

纠正首次调用的测试类名后，三项用例均通过。延迟最终时间检查产生 `CLOCK_UNKNOWN` 且新增接受数为零。恢复查询未得到结果时，资源及占用见证未变，模拟效果数和结算数为零。区间跨越失效时间与已明确过期在时钟层返回不同判定。这些是分属接受、恢复和时钟层的既有断言，尚未汇成完整的逐案差分账本。[初次调用日志](../evidence/g7/operational-unknown-initial.log) · [修正后日志](../evidence/g7/operational-unknown.log)

## 权威发布顺序的重复观测

复用 G5 合法夹具串行运行 10 次，每次建立两个独立临时语料。两个发布顺序各运行 10 次，全部提交，冻结或当前版本断言均通过，工具效果调用为零。每次输出保存在 JSON Lines，发布引用是临时合成记录的摘要。两个顺序由夹具明确依次执行；该记录仍不表明两个事务曾同时竞争，也未覆盖同账本共享 POLICY 的双接受历史。[20 条样本](../evidence/g7/authority-schedule-pairs.jsonl)

## 新增正常冻结差分实验

PAY、IND、MED 各在一份种子语料中执行正常接受与一次用新 ticket 认证的原请求重试。预期上下文和引用在接受前从签发对象和 Action 构造，冻结结果在之后从权威账本读取。预期部分未调用 CommonGuard，规范哈希与编码函数和应用共用。依赖预期使用种子链声明并对照签名 Permit，因此验证的是接受时冻结与签发内容一致，无法独立验证业务依赖的推导完整性。

三 Profile 的实际 COMMIT 均保留匹配上下文、Action、复核及授权/许可/证明引用和依赖快照（PAY 17 项，IND/MED 各 21 项）。Acceptance 指向原 COMMIT。重试后两对象内容及逻辑状态保持相等，每个 Profile 为一条接受、一条 outbox、零 attempt、零效果。回执签名的独立进程测试另见正常回归日志。该新增实验只有正向样本，完整逐案负例及外部复验仍未验收。[结果 JSON](../evidence/g7/normal-freeze-oracle.json)

## PAY 权威依赖的独立预期

另行执行正常 PAY CLEAR、FLAG、INSUFFICIENT。参考规格从 Action、适用任务、签发 Assessment 所固定的 cutoff、登记角色和通过身份校验的当前权威行中重算预期。它独立选择截止时点前且符合相似度规则的历史记录，得出复核用途与需要纳入的资格，再解析种子来源的现行依赖。该参考计算未调用应用 guard、应用依赖派生函数或以输入的依赖列表作预期。它与真实实现共用规范编码、权威行读取和语料，测试未验证这些共用层的独立正确性。

| PAY 模式 | 独立预期复核 | 预期 / 已签 Permit / COMMIT 依赖项 | 实际结果 |
| --- | --- | --- | --- |
| CLEAR | 无 | 15 / 15 / 15 | COMMITTED |
| FLAG | ANOMALY | 17 / 17 / 17 | COMMITTED |
| INSUFFICIENT | LOW_EVIDENCE | 17 / 17 / 17 | COMMITTED |

三份签名 Permit 均核验，三个精确规范集合与实际复核用途均相等，且无工具效果。结论覆盖三个既有正常 PAY 语料。[结果 JSON](../evidence/g7/pay-dependency-oracle.json)

## IND 与 MED 权威依赖的独立预期

参考计算从动作、适用任务、场景单位或就诊记录、行为、登记资格和权威现行行推导依赖。复核用途依据 IND 的 NORMAL 或 INSPECT 路由和 MED 的临床复核要求。每案均校验真实签名 Permit，并将预期集合分别与 Permit 和 COMMIT 对照。

| 样例 | 预期复核 | 预期 / 已签 Permit / COMMIT 依赖项 | 实际结果 |
| --- | --- | --- | --- |
| IND NORMAL | 无 | 18 / 18 / 18 | COMMITTED |
| IND INSPECT | QUALITY_REVIEW | 21 / 21 / 21 | COMMITTED |
| MED | CLINICAL_REVIEW | 21 / 21 / 21 | COMMITTED |

三案的精确集合及复核用途均匹配，工具效果计数均为零。该证据覆盖所选正常语料，异常权威状态和完整测试矩阵仍待验证。[结果 JSON](../evidence/g7/scene-dependency-oracle.json)

## 应用请求边界的重新准备

`RequestBoundW` 在 prepare 和 accept 时检查当前应用提交。请求存储的 `SHORT_FIELDS` 只有 ChallengeRequest、Challenge 与 CommitProof。已冻结请求的替换要求其他字段全部相等，其中包括 Basis、Authorization、IssueRequest、Permit 及其权威依赖。该入口能更新同一操作的短链。政策变化所需的长链重新签发要经过新请求分配。这个源码约束是 G5 同操作重新准备模型与生产应用路径映射时的一项边界。[请求存储](../../../../../competition/application/request_store.py) · [请求绑定入口](../../../../../competition/application/request_bound_w.py)

使用冻结版本的真实测试夹具复跑了两个既有用例。短链过期后，经重新签发可以用原 Permit 提交。已接受操作走正式重试入口时仍返回原冻结回执核心。这两个用例均通过。[既有续签与恢复测试日志](../evidence/g7/request-bound-renewal-baseline.log)

新增两条在独立临时账本中的正向路径。使用现有签名 broker、`TrustedActionResolver`、可信编排入口和 `RequestBoundW`。

| 路径 | 运行结果 |
| --- | --- |
| 同操作短链续签 | 提交版本由 1 变为 2，保留全部非短链字段和原操作标识。替换前已有准备 ticket，替换后取得不同的 ticket。最终一次接受，零效果。 |
| POLICY 与 TASK 更新后分配新操作 | 先准备旧操作，再通过 C 发布 POLICY 版本 2 和绑定该 POLICY 的 TASK 版本 2。为同一业务单元按新请求分配不同操作标识。新操作一次接受，COMMIT 绑定真实 POLICY 和 TASK 版本与引用。旧请求保持冻结，工具调用、attempt 及结算均为零。 |

这两条独立路径分别覆盖应用支持的短链替换及权威更新后从新请求重新签发。前者保留原长期授权，后者使用不同的操作标识。G5 模型中同标识且替换长期授权的抽象路径仍缺生产等价见证。同时竞争和跨场景矩阵仍待验证。实验初稿报告两项夹具障碍，修订后两案均通过。[复验命令](../REPRODUCE.md) · [最终结果](../evidence/g7/request-bound-reprepare.json) · [初稿结果](../evidence/g7/request-bound-reprepare-initial.json)

## 七条正常路径的依赖投影与冻结对照

覆盖 PAY 三个风险模式、IND 三条路线和 MED 默认模板。每个用例在单独的临时账本中由现有种子与签名代理生成完整授权链。接受前从已认证的权威行求期望投影。PAY 单独构建 Basis 投影，把非资格业务记录、H/E 资格和已解析来源依赖纳入。消息投影另加其他签发者的适用资格。IND/MED 沿用场景的独立期望，两种投影相同。预期函数不调用被测 Guard 或 `derive`，复用规范编码、签名校验和经认证的权威状态读取。

七次真实接受全部通过。逐份验签并核对 46 份链上报文，另核对每份签名回执与其 COMMIT 内容摘要一致。COMMIT 的上下文与审批、授权、Permit 和 CommitProof 引用均匹配独立计算结果。各样本新增一条接受和一条 outbox，领取和外部效果均为零。PAY 的 Basis 为 9 项，报文和 COMMIT 分别为 15、17、17 项。IND 的 RELEASE、QUARANTINE 为 18 项，INSPECT 和 MED 默认模板为 21 项。

本批增加 IND 的 QUARANTINE 以及对每条样本的 Basis、全链签名和回执检查。样本为正常路径，未覆盖任务书各类拒绝、未知条件或 MED 的其他模板。公开结果只保留用例、计数和逐项判定，省去随机对象引用和签名内容。[脚本](accepted_projection_matrix.py) · [实测结果](../evidence/g7/accepted-projection-matrix.json)

## 准备后权威信息不可用与恢复

每个 Profile 用完整的合法签名链准备票据和接受挑战，然后在独立临时账本模拟三种故障。第一种暂时移除该操作的否决覆盖行。第二种暂时移除 PAY ORDER 或 IND/MED EVIDENCE 的当前行。第三种沿用现有时钟回归的故障注入方式，在事务内第二次 Guard 核验后延迟，触发正常的时钟样本年龄检查。两类缺失行均从同一账本恢复原字节，模拟短暂不可读。没有生成替代授权记录。

九个样本分别返回预计的 `DENY_COVERAGE_UNKNOWN`、`STATE_UNAVAILABLE` 与 `CLOCK_UNKNOWN`。对照失败前、失败后和恢复后新接受前的九张已接受业务表，包括接受序列、操作、意图、已消费引用、业务可变状态、资源、预留、flight 和 outbox，行集合均保持相等。首次接受 nonce 的消费回滚。恢复后用同一准备票据和新的接受挑战，九个正常控制均提交，各增一条接受和一条 outbox，无领取或外部效果。

这是本地故障注入，覆盖三种选择的未知来源及恢复行为。否决事实存在、信任域远程故障和全部未知原因仍需各自的直接证据。[脚本](acceptance_unknown_matrix.py) · [九组结果](../evidence/g7/acceptance-unknown-matrix.json)

## 已知否决与后续批准

对 PAY、IND、MED 各运行独立正常控制、U 的 EXECUTE 否决及 V 的适用复核用途否决。所有操作先通过现有签名流程与准备入口。使用正常签名代理和发布入口为同一操作依次发布 DENY 与 APPROVE。分别在发布 DENY 后、发布 APPROVE 后用新的持有者接受挑战尝试接受。通过登记公钥独立验签，核对两条发布日志的上下文、用途、判定、精确引用和顺序。

三条正常控制均提交。六个已知否决样本在后续批准前后共十二次返回 `REVIEW_DENY`，区分于缺失否决覆盖的 `DENY_COVERAGE_UNKNOWN`。每次拒绝前后对照九张业务表及 nonce，验证无新增业务接受或消费。六个否决账本的接受、outbox、领取和外部效果计数均为零。结论适用于该操作和 Basis 的完整否决覆盖，未涉及新 Basis 的重新授权或其他发布生命周期。[脚本](acceptance_deny_matrix.py) · [结果](../evidence/g7/acceptance-deny-matrix.json)

## 两种确定写入顺序的十次独立复跑

沿用 G5 的真实 CommonW 与 C 发布夹具。每种顺序各建立十个独立 IND 测试账本。两个调用使用真实写事务，以事务入口同步信号确定写入先后。每次比较事务进入顺序、共享发布与提交日志、冻结 POLICY 引用和外部效果计数。

- 接受先行的十次均提交，冻结第 1 版 POLICY，随后发布第 2 版。每账本一条接受和一条 outbox。
- 发布先行的十次均返回 `STALE`。无该候选的 W_COMMIT、接受或 outbox。
- 二十次均未领取或触发外部效果。

模型与实现按下列边界对应。抽象反例和合法见证分别记录。

| 模型轨迹 | 实现对应与判定 |
| --- | --- |
| TLC 分离检查与提交，省略复查时允许旧版本接受 | 抽象造成。真实 CommonW 在接受写事务中复查，合法发布先行的十个样本均拒绝旧候选。[抽象轨迹](../evidence/g5-check-commit-Unchecked.raw.log.gz) · [实测](../evidence/g7/policy-acceptance-concurrency-20.json) |
| Tamarin 动态单依赖准备后状态不可用，禁止新接受 | 语义可映射并有回归。真实三个 Profile 的必要来源暂时缺失均返回 `STATE_UNAVAILABLE` 并回滚。符号模型是一条权威依赖，实测触发在实际来源读取。[模型引理](../evidence/g4/protected-chain-current-authority-prefix.log) · [实测](../evidence/g7/acceptance-unknown-matrix.json) |
| TLC 回执失败后可恢复并保持冻结记录 | 局部语义可映射。实际进程提交后退出，恢复的回执仍绑定原冻结记录。重复领取的真实竞争另有同一 attempt 证据，两种实测来自独立用例。[回执与领取轨迹](../evidence/g5-lifecycle-ReceiptRecovery.raw.log.gz) · [实现测试](../evidence/g5-lifecycle-implementation.raw.log.gz) |

## 同一 ROLE 的撤销、再授予及重新签发

三个 Profile 分别使用原链准备票据。经 C 真实签名发布，将同一 G 角色记录从第 1 版有效推进至第 2 版撤销，再至第 3 版有效。两个变化各用新的接受挑战检验旧票据，随后为同一业务输入的新操作重新派生并签发。检查三条权威发布日志中的版本、活动标记、独立记录引用及当前行，并核对新 Permit 与冻结 COMMIT 的依赖引用。

撤销后的三组旧票据均返回 `REVOKED`。再授予后 PAY 返回 `DEP_CONFLICT`，IND 和 MED 返回 `BASIS_BINDING`，与资格是否进入 Basis 投影一致。六次拒绝均回滚业务状态及接受 nonce。新签发的三组各提交一次，冻结同一第 3 版资格，每账本仅一条接受和一条 outbox，未领取或触发外部效果。

本组覆盖角色资格更新，密钥撤销墓碑、其他角色和更多状态组合有不同的规则及边界。[脚本](role_regrant_acceptance.py) · [结果](../evidence/g7/role-regrant-acceptance.json)

## 合法来源发布与重新签发

三个 Profile 各先为原签名链准备票据。在独立临时账本中，由合法 E 测试密钥签署同一来源对象的第 2 个版本，经正常 C 签名发布入口写入。PAY 更新 ORDER 的签名来源，IND 与 MED 更新 EVIDENCE 及对应场景的来源引用，MED 的新动作还带新的记录引用。旧票据仍使用完整原链。为新来源版本重新派生时使用新操作和新签名链。

PAY 和 IND 的旧链返回 `ASSESSMENT_MISMATCH`，MED 返回 `BINDING`，均回滚业务状态及 nonce。新链三组均实际接受。Basis 精确引用新的来源记录，冻结的 COMMIT 上下文认证该 Basis。每个账本只新增一条接受和一条 outbox，未产生领取或外部效果。此验证覆盖选定来源及配套发布，新旧版本保留原业务路线与用途，完整跨任务和跨范围矩阵仍需独立证据。[脚本](source_revision_acceptance.py) · [结果](../evidence/g7/source-revision-acceptance.json)

## 同账本三版本生命周期回归

在同一临时 IND CommonW 账本为三个不同 unit 和 task 正常签发，使用 C 的签名发布入口依次沿同一 POLICY key 推进版本 1、2、3。每次提交时核对全部 `checked_deps` 与当时当前行一致，并独立核对冻结 POLICY 的 key、版本。第一项在第二项的 EVIDENCE 行暂不可读时正常取得领取。第二项已取得签回执，故障期间授权审计返回原冻结对象，新领取返回 `STATE_UNAVAILABLE`，九张业务表和领取 nonce 的消费状态均不变。恢复 EVIDENCE 后完成首次领取。

第三项在本地模拟 X 签署超时时完成提交，回执保持 PENDING。恢复实际签署后得到 SIGNED 回执并成功首次领取。最后对三个操作分别重新授权领取和审计，三个重试分别复用各自 attempt，三个历史 COMMIT 保持原值，三个 X 回执均验签并绑定对应冻结引用。三次独立运行的规范 JSON 字节一致，账本有三条提交、outbox 和 attempt，工具执行、查询、结算计数均为零。[脚本](three_policy_lifecycles.py) · [结果](../evidence/g7/three-policy-lifecycles.json)

这是三版本模型见证的实现对应。模型的 POLICY 0–2 映射到实际版本 1–3，模型的共享 EVIDENCE 状态映射到本实验另一操作的特定源行不可读。真实步骤额外使用不同业务 unit、task、角色资格、可信时间、授权审计及签名回执。所测流程是串行调度，结论限于该 IND 账本和故障窗口。[模型见证](../formal/tla/README.md#三版本的联合生命周期见证)

## 从同一 Guard 报文包到冻结 COMMIT

七个正常样本先独立核对 46 个信封的签名及 61 条精确引用，再经真实准备和新接受核对同一请求摘要、最后一次 Guard 的 `chain_refs`、冻结报文、`checked_deps`、COMMIT 的选择性引用以及 X 签回执对 COMMIT 摘要的绑定。七组分别只产生一次提交与待领取 outbox，未调用工具。两次独立运行输出逐字节一致。另在同一 IND 账本的 POLICY 1、2、3 三个接受上，将每次冻结报文和最终 Guard 引用与实际申请作等值核对，原三版本结果逐字节一致。[七组线报文结果](../evidence/g7/guard-bundle-acceptance.json) · [三版本记录](../evidence/g7/three-policy-lifecycles.json)

## POLICY 和 G ROLE 双发布

两组正常回归从独立 IND 账本开始，分别由 C 先发布 POLICY 再发布 G ROLE，或先更新 ROLE 再发布 POLICY。每组以最终状态组装全签名链。真实接受后核对所有当前依赖及精确报文引用，独立检查两项身份、版本和权威引用，并执行签回执的授权历史审计。各自只有一次新提交与待领取 outbox。两个顺序分别重复，规范输出一致。[运行结果](../evidence/g7/paired-policy-role-acceptance.json)
