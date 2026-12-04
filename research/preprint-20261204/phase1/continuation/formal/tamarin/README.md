# 最小签发上下文模型

Tamarin 1.12.0 和 Maude 3.5.1 对 `honest_min.spthy` 完成全部两个引理。模型 SHA-256 为 `82775a33ac8ef7ccdd0992f220274c9a612f764292dace032edb73fc4995c49f`。

| 引理 | 结果 | 限定 |
| --- | --- | --- |
| `honest_accept_exists` | 可达，22 步 | 签发上下文、来源认证和授权可推进至一次抽象接受。 |
| `acceptance_has_matching_honest_issue` | `PROVED_SYMBOLIC`，7 步 | 每次抽象接受对应先前的同上下文 C 签发事件。 |

签名是符号理论。角色密钥诚实生成，无角色密钥泄露规则。公共网络输入在 W 处受签名和元组相等检查约束。通用 Equality restriction 将事件中的相等检查转成判定条件；它没有直接写入接受与签发的事件对应性质。此模型把 C 的权威事实发布简化成上下文签发，把 E 与 U 的输出简化为元组，并省略 V、G、X、prepare、版本发布、资格、时钟、事务和证据冻结。S0 的更新后再签发分支，以及 S1 完整角色覆盖仍欠验证。S2–S5 未在该模型中证明。

[工具原始输出](../../evidence/honest-min-tamarin.log)
