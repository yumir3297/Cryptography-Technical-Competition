# 源码与认证关系映射

审阅基线为 `57ce184`。以下是静态源码映射。源码位置均相对于该提交的仓库根目录。

| 关系或事件 | 主要源码位置 | 需要在研究抽象中保留的语义 |
| --- | --- | --- |
| 权威发布与当前版本 | `competition/core/trusted_state.py:67`、`:95`、`:100`、`:164` | C 的签名绑定 Profile、scope、namespace、key、记录和发布前版本。事务推进当前版本并写入发布日志。读取校验 active、证书及具体 revision/ref。KEY 的撤销墓碑限制同一键复活。 |
| W 所有的动态状态 | `competition/core/w_state.py:11`、`:24` | W 可变记录锚定未改变的 C 创始记录，独立校验 revision/ref。研究规格需分别处理 C 发布和 W 接受造成的版本推进。 |
| 业务依赖与复核用途 | `competition/profiles/authorization_pay.py:31`、`:111`、`:119`；`competition/profiles/authorization_scene.py:73`、`:88`、`:120` | PAY 从权威行和风险规则推导依赖与复核，并检查认证来源的嵌套依赖及合并一致性。PAY 的 Basis 依赖和消息依赖有不同投影。场景适配器使用场景读取及绑定规则，返回场景派生依赖和复核集合。 |
| 主体、签名、用途及上下文 | `competition/core/authorization.py:16`、`:36`；`competition/core/trusted_state.py:172` | 消息匹配指定角色、主体、密钥、Profile、scope 和签名类型。W 检查当前资格、动作约束和有效时窗，重新构造动作上下文并比对 Assessment 与 Basis。 |
| 审批、许可与证明引用 | `competition/core/authorization.py:55`–`:78` | 审批用途由权威规则确定。Authorization、IssueRequest、Permit 验证准确的审批与授权引用。ChallengeRequest、Challenge、CommitProof 分别验证用途、消息引用与会话关联。所有这些输入的消息依赖比较同一派生集合。 |
| 否决覆盖 | `competition/core/trusted_state.py:218`、`:229`；`competition/core/authorization.py:79` | 根认证覆盖与具体上下文和应有用途集合关联。覆盖读取核对记录数量、发布日志和已签消息，随后 guard 检查适用否决。 |
| 准备、授权入口与接受事务 | `competition/core/common_w.py:254`、`:257`、`:275`、`:284`；`competition/application/request_bound_w.py:6`、`:20`；`competition/application/local_runtime.py:164` | prepare 保存提交与工单绑定。接受入口验证 H 的工单证明及 nonce。IND 应用包装层检查当前提交。新接受在同一事务内重新派生、更新逻辑接受序号，冻结记录并写入意图、资源预留和 outbox。已有记录路径仍经入口认证及请求一致性检查。 |
| COMMIT 与 X 回执 | `competition/core/common_w.py:320`、`:327`、`:347` | COMMIT 保存 `checked_deps`、动作、引用与资格见证。回执在提交后签署冻结内容，包含 COMMIT 引用，回执自身 `body.deps` 为空。回执签署可能保持待处理。 |
| 领取边界 | `competition/core/common_w.py:395`、`:408`；`competition/core/w_state.py:20` | 领取另有资格、覆盖、时窗与工具信任检查。对 W 自己推进的状态使用限定的归属见证和 overlay。 |

尚未逐字段追踪三种 Profile 的底层业务判定、E 的所有来源签发分支和客户端审批界面，也未穷举服务接线、数据库故障恢复或外部工具。这里的事务映射以共享同一权威数据库与 `TrustedState.tx()` 为前提。没有执行源码、模型或回归用例。

## G1 签发、编码与时钟的精确定位

| 领域 | 冻结源码区间 | 观察与建模限制 |
| --- | --- | --- |
| 规范编码及标识 | `competition/support/wire.py:58–86`、`:88–104` | 签名规范编码为排序键的紧凑 UTF-8 JSON，键限 ASCII，值采用受约束的字典、列表、字符串和布尔值。字节解析拒绝重复键并验证规范编码；接收已解析对象的路径应另追其解析入口。Base64url 编码按字节长度核验。KEY、对象、记录与动作摘要分别使用域标识。 |
| 签名构造与验证 | `competition/support/wire.py:106–145`、`:154–187`；`competition/core/signer_broker.py:74–89` | Envelope 签名覆盖 `ZJJ-SIG-v1`、protected 和 body；摘要引用定位内容，验签独立完成。严格验签还检验公钥点、签名点和标量编码。历史 Identity 签发默认使用 ZJJ-AAP；比赛 broker 签发绑定比赛 proto。符号模型需分别保留认证域和用途，字节级验证另作假设。 |
| 固定 scope 与角色 | `competition/support/broker_policy.py:38–46`；`competition/core/trusted_state.py:9–23`、`:172–189`；`competition/core/authorization.py:16–25`、`:36–48` | Envelope 的通用解析约束 scope 形状及 Profile 对应场景。比赛 guard 另校验完整固定 scope、消息类型、角色、主体和密钥，并依据当前 KEY/ROLE 行检查用途及动作业务约束。 |
| broker 签发前件 | `competition/core/signer_broker.py:22–42`、`:44–57`、`:60–89` | 角色 roster 绑定持钥者。调用证明认证具体 Profile、scope、主体和待签对象与动作的请求摘要，消费限时 nonce。签发前校验角色类型、Schema、动作绑定及当前资格，完成前重新收紧时窗。broker 不做业务审批决定或独立推导完整依赖；性质若依赖诚实 U/V 的业务决定，须另定义其来源和前件。 |
| 正常签发组装 | `competition/profiles/authorization_seed.py:71–88`、`:93–108`、`:179–190` | 初始化的正常轨迹由权威适配器计算 Assessment、Basis 和复核用途，按用途签发 Review，随后组装 Authorization、IssueRequest、Permit、ChallengeRequest、Challenge 与 CommitProof。可选 preapprover 在发出调用挑战前看到待签消息，正常轨迹的组装不能自动外推成所有 broker 调用的业务前件。 |
| C 认证时间与最终时窗 | `competition/core/signing.py:66–77`、`:88–113`；`competition/core/trusted_state.py:76–78`；`competition/core/event_clock.py:6–56`；`competition/core/common_w.py:68–87`、`:313–324` | 本机 C 签名样本绑定运行实例、Profile、完整 scope、操作、阶段和引用；验证在调用事务内消费单调样本序号并维护时间下界。单调时龄扩大时间区间，整体满足 `iat <= lo <= hi < exp` 才通过；接受末端重新核窗口。C 样本序列、W 的接受序号与 SQLite 写入序列具有不同证据语义。时钟服务使用同机墙钟和单调钟。 |
| X 已提交回执 | `competition/core/common_w.py:347–363`；`competition/core/common_receipt.py:61–72`、`:81–113` | 当前公共 W 回执路径调用专用 X 签名进程，后者从只读账本读取已提交记录并校验冻结内容、主体资格和时窗，W 再核签名及冻结内容。历史 `competition/core/signing.py:114–132` 使用另一张接受表，单独保留历史适用范围。 |

## 比赛代码与 R2 的关系

`competition/support/schema.py:48–61` 从保留的 R2 2.6 definitions 派生比赛视图，将核心 Envelope 的 protected.proto 固定为 ZJJ-CORE-COMP-1。签名域以及动作与记录哈希的基础定义继续使用原约定；proto 位于签名保护范围内。业务差异包括认证输入统一声明完整派生依赖、Acceptance 的 deps 为空而依赖和资格见证固定于 COMMIT、Review 的比赛受众为 H/G/X、每阶段重验资格窗口，以及应用身份挑战与回执、状态投影各有自己的职责与证据边界。历史 R2 要求按类型解释依赖，Review 受众还要求实际 U，资格时间继承、签名 Result/AUDITBundle 及正式 F/U 语义各有独立义务。R2 对照及边界见 `competition/docs/final/r2-application-mapping.md:5–22`；当前验证路径见 `competition/core/authorization.py:56–81` 与 `competition/core/common_w.py:320–329`、`:528–542`。这些是 G1 静态审阅结论，尚无对应的本轮运行证据。
