# 原子接受的有限状态抽象

`Small.cfg` 固定 2 个候选、2 个上下文、3 个依赖键、每键版本标签 0 和 1，以及 `nextSeq < 6` 状态约束。两候选共享 POLICY，分别还要求 TASK、EVIDENCE。模型根据发布日志重建接受之前的依赖版本，并从独立的撤销与恢复事件重建可用性。每个接受见证与相同序列位置的接受事件核对。

TLC 2.19 完成模型检查，退出 0。报告生成 400,593 状态、44,409 个不同状态、队列剩余 0，完整搜索深度 6。资源参数为 2 workers、4 GiB Java heap、seed 1、fingerprint 0。模型 SHA-256 为 `765dccf2ec9ebb2c6f1ff13b3f4ac6cfec65682e323f86bd80815c73abbbe96e`，配置 SHA-256 为 `fd084780b1bc69fc01ba8197ec34913192591296fb9236fca060540af9b8d630`。

模型只处理固定上下文、发布与接受的序列、可用性和冻结版本见证。版本标签可重复切换，未建模真实记录的单调 revision、ref 和 active。签发、prepare、claim、重试、规则更新、否决覆盖、完整权威事务细节与独立范围覆盖见证仍缺失。结论仅为该抽象和配置的 `VERIFIED_BOUNDED`；G5 保持部分完成。该原始 Small 运行未包含 medium 或非原子对照。

[检查输出](../../evidence/atomic-tlc-small.log) [SANY 输出](../../evidence/atomic-sany.log) [初次运行错误](../../evidence/atomic-tlc-initial.txt)

## Small 动作覆盖复跑

使用原模型和配置，增加 `-coverage 1`，保留 2 workers、4 GiB heap、seed 1、fingerprint 0。仍报告 400,593 个生成状态、44,409 个不同状态、队列为空、深度 6，退出 0。TLC 对 Publish、Revoke、Recover、UnknownRead 和 Accept 各报告非零计数。这个复跑证实五类动作都被搜索覆盖，尚不能确认具体的更新与接受调度、同一候选的复合历史或未建模的生命周期。[覆盖日志](../../evidence/atomic-tlc-small-coverage.log)

## 真实 CommonW 隔离夹具

在冻结比赛源码上复跑 `competition.tests.test_submission_renewal.SubmissionRenewalTests` 的两项既有测试，均通过。第 87–101 行使用屏障启动当前提交的更新与接受，验证唯一胜出且最终只有一条接受记录。第 113–121 行检查已接受提交及其冻结回执在重试后保持一致。这里更新的是提交链的当前指针，源码路径与 C 发布权威依赖不同，不能把该运行当作 C 政策发布与接受的并发实测。屏障控制起跑，测试也没有分别强制两个提交顺序。[运行日志](../../evidence/g5-existing-renewal-race.log)

## Medium 有界执行结果

`MediumAcceptance.tla` 和 `Medium.cfg` 分别使用 SHA-256 `bd5785cdfbc8e3289544b76207359f68666f7cecd89f3e9f2f171cb4d54f7350` 和 `4d0a00ffe4c379cea2af66628ede8dae4fe7ad46b2cc23a5ed07ab3dbe02ba62`。SANY 解析和语义检查通过。初稿在依赖变量量词处失败，退出 150。修订后 TLC 2.19 退出 0，生成 **5,630,606** 个状态，**512,424** 个不同状态，队列剩余 0，完整搜索深度 6。运行 40.04 秒，峰值 RSS 1,707,573,248 bytes。Publish、Revoke、Recover、SetReview、Prepare、Accept 均有非零动作覆盖。

历史重放核对了已接受见证的必要依赖版本、可用性和复核条件，仅覆盖 `Len(history) < 6` 下的状态。正式 G5 保持部分完成。多个候选的完整生命周期、独立具名的复合路径见证、非原子对照及 C 发布和接受的实际确定排序仍无完整证据。[Medium 运行日志](../../evidence/g5-medium-tlc.log) · [初稿错误](../../evidence/g5-medium-initial.log) · [模型与源码边界](SOURCE_BOUNDARIES.md)

## 具名正常调度见证

`MediumWitness.tla` 扩展原 Medium 模型，仅增加历史观察谓词。TLC 对三个配置均报告相应的否定可达谓词被违反并退出 12。这是目标正常状态可达的证据，原 Medium 的安全不变量检查仍是独立运行。搜索在找到首条符合条件的轨迹后停止。

| 见证配置 | 观察到的顺序 | 冻结政策版本 |
| --- | --- | --- |
| PolicyThenAccept | 发布，准备 A，接受 A | A 使用 1 |
| AcceptThenPolicy | 准备 A，接受 A，发布 | A 仍为 0，当前变为 1 |
| TwoAcceptsAcrossPolicy | 准备并接受 A，发布，准备并接受 B | A 仍为 0，B 使用 1 |

最后一条路径跨两个候选与共享依赖。它未建立同一候选更新后重新签发、重新准备的可达性，也不覆盖三个候选全部接受。 [更新先于接受](../../evidence/g5-witness-PolicyThenAccept.log) · [接受先于更新](../../evidence/g5-witness-AcceptThenPolicy.log) · [两个接受跨发布](../../evidence/g5-witness-TwoAcceptsAcrossPolicy.log)

## C 发布与真实 CommonW 的两个顺序

使用两个独立的 `IND-DEMO-1` 临时夹具，发布均由真实的受信 C 路径推进 U 的 ROLE 版本，没有修改生产源码。

- 先准备并接受，再发布。U 的 ROLE 当前 revision 从 1 进到 2，已接受 COMMIT 及其 21 项依赖见证保持不变。
- 先发布，再生成新候选的签发链、准备并接受。COMMIT 的 21 项依赖见证与读取的权威 revision/ref 一致。

两条路径均 `COMMITTED`，无工具执行调用。真实夹具的发布是 ROLE 更新，TLC 具名见证使用 POLICY 更新。对应的是同一类型的顺序及冻结义务，各自的依赖键与事务实现边界不同。两个顺序是独立串行样本；此前既有并发回归的更新对象是提交链。未对 C 发布与接受同时启动并强制选定胜出的次序。[实测 JSON](../../evidence/g5-common-w-positive-schedules.json)

## 同一账本的共享 POLICY 双接受

在一个临时 `IND-DEMO-1` CommonW 账本中，先通过真实签发、prepare 和 accept 提交操作 A。随后通过既有夹具登记第二个工业单位。C 对同一 POLICY 键签发并发布 revision 2，更新第二个单位的 TASK 策略绑定，再重新签发并提交操作 B。

两个操作各冻结 21 项依赖，A 和 B 的 POLICY 条目分别绑定实际的 revision 1 和 revision 2 及其精确引用。B 的依赖快照与权威读数一致。B 提交后，A 的冻结记录内容保持一致。账本观察到两条接受、两条 outbox、零执行 attempt、零工具执行调用、零结算。

此结果在一个真实事务账本中对应 `TwoAcceptsAcrossPolicy` 的串行形状。夹具另含登记、TASK 发布和签发步骤。C 发布与 CommonW 接受在本次实验中依次执行，分离检查与提交的模型及实际事务竞争结果见下。[实测 JSON](../../evidence/g5-shared-policy-positive.json)

## 同一操作的旧候选退休与重新准备

`MediumReprepare` 复用 Medium 的准备、发布、接受和历史回放规则，并允许对尚未接受且 POLICY 版本已变化的操作退休旧候选。配置含两个操作、四个依赖键、两个版本和最多五条历史事件。类型检查包含退休事件，安全检查分别覆盖依赖闭包、scope、准备快照、复核条件、事件时回放及每操作至多一次接受。SANY 通过。TLC 生成 800,879 个状态，检查 96,176 个不同状态，队列清空，深度 6，退出 0。[安全检查](../../evidence/g5-ReprepareSafety.log)

独立的可达性配置通过检查目标历史的否定，找到 `opA` 在 POLICY 0 时准备、POLICY 发布到 1、退休旧候选、按 1 重新准备、按 1 接受的完整轨迹。最终见证冻结 POLICY 1 和所需 TASK、POLICY 两项，TLC 报告指定否定不变量被违反并退出 12。该次为找到第一条见证后停止。初次配置把表达式直接写在 `CONSTRAINT` 后，TLC 退出 151；最终配置采用具名谓词。[五步见证](../../evidence/g5-ReprepareWitness.log) · [初次配置错误](../../evidence/g5-reprepare-initial.log)

退休是模型中的候选选择，重签、当前提交切换、真实并发和完整事务生命周期仍待验证。[实现边界](SOURCE_BOUNDARIES.md)

## 检查与提交分离的原子性对照

`AcceptanceCheckCommit.tla` 扩展原 Small 模型。两种分离配置运行相同的检查、权威更新和提交动作，并使用相同的不变量、两个候选、两种版本值和五条日志事件上限。唯一配置差异是提交时是否原子复查必要依赖的可用性及版本。检查状态允许保留一次快照，模型不包含重新准备或重复检查。沿用 Small 的版本值抽象，版本可以回到原值。真实单调 revision、引用、签名与事务故障未建模。

| 配置 | TLC 退出码 | 生成状态 | 不同状态 | 未处理 | 深度 |
| --- | --- | --- | --- | --- | --- | --- |
| Small 原子基线 | 0 | 400,593 | 44,409 | 0 | 6 |
| 分离且提交时不复查 | 12 | 512 | 493 | 432 | 4 |
| 分离且提交时复查 | 0 | 2,432,043 | 276,981 | 0 | 8 |

SANY 通过。未复查配置违反 `AtomicHistoricalSnapshot`。最短反例包含三次状态转移和四个状态，是抽象模型反例。提交时复查的配置在同一状态界内搜索完毕。该对照验证了提交规则所需的当前性约束。真实 CommonW 在共享 SQLite 事务内检查当前状态并写入冻结记录，对应 `competition/core/trusted_state.py:67–74,100–153` 和 `competition/core/common_w.py:284–341`。同账本 POLICY 夹具提供串行顺序的实现证据，选定 POLICY 的并发顺序见下，完整生命周期仍待覆盖。[原子基线](../../evidence/g5-check-commit-Small.raw.log.gz) · [抽象反例](../../evidence/g5-check-commit-Unchecked.raw.log.gz) · [复查结果](../../evidence/g5-check-commit-Rechecked.raw.log.gz) · [SANY](../../evidence/g5-check-commit-sany.raw.log.gz)

## 同账本 POLICY 发布与 CommonW 接受并发

在临时 IND SQLite 账本上启动两个线程，分别走正常的 C 签名发布和持有者签名接受入口。首个线程拿到真实写事务后，在另一个线程到达事务入口时放行。事务内容按原实现执行。夹具控制写事务的进入顺序，未测量 SQLite 等锁时间。每种顺序使用三个独立账本，准备票据和接受 nonce 均先于竞争产生。

- 接受先进入的三次均提交，并冻结第 1 版 POLICY 的准确引用。W_COMMIT 在第 2 版发布之前，每次各一条接受和 outbox。
- 发布先进入的三次均更新到第 2 版，旧候选返回 `STALE`。没有为旧候选写入 W_COMMIT、接受或 outbox。
- 六次样本均未触发外部效果。

这覆盖了模型中的接受先行和发布先行复查。真实实验限于选定的 POLICY、一个旧候选和两种受控顺序。完整恢复与领取链仍待验证。一次从交付子目录重跑时，签名子进程初始化返回 `SIGNER_UNAVAILABLE`，未进入实验。按复验命令从仓库根目录重跑后通过。[脚本](../../implementation/policy_acceptance_concurrency.py) · [结果](../../evidence/g5-policy-acceptance-concurrency.json)

## 提交、回执和领取的生命周期边界

`AcceptanceLifecycle.tla` 使用两个操作、一个共享权威依赖和两个单调版本。原子接受同时生成冻结记录、待回执状态和 outbox。提交前回滚只记录故障标记，保留票据。收据失败保留已提交记录，完成后可创建唯一领取。领取时复查依赖版本和可用性；已领取操作的重试只返回同一领取。已知失效可取消待处理操作，未知状态不允许新提交或新领取。受信查询和相同请求的接受重试共用抽象的读取动作。

TLC 2.19 生成 188,352 个状态，访问 52,134 个不同状态，队列为零，搜索深度 19，安全配置退出 0。检查接受和 outbox 共现、读取返回不改变冻结记录、新领取只使用匹配且已签回执的记录，以及接受与领取发生时的权威状态。关闭死锁检查，因为所有候选终止且权威被撤销允许无后继状态。本次未作公平性或活性断言。

另外用三个否定见证谓词分别找到提交前回滚、回执失败后完成并领取及重试、撤销后取消且无领取，分别需要 2、6、4 次状态转移。这些配置的退出 12 对应预期存在轨迹。模型将提交后但尚未生成回执的状态用待回执表示，未建模进程重启。冻结实现的提交后实际退出与回执恢复测试通过，八次领取竞争与撤销后的处理测试也通过。源码对应 `competition/core/trusted_state.py:67–74` 和 `competition/core/common_w.py:284–359,407–435`。模型只覆盖一个依赖身份、预设可获得的回执签名和有界故障标记，省略多个依赖、时钟、真实事务同时性、持有者和 worker 认证以及外部效果与结算。

初版混用字符串和记录表示空值，TLC 在初始状态退出 75。改用可空序列后完成检查。[SANY](../../evidence/g5-lifecycle-sany.raw.log.gz) · [安全搜索](../../evidence/g5-lifecycle-safety.raw.log.gz) · [实测](../../evidence/g5-lifecycle-implementation.raw.log.gz) · [初版诊断](../../evidence/g5-lifecycle-initial.raw.log.gz)

## Medium 的三个候选跨 POLICY 发布并接受

`MediumPolicyProgression.tla` 沿用原 Medium 的准备、接受和历史重放谓词。子图只允许 POLICY 发布、复核条件切换及三个候选的准备和接受。沿用三个操作、两个 scope、四个依赖身份和三个版本值，并将历史上限增加到八条事件。该子图保留可达调度和安全谓词，权威可用性固定，其他依赖不更新，也不纳入生命周期模型的回执及领取。

SANY 通过。安全配置检查全部 89,001 个不同状态，生成 215,863 个状态，队列为零，深度 9，退出 0。见证配置退出 12，违反的是对目标路径的否定谓词。轨迹先准备并接受 opA，再发布 POLICY 版本 1、启用复核条件，随后分别准备并接受 opB、opC。历史重放不变量持续核对各自的接受点版本与复核条件。该复核条件是原 Medium 的抽象布尔量，未绑定具体 Review 报文。七步发布和接受历史加一次复核条件切换共八次转移，实际所用的接受顺序仅为该子图的存在证据。[解析](../../evidence/g5-medium-policy-progression-sany.raw.log.gz) · [安全运行](../../evidence/g5-medium-policy-progression-Safety.raw.log.gz) · [完整见证](../../evidence/g5-medium-policy-progression-Witness.raw.log.gz)

## Medium 的 POLICY 进阶与 EVIDENCE 读取恢复

`MediumAvailability.tla` 复用 Medium 的状态转移和八个原配置不变量。三个候选跨两个 scope，使用四个依赖身份。子图允许 POLICY 依次从 0 发布到 1 和 2、一次复核条件开启、一次 EVIDENCE 不可用及恢复，以及各候选一次准备和一次接受。这些动作保证最多 11 个历史事件，配置将此上限作为不变量核验。EVIDENCE 的暂时不可用复用父模型的布尔可用性动作，不改变版本或签发凭证。有限动作耗尽或固定票据过时后允许终止，故关闭死锁检查。该子图没有活性结论。

SANY 通过。安全配置穷尽 243,572 个不同状态，队列为零，深度 12，退出 0。三个见证配置各只违反预设的否定见证谓词，退出 12。

| 见证 | 步数 | 实际调度 |
| --- | ---: | --- |
| 三候选 | 11 | EVIDENCE 不可用时，不依赖它的 opA 在 POLICY 0 下准备并接受。随后发布 POLICY 1 和 2，开启复核并恢复 EVIDENCE。opB 和 opC 分别在 POLICY 2 下准备并接受。 |
| 依赖项不可用 | 2 | opB 准备后丢失 EVIDENCE 可读性。票据版本、复核条件和其他依赖仍匹配，EVIDENCE 可用性阻止接受。 |
| 同一票据恢复 | 4 | opB 准备、EVIDENCE 不可用、恢复同一版本、使用原准备快照接受。 |

结果仅覆盖这个子图，不含重准备、真实 Review 报文、已接受操作的回执及领取、或多种依赖同时不可用。冻结实现中，已有 IND 和 MED 的独立 EVIDENCE 暂时不可用及恢复回归，以及单 POLICY 的并发排序夹具。两个实验各有实现证据，三候选联合调度只在模型中得到见证。[逐运行命令、证据及摘要](../../evidence/g5-medium-availability.json) · [实现恢复回归](../../evidence/g7/acceptance-unknown-matrix.json) · [真实并发结果](../../evidence/g7/policy-acceptance-concurrency-20.json)

## 多依赖的接受、回执与领取

`DependencyLifecycle.tla` 组合 Medium 的三个候选、两个 scope 和四个依赖身份，以及单依赖生命周期的准备、回滚、提交、回执失败与完成、读取、领取、重试和取消。每个候选冻结自身的依赖投影。POLICY 同一抽象身份可连续更新至版本 2；EVIDENCE 可暂时不可用并恢复，或进入已知撤销。模型将有意义的 POLICY 版本变化抽象为依赖更新，固定复核条件并假设角色、时间与签名服务的适用前提成立。

时间局部性质在新提交和新领取的转移上分别检查接受前的依赖版本与可用性，另核对领取前已签回执以及票据、提交和领取记录不再变动。已提交记录、outbox 和回执同时出现；读取返回原冻结记录；既有领取的重试保留同一记录。组合故障的取消只在所需依赖状态均可读且存在确定失效时开放。实际 CommonW 按 Guard 首个错误及允许取消的错误集合决定。抽象 EVIDENCE 代表业务推导所访问的特定权威身份，IND/MED 会重查该类原始经认证对象及传递引用。终止状态允许有限候选动作耗尽，配置关闭死锁检查，结论限于安全性质。

两个见证在双候选配置找到。八步路径在 opB 准备后进入 EVIDENCE 不可用，opA 在此期间领取，opB 恢复后用原票据提交。十一步路径在两个候选已签回执后进入不可用状态，opA 在此时领取，opB 的其他领取前提在失去可读性时均成立。恢复后 opB 对原冻结记录创建领取，重试复用该领取。HTTP 提交后断线重启、八次并发领取及已知撤销下取消的独立实现对照均通过。[准备见证](../../evidence/g5-dependency-lifecycle-joint.log.gz) · [领取恢复见证](../../evidence/g5-dependency-lifecycle-recovery.log.gz) · [实现对照](../../evidence/g5-dependency-lifecycle-controls.log)

### 逐操作验证的投影依据

选择一个操作，保留共享版本与可用性向量及该操作的全部本地映射项。任何三操作初始状态都投影到对应单操作初始状态。POLICY 发布及 EVIDENCE 状态变化在投影前后产生同样的共享向量，并为所选操作更新相同的观察标记。所选操作的转移只读取共享向量和自己的映射项，并只写自己的项；其他操作的转移投影为停顿。模型的行为规格允许停顿。

配置的类型条件检查共享向量以及每个操作映射项的值域。其余各不变量和转移性质是对各操作的独立合取，且转移性质在投影停顿上成立。因此三项单操作检查可覆盖完整模型所写的这些安全性质。该推理依赖模型中没有跨操作资源或业务状态写入，联合调度存在性仍由双操作见证单独验证。

三操作联合搜索在 600 秒时限收到 SIGTERM。最后一次采样记录 65,615,730 个生成状态、18,109,075 个不同状态、队列剩余 8,195,502，报告深度 17。该运行记为 `INCONCLUSIVE`。三个保留同一组性质的逐操作配置分别穷尽 1,449、3,717、3,717 个不同状态，队列均为零，退出 0。结合投影依据，模型中的这些逐操作安全性质获得组合式有界验证。跨操作资源竞争和实际接受、回执、领取的同账本联合验证仍待补充。[运行清单和日志](../../evidence/g5-dependency-lifecycle.json)

### 三版本的联合生命周期见证

`DependencyLifecycleThreeRevisions` 以调度索引选取原模型动作。每步仍须满足原动作的全部前件，原变量上的投影是原模型的一条可达路径。安全配置保留原有五项不变量和转移性质，穷尽 24 个状态、队列归零。见证配置也检查这些性质，并在第 24 个状态达到目标，产生 23 步见证及预期退出 12。

三个操作分别冻结 POLICY 版本 0、1、2。opA 在 EVIDENCE 暂不可读时取得首次领取，它的必要集合不包含 EVIDENCE。opB 的签发已完成并持有签回执，EVIDENCE 故障期间读取冻结记录，恢复后首次领取。opC 先经历一次回执完成失败，然后完成回执并首次领取。所有操作最终重试，保留原有冻结记录与领取关联。这个结果只检验选定调度的可达性及路径上的原安全公式。原三候选无约束搜索仍依据实际完成的范围判定。[模型](DependencyLifecycleThreeRevisions.tla) · [运行与日志](../../evidence/g5/dependency-lifecycle-three-revisions.json)

分别用 AB、AC、BC 两操作配置复跑原模型。三个配置只改变 `Ops` 的取值，保留相同的五条不变量和转移性质。分别穷尽 720,813、720,813、1,849,289 个不同状态，队列均归零，深度为 26、26、28。AB 与 AC 状态数一致反映该抽象中 B 和 C 共有动态 POLICY 与 EVIDENCE，C 的另外两条依赖保持初始状态。实际作用域和依赖集合仍按各自定义保留。结论限于两候选组合，保留原三候选的 600 秒未穷尽记录。[逐组合复验](../../evidence/g5/dependency-lifecycle-three-revisions.json)

## 共享容量下的接受、取消和领取

在 `DependencyLifecycle` 基础上，两项候选共享一个容量为 1 的资源池。接受在原依赖核对基础上占用容量，符合原模型失效条件的未领取取消释放容量，其他转换保持计数。TLC 对安全配置生成 532,481 个状态，穷尽 156,333 个不同状态，队列为 0，深度 25。原状态不变量和时序性质同时通过，新增不变量验证计数等于持有预留的 pending 或 started 记录数，并始终在容量范围内。见证配置在第 9 个状态命中预设谓词，显示 POLICY 更新后，首个操作取消，第二个操作接受并领取。该配置的退出码 12 对应预期见证。[模型](SharedReservationLifecycle.tla) · [可复验记录](../../evidence/g5-shared-reservation.json)

真实 IND 同账本对照使用两个独立 unit、task 和 principal。第一个操作在 POLICY 1 下占用容量，第二个在 POLICY 2 下准备，首次接受因容量耗尽回滚，nonce 与业务行不变。取消首个待领取操作后，第二个用原票据接受，领取重试返回同一 attempt。两份历史记录可核验，真实预留计数为 1、0、1，未派发或结算。另复跑已有四个接受、资源及取消竞争测试。[真实移交](../../evidence/g7/shared-reservation-lifecycle.json)

范围限两个候选、单位成本、固定容量与单账本。模型未展开成功或失败结算及跨账本调度。真实移交用例采用顺序执行，独立竞争测试覆盖最后一份资源的并行接受。

初次干净归档复验中，第二个操作已完成提交，首次返回的回执仍处于待签状态。修订用例后，先明确核对提交，再在需要时调用已有的回执完成接口，最终仍要求签名回执和准确历史引用。原失败输出已归档，待签原因未确认。[初次运行](../../evidence/g5-shared-reservation-initial-replay.raw.log.gz)

## 共享容量下的终局结算

容量一、两候选安全配置穷尽 1,293,933 个状态（生成 5,496,257 个，深度 28），继承接受、依赖、读取及领取约束，另检查容量、预留与已消费计数对应，以及每个已确认终局的不可变性。见证配置在第 11 个状态命中 A 确认失败释放预留、B 成功结算的调度。终局输入抽象为已经认证的结果；模型未涵盖多 Tool 账本、终局冲突、查询协议或交错结算活性。

真实 IND 模拟器查询尚无终局后继续正常执行。账本依次观测到 `(reserved, spent)` 为 `(1,0) → (1,0) → (0,1) → (0,1)`。成功后独立签发的第二个单元因容量耗尽被拒，业务行和 nonce 不变。原接受回执通过签名和 COMMIT 绑定核验。确认失败释放的路径仅有模型证据。[TLC 配置与日志](../../evidence/g5-shared-settlement.json) · [真实回归](../../evidence/g7/shared-settlement-lifecycle.json)
