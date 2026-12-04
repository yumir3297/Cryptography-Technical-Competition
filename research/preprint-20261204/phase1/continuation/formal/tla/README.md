# 原子接受的有限状态抽象

`Small.cfg` 固定 2 个候选、2 个上下文、3 个依赖键、每键版本标签 0 和 1，以及 `nextSeq < 6` 状态约束。两候选共享 POLICY，分别还要求 TASK、EVIDENCE。模型根据发布日志重建接受之前的依赖版本，并从独立的撤销与恢复事件重建可用性。每个接受见证与相同序列位置的接受事件核对。

TLC 2.19 完成模型检查，退出 0。报告生成 400,593 状态、44,409 个不同状态、队列剩余 0，完整搜索深度 6。资源参数为 2 workers、4 GiB Java heap、seed 1、fingerprint 0。模型 SHA-256 为 `765dccf2ec9ebb2c6f1ff13b3f4ac6cfec65682e323f86bd80815c73abbbe96e`，配置 SHA-256 为 `fd084780b1bc69fc01ba8197ec34913192591296fb9236fca060540af9b8d630`。

模型只处理固定上下文、发布与接受的序列、可用性和冻结版本见证。版本标签可重复切换，未建模真实记录的单调 revision、ref 和 active。签发、prepare、claim、重试、规则更新、否决覆盖、完整权威事务细节与独立范围覆盖见证仍缺失。结论仅为该抽象和配置的 `VERIFIED_BOUNDED`；G5 保持部分完成。未运行 medium 或非原子对照。

[检查输出](../../evidence/atomic-tlc-small.log) [SANY 输出](../../evidence/atomic-sany.log) [初次运行错误](../../evidence/atomic-tlc-initial.txt)
