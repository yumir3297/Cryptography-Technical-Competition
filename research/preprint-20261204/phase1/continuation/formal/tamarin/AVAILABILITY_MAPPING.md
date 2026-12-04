# S5 判定与源码映射

冻结基线为 `57ce184`。W 在新接受事务内重验 guard。已有接受查询走同请求引用及身份检查，语义不产生新的接受。两条路径见 `competition/core/common_w.py:284–344`。

| 观测 | 源码判定 | 抽象对应 |
| --- | --- | --- |
| 权威来源 | `TrustedState.current` 缺行时报告 `STATE_UNAVAILABLE`，非活动行报告 `REVOKED`。还须核对正确信任域、发布证书和记录身份。 | 不可用与已知无效分开。模型若只区分可用性，撤销路径不计入结果。源码 `competition/core/trusted_state.py:164–170`。 |
| 当前身份资格 | `credential` 读取当前 KEY/ROLE 与应用目的、时窗等字段。 | 对照抽象的资格观测，不从候选自报权限派生。具体角色隔离、撤销与消息认证需单独验证。源码 `competition/core/trusted_state.py:172–189`。 |
| 事件时间 | `lo >= exp` 明确过期，否则要求 `iat <= lo` 与 `hi < exp`。 | 区间不确定与明确过期是不同结果。源码 `competition/core/event_clock.py:51–56`。 |
| 否决覆盖 | C 签署准确 ctx 和目的，W 重算适用目的并验证顺序、来源、签名和记录引用。覆盖不可确认为 `DENY_COVERAGE_UNKNOWN`，已确认适用否决为 `REVIEW_DENY`。 | 完整且无否决、完整且有否决、无法确认覆盖是三个状态。覆盖未知不能解释为已验证的空否决集合。源码 `competition/core/trusted_state.py:218–251`、`competition/core/authorization.py:79–81,108–128`。 |

抽象结论需配合可达性见证。正常接受、已知否决、每个被模型覆盖的未知输入均需单独出现。如果模型没有既有接受、恢复和完整权威发布历史，其结果只说明所建模的新接受判定。

此候选通过独立于 Accept 的场景事件记录判定输入。场景事件与对应守卫事实由同一规则产生，因而二者的一致耦合是模型前提。该模型检验分支可达性及判定规则组合，尚未验证发布、读取、证书、事务和事件日志之间的耦合关系。单个输入未知的样本也不能代表任意多个故障、恢复或跨阶段组合。

## 实跑结论

以 Tamarin 1.12.0 和 Maude 3.5.1 执行 `tamarin-prover --quiet --quit-on-warning --prove --stop-on-trace=BFS +RTS -N1 -RTS formal/tamarin/knowledge_availability.spthy`。模型 SHA-256 为 `49e64728bdcefc4792bc65538b09def3e73e008808c1f6505d3f33a3bc3a53c6`，退出 0，全部 12 条引理完成。

六条存在见证覆盖全部已知且无否决、全部已知且有否决，以及每一项各自未知。六条全轨迹引理确认接受有更早的四项已知读事件，同一新请求在已知否决或四类单项未知条件下均不被接受。这是有限判定图的证据，完整 S5 仍为 `INCONCLUSIVE`。[完整证明日志](../../evidence/g4/knowledge-availability.log)
