# G3 独立轨迹与源码核对

审阅对象为 `57ce184` 的比赛源码和 continuation 内留存的运行证据。下面对照事件含义和校验位置。此次仅阅读源码、模型与日志，未运行模型、用例或轨迹。

| 轨迹 | 静态源码对应 | 可核对的已执行证据及限度 |
| --- | --- | --- |
| 正常签发、准备与新接受 | `competition/profiles/authorization_seed.py:179–190` 派生 Assessment、Basis、必要用途并准备正常认证链。 `competition/core/common_w.py:257–267` 认证提交并保存工单。 `competition/core/authorization.py:36–80` 重新构造上下文，核验派生依赖、复核与精确引用。 `competition/core/common_w.py:284–344` 在接受事务重新执行 guard，冻结 COMMIT、预留、outbox 和日志。 `:347–363` 后续尝试签发回执。 | [Tamarin 日志](evidence/honest-min-tamarin.log) 验证 `honest_accept_exists`（22 步）与 `acceptance_has_matching_honest_issue`（7 步）。证明针对简化的 C/E/U 上下文签发模型，未表达准备工单、独立 G 或必要 V、完整依赖与回执。 `competition/tests/test_common_w.py:19` 描述三 Profile 新接受与待领取 outbox 的真实回归；[基线摘要](evidence/baseline-unittest-summary.txt) 记录 37 项通过，但没有逐用例轨迹。 |
| 正常权威更新与接受排序 | `competition/core/trusted_state.py:67–74` 定义 `BEGIN IMMEDIATE` 与提交/回滚。 `:119–153` 在该事务域认证并替换权威状态，递增 revision、写日志。 `:164–170` 读取具体 active 行并验证 revision/ref。 `competition/core/common_w.py:284–344` 在同域重新核验与写入；提交较早的权威更新进入后续接受的当前视图，接受提交后的发布只影响后续当前状态。 `competition/core/w_state.py:11–30` 的 W 自有推进另计。 | [TLC 日志](evidence/atomic-tlc-small.log) 在当前有限配置下完成搜索，400,593 个生成状态、44,409 个不同状态、队列为空、深度 6。 `formal/tla/AtomicAcceptance.tla:21–59` 直接定义原子更新与接受，`:74–98` 用抽象历史核对冻结快照。该结果支持此配置内部的历史顺序一致性，未验证 SQLite 的具体线性化，也未附具名的正常更新竞争见证或逐项实现轨迹。 |
| 上下文不一致时阻断新接受 | `competition/core/authorization.py:36–55` 依据当前 Profile 与动作重建 ctx，并检查 scope、主体、Basis 和 Assessment。 `:56–78` 核对签发用途及各消息承诺的上下文、准确引用和受众。失败在 `competition/core/common_w.py:284–344` 的新接受事务内向外传播，`competition/core/trusted_state.py:67–74` 保持事务回滚。已存在请求的返回路径另有身份和请求绑定。 | [Tamarin 最小模型](formal/tamarin/honest_min.spthy) 第 60–80 行使用相等谓词限制接受，并证明接受的上下文有对应的先前诚实签发。此对应关系支持抽象性质；日志未提供独立的拒绝事件见证。TLC 的接受规则直接赋予正确上下文，不能替代源码中对输入不一致的判断证据。 |

## 验收缺口

[任务书](TASKBOOK.md) 第 405–407 行要求三类轨迹的独立复核，以及关系图、Graphviz 和字段—边—谓词—真实校验点映射。本次独立静态复核覆盖三类路径，并指出上述运行证据的限度。[关系图 JSON](typed_graph.json) 和 Graphviz 文件均已存在；关系图在本次核查之后补充选定边的性质和源码区间；字段与谓词表见 [GRAPH_PREDICATES.md](GRAPH_PREDICATES.md)。[源码映射](SOURCE_MAP.md) 和 [性质规格](PROPERTY_SPEC.md) 提供补充，高层 S0–S7 可定位，现已补充统一的前件、后件、信任条件和可证伪条件对照；复核分支可达性、更新后的重新授权与回执待签状态仍待后续实验。现有工具日志也不支持升级 G4/G5 全量验收。
