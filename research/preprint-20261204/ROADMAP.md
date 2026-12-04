# 从国赛交付到论文研究：推进路线（2026-12-04）

基线：main `b2b30dd5ed31389a0fb78f80005daaaa8ffa131b`；统一规范 competition/docs/final/competition-protocol.md。
本目录仅为研究材料，不替代协议正文或修改生产运行逻辑。

## 唯一主线
面向非确定性智能体，在明确可信边界内，利用密码学认证依赖与原子状态迁移保持动态任务约束，使动作接受可验证、可拒绝、可历史复算。不证明目标可达、规划正确、真实外部效果或全局 exactly-once。

## 推进优先级
1. P0 动态状态下的密码学关系一致性：抽象 Task/Policy/State/Action/Approval/Permit/RequiredDeps，研究依赖完整性、精确引用、接受时当前性以及最小必要关系；先做最小模型和消融反例，再用 Tamarin 证明关键认证性质。
2. P1 动态 GoalFloor：动态成本、版本变动、多 Goal 共享资源、共享义务和 UNKNOWN；先比较普通预算、最强静态预留及动态配额强基线。AND/OR 及共享义务是待验证探索，不预先加入协议；不负责证明可达性。
3. P1 历史授权可复算：StateRef/CheckRef/COMMIT/Acceptance，分别解决历史真实性、完整性、确定性复算；区分当前性和历史有效性，不把 W 的签名当作现实状态证明。
4. P0 工程正确性：交错结算缺陷（CORE_DEFECT_INTERLEAVED_SETTLEMENT.md），研究历史 checkpoint 的祖先证明或有序方案；检查 Goal 更新是否保持不变量，补足并发、恢复、活性与模型/实现映射。
5. P1 外部公开问题同性质复验：AADP currentness、AAE 动态状态复算、AP2-02/07、ACP-15、AP2 跨商家预算、CaMeL 合法动作组合问题；原生、合理增强、消融、完整四组公平基线，N/A 不算失败。

## 实施顺序
冻结基线 → 最小形式化反例搜索（TLA+/Tamarin，优先关系结构）→ 最小修正 → 动态强基线实验 → 按结果深入结构 → 严格证明及实现一致性 → 论文/预印本。Lean 4 仅在一般不变量值得证明时引入。不因工具数量或代码规模宣称贡献。

## 现有证据及限制
- DIFFERENTIAL_EFFECTIVENESS_REPORT.md：固定成本配对 20 条，普通 AADP 与 ZJJ off 均 6 条违反，最强静态 AADP 与 enforce 均 0 条；动态优势未证实。
- 10/10 真实签名非法关系组合被拒；签名单独基线是分析性基线，不是原生竞品缺陷。
- CAPABILITY_COVERAGE_REPORT.md：共同适用 10/12，跨域凭证及 LLM 端到端未充分验证。
- 交错结算缺陷未修复；正式 39 项为 2 PASS / 22 PARTIAL / 15 NOT_RUN。此前全量回归未单次全绿。
- 不增加演示场景，不堆砌 ZK/链/MPC，不重复固定成本验证，不重建协议。所有结论分开标注设计、模型、实际实现、第三方对照及未证实。

## 外部研究入口（待逐条重新核验版本和原文）
- AADP: https://datatracker.ietf.org/doc/html/draft-saha-aadp-04 ; https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00
- AAE: https://datatracker.ietf.org/doc/html/draft-kroehl-agentic-trust-aae-03
- AP2 issue: https://github.com/google-agentic-commerce/AP2/issues/207
- A Formal Analysis of Agent Payment Protocols: https://arxiv.org/abs/2609.00060
- CaMeL: https://arxiv.org/abs/2503.18813
- Tether: https://arxiv.org/abs/2611.25599
