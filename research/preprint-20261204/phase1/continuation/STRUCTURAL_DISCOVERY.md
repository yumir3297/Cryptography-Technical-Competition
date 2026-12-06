# 从既有结构推导科研命题

本清单从 `26d19c2e1e460da5f50cfd16f0d93bfbb2e9f26e` 的研究证据和冻结实现 `57ce184544a5e4f721bf6c716ad99826da548012` 起步。发现支线初始占约四分之一的研究资源。G4–G8 继续采用原性质、威胁模型与验收尺度。在重要证明批次、明确反例、结构性质或有区分度的对照之后，分别记录触发证据、关联特性、可证伪命题及保留或终止理由。这里的资源比例是安排目标。

事实分三个层次。**实现**表示冻结源码确实执行所述检查，实测范围见相应证据。**模型**表示有独立的抽象或离线测量边界。**假设**表示等待验证的命题。G4–G8 的整体状态仍遵循验收表。[性质规格](PROPERTY_SPEC.md) · [威胁模型](THREAT_MODEL.md) · [字段映射](GRAPH_PREDICATES.md) · [验收](ACCEPTANCE.md) · [结果索引](RESULTS.json)

## 结构特性清单

记 `a` 为规范化动作，`c` 为上下文，`s_t` 为事务位置 `t` 的权威视图，`R(s_t,a)` 为独立规则派生的必要项，`P_i(R)` 为角色或记录采用的依赖投影。依赖身份 `k=(profile,namespace,key)` 与版本、内容引用、可用性分别记录。表中待验项属于研究假设。

| 层次与特性 | 定义、依据及协议作用 | 实现定位与现有证据 | 信任条件、边界及待验能力 |
| --- | --- | --- | --- |
| 实现 · 有类型精确引用 | `h_o=H(canon(["ZJJ-OBJ-v1",protected,body]))`。内容承诺与域分离定位被验证对象，签名独立认证该内容。 | [wire.py](../../../../competition/support/wire.py#L88-L104) · [引用和角色字段](GRAPH_PREDICATES.md) · [保护头溯源](formal/tamarin/G4_ATTEMPTS.md) | 规范编码、哈希、签名和登记密钥可信。引用定位受保护内容。可研究相同授权语义下的具体审批归属。 |
| 实现 · 多主体共同上下文 | 各角色对其签名域中的 `c` 或规范动作承诺验签；Guard 独立重建动作、主体、策略和 Basis 关联。 | [authorization.py](../../../../competition/core/authorization.py#L16-L58) · [精确审批对照](evidence/g6/exact-review-reference.json) | 适用签发者诚实且资格现行。不同角色形成职责相依的链。完整公开网络 S1 仍未闭合，可研究哪些归属信息只有跨角色才可判定。 |
| 实现 · 独立依赖与用途推导 | `R(s_t,a)=(D,U)` 来自适用业务规则的输入，Guard 比较消息声明、复核用途、Assessment 与各自投影。 | [PAY 推导](../../../../competition/profiles/authorization_pay.py#L111-L146) · [场景推导](../../../../competition/profiles/authorization_scene.py#L73-L125) · [签名链与冻结 oracle](evidence/g7/normal-freeze-oracle.json) | 规则与权威视图可信。正确性依赖适用规则完备性和覆盖样本。可研究业务派生与执行所需状态的交界。 |
| 实现 · 覆盖与冲突检查 | `Declared_i=P_i(R)`，合并时依赖身份和其认证版本/引用需一致；具体复核用途须全覆盖。 | [authorization.py](../../../../competition/core/authorization.py#L36-L81) · [结构审查](STRUCTURAL_REVIEW.md) · [依赖字段枚举](evidence/g6/retained-dependency-fields.json) | PAY 的 Basis、消息声明及冻结记录各有口径。EVIDENCE 等场景来源可经认证原件和传递引用检查。待验完整根能否保留签发者同意与故障语义。 |
| 实现 · 权威行身份、版本和活动状态 | 当前依赖判定读取 `Current(k)=(revision,ref,active)` 并验 C 的身份和记录证书。发布从当前 revision 推进，KEY 另有墓碑约束。 | [trusted_state.py](../../../../competition/core/trusted_state.py#L94-L170) · [角色再授予](evidence/g7/role-regrant-acceptance.json) · [来源发布](evidence/g7/source-revision-acceptance.json) | 可信权威、状态库与适用的引用算法。对特定 POLICY 的有效内容或引用变化与纯数字版本变化须分开。待验作用域内的更新影响集合。 |
| 实现 · 接受点重验 | 新接受依赖 `R(s_t,a)` 和 `s_t` 的现行判定，固定 ticket 后仍重跑 Guard；后续的 W 状态改变另行记录。 | [common_w.py](../../../../competition/core/common_w.py#L257-L341) · [G4 动态符号证据](formal/tamarin/G4_ATTEMPTS.md) | 可信时钟、权限、同事务读取。公开网络、跨依赖与资格组合仍有未决。待验各类当前性见证可否用统一、可审计的顺序接口表达。 |
| 实现 · 验证与原子接受 | 同一权威库的 `BEGIN IMMEDIATE` 排序发布与接受；合法新接受原子写入冻结记录、业务变更及 outbox。 | [事务入口](../../../../competition/core/trusted_state.py#L67-L74) · [冻结和提交](../../../../competition/core/common_w.py#L284-L341) · [两种真实先后](evidence/g7/policy-acceptance-concurrency-20.json) · [有界原子性对照](formal/tla/README.md) | 共享 SQLite 事务域。分离检查的模型已有局部反例，跨权威域和外部系统的原子性仍开放。 |
| 实现 · 接受快照与回执 | `COMMIT=(a,checked_deps,refs,accept_seq,…)`。X 从已持久化 core 生成回执并绑定 `commit_record_ref`。 | [冻结及回执](../../../../competition/core/common_w.py#L320-L363) · [中断和恢复对照](evidence/g5-dependency-lifecycle-controls.log) | 可信存储、X 签名及授权读取。回执可待签，记录查询可能另需现行资格。待验授权审计与新领取对故障的差异。 |
| 实现 · 未知、确定否决和失败回滚 | 所需状态/覆盖未知时新接受关闭。可核验的 DENY 与不可核验的覆盖使用不同判定。 | [权威读取和覆盖](../../../../competition/core/trusted_state.py#L164-L250) · [Guard 否决](../../../../competition/core/authorization.py#L73-L81) · [九组未知与恢复](evidence/g7/acceptance-unknown-matrix.json) · [已知否决](implementation/G7_MAPPING.md) | 测试限于指定来源、覆盖和时钟故障。字段中的依赖列表尚无证据完整描述可用性。待验按阶段区分故障影响是否可行。 |
| 实现 · 更新、退休与重签 | 旧候选保持可作为历史对象；在现行绑定或权威状态变化后，用适用的新准备或签发路径重新接受。 | [应用提交绑定](../../../../competition/application/request_bound_w.py) · [两类重准备](implementation/G7_MAPPING.md#应用请求边界的重新准备) · [有限重准备](formal/tla/README.md) | 同一操作短链续期与新操作长链重新签发适用范围不同。待验最少重签范围及分阶段缓存成本。 |
| 实现 · 领取与重试分界 | 首次领取要求已签回执、待领取状态和新的权限/依赖/时钟等检查；已有 attempt 按授权重试复用。 | [common_w.py](../../../../competition/core/common_w.py#L395-L433) · [领取恢复与并发](evidence/g5-dependency-lifecycle.json) · [实现对照](evidence/g5-dependency-lifecycle-controls.log) | 已领取、外部执行、业务效果和结算分别建模。领取后撤销的即时外部效果保证仍无依据。 |
| 实现 · 资源与任务容量 | 事务检查 `spent+reserved+candidate≤capacity`、任务 flight 上限、意图与资源归属，将实际预留写进 COMMIT。 | [容量和预留](../../../../competition/core/common_w.py#L294-L329) · [末个资源并发测试](../../../../competition/tests/test_w_acceptance_races.py#L34-L43) | 按同账本和指定资源解释。检验的是接受前容量与约束；跨账本可行性、调度活性和结算不在此证据内。 |
| 实现 · 配置型未来义务保留 | GoalFloor `enforce` 条件下检查 `spent+reserved+candidate+remaining_floor≤capacity`，并检查匹配义务及其状态。 | [goal_floor.py](../../../../competition/core/goal_floor.py#L124-L206) · [配置与回归](../../../../competition/tests/test_goal_floor.py) | 构造缺省为 `off`。`shadow` 记录结果，`enforce` 才约束接受。依赖同资源键、可信义务和已知状态。待验该局部保留不变量与可行调度之间的条件，当前不主张全局可满足。 |
| 模型 · 单依赖故障局部性 | 同一抽象权威状态中，`d∉R(s,a)` 时，单一 `d` 不可用可与无关候选接受或领取并存。 | [Medium 可用性见证](evidence/g5-medium-availability.json) · [联合生命周期见证](evidence/g5-dependency-lifecycle.json) | 抽象模型用固定依赖集和独立读取前提。现实中还存在隐含来源、资格、否决、时钟和共享存储。待验实际读取影响集合，严禁从一次模型见证推得系统级隔离。 |
| 模型与离线实验 · 依赖冗余和完整根 | 以 `P_i(R)` 为基准，区分已签列表恢复、签发时同意和接受语义；根引用额外要求对象可读。 | [关系组与 Pareto 条件](G6_RELATION_GROUPS.md) · [有限根模型](formal/tla/DependencyRepresentations.tla) · [真实列表的离线根试验](evidence/g6/signed-root-fixture.json) | 限于所测集合与发布/可用性窗口。PAY Basis 独用与原同意语义不等价。完整根的协议替换及全局最小性保持未决。 |

## 首次触发扫描

触发批次是多依赖生命周期的两个正向见证、联合搜索未决与三个逐操作安全检查。扫描次序从字段到行为，再到反向边界。[触发结果](evidence/g5-dependency-lifecycle.json)

| 次序 | 观察及决定 |
| --- | --- |
| A · 单一特性 | 精确引用提供内容归属。以四组实际审批对区分业务授权与证据身份。把“只要审批引用不同，业务结果就必定不同”淘汰为一般命题。 |
| B · 直接相连的双特性 | 独立依赖派生与逐对象精确绑定共同约束覆盖。现有 PAY Basis 的实测投影不足以替代完整显式依赖同意。保留完整根候选及对象不可用代价。 |
| C · 因果相连的多特性 | 冻结、独立授权读与领取重验把同一提交的审计和新领取变成不同阶段。候选命题是隔离的 EVIDENCE 读取故障可能阻止新领取，同时保留授权审计能力。 |
| D · 由负结果反查边界 | G5 分离检查的有限反例定位接受点重验的作用。三操作生命周期的未穷尽运行定位工具与组合状态范围。两个结果分别限制正确性和覆盖结论。 |
| E · 条件与边界 | 把故障隔离前提落实为特定阶段的读取集合、独立时钟和一致事务语义。观察到读取只建立该执行的读取事实，不能直接视为必要关系、充分条件或反事实影响。 |

## 本轮候选命题与停止条件

**阶段读取足迹。** 设 `D_τ(a)` 为阶段 `τ` 的已签或冻结依赖投影，`O_τ(a,ρ)` 是正常执行 `ρ` 中由指定权威读取入口观察到的依赖身份。候选问题是 `D_τ` 能否覆盖所有这类实际读取。发现 `namespace(O_τ) ∖ namespace(D_τ)` 非空，即可否定该实现路径上仅凭显式列表重建观测读取命名空间的断言。此判定不涉及业务违规，也不将观测入口之外的数据库查询或时钟列为已覆盖。

在另一项只用于形式推理的条件命题中，固定初始局部状态、事务序列、时钟和调度。若授权阶段确定性地只通过建模的读取接口获得外部数据，并且两次运行对基准轨迹所发出的所有查询返回相同结果，则可按执行步数归纳得到相同的阶段决定。这个充分条件包含所有实际读取、隐含读取及分支输入；它不能由签名列表的完整覆盖单独推出。针对必要性，要另外展示可达且合法的单一状态变化造成结果改变。

**授权审计与新领取的故障分界。** 设已签回执匹配持久化 `COMMIT=C`，原操作仍待领，H 当前读取资格、时钟与账本可用。若一次隔离故障仅使领取所需、审计不读取的 EVIDENCE 原件不可读，则候选预测为授权审计仍能返回匹配 C 的历史证据，新领取返回选定的不可用判定且无新 attempt。恢复相同证据后，第一次领取应绑定原 C，重试复用该 attempt。当前只有相邻的模型和实现证据；真实同账本配对仍待运行。读取已提交记录仍受当前审计授权约束；也要区分审计日志和 nonce 的正常写入与新增业务接受或领取。[审计和领取入口](../../../../competition/core/common_w.py#L395-L433) · [审计投影](../../../../competition/core/common_w.py#L528-L542)

## 已知方法与待匹配问题

数据溯源早已区分输出来源与影响输出存在的输入。动态程序切片也把一次执行的依赖与一般程序行为分开。Zanzibar 处理权限判断在一致快照下的读取与新鲜度，AP2 在支付核验与争议证据层有时间分界。因而把“读取观测”“按当前状态另行授权”或“历史证据归属”本身作为独立创新方向均无依据。保留的实际问题是，在相同信任和故障预算下，能否利用既有提交证据解释哪一阶段可用、哪一阶段必须关闭，并以成熟方案的相同观察界面比较。当前未建立同等方案的证据优势。[数据溯源原文](https://homepages.inf.ed.ac.uk/opb/papers/ICDT2001.pdf) · [动态切片原文](https://doi.org/10.1016/0020-0190(88)90054-3) · [Zanzibar 原文](https://www.usenix.org/system/files/atc19-pang.pdf) · [AP2 等固定对照](LITERATURE.md)

## 第一项实现扫描结果

在三个默认正常签发夹具的独立临时账本中，各运行一次准备和新接受。观察器原样转发 `TrustedState.current` 和 Guard 方法，并分别计数成功返回的权威读与 Guard 调用。输出只保留命名空间、计数和布尔核对。三个样本均产生一次接受和待领取 outbox，未领取且未触发工具。实际三次 Guard 输入的命名空间与冻结 `checked_deps` 的命名空间一致。

| Profile | 观察到读取但未直接出现在声明或冻结列表中的命名空间 |
| --- | --- |
| PAY 默认样本 | 无 |
| IND 默认样本 | `EVIDENCE`、`IDENTITY`、`PACKAGE` |
| MED 默认样本 | `EVIDENCE`、`IDENTITY` |

两次运行的 2,334 字节 JSON 完全一致。源代码为观察差异提供解释，场景适配器检查认证原件及传递引用，相关类型并非受支持的 wire Dep 命名空间。结论限于三个正常样本的 `current` 调用和命名空间。计数含多次校验，不度量端到端延迟。PAY 样本的命名空间相等也不足以证明记录键集合相等。上述结果保留阶段可用性命题，后续需用具体授权审计和领取的配对观察建立故障边界。[场景适配器](../../../../competition/profiles/authorization_scene.py#L1-L7) · [观测脚本](implementation/current_namespace_trace.py) · [结果](evidence/discovery/current-namespace-trace.json)

## 配对验证：审计与新领取的阶段分界

在独立的 IND 和 MED 临时账本中，经正常签发和接受取得已签但待领取的提交。用原有不可用夹具暂时隐藏该操作所需的一个 EVIDENCE 当前行，随后恢复相同内容。故障期间，授权 AUDIT 返回与原领取挑战所绑定的 COMMIT 相同的冻结记录，X 回执通过签名验证且认证该 COMMIT 的摘要。新领取在两组均返回 `STATE_UNAVAILABLE`，九张业务表及该领取 nonce 的消费状态保持原值，未产生 attempt。恢复后第一次领取成功，重试复用同一 attempt，未执行工具。康复后的领取是该配对的正常控制。两次运行的 JSON 逐字节一致。[对照脚本](implementation/audit_claim_availability.py) · [两组结果](evidence/discovery/audit-claim-availability.json)

该证据限于同一个待领取操作的局部 EVIDENCE 不可读。可用的历史证据还依赖保留记录、读者当前资格、可信时钟及取得回执的条件。停用审计自身所需资格、账本整体不可用、可读取的原始签名许可集合，以及第三方离线验证，均有另外的前提。相关根表示的独立 TLC 实验确认了固定授权及冻结投影下的历史读取范围，由此可把对照问题明确为某种证据回答哪些历史查询。真实实现仍使用原直接列表。[G6 根表示证据](G6_RELATION_GROUPS.md#完整根在接受后的证据可用性)

AP2 固定规范中，争议核查已要求把 Checkout/Payment 的原许可和对应回执联结，并校验摘要。其保存与检索机制由部署方确定。AADP 草案也区分执行前状态检查与接收方签名确认。保留同等材料的强对照应采用同样的读者授权、证据范围与故障窗口。广义的历史证据与实时授权分界已有先例。当前两组配对支持本实现的阶段故障边界，尚无优势证据。[AP2 争议核查](https://github.com/google-agentic-commerce/AP2/blob/e1ea56db72a6385bce3e5c1112b3a56ce60acb43/docs/ap2/specification.md#dispute) · [AADP 状态模式与确认](https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00#section-7)

## GoalFloor 的顺序资源记账

触发证据是配置型未来义务保留的源码映射与原生回归。只在 `enforce` 且 GoalFloor 适用时讨论。设单一资源容量为 `C`，已用为 `S`，已预留为 `R`，当前仍为 OPEN 的认证义务成本和为 `F`。固定可读的目标、容量、义务定义、资源键和单位。候选成本由 W 的计划独立计算，记为 `c`。候选匹配的 OPEN 义务成本和记为 `M`。

源码在接受事务判定 `S+R+c+F−M≤C`，并把匹配义务置为 PENDING、资源增加预留 `c`。因此，接受前后的 `S+R+F` 之差为 `c−M`。若候选正好履行一个等成本义务，`M=c`，总量守恒。随后成功结算原子转移同量预留至已用，并把该义务置为 DONE，故 `S+R+F` 再次守恒。对同一账本上的连续成功步骤，若每条 OPEN 义务都有独立、可授权且能顺序完成的等成本动作，初始 `S+R+F≤C` 足以使这些动作逐条满足该容量不等式。存在合法动作、时窗、签发资格与外部成功属于条件；公式只证明容量门槛。[GoalFloor 判定](../../../../competition/core/goal_floor.py#L124-L186) · [接受及义务登记](../../../../competition/core/common_w.py#L294-L337) · [结算与资源变更](../../../../competition/core/common_w.py#L501-L527)

这一推导不适用于普通接受自动提供未来义务保证的解释。默认 `off` 不执行该规则，`shadow` 记录判定而不阻止接受。PENDING 或 BLOCKED 可阻止新接受，目标变更、取消、未知结果、跨资源或时间约束需要其他前提。命题限定一次匹配一个义务，多个目标组的共享动作需要另行核对其业务含义。现有 13 条原生回归全部通过，覆盖强制模式容量拒绝、影子模式、成功结算、挂起拒绝及并发单胜等。它们支持具体源码映射。容量守恒是条件推导，没有建立调度活性或独立新颖性。[完整回归输出](evidence/discovery/goal-floor-controls.log)

源码允许不同目标组使用相同的动作选择器。每个匹配项都必须具有成本 `c`，接受仍只预留一份 `c`，成功结算标记同次操作关联的全部目标组。若一次动作满足 `m>1` 个已认证等成本义务，记账量相应减少 `(m−1)c`。因此逐行总和只有在义务确实要求独立效果或具备可相加的成本下界时，才能解释为未来实际支出的下界。共享动作是否真正能履行多个义务取决于目标规则，当前原生回归未单列跨组匹配。[每组目标规则](../../../../competition/core/goal_floor.py#L80-L108) · [发布约束](../../../../competition/core/trusted_state.py#L110-L135) · [组级提交与结算](../../../../competition/core/common_w.py#L330-L337)

**成熟机制对照。** 对聚合量预留并维持数值边界已有 escrow 事务先例；有界计数器进一步用分配扣减权的方式处理副本。GoalFloor 此处可独立考察的字段是经 C 认证的义务如何通过同一动作映射至 W 的一次预留与多个目标组的状态变化。已有证据限于同账本接受与结算，缺少分布式数值不变量、业务目标可调度性与匹配成本的强对照，结构优势仍未建立。[Escrow 事务](https://www.cs.umb.edu/~poneil/EscrowTM.pdf) · [有界计数器](https://arxiv.org/abs/1503.09052)

**跨组实测。** 使用正常的 C 发布入口，为两个不同目标组分别签发一个成本为 1 的义务，二者匹配同一 IND 操作，容量为 2。冻结记录中两个目标引用均与实际发布结果一致。签署接受后资源从 `(reserved,spent)=(0,0)` 变为 `(1,0)`，两条链接都为 PENDING。一次本地模拟成功结算后资源为 `(0,1)`，两条链接都为 DONE。候选成本为 1，匹配前逐义务成本和为 2，扣除匹配后的剩余 floor 为 0。两次独立复跑的规范化 JSON 逐字节一致。样本说明，对有共同效果的认证义务，逐行成本和可以超过实现实际支出。业务义务的等效性仍由签发规则确定，结论限于此一个正常合成操作。[结果](evidence/discovery/goal-floor-cross-group.json)

## 动态权威与最终公开提交的特性扫描

本次批次在模型中确认两个直接相连的作用。签名声明及线性挑战把一次最终提交追溯到具体的持有者步骤。接受时的线性现行状态把同一次接受约束到仍可用的签名依赖。设 `Q` 为两条保证在同一接受事件上同时成立。在诚实注册、无密钥泄露、上游私有交接和单依赖单转换模型下，最终提交经过公开信道后仍得到 `Q`。其中签名来源由共享 scope 投影自动验证，动态现行性及签发、准备与冻结之间的对应由原公式的手工迹迁移给出。[模型与证明范围](formal/tamarin/PUBLIC_INGRESS_TRACE_TRANSFER.md#动态权威与公开最终提交)

共享 scope 的双操作见证排除了来源投影对「每个 scope 只准备一个操作」的依赖。来源投影没有权威可用性条件，该投影中的签名来源结论本身无法推出接受时仍有效。这将模型中的必要问题限定到两类独立约束，即一次公开提交的签署对应和接受点的现行状态。线性 nonce、票据或现行状态检查各自是否可被更简关系替代，仍需相同观察范围下的独立验证。Zanzibar 已将一致性和新鲜度纳入权限判定，对本批结果无需给出独立创新主张。下一可比较的问题是其他机制能否用相同信任和现行性预算维持同一组接受观察。[Zanzibar](https://www.usenix.org/system/files/atc19-pang.pdf)

## 依赖的阶段边界与历史版本共存

三候选联合生命周期见证把此前独立观察放在同一条合法路径上。POLICY 版本 0、1、2 对应的三份冻结记录共存，已经领取的操作在后续发布后仍保留原领取关联。在同一调度中，EVIDENCE 暂不可读时，不依赖它的 opA 首次领取成立，依赖它的 opB 可读历史但首次领取安排在恢复后。作用来自操作各自的依赖集合，以及模型将新领取、读取历史和已有领取重试定义为三个阶段。真实实现的重试入口仍检查调用授权；此处涉及的是已有领取的关联和状态，外部工具执行与结算需各自的前提。[三操作模型](formal/tla/README.md#三版本的联合生命周期见证) · [领取与读取源码](../../../../competition/core/common_w.py#L408-L421)

按阶段区分读取集合的充分条件可以同时解释版本共存和临时可用性的观察。它依赖不跨操作写入业务资源的模型边界，并受真实实现共享账本、时钟及读者授权的约束。该见证与现有快照或审计机制的差异仍需同等观察条件下的对照。[阶段边界配对](#配对验证审计与新领取的阶段分界)
