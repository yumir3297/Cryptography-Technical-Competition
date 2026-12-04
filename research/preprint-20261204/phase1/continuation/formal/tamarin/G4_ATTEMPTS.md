# G4 候选模型运行证据

既有 `honest_min.spthy` 的两个结果保持原适用范围。本轮另行建立直接认证链与权威状态子模型，二者没有组成同一安全定理。

| 候选模型 | 实际执行 | 结果 |
| --- | --- | --- |
| `direct_full.spthy` | `tamarin-prover --prove --quit-on-warning +RTS -N2 -RTS formal/tamarin/direct_full.spthy`。初稿提示有未绑定的 nonce，修订后重跑。 | 修订版加载、翻译和闭合，推导检查超过工具默认预算，严格模式退出 1。无 S1–S3 新结论。需独立完善无 V 签名的可选复核分支、权威依赖推导和逐条引用见证。 |
| `authority_currentness.spthy` | 使用 `--stop-on-trace=BFS`，分别尝试三条 exists-trace 和单条 `fresh_accept_exists`，外层预算 45 秒和 30 秒。 | 通过模型加载和推导检查，完成 sources saturation，在外层时限退出 142，无完整引理摘要。S0、S4 的新候选结果为 `INCONCLUSIVE`。 |

日志位于 [evidence/g4](../../evidence/g4/)。当前性子模型使用权威实例标识、线性版本状态、独立发布事件和分离的签发、prepare、accept 步骤。该抽象省略规范依赖身份、业务派生、认证主体与事务实现。在证实正常接受、更新后再授权、恢复后的可执行性之前，禁止用该候选提升 S0、S4 或 H1 状态。
