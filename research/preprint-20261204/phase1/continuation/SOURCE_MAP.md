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

尚未逐字段追踪三种 Profile 的底层业务判定和编码规范，也未逐个核对签发入口、跨进程时钟、所有服务接线、数据库故障恢复或外部工具。这里的事务映射以共享同一权威数据库与 `TrustedState.tx()` 为前提。没有执行源码、模型或回归用例。
