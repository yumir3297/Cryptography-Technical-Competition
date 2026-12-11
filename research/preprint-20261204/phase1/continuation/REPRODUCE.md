# Reproduction notes

## 统一复验入口

入口用固定的运行目录和参数执行清单中的对照，运行输出写入独立目录。可以用 `--list` 查看检查项，用 `--group` 或 `--case` 选取检查。采用已安装项目依赖的研究 Python 解释器。每次使用一个外部结果目录，避免把运行生成物写入源码树。

```sh
phase1=research/preprint-20261204/phase1/continuation
python "$phase1/scripts/run_checks.py" --list
python "$phase1/scripts/run_checks.py" --group manifest --case baseline_relation_enumeration_exact \
  --output "$(mktemp -d)"
```

运行全部已登记项时，须预先配置 PATH 上的 Node、Tamarin、Maude、Java，以及固定的 `TLA_JAR`。外部测试使用各自固定 Git 提交与隔离 Python 环境，分别通过 `AP2_CHECKOUT`、`AP2_PYTHON`、`ONEDOOR_CHECKOUT`、`ONEDOOR_PYTHON` 指定。ACP 公开样例校验需要 `ACP_CHECKOUT` 的干净检出。依赖版本和独立命令见下文及环境记录。

```sh
python "$phase1/scripts/run_checks.py" --all --output "$(mktemp -d)"
```

每个检查项的预期退出码和输出条件独立核对。预期否定的工具探针或用于确认正常调度可达性的见证，只有出现指定结果才通过该检查项。缺少依赖、超时、验证失败分别保留输出及状态，后续检查继续运行。复验结果说明目录内的已登记项是否重现，闸门及总体研究结论仍依据证据范围单独验收。[检查清单](scripts/reproduction_checks.json)

Run from the repository root. The baseline focused suite was invoked with the four-module command below; its captured output is in `zjj-research-tools/evidence/baseline-unittest.log`.

```bash
../zjj-research-tools/venv/bin/python -m unittest -v \
  competition.tests.test_common_authorization competition.tests.test_pay_authorization_adapter \
  competition.tests.test_scene_authorization_adapter competition.tests.test_w_acceptance_races
```

Observed baseline result: 37 tests, exit 0, 80.712 seconds.

TLC was run against the independent toy smoke models (not protocol models). From `zjj-research-tools/`:

```bash
java -cp tla2tools.jar tlc2.TLC -config ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/Passing.cfg ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/Passing.tla
java -cp tla2tools.jar tlc2.TLC -config ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/FalseInvariant.cfg ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/FalseInvariant.tla
```

Expected observed outcomes: passing toy exits 0 with 1 distinct state; false invariant reports a violation and exits 12 with 2 distinct states. Rerun logs are retained under `continuation/evidence/smoke/`. The initial sandbox RMI failure (exit 255) is historical setup evidence; it is not the final model-check result.

Official tool references specified by the taskbook: [TLA+ releases](https://github.com/tlaplus/tlaplus/releases), [TLA+ command-line use](https://github.com/tlaplus/tlaplus/blob/master/USE.md), and [Tamarin installation manual](https://tamarin-prover.com/manual/master/book/002_installation.html). The recorded local JAR digest is not claimed as a published upstream checksum.


With the verified Tamarin and Maude directories on PATH, run from the repository root.

```bash
smoke=research/preprint-20261204/phase1/continuation/evidence/smoke
tamarin-prover --prove +RTS -N2 -RTS "$smoke/exists_trace.spthy"
tamarin-prover --prove +RTS -N2 -RTS "$smoke/false_assertion.spthy"
```

Require summaries `exists_trace (exists-trace): verified` and `intentionally_false (all-traces): falsified`, respectively. Both return exit 0.

Recreate the original finite enumeration from the frozen checkout.

```bash
phase1=research/preprint-20261204/phase1
observed=$(mktemp)
node "$phase1/relation_model.js" > "$observed"
python3.13 - "$phase1/results.json" "$observed" <<'PY'
import json
import sys
from pathlib import Path

expected, observed = [json.loads(Path(path).read_text()) for path in sys.argv[1:]]
assert expected == observed
print("baseline JSON identical")
PY
```

Run the minimal symbolic model from the research continuation directory.

```bash
tamarin-prover --quit-on-warning --prove +RTS -N2 -RTS formal/tamarin/honest_min.spthy
```

The expected model-specific lemma results are `honest_accept_exists: verified` and `acceptance_has_matching_honest_issue: verified`. The exact tool output includes a lemma quantifier and step count.

For the finite atomic ordering abstraction, copy `formal/tla/AtomicAcceptance.tla` and `formal/tla/Small.cfg` from this directory to a fresh scratch directory. Run there with `TLA_JAR` set to the verified JAR's absolute path.

```bash
java -cp "$TLA_JAR" tla2sany.SANY AtomicAcceptance.tla
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
  -workers 2 -seed 1 -fp 0 -config Small.cfg AtomicAcceptance
```

The recorded run exits 0 with 44,409 distinct states, an empty queue and depth 6. See the model README for constraints.

From the continuation directory, with the pinned Tamarin and Maude on PATH, reproduce the two G4 abstract state results.

```bash
tamarin-prover --quiet --quit-on-warning --prove +RTS -N1 -RTS formal/tamarin/authority_currentness_finite.spthy
tamarin-prover --quiet --quit-on-warning --prove --stop-on-trace=BFS +RTS -N1 -RTS formal/tamarin/knowledge_availability.spthy
shasum -a 256 -c MANIFEST.sha256
```

The first model reports seven verified lemmas for the finite authority phase graph. The second reports twelve verified lemmas for availability and denial verdicts. These are separate models. Full authentication chain, authority lifecycle, and implementation checks require separate evidence.

For G5 Medium, copy `formal/tla/MediumAcceptance.tla` and `formal/tla/Medium.cfg` to a fresh scratch directory. Run there with the pinned absolute `TLA_JAR` path.

```bash
java -cp "$TLA_JAR" tla2sany.SANY MediumAcceptance.tla
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
  -workers 2 -seed 1 -fp 0 -coverage 1 -config Medium.cfg MediumAcceptance
```

Expect exit 0 with 512,424 distinct states, an empty queue and search depth 6 for the recorded configuration. Adding `-coverage 1` to the original Small command reproduces its action-coverage run.

For the three G5 permitted-schedule witnesses, copy `MediumAcceptance.tla`, `MediumWitness.tla`, and the three named configs to a new scratch directory. With the pinned `TLA_JAR`, run this loop there.

```bash
for witness in PolicyThenAccept AcceptThenPolicy TwoAcceptsAcrossPolicy; do
  code=0
  java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
    -workers 1 -seed 1 -fp 0 -config "$witness.cfg" MediumWitness || code=$?
  test "$code" = 12 || exit 1
done
```

For each run, also match the reported invariant to `No` followed by the config name. The intentional negation tests normal reachability in the existing atomic transition system. Inspect the trace for action order and frozen POLICY versions.

From the repository root with the pinned Python dependencies installed, run the two isolated CommonW positive schedules.

```bash
python research/preprint-20261204/phase1/continuation/implementation/common_w_positive_schedule.py
```

Expect exit 0 and `passed: true`, two committed acceptances across separate seeded runs, and zero tool invocations. Signed record references are generated per run.

From the checkout root with Python 3.13 and the locked research dependencies, run the G6 authenticated fixture comparison and normal-message inventory.

```bash
python research/preprint-20261204/phase1/continuation/exploration/authenticated_representation_comparison.py
python research/preprint-20261204/phase1/continuation/exploration/projection_inventory.py
```

Expect agreement on 27 comparable fixture snapshots, UNKNOWN for an unavailable complete-set object, and 62 verified normal signatures in the default inventory. See G6_RELATION_GROUPS.md for scope and byte counts.

For the existing CommonW normal-lifecycle and recovery controls, run these tests from the checkout root with the pinned Python environment.

```bash
python -m unittest -v \
  competition.tests.test_common_w.SharedWTests.test_three_profiles_share_real_acceptance_and_pending_outbox_transaction \
  competition.tests.test_common_w.SharedWTests.test_full_chain_exec_query_and_once_settlement_three_profiles \
  competition.tests.test_w_recovery.WRecoveryTests.test_three_profiles_lost_ack_query_same_fact_without_new_exec \
  competition.tests.test_w_recovery.WRecoveryTests.test_actual_w_exit_after_commit_recovers_exact_frozen_acceptance \
  competition.tests.test_common_receipt.CommonReceiptTests.test_committed_receipt_is_signed_by_actual_other_process
```

The recorded run had five passing test methods. The fixture tool effects are local simulations and the crash test uses an isolated worker process.

For ordinary availability and time-failure controls, run these existing fixture tests.

```bash
python -m unittest -v \
  competition.tests.test_common_w.SharedWTests.test_delayed_final_acceptance_guard_cannot_publish_a_stale_time_sample \
  competition.tests.test_w_recovery.WRecoveryTests.test_unknown_query_preserves_resource_flight_and_creates_no_effect \
  competition.tests.test_event_clock.EventClockSafety.test_interval_crossing_expiry_is_unknown_and_expired_lo_is_false
```

The first invocation named the clock test class incorrectly and exited 1. With the class name corrected, all three tests passed.

Repeat the two serialized ROLE publication schedules ten times from the checkout root.

```bash
for sample in {1..10}; do
  python research/preprint-20261204/phase1/continuation/implementation/common_w_positive_schedule.py || exit 1
done
```

Expect ten JSON lines with two committed schedules per line. These are serialized positive controls, each with a fresh temporary store.

Run the normal CommonW freeze and retry comparison from the checkout root.

```bash
python research/preprint-20261204/phase1/continuation/implementation/normal_freeze_oracle.py
```

Expect exit 0 and `passed: true` for PAY-1, IND-DEMO-1 and MED-DEMO-1. Each profile uses one fresh temporary store with one committed acceptance, one outbox entry and zero attempts or effects.

## Clean checkout and evidence integrity

Check out the research branch in a fresh directory and record the exact commit. The baseline source commit is in `RESULTS.json`. Create a Python 3.13 venv outside the checkout and install the research packages listed in `evidence/pip-freeze.txt`. Use the versions and tool checksums in `ENVIRONMENT.md`, with Tamarin and Maude on PATH and `TLA_JAR` set to the absolute verified JAR path. The explicit commands above run the individual checks. The original 37-test command uses the local sibling venv path from the first run; substitute the fresh venv interpreter in a new checkout.

From the continuation directory:

```bash
python3.13 scripts/verify_manifest.py
shasum -a 256 -c MANIFEST.sha256
```

This checks artifact content and structured result references. Read each proof summary and model checker result against its expected result. In particular, Tamarin exit 0 can accompany a falsified lemma and is insufficient by itself. To repeat the Medium check with a second fingerprint, use the Medium command above with `-seed 2 -fp 1` and omit `-coverage 1`. The expected distinct count is 512,424 at the same state bound.

The two individually verified honest-chain existence lemmas can be replayed from the continuation directory. Use an outer wall-clock budget of 600 seconds per run.

```bash
for lemma_name in required_review_accept_exists no_review_accept_exists; do
  tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 \
    --lemma="$lemma_name" --prove="$lemma_name" --stop-on-trace=BFS +RTS -N2 -RTS \
    formal/tamarin/honest_chain_witness.spthy
done
```

Check each selected lemma's `verified` line. Unselected lemmas remain `analysis incomplete` in these runs.

To check the two private honest-chain correspondence lemmas in a separate run:

```bash
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 \
  --lemma=no_review_accept_has_honest_start --lemma=review_accept_has_honest_v_review \
  --prove=no_review_accept_has_honest_start --prove=review_accept_has_honest_v_review \
  +RTS -N2 -RTS formal/tamarin/honest_chain_witness.spthy
```

Require both selected lemma summaries to report verified. These properties concern private honest handoff and do not cover the complete public-network protocol.

From the repository root run the normal PAY independent dependency comparison.

```bash
python research/preprint-20261204/phase1/continuation/implementation/pay_dependency_oracle.py
```

Expect exact dependency and review-purpose agreement for CLEAR, FLAG and INSUFFICIENT, with committed acceptances and zero effects.

### 报文引用修订模型的全轨迹引理

在交付目录使用已固定的 Tamarin 和 Maude，外层时间上限为 600 秒。两个选中引理应分别报告 `verified (3 steps)`。

```sh
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 \
  --lemma=no_review_accept_has_honest_start --prove=no_review_accept_has_honest_start \
  --lemma=review_accept_has_honest_v_review --prove=review_accept_has_honest_v_review \
  --stop-on-trace=BFS +RTS -N2 -RTS formal/tamarin/honest_chain_wire_witness.spthy
```

要复跑两条存在引理，每次只保留一组 `--lemma` 与 `--prove`。选择 `required_review_accept_exists` 应见 8 步，选择 `no_review_accept_exists` 应见 7 步。原样输出的 gzip 文件和验证摘要均存于 `evidence/g4/`。

### IND 与 MED 权威依赖的独立预期

从仓库根目录使用已固定依赖的 Python 3.13 环境运行。预期三案均通过，依赖数依次为 18、21、21。

```sh
python research/preprint-20261204/phase1/continuation/implementation/scene_dependency_oracle.py
```

### G5 同账本共享 POLICY 双接受

从仓库根目录使用已固定依赖的 Python 3.13 环境运行。预期同一 POLICY 键的两个精确引用分别绑定 revision 1 和 2，两个操作均 `COMMITTED`，21 项依赖分别冻结，首次冻结记录在后续提交后内容一致，工具执行调用为零。

```sh
python research/preprint-20261204/phase1/continuation/implementation/shared_policy_positive.py
```

### G6 多签发者的完整列表与完整根

从仓库根目录使用已固定依赖的 Python 3.13 环境运行。输出包括 20 个签发者数量与依赖数量组合，每个组合按三种对象传输方式计量。对象可用时，两种编码在每个组合的三个权威读数样例上给出相同判定。根对象不可用时，依赖全现行的对照中，直接列表返回 `ACCEPT`，根候选返回 `UNKNOWN`。

```sh
python research/preprint-20261204/phase1/continuation/exploration/multisigner_representation_comparison.py
```

### G7 外部原生测试

将 [onedoor](https://github.com/shamiksaharcciit-oss/onedoor) 检出到独立目录的 `38acd847372067d74fbc9ae99b8cab3843778406`，将 [AP2](https://github.com/google-agentic-commerce/AP2) 检出到另一目录的 `e1ea56db72a6385bce3e5c1112b3a56ce60acb43`。两者各建立 Python 3.13.16 虚拟环境。将各自的固定依赖清单安装到相应环境。在两份检出的仓库根目录分别执行以下命令。[onedoor 依赖清单](evidence/g7/external-onedoor-requirements.txt) · [AP2 依赖清单](evidence/g7/external-ap2-requirements.txt) · [onedoor 运行记录](evidence/g7/external-onedoor-native.log) · [AP2 运行记录](evidence/g7/external-ap2-native.log)

onedoor 预期 3 项通过。禁用插件自动加载时，配置中的 pytest-asyncio 选项会产生一条警告。

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -vv -p no:cacheprovider \
  tests/permit/test_recipient.py::test_a_valid_permit_from_end_to_end_is_verified \
  tests/permit/test_recipient.py::test_a_repeated_presentation_with_the_same_content_digest_returns_the_stored_result \
  tests/permit/test_recipient.py::test_status_checked_currentness_could_not_be_checked
```

AP2 预期 4 项通过。

```sh
PYTHONPATH=code/sdk/python PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -vv -p no:cacheprovider \
  code/sdk/python/ap2/tests/payment_mandate_chain_tests.py::test_full_payment_end_to_end \
  code/sdk/python/ap2/tests/checkout_mandate_chain_tests.py::test_full_checkout_end_to_end \
  code/sdk/python/ap2/tests/issuer_jwt_hash_tests.py::test_issuer_jwt_hash_chain_without_redaction_verifies \
  code/sdk/python/ap2/tests/constraints_tests.py::test_payment_reference_match
```

### G7 AP2 精确 Checkout 引用的正向重建

使用上一节同一 AP2 提交与虚拟环境。在本研究仓库根目录运行，将 `AP2_CHECKOUT` 设为 AP2 源码检出目录，`AP2_PYTHON` 设为其测试虚拟环境内的解释器。程序只输出判定，密钥、令牌和交易数据均为本地样例。预期两条委托链的违例数组为空，商户 Checkout JWT 的摘要与 Open Checkout Mandate 的摘要分别匹配各自的字段。

```sh
PYTHONPATH="$AP2_CHECKOUT/code/sdk/python" "$AP2_PYTHON" \
  research/preprint-20261204/phase1/continuation/implementation/ap2_checkout_positive.py
```

### G4 私有交接模型的精确消息体溯源

从交付目录使用固定的 Tamarin 和 Maude，外层上限为 300 秒。两条存在引理检查同一模型的两种授权路径可达。两条全轨迹引理分别检查授权判定所用的四个有类型消息体是否由相应角色按序签发，以及关联的 attempt、session、nonce 是否一致。

```sh
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 --stop-on-trace=BFS \
  --lemma=no_review_accept_exists --prove=no_review_accept_exists \
  --lemma=required_review_accept_exists --prove=required_review_accept_exists \
  --lemma=no_review_exact_provenance --prove=no_review_exact_provenance \
  --lemma=review_exact_provenance --prove=review_exact_provenance \
  +RTS -N2 -RTS formal/tamarin/honest_chain_exact_provenance.spthy
```

### G5 同一操作的 POLICY 更新后重新准备

将 `MediumAcceptance.tla`、`MediumReprepare.tla`、`ReprepareSafety.cfg` 和 `ReprepareWitness.cfg` 复制至新的临时目录。在该目录使用现有绝对路径 `TLA_JAR`。

```sh
java -cp "$TLA_JAR" tla2sany.SANY MediumReprepare.tla
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
  -workers 1 -seed 1 -fp 0 -config ReprepareSafety.cfg MediumReprepare
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
  -workers 1 -seed 1 -fp 0 -config ReprepareWitness.cfg MediumReprepare
```

安全配置应退出 0，检查 96,176 个不同状态并清空队列。见证配置应退出 12 且报告 `NoReprepareAfterPolicy` 被违反。核对输出中的五步历史及最终冻结的 POLICY 版本 1。

### G6 有限观察语料的关系子集枚举

在仓库根目录使用 Python 3.13。标准输出包括九个抽象场景、全部 1,024 个子集及其冲突类。单看业务判定应有 272 个可区分子集，同时保留审计归属应有 56 个。完整输出的散列及逐条删除场景的敏感性复算已归档。

```sh
python3.13 research/preprint-20261204/phase1/continuation/exploration/relation_observability_search.py
```

### G7 请求边界既有续签与恢复回归

从仓库根目录使用已固定依赖的研究 Python 运行以下两个同步用例。预期两项均通过。第一项等待样例短链到期，再验证原 Permit 下的重新签发，第二项核对已接受重试的原冻结回执。

```sh
python -m unittest -v \
  competition.tests.test_submission_renewal.SubmissionRenewalTests.test_expired_short_chain_renews_using_original_permit \
  competition.tests.test_submission_renewal.SubmissionRenewalTests.test_accepted_packet_never_changes_and_recovery_retains_frozen_core
```

### G7 请求边界两条重新准备路径

从仓库根目录用固定的研究 Python 环境运行。两案各断言一次接受及零工具效果。同操作短链案应得到提交版本 2，政策更新新分配案应冻结 POLICY 与 TASK 的版本 2。已签对象和临时标识不写入结果。

```sh
python research/preprint-20261204/phase1/continuation/implementation/request_bound_reprepare.py
```

### G4 受保护对象的私有交接溯源

将 `formal/tamarin/honest_chain_protected_refs.spthy` 复制到新目录，在该目录使用固定的 Tamarin 1.12.0 和 Maude 3.5.1，外层上限 420 秒。两条可达性引理预期分别为 8 步、9 步，两条受保护对象溯源引理按同一分支各为 8 步、9 步。

```sh
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 --stop-on-trace=BFS \
  --lemma=no_review_accept_exists --prove=no_review_accept_exists \
  --lemma=required_review_accept_exists --prove=required_review_accept_exists \
  --lemma=no_review_protected_provenance --prove=no_review_protected_provenance \
  --lemma=review_protected_provenance --prove=review_protected_provenance \
  +RTS -N2 -RTS honest_chain_protected_refs.spthy
```

### G4 CommonW 接受事务的单依赖边界

复制 `formal/tamarin/common_w_acceptance_boundary.spthy` 到新的临时目录。在该目录使用固定的 Tamarin 1.12.0 和 Maude 3.5.1，外层上限 300 秒。应看到四条存在引理、五条全轨迹引理均为 `verified`。

```sh
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=180 \
  --stop-on-trace=BFS --prove +RTS -N2 -RTS common_w_acceptance_boundary.spthy
```

统一复验目录中的用例名是 `tamarin_g4_common_w_acceptance_boundary`。

### G4 受保护签名链与 CommonW 接受联合尝试

从新目录运行复制后的 `protected_chain_common_w.spthy`，使用固定 Tamarin 与 Maude。先按日志中的严格命令检查良构（外层 300 秒），再按同一日志中的证明命令选取四条引理（外层 560 秒）。原实验的严格检查通过，证明超时。证明判定以引理摘要为准。[命令与证据](evidence/g4/protected-chain-common-w.log)

当前模型在五处私有交接前提使用 `no_precomp`。以日志中的同一证明命令运行该模型，外层上限 480 秒。预期四条选中引理均显示 `verified`。解压原版归档可复跑前述超时实验。[当前模型命令与结果](evidence/g4/protected-chain-common-w-no-precomp.log) · [原版模型](evidence/g4/protected-chain-common-w-original.spthy.gz)

### G4 动态权威与受保护签名链

将 `formal/tamarin/protected_chain_current_authority.spthy` 复制到临时目录。使用固定的 Tamarin 和 Maude，按摘要中的命令逐条选择引理。首轮外层上限为 500 秒，预期三条存在引理和三条全轨迹引理验证成功。[命令与结果](evidence/g4/protected-chain-current-authority.log)

同一模型的第二轮选取新接受的有序溯源与票据和冻结对应引理，外层上限 450 秒。预期两条均显示 `verified`。[命令与结果](evidence/g4/protected-chain-current-authority-provenance.log)

上述动态模型两轮的原始文件可从 `evidence/g4/protected-chain-current-authority-original.spthy.gz` 解压到临时目录，文件名保存为 `protected_chain_current_authority.spthy`。当前新增观察和引理的版本可用 550 秒外层上限复验，预期八条选中引理均为 `verified`。[当前模型命令与结果](evidence/g4/protected-chain-current-authority-prefix.log)

### G4 IND/MED 静态依赖投影

复制 `formal/tamarin/scene_dependency_projection.spthy` 到新的临时目录，按日志中的命令用固定 Tamarin 和 Maude 运行，外层上限为 180 秒。预期五条存在引理及三条全轨迹引理全部显示 `verified`。[复验命令与结果](evidence/g4/scene-dependency-projection.log)

### G4 PAY 报文与 Basis 依赖投影

使用固定的 Tamarin 和 Maude，将 `formal/tamarin/pay_dependency_projection.spthy` 复制到新目录。按日志中的命令运行，外层上限为 180 秒。预期四条存在引理和三条全轨迹引理显示 `verified`。统一复验用例为 `tamarin_g4_pay_dependency_projection`。实现正向对照可用 `g7_pay_dependency_oracle` 复跑。[命令与结果](evidence/g4/pay-dependency-projection.log)

### G4 PAY 历史分类的实现对照

从交付目录运行 `python3.13 implementation/pay_history_oracle.py`，使用已安装竞赛依赖的环境。统一复验用例为 `g4_pay_history_oracle`。预期 1,302 个用例和零处差异。[归档结果](evidence/g4/pay-history-oracle.json)

### G5 检查与提交分离的原子性对照

将 `AtomicAcceptance.tla`、`AcceptanceCheckCommit.tla`、`Small.cfg`、`Unchecked.cfg` 和 `Rechecked.cfg` 复制到新目录。在该目录使用固定的 `TLA_JAR`，按以下命令复验。Unchecked 预期退出 12 并报告 `AtomicHistoricalSnapshot`，其余两组均预期退出 0、队列为零。

```sh
java -cp "$TLA_JAR" tla2sany.SANY AcceptanceCheckCommit.tla
java -Xmx4g -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config Small.cfg AtomicAcceptance
java -Xmx4g -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config Unchecked.cfg AcceptanceCheckCommit
java -Xmx4g -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config Rechecked.cfg AcceptanceCheckCommit
```

统一复验目录提供 `tlc_check_commit_unchecked` 和 `tlc_check_commit_rechecked` 两个用例。

### G5 POLICY 发布与接受并发

从仓库根目录使用已安装竞赛依赖的解释器运行 `python research/preprint-20261204/phase1/continuation/implementation/policy_acceptance_concurrency.py`。统一复验用例为 `g5_policy_acceptance_concurrency`。预期 3 次 `COMMITTED`、3 次 `STALE`，且所有样本均无外部效果。[结果](evidence/g5-policy-acceptance-concurrency.json)

### G5 提交、回执和领取的生命周期边界

将 `AcceptanceLifecycle.tla` 和 `Lifecycle*.cfg` 复制到临时目录。在该目录使用固定的 `TLA_JAR`，运行 `java -cp "$TLA_JAR" tla2sany.SANY AcceptanceLifecycle.tla`。TLC 命令为 `java -Xmx4g -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config Lifecycle.cfg AcceptanceLifecycle`。安全配置预期退出 0。其余三个配置预期退出 12，各自给出否定见证谓词的轨迹。统一复验用例以 `tlc_lifecycle_` 开头。

### G5 三候选跨 POLICY 与复核条件

将 `MediumAcceptance.tla`、`MediumPolicyProgression.tla` 和两个 `MediumPolicyProgression*.cfg` 复制到新的临时目录。使用固定 `TLA_JAR`。统一复验用例为 `tlc_medium_policy_progression_safety` 与 `tlc_medium_policy_progression_witness`。安全用例预期退出 0，见证用例预期退出 12 并报告第九个状态。

```sh
java -cp "$TLA_JAR" tla2sany.SANY MediumPolicyProgression.tla
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config MediumPolicyProgressionSafety.cfg MediumPolicyProgression
java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 -config MediumPolicyProgressionWitness.cfg MediumPolicyProgression
```

### G6 具体 Review 引用的 Guard 对照

从仓库根目录使用安装了竞赛依赖的解释器运行 `python research/preprint-20261204/phase1/continuation/exploration/exact_review_reference.py`。统一用例名为 `g6_exact_review_reference`。四组都应报告业务观察相等以及 Review 和审计链引用不同。[归档结果](evidence/g6/exact-review-reference.json)

### G6 从真实签名引用恢复依赖列表

从仓库根目录运行 `python research/preprint-20261204/phase1/continuation/exploration/retained_dependency_fields.py`，使用安装竞赛依赖的解释器。统一复验用例为 `g6_retained_dependency_fields`。预期七条完整签名链、14 个配置与 1,408 个子集。[归档结果](evidence/g6/retained-dependency-fields.json)

### G6 真实依赖集合的完整根编码

从仓库根目录用安装竞赛依赖的解释器运行 `python research/preprint-20261204/phase1/continuation/exploration/signed_root_fixture.py`。统一复验用例为 `g6_signed_root_fixture`。应看到 21 个判定相同样本和 7 个根缺失差异。[结果](evidence/g6/signed-root-fixture.json)

### G6 三种依赖表示的动态状态对照

将 `DependencyRepresentations.tla` 和对应的三个 `DependencyRepresentations*.cfg` 复制到新目录。统一复验用例以 `tlc_dependency_representations_` 开头。Safety 预期退出 0，RootOutage 和 LocalBaseline 预期退出 12。可按下列命令逐个运行。

```sh
java -cp "$TLA_JAR" tla2sany.SANY DependencyRepresentations.tla
for variant in Safety RootOutage LocalBaseline; do
  java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC -workers 1 -seed 1 -fp 0 \
    -metadir "states-$variant" -config "DependencyRepresentations$variant.cfg" DependencyRepresentations
done
```

### G7 完整签名链的依赖与提交投影矩阵

从仓库根目录运行 `python research/preprint-20261204/phase1/continuation/implementation/accepted_projection_matrix.py`，使用安装竞赛依赖的解释器。统一用例为 `g7_accepted_projection_matrix`。应看到七条接受路径全部通过，46 份原链报文和七份回执通过校验。[结果](evidence/g7/accepted-projection-matrix.json)

### G7 ACP 委托认证的公开样例

将 `ACP_CHECKOUT` 设为干净的 ACP 固定提交 `7fdd78df677a94dce04c770644b0fbbb1401272b` 的本地目录。在仓库根目录，用安装了 jsonschema 4.26.0 的解释器执行下列命令。四份流程样例应匹配，成功检索的公开和内嵌样例预期报告相同的 `additionalProperties` 诊断。统一用例名为 `g7_external_acp_authentication_examples`。

```sh
python research/preprint-20261204/phase1/continuation/implementation/acp_authentication_examples.py "$ACP_CHECKOUT"
```

### G7 准备后未知状态与恢复

由仓库根目录和竞赛依赖环境运行 `python research/preprint-20261204/phase1/continuation/implementation/acceptance_unknown_matrix.py`。统一复验用例为 `g7_acceptance_unknown_matrix`。预期三个 Profile 各三种未知状态，失败后业务表与接受 nonce 状态保持一致，恢复后九组正常提交。[结果](evidence/g7/acceptance-unknown-matrix.json)

### G7 已知否决与后续批准

从仓库根目录使用竞赛依赖解释器执行 `python research/preprint-20261204/phase1/continuation/implementation/acceptance_deny_matrix.py`。统一复验用例为 `g7_acceptance_deny_matrix`。应看到三个正常控制提交，六个已知否决样本各两次拒绝，业务状态保持一致。[结果](evidence/g7/acceptance-deny-matrix.json)

### G7 POLICY 发布与接受的二十次复跑

从仓库根目录使用竞赛依赖环境运行 `python research/preprint-20261204/phase1/continuation/implementation/policy_acceptance_concurrency.py --repetitions 10`。统一用例为 `g7_policy_acceptance_concurrency_20`。预期两个写事务顺序各通过十次，外部效果为零。[逐样本结果](evidence/g7/policy-acceptance-concurrency-20.json)

### G7 ROLE 撤销、再授予与重新接受

从仓库根目录使用竞赛依赖解释器运行 `python research/preprint-20261204/phase1/continuation/implementation/role_regrant_acceptance.py`。统一复验用例为 `g7_role_regrant_acceptance`。三个 Profile 分别应在撤销和再授予后拒绝旧票据，并使用新签发链提交。[结果](evidence/g7/role-regrant-acceptance.json)

### G7 来源更新后的重新签发与接受

从仓库根目录使用竞赛依赖解释器运行 `python research/preprint-20261204/phase1/continuation/implementation/source_revision_acceptance.py`。统一复验用例为 `g7_source_revision_acceptance`。三个 Profile 应回滚旧票据接受，并使用绑定新来源的链提交。[结果](evidence/g7/source-revision-acceptance.json)

G4 公开网络必需复核见证的 DFS 复查，使用固定 Tamarin 和 Maude，在临时目录中复制 `formal/tamarin/direct_full.spthy` 后按日志命令运行，外层上限为 300 秒。原实验超时，无引理判定。[命令与结果](evidence/g4/direct-network-required-dfs-injective.log)

动态单权威模型的当前 SHA 另有四条引理复验。复制当前 `protected_chain_current_authority.spthy` 到新目录，按日志命令使用 480 秒外层上限，四条选中引理应显示 `verified`。[命令与结果](evidence/g4/protected-chain-current-authority-current-sha.log)

### G4 严格证明的统一入口

以下五个登记用例复验保护对象溯源、固定权威联合接受、动态权威的两个引理批次及 IND/MED 静态投影。复验器逐个复制模型到新目录，要求严格良构通过，并逐项匹配已选引理的量词和 `verified` 判定。动态权威的两个批次读取同一模型文件。日志中的存在见证和全轨迹结果依各自的量词解释。

```sh
phase1=research/preprint-20261204/phase1/continuation
python "$phase1/scripts/run_checks.py" \
  --case tamarin_g4_protected_refs \
  --case tamarin_g4_integrated_acceptance \
  --case tamarin_g4_dynamic_authority_prefix \
  --case tamarin_g4_dynamic_authority_currentness \
  --case tamarin_g4_scene_dependency_projection \
  --output "$(mktemp -d)"
```

## 分批复验结果索引

当一个干净检出的目录分批完成时，从研究 worktree 运行下面的命令。每个批次目录应仅包含入选的通过记录，每项恰好出现一次。首次失败的元数据与日志应保留在原运行目录。索引程序用固定检出的目录配置重算输出条件并核对输入摘要。

```sh
phase1=research/preprint-20261204/phase1/continuation
python3.13 "$phase1/scripts/index_reproduction.py" "$checkout" "$phase1" "$batch1" "$batch2"
```

64 项复验使用四个批次，有效结果数分别为 37、14、5 和 8。第二批的 13 项 TLC 初次运行退出 255，并报告本地 Java RMI 套接字被拒绝。后两批使用同一检出和相同用例配置完成这些检查。[结果索引](evidence/g8/clean-catalogue-64.json) · [初次退出记录](evidence/g8/clean-catalogue-64-sandbox-attempts.json)

## CommonW 公开接受证明的独立复验

将 `formal/tamarin/common_w_acceptance_public_ingress.spthy` 复制到新目录，在该目录使用固定 Tamarin 1.12.0 和 Maude 3.5.1 执行。外层时限为 90 秒，严格检查通过且摘要应列出九条 `verified` 引理。[引理摘要](evidence/g4/common-w-acceptance-public-ingress.log)

```sh
tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=45 --prove +RTS -N1 -RTS common_w_acceptance_public_ingress.spthy
```

双分支版本使用独立 scratch 中的 `formal/tamarin/protected_chain_common_w_public_ingress.spthy` 副本。四条引理的原始命令、模型摘要和实际中止时间见对应日志。复跑时可用外层子进程超时执行预算，并保留信号、已输出引理以及完整输出。[双分支尝试](evidence/g4/integrated-public-ingress-bfs.log)

## Medium 的 POLICY 进阶与 EVIDENCE 恢复

将 `MediumAcceptance.tla`、`MediumAvailability.tla` 及四个 `MediumAvailability*.cfg` 从 `formal/tla` 复制到新 scratch。在该目录使用固定 `TLA_JAR`，依次执行：

```sh
java -cp "$TLA_JAR" tla2sany.SANY MediumAvailability.tla
for case in MediumAvailability MediumAvailabilityWitness MediumAvailabilityDown MediumAvailabilityRecovery; do
  java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
    -workers 1 -seed 1 -fp 0 -metadir "states-$case" -config "$case.cfg" MediumAvailability.tla
done
```

安全检查需退出 0、队列耗尽且报告 243,572 个不同状态。后三项需退出 12，并按顺序仅报告 `NoJointWitness`、`NoDownReady` 和 `NoRecoveredTicket`。元数据收录原始命令、配置及模型摘要、外层预算、返回码、耗时和峰值 RSS。压缩日志将本机路径替换成占位符，保留原始与归档摘要。[复验元数据](evidence/g5-medium-availability.json)

## 多依赖的接受、回执和领取

将 `formal/tla/DependencyLifecycle.tla` 和六个对应 `.cfg` 复制到新 scratch。用固定 `TLA_JAR` 从该目录运行：

```sh
java -cp "$TLA_JAR" tla2sany.SANY DependencyLifecycle.tla
for case in DependencyLifecycleWitness DependencyLifecycleClaimRecovery DependencyLifecycle DependencyLifecycleOpA DependencyLifecycleOpB DependencyLifecycleOpC; do
  java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
    -workers 1 -seed 1 -fp 0 -metadir "states-$case" -config "$case.cfg" DependencyLifecycle.tla
done
```

两个存在性配置应分别仅报告其预设否定谓词 `NoJointWitness` 和 `NoClaimRecoveryWitness` 被违反，退出 12。三个逐操作安全配置应分别搜索 1,449、3,717、3,717 个不同状态并清空队列，退出 0。原三操作安全配置在独立 600 秒外层时限下保留未耗尽的队列和 SIGTERM 记录。[逐项元数据](evidence/g5-dependency-lifecycle.json)

## 结构发现支线的普通权威读取扫描

从仓库根目录用已安装比赛依赖的研究解释器运行。程序建立独立临时账本，执行各 Profile 的正常准备和接受。票据、凭据、记录身份均不进入观测输出。

```sh
phase1=research/preprint-20261204/phase1/continuation
observed=$(mktemp)
python "$phase1/implementation/current_namespace_trace.py" > "$observed"
cmp "$observed" "$phase1/evidence/discovery/current-namespace-trace.json"
```

两次运行均退出 0，规范化 JSON 的 SHA-256 为 `7007531cd475e2022f72073e81b1ee1556ccf820d4a2c167cc0b2a4d241efa37`。[特性与证据边界](STRUCTURAL_DISCOVERY.md)

## 完整根的提交后证据和真实审计配对

把 `formal/tla/DependencyCommitEvidence.tla` 及同名前缀的两个配置复制到新 scratch。从该目录选择固定 `TLA_JAR`：

```sh
java -cp "$TLA_JAR" tla2sany.SANY DependencyCommitEvidence.tla
for cfg in DependencyCommitEvidenceSafety DependencyCommitEvidenceWitness; do
  java -Xmx4g -XX:+UseParallelGC -cp "$TLA_JAR" tlc2.TLC \
    -workers 1 -seed 1 -fp 0 -metadir "states-$cfg" -config "$cfg.cfg" DependencyCommitEvidence.tla
done
```

安全配置退出 0 并穷尽 144 个状态。见证仅报告 `NoHistoricalWitness`，退出 12，包含两个在版本变化及根不可读后发生的读取。[命令、摘要和日志](evidence/g6/dependency-commit-evidence.json)

真实审计配对从仓库根目录用研究解释器运行。预期退出 0，两个 Profile 的 `observed_code` 均为 `STATE_UNAVAILABLE`，且所有试验谓词均为真。

```sh
phase1=research/preprint-20261204/phase1/continuation
observed=$(mktemp)
python "$phase1/implementation/audit_claim_availability.py" > "$observed"
cmp "$observed" "$phase1/evidence/discovery/audit-claim-availability.json"
```

AP2 原生回执复验从固定提交的干净归档运行，使用登记的 `AP2_PYTHON` 及归档内 SDK。两个实跑命令、所选测试与退出码见证据。预期五项正常用例和一项引用未找到的对照通过。[原生回执日志](evidence/g7/external-ap2-receipt-native.log)

从研究仓库根目录，用已固定的干净 AP2 源码及解释器复跑合成争议证据包。预期退出 0，与归档 JSON 逐字节一致。SDK 会在 stderr 记录移除原许可时的一次预期引用查找失败。

```sh
phase1=research/preprint-20261204/phase1/continuation
observed=$(mktemp)
PYTHONPATH="$AP2_CHECKOUT/code/sdk/python" "$AP2_PYTHON" \
  "$phase1/implementation/ap2_dispute_evidence.py" > "$observed"
cmp "$observed" "$phase1/evidence/g7/external-ap2-dispute-evidence.json"
```

从仓库根目录，用已安装比赛依赖的研究解释器运行 `python -m unittest -v competition.tests.test_goal_floor`。原生 13 项回归预期退出 0。[日志](evidence/discovery/goal-floor-controls.log) · [适用条件](STRUCTURAL_DISCOVERY.md#goalfloor-的顺序资源记账)

跨组 GoalFloor 对照从仓库根目录运行 `python research/preprint-20261204/phase1/continuation/implementation/goal_floor_cross_group.py`。用研究解释器，预期退出 0，输出逐字节匹配归档，含一次模拟效果及两条已完成义务。[跨组实测](evidence/discovery/goal-floor-cross-group.json)

在新 scratch 中复制 `formal/tamarin/acceptance_claim_origin_projection.spthy` 并使用已固定的 Tamarin 与 Maude。从该目录执行 `tamarin-prover --quiet --quit-on-warning --derivcheck-timeout=45 --prove +RTS -N1 -RTS acceptance_claim_origin_projection.spthy`。预期良构检查通过，来源证明和可达见证分别为 4 步和 9 步。与原整合模型的迹映射见 G4 记录。[复验输出](evidence/g4/acceptance-claim-origin-projection.json)

最终公开提交的双向迹迁移依赖此前私有模型的四条已验证公式以及公开签名来源投影。用固定模型摘要、原始引理输出与迹迁移记录复核。新增见证的 DFS 尝试使用 480 秒外层预算，运行命令与终止状态另有记录。[迹迁移](formal/tamarin/PUBLIC_INGRESS_TRACE_TRANSFER.md) · [新增见证尝试](evidence/g4/public-ingress-guided-dfs.json)

## 动态权威的公开最终提交

使用 Tamarin 1.12.0 和 Maude 3.5.1，从 continuation 目录执行共享 scope 投影。复现要求为三条引理均报告 `verified`。整合模型的解析、直接求解的原始终止状态以及迁移所依赖的私有模型证明分别见归档元数据。[记录](evidence/g4/dynamic-public-scope-runs.json)

```bash
python3.13 scripts/run_checks.py --case tamarin_acceptance_claim_origin_shared_scope
```

## G5 三版本联合生命周期

设定固定的 `TLA_JAR`，使用 Java 21 运行两个用例。安全配置应穷尽 24 个状态并退出 0。见证配置应在第 24 个状态报告 `NoThreeRevisionLifecycle`，按预期退出 12。[运行记录](evidence/g5/dependency-lifecycle-three-revisions.json)

```bash
python3.13 scripts/run_checks.py \
  --case tlc_dependency_lifecycle_three_revisions_safety \
  --case tlc_dependency_lifecycle_three_revisions_witness
```

同一记录还归档了原 `DependencyLifecycle.tla` 的 AB、AC、BC 两候选配置。将原模型及 `DependencyLifecyclePair*.cfg` 复制到临时目录，用记录中逐配置命令复跑。三项均预期退出 0，队列为零。

## G6 等口径 gzip 传输对照

从仓库根运行以下命令。原签名验证和权威状态对照须通过。以相同选项独立运行三次可复核样本分布。新鲜签名和引用使实际压缩长度存在少量变化。[三轮证据与工具版本](evidence/g6/signed-root-transport-compression.json)

```bash
PYTHONPATH=. python research/preprint-20261204/phase1/continuation/exploration/signed_root_fixture.py --transport-compression
```

## G7 三版本 IND 同账本回归

从 continuation 目录使用配置好依赖的 Python 运行。预期结果与归档 JSON 字节一致。[预期输出](evidence/g7/three-policy-lifecycles.json)

```bash
python scripts/run_checks.py --case g7_three_policy_lifecycles
```

## G4 Guard 公开报文来源

用固定的 Tamarin 1.12.0 和 Maude 3.5.1 从 continuation 目录执行。预期取得两条全迹性质与两条存在见证。[模型及运行记录](evidence/g4/public-guard-envelope-origin.json)

```bash
python3.13 scripts/run_checks.py --case tamarin_public_guard_envelope_origin
```

## G4 公开 Guard 整包联接和真实引用

使用固定 Tamarin 1.12.0 与 Maude 3.5.1，从 continuation 目录运行联接投影全迹检查和真实引用核对。整合模型的命令、超时记录及手工迁移前提见证据记录。[归档](evidence/g4/public-guard-bundle.json)

```bash
python scripts/run_checks.py --case tamarin_public_guard_bundle_linkage --case g7_guard_bundle_edges
```

## G4 公开联接的动态接受

使用固定 Tamarin 1.12.0 与 Maude 3.5.1。接受投影的十条引理应全部报告 `verified`。两个真实接受用例应逐字节匹配归档 JSON。完整整合运行与接受投影各有日志。[证据索引](evidence/g4/public-guard-bundle-acceptance.json)

```bash
python scripts/run_checks.py --case tamarin_public_guard_bundle_acceptance \
  --case tamarin_public_guard_bundle_acceptance_integrated_linkage \
  --case g7_guard_bundle_acceptance --case g7_three_policy_lifecycles
```

## G4 双依赖状态和真实重签

使用固定 Tamarin 1.12.0 与 Maude 3.5.1，从 continuation 目录运行双依赖状态投影及真实回归。模型应报告九条引理已验证，真实用例应匹配归档 JSON。[证据文件](evidence/g4/paired-authority.json)

```bash
python scripts/run_checks.py --case tamarin_paired_authority_state --case g7_paired_policy_role_acceptance
```

## S3 独立依赖覆盖

用固定 Tamarin 1.12.0 和 Maude 3.5.1 运行接受模型。预期四条全轨迹引理和八个正常见证通过。真实接受矩阵的规范化输出应与归档结果逐字节一致。

```bash
python scripts/run_checks.py --case tamarin_acceptance_dependency_coverage --case g7_accepted_projection_matrix
```

## PAY 来源重叠依赖

```bash
python scripts/run_checks.py --case tamarin_pay_source_overlap --case g7_pay_source_projection_acceptance
```

预期三条引理通过，12 个真实接受样本与归档 JSON 逐字节一致。[运行记录](evidence/g4/pay-source-overlap.json)

## PAY 来源队列与边界正例

```bash
python scripts/run_checks.py --case g7_pay_source_worklist_boundary --case g7_pay_source_projection_acceptance
```

首项复验抽象集合判定与两个真实接受边界样本。两项的规范输出均应与已归档结果逐字节一致。

## PAY 嵌套来源引用

```bash
python scripts/run_checks.py --case tamarin_pay_nested_source_reference --case pay_nested_source_schema_audit
```

预期两个引理通过，类型审计的规范输出与归档逐字节一致。

## PAY 来源依赖动态更新

```bash
python scripts/run_checks.py --case tamarin_pay_source_dynamic_phased --case g7_pay_source_dynamic_acceptance
```

预期两条分阶段引理通过，三次真实更新与重新接受结果逐字节匹配。

## 同一来源依赖版本的重复发布

```bash
python scripts/run_checks.py --case tamarin_pay_source_republication_state --case g7_pay_source_republication_acceptance
```

预期三条状态引理通过，三个真实风险分支的输出逐字节匹配。

## 反复 ORDER 发布的整合证明

```bash
python scripts/run_checks.py --case tamarin_pay_source_integrated_selected
```

预期指定的两条全轨迹引理通过。其他引理按实际专项运行单独登记。

## PAY 来源暂不可读与原票据恢复

```bash
python scripts/run_checks.py --case tamarin_pay_source_availability --case g7_pay_source_recovery_acceptance
```

预期三条引理通过，六个真实样本的规范输出与归档一致。

## PAY 来源不可读期间推进版本

```bash
python scripts/run_checks.py --case tamarin_pay_source_outage_replacement --case g7_pay_source_outage_replacement --case g7_pay_source_dynamic_acceptance
```

预期五条引理通过，真实换版与原有动态换版两项回归的输出均与各自归档逐字节一致。

## G5 共享预留

```bash
python scripts/run_checks.py --case tlc_shared_reservation_safety --case tlc_shared_reservation_witness --case g7_shared_reservation_lifecycle
```

安全配置应穷尽状态，见证配置应退出 12 并命中事先指定的谓词。真实账本输出应与归档逐字节一致。

## G5 共享容量结算与 G7 IND 对照

```bash
python scripts/run_checks.py --output /tmp/zjj-shared-settlement \
  --case tlc_shared_settlement_safety --case tlc_shared_settlement_witness \
  --case g7_shared_settlement_lifecycle
```

设置固定的 `TLA_JAR` 后执行。安全配置应退出 0，穷尽 1,293,933 个状态。见证配置应在第 11 个状态命中 `NoFailureThenSuccess`，退出 12。IND 输出应与规范化归档逐字节一致。

## G6 双签发者的依赖编码

```bash
python scripts/run_checks.py --output /tmp/zjj-dependency-encodings \
  --case tamarin_dependency_commitment_encodings
```

使用固定的 Tamarin 和 Maude 版本。严格模式应通过全部良构检查并报告六条引理 verified。
