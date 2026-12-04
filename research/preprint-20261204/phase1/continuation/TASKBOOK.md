# ZJJ-CORE Phase 1｜动态认证关系一致性：科研验证与结构探索任务书

> **执行对象**：Mac 本地 Codex / OpenCode（具备终端、文件、Git、联网文献检索权限的科研执行 Agent）  
> **研究基线**：2026-12-04；线上 `main` 已核对 HEAD `57ce184544a5e4f721bf6c716ad99826da548012`。  
> **工作性质**：科研探索、形式化验证、真实实现对照；不是功能开发、竞赛包装、第三方安全认证。  
> **优先目标**：证明或证伪现有认证关系结构的安全性质，寻找最小充分结构，并判断其相对于成熟方案的真实差异。  
> **执行原则**：先验证、再解释、后修正。允许得到负结果，不允许以扩大代码量或模型数量代替研究成果。

---

## 0. 给执行 Agent 的总指令

你是一名承担本项目形式化方法与密码学协议研究的执行者。请在独立 Git worktree 中从基线开始，完成本任务书规定的工作，并依据实际结果调整探索路径。

本轮聚焦 `Phase 1：动态状态下的密码学关系一致性`，不主动开展 GoalFloor AND/OR 扩展、跨商家部署、跨组织信任协议、新密码学原语、完整历史证明系统或新演示软件开发。它们仅作为范围边界、后续研究接口或必要的反例背景。

执行时必须：

1. 先阅读指定协议正文、源码、已有实验和外部研究；不得仅依据对话概述自行重造一套安全模型。
2. 先冻结威胁模型、性质和基线，再做实验；任何变更必须记录原因并保留原版结果。
3. 使用形式化工具实际运行模型。不得把 AI 生成的推导、编译成功、模型看起来合理、测试通过等同于严格安全证明。
4. 优先寻找会否定自身主张的反例：诚实签发条件下攻击是否可达；成熟方案是否能实现同一性质；所谓必需的绑定是否能够由其他绑定传递保证；真实代码是否与模型不一致。
5. 独立完成可执行的阶段；遇到阻塞，隔离该阶段并继续无依赖工作，明确记录 BLOCKED / INCONCLUSIVE，不编造结果。只有影响权限、原主线、可信根或不可逆外部操作的变更才请求用户确认。
6. 所有工作以研究证据为单位进行提交。默认只修改研究分支中的研究目录及专用测试，不改 `main`，不合并 PR，不进行生产操作，不使用真实支付、医疗记录或第三方服务攻击测试。
7. 不用额外 GPU，不调用付费模型 API 作为证明依赖。仅在必要时用高推理能力模型辅助建模、审稿式复核与反例解释；证明结论以工具日志和可复现实验为准。

## 1. 研究背景、现有证据及边界

### 1.1 当前协议的真实结构

ZJJ-CORE 面向高后果 Agent 动作，将 Agent 的非确定性提案与受信系统的确定性安全判断分离。

- C：认证发布 Task、Policy、角色资格、控制记录、GoalFloor 等；记录具有版本、引用和认证来源。
- E：认证来源事实；H：持有者及提交者；U/V：授权与必要复核；G：Permit；X：挑战及接受回执的认证。
- W：依据受信规则独立推导 `Basis`、`Assessment`、`RequiredDeps`，检查签名、上下文、依赖、用途、否决覆盖、当前性；在接受事务中冻结 COMMIT 并更新资源、意图及相关状态。
- Tool / effect endpoint：按冻结动作与唯一 Attempt 运行模拟业务工具并提供终局证据；与 W 内部数据库事务不是同一原子外部效果。

现有设计的研究切入点不是 Ed25519 / SHA-256 本身，而是：**不同来源的认证对象、必要业务依赖与动态状态共同构成一次动作接受的条件。**

### 1.2 必须继承的结果（不是本轮新结果）

| 来源 | 已有结论 | 不允许推导出的结论 |
|---|---|---|
| `DIFFERENTIAL_EFFECTIVENESS_REPORT.md` | 10/10 真实签名的非法对象组合被拒 | 不能宣称所有关系攻击均被阻止；不能宣称竞品全部失败 |
| 同上 | 20 条配对序列：普通 AADP、ZJJ off 各 6 条下界违反；最强静态 AADP、ZJJ enforce 均 0 条 | 固定成本实验不支持 GoalFloor 相对最强静态基线的优势 |
| `CAPABILITY_COVERAGE_REPORT.md` | 10/12 项共同适用能力充分验证 | 不是普遍能力覆盖率，不是顶会水平证明 |
| `research/preprint-20261204/phase1/results.json` | 55,296 个有限组合；48 个合法；完整抽象模型 0 违规接受、0 合法拒绝 | 不是 55,296 次真实攻击，不是无界证明，不是实际协议完整验证 |
| 上述 Phase 1 模型消融 | 去上下文 144、去精确引用 48、去依赖覆盖 472、去当前性 78、仅 prepare 检查 168 个规格违规接受 | 计数不是攻击概率；依赖声明不完备的签发者是否真实可达需复核；同语义 Approval 替换未必产生业务危害 |
| `CORE_DEFECT_INTERLEAVED_SETTLEMENT.md` | 真实 W 的交错结算活性问题已复现 | 不能宣称整个执行/结算闭环已充分证明 |
| `RESEARCH-STATUS-20261124.md` | 正式 39 项 2 PASS / 0 FAIL / 22 PARTIAL / 15 NOT_RUN，历史全量回归未单次全绿 | 不可改写为全面通过；不得与本轮研究验收混用 |

### 1.3 研究范围和非目标

本轮安全保证限定于受信 C/E/W、指定诚实角色及受控时钟/状态源、正确的签名验证、唯一受信接受入口及其权威事务域。Agent 及不可信通信可恶意；不能假设 Agent 会诚实填写必要依赖。

不保证真实外部世界事实、任意跨组织共享状态、恶意 W 伪造整个账本、任意时刻的即时撤销、外部效果 exactly-once、Agent 规划正确或目标最终可达。领取后的撤销与接受点当前性是不同问题。GoalFloor 有其独立依赖与 enforce 配置，本轮不把默认 off 误写为保护开启。

## 2. 科学问题与可证伪假设

### RQ1：必要依赖与动态认证关系能否严格保证？

在同一权威状态域内，诚实接受者是否能够排除：

- 不同任务/动作/作用域的真实凭证组合；
- 同上下文但授权语义、用途、主体或实际引用不同的凭证组合；
- 真实签名的过时依赖及遗漏依赖；
- prepare 合法而 accept 时已失效的动作；
- 依赖无法确认、否决覆盖不完整时的错误接受。

**H1（待证伪）**：在明确签发、状态发布、当前性及事务假设下，现有关系结构满足定义好的动作认证、依赖闭包和接受点当前性。若找到实际可达反例，H1 应被限定或否定，不能通过增加未经证实的假设掩盖。

### RQ2：哪些关系是真正不可缺少的？

**H2（待证伪）**：现有协议中重复声明的某些依赖，可由完整验证的认证引用路径传递承诺，在保持同一安全性质、签名者同意语义及信任假设时减少重复。

反假设：直接声明承担独立签名者同意、作用域限制、撤销语义、局部验证或可用性职责，传递引用不能等价替代。任何该类反例都属于有效研究发现。

### RQ3：是否存在超越成熟授权方案的可验证增量？

**H3（待证伪）**：对动态依赖变化及多角色认证上下文，ZJJ-CORE 的组织方式在明确观察信息和信任边界下提供可测的额外性质，或者以更少关系、更低验证/通信成本实现相同性质。

对 H3，不以“对方没有同名字段”或“对方不在同一业务范围”为证据。若成熟机制在公平增强后能等价解决且成本相当，应承认未找到差异，收缩创新主张。

### 2.1 结果判定规则

本研究不预设 H1、H2、H3 全部成立。任务完成与假设成立是两个独立指标：完整可信的反例、对等价性的否定、与成熟基线的等价结论，均可成为合格的科研交付；但不能将被证伪的性质标为 PASS。

## 3. Mac 本地环境与隔离配置

### 3.1 先探测，再安装

面向用户的 MacBook Air（规划按 16GB 内存配置，实际架构/内存/系统版本以本地探测为准）。无需独显。默认使用原生 macOS，重型或仅 Linux 的工作可在独立 Linux 环境执行，但不得假定远端已连接或安装。

```bash
uname -m
sw_vers
sysctl -n hw.memsize
sysctl -n hw.logicalcpu
df -h .
git --version
xcode-select -p
command -v brew || true
command -v python3.13 || true
command -v node || true
command -v java || true
command -v tamarin-prover || true
command -v maude || true
command -v dot || true
```

记录 `ENVIRONMENT.md` 与 `environment.json`，包含硬件、系统、磁盘剩余、工具版本、实际可运行性、安装来源、校验值、Git 基线、环境差异。不要记录用户名、家目录绝对路径中的个人信息、认证 token、环境密钥或完整 `env` 输出。

如 Homebrew / Xcode CLT 缺失，使用官方安装入口（<https://brew.sh/>，`xcode-select --install`）。需用户交互或提权时标记阻塞，不自动绕过权限或关闭系统防护。

### 3.2 建立研究分支与独立 worktree

以下命令在现有仓库根目录的 Bash/Zsh 环境运行。没有仓库时先正常 clone，不覆盖已有工作区。

```bash
# 如尚未克隆：
# git clone https://github.com/yumir3297/Cryptography-Technical-Competition.git
# cd Cryptography-Technical-Competition

git remote -v
git status --short
git fetch origin
BASE=57ce184544a5e4f721bf6c716ad99826da548012
git cat-file -e "$BASE^{commit}"
git show -s --format='%H %s' "$BASE"
git log -1 --format='%H %s' origin/main
git worktree list
# 确保路径不存在、分支名未使用，再执行：
git worktree add -b research/cryptographic-relational-closure ../zjj-relation-research "$BASE"
cd ../zjj-relation-research
```

若分支或 worktree 已存在，核实基线与未提交改动后续做；若远端 main 更新，先比较，不自动切换、重置、强推或覆盖任何本地研究。需要变更冻结基线时保留旧证据并建立新 manifest。保存本地研究路径，不把主线改为实验分支。

### 3.3 工具选择、职责与配置

| 工具 | 用途 | 优先级 | 不能代替的事情 |
|---|---|---|---|
| Python 3.13 + repo requirements | 真实代码、签名测试、独立 oracle、差分重放 | 必需 | 不能证明任意轨迹 |
| Node.js | 复现已有 JS 枚举 | 必需 | 不能把有限组合当无界证明 |
| Tamarin + Maude | 消息认证、跨阶段关系、符号攻击者、动态发布/撤销事件的轨迹性质 | 必需 | 不证明 Ed25519 实现、SQLite 真实事务、物理效果 |
| TLA+ / TLC + Java | 更新/接受竞争、状态迁移、原子排序、有限并发反例 | 必需 | TLC 穷举限于所列边界，不是无界定理 |
| Lean 4 / Lake | 确有价值时形式化一般性的关系闭包、传递承诺抽象或最小性命题 | 条件启用 | 不用 Lean 包装显然的布尔条件或替代真实协议模型 |
| ProVerif / EasyCrypt / TLAPS | 仅在已有方法不能覆盖具体性质、且收益明确时另立任务 | 非本轮必需 | 不为工具数量而安装或重写模型 |
| Graphviz | 生成类型依赖图和反例图 | 建议 | 图本身不构成证明 |

优先复用现有工具，缺项再安装。执行前检查 `brew info` 与系统兼容性；下面为官方推荐安装路线，实际版本记录后固定，不盲目升级已有环境。

```bash
# 只安装缺失项；无需 brew upgrade
brew install python@3.13 node openjdk@21 graphviz
brew install tamarin-prover/tap/tamarin-prover

# 使 Homebrew JDK 可用（不需要系统级 sudo 链接）
export JAVA_HOME="$(brew --prefix openjdk@21)/libexec/openjdk.jdk/Contents/Home"
export PATH="$JAVA_HOME/bin:$PATH"

python3.13 -m venv .venv-research
source .venv-research/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pip freeze
node --version
java -version
tamarin-prover --version
maude --version
dot -V
```

Tamarin 官方 macOS 安装：<https://tamarin-prover.com/manual/master/book/002_installation.html>。如 Maude 缺失，检查当前 tap 依赖，根据官方手册安装 `tamarin-prover/tap/maude`；Haskell Stack 仅在确需源码构建时安装。Tamarin 安装失败时，优先使用官方支持的 release/平台或 Linux 环境，保留失败日志，不以自制脚本冒充 Tamarin。

**TLA+：**从 <https://github.com/tlaplus/tlaplus/releases> 选择一个明确版本的稳定 release，下载其 `tla2tools.jar` 到 `.research-tools/tla2tools.jar`（工作树内忽略目录），记录 release tag、原始下载地址、SHA-256；有官方校验值时比对。不要把 latest URL 作为最终可复现依赖。

```bash
mkdir -p .research-tools
# 此处 URL 必须由本地 Agent 从官方 release 实际选择并写入 manifest
# curl -fL "$TLA2TOOLS_RELEASE_URL" -o .research-tools/tla2tools.jar
shasum -a 256 .research-tools/tla2tools.jar
java -cp .research-tools/tla2tools.jar tla2sany.SANY -help
java -jar .research-tools/tla2tools.jar -help
```

官方命令行文档：<https://github.com/tlaplus/tlaplus/blob/master/USE.md>（Java 11+；本任务默认 Java 21）。

**Lean 4（条件启用）：**优先通过官方 <https://lean-lang.org/install/manual/> / <https://github.com/leanprover/elan> 安装 elan，先核对平台支持与已存在的工具链。启用后固定 `lean-toolchain` 和 `lake-manifest.json`，运行 `lean --version`、`lake --version`、`lake build`，检查 `sorry` / `admit` 和自定义公理，使用 `#print axioms` 记录关键定理的依赖。不要为简单命题下载整套 Mathlib 缓存；确需时先说明理由。未经启用不得将 Lean 标为已验证。

### 3.4 Mac 资源预算与过程管理

- 默认串行运行重型 prover；TLC 初始 2 workers、JVM `-Xmx4g`，视实际内存压力调到 4 workers / 6GB；不要同时跑多个大 Tamarin 作业、TLC 和 Docker。
- 首轮每个 Tamarin lemma 以 10–20 分钟为资源预算，每个 TLC 配置以 10–20 分钟为资源预算；困难项可在记录原因后单独增加预算至 60 分钟，仍无法完成则标 INCONCLUSIVE 并保留 partial proof/trace，不伪造终止。
- 时间预算是执行侧默认上限，可按实际机器调整，非完成时长承诺。对 macOS 不依赖 GNU `timeout`；实现 Python subprocess 超时包装，记录返回码、超时/信号、耗时、峰值 RSS（可用 `/usr/bin/time -l` 或等效工具）。对子进程组进行受控终止，不杀死用户其他进程。
- 重启可通过 run_id、阶段 manifest、模型 hash、命令与日志恢复；不要依赖 AI 会话历史。持续观察内存压力、磁盘及散热，使用 `caffeinate -i` 仅用于用户同意的运行，结束后退出；不默认设置常驻后台服务。
- Linux-only 测试使用隔离的 Linux 环境（若本机已有 Docker，可在资源允许时执行；或者迁移到经用户授权的 Linux 主机）。Mac 上跳过/失败必须单列，不作为通过。
- 所有新工具、venv、临时数据库、测试密钥、运行大日志放隔离路径；用本地 `.git/info/exclude` 或经审查的研究目录忽略规则，不提交这些内容。至少保留可公开复验的精简日志、反例及 hash。

### G0 环境验收

- Python、Node、Tamarin、Maude、Java、TLC 有实际版本和可执行记录；`pip check` 成功或明确异常。
- Tamarin 的独立微型 smoke theory 至少有一个成功执行的 `exists-trace` 及一个预期反例；TLC 的独立小模型至少有一份成功检查与一份故意破坏的不变量反例。
- 工具 smoke test 必须独立于正式模型，验证证明结果解析没有把 falsified 或 timeout 当成成功。
- 复现基线存在；环境阻塞则 G0=BLOCKED，仍可继续文献/源码审查，但后续相关证明不能标 PASS。

## 4. 研究目录与必读材料

保持原有 `research/preprint-20261204/phase1/` 三份结果不变；本轮在其下新建独立版本目录。

```text
research/preprint-20261204/
├── ROADMAP.md                    # 已有，不重写
├── phase1/
│   ├── relation_model.js         # 已有，原样复现
│   ├── results.json              # 已有，原样保留
│   ├── REPORT.md                 # 已有，原样保留
│   └── continuation/
│       ├── TASKBOOK.md
│       ├── ENVIRONMENT.md
│       ├── environment.json
│       ├── LITERATURE.md
│       ├── SOURCE_MAP.md
│       ├── THREAT_MODEL.md
│       ├── PROPERTY_SPEC.md
│       ├── DECISIONS.md
│       ├── hypotheses.json
│       ├── formal/tamarin/       # .spthy, lemmas, model variants
│       ├── formal/tla/           # .tla, .cfg, trace replay
│       ├── formal/lean/          # 仅条件启用
│       ├── exploration/         # 图、关系搜索、独立规格与可执行模型
│       ├── implementation/      # 隔离的真实协议测试/适配器
│       ├── benchmarks/          # 公平基线与性能
│       ├── counterexamples/     # 最小反例及重放脚本
│       ├── evidence/            # 精简原始证据、manifest、结果
│       ├── scripts/             # bootstrap/check/run/report
│       ├── ACCEPTANCE.md
│       ├── RESULTS.json
│       ├── REPRODUCE.md
│       └── FINAL_REPORT.md
└── ...
```

必读顺序（在冻结 SHA 上读取，文件缺失时记录，不臆造路径/行号）：

1. `README.md`、`INSTALL_AND_SCOPE.md`、`REPRODUCTION_GUIDE.md`、`FINAL_VERDICT.md`、`RESEARCH-STATUS-20261124.md`。
2. `competition/docs/final/competition-protocol.md`、`security-boundaries.md`、`r2-application-mapping.md`（后三个在相应 docs/final 目录），以及 `competition/evaluation/threat_model.md`。
3. `competition/core/authorization.py`（CommonGuard）、`trusted_state.py`（C 发布/current/事务/否决覆盖）、`common_w.py`（prepare/accept/receipt/claim/settle）、`w_state.py`（领取 overlay）、`signer_broker.py`、`signing.py`、`candidate_ingress.py`、`event_clock.py`、`common_receipt.py`。
4. `competition/profiles/authorization_pay.py`、`authorization_scene.py`、`competition/support/pay_dependencies.py`、`competition/support/wire.py`、`competition/support/schema.py`；定位实际 SceneReader/派生依赖函数、消息与业务字段、规范编码和签名域。
5. `system_dev/v26/01_core_contract.md`、`04_tool_final_recovery.md`、`contracts/`；识别比赛实现和原 R2 合同差异，不把历史规范等同于当前实现。
6. `competition/tests/test_common_authorization.py`、`test_pay_authorization_adapter.py`、`test_scene_authorization_adapter.py`、`test_w_acceptance_races.py`；定位现有证据验证、签名 broker、恢复测试和外部基准的真实 fixture。
7. `DIFFERENTIAL_EFFECTIVENESS_REPORT.md`、`CAPABILITY_COVERAGE_REPORT.md`、`COMPETITOR_SOURCE_MANIFEST.md`、`THREAT_MODEL_COMPARISON.md`、`CORE_DEFECT_INTERLEAVED_SETTLEMENT.md`；以及已有 Phase 1 模型及报告。

在 `SOURCE_MAP.md` 记录精确文件路径、函数、冻结 SHA、行区间、对应字段、验证点、状态读取点、签名范围、信任主体、对应规范及已知不一致。不得用人工想象补全协议字段。

## 5. 阶段 A｜复现、审查与冻结研究问题

### A1. 复现第一轮有限模型

```bash
node research/preprint-20261204/phase1/relation_model.js > /tmp/zjj-phase1-baseline.json
# 将 JSON 结构与原 results.json 比较，不能只比较一行数字
python - <<'PY'
import json
from pathlib import Path
p=Path('research/preprint-20261204/phase1/results.json')
a=json.loads(p.read_text()); b=json.loads(Path('/tmp/zjj-phase1-baseline.json').read_text())
assert a == b, 'baseline mismatch; preserve and investigate'
print('baseline JSON identical')
PY
```

如果数据不一致，保留二者并定位版本/执行差异，不修改原数据以匹配预期。

必须提出至少以下批判并验证其影响：

- 原模型的签名对象是抽象预先给定的；其中不完备声明是否能在真实诚实签发流程中出现？将“诚实签发/攻击者可重组”与“被授权签发者产生语义错误对象”分开。
- 完整 guard 与 oracle 是否共享过多判断逻辑？能否用独立状态迁移规格检查因果事件，而不是把同一谓词抄两遍？
- `no_exact_ref` 反例是否存在真正语义差异？如果两份 Approval 的授权效果等价，仅违反字节级精确引用属于所定义的审计/绑定性质，不自动构成越权。
- 原模型中状态仅有 revision，真实协议还必须考虑 namespace、key、ref、scope、类型、active、资格、用途及否决覆盖；同 revision 不同 ref 是否符合发布者假设？
- 原结果是组合枚举，不是带签发、撤销、接受、领取事件的可达轨迹。扩展时优先改进语义，不优先放大数字。

### A2. 真实基线回归

从仓库根目录运行并保存 stdout/stderr/exit status，最少：

```bash
python -m unittest -v \
  competition.tests.test_common_authorization \
  competition.tests.test_pay_authorization_adapter \
  competition.tests.test_scene_authorization_adapter \
  competition.tests.test_w_acceptance_races
```

如模块导入、macOS 平台或时钟窗口失败，归因后在原基线单独重跑，记录首次与重跑；不要删除失败测试或改时钟/安全阈值来获得通过。使用真实运行机制、临时目录、测试账号及固定种子，不运行真实支付或工业设备。

### G1 验收

- 原结果 JSON 完全复现，或差异有可验证的归因；原始记录不被覆盖。
- 四个核心模块有完整执行记录；平台限制单独标识。
- `SOURCE_MAP.md`、`THREAT_MODEL.md`、`PROPERTY_SPEC.md`、`hypotheses.json` 完成并冻结 SHA/hash。
- 至少明确一种可能证伪原有创新主张的情况。没有该检查不得进入盲目扩大测试阶段。

## 6. 阶段 B｜文献审查与公平对照的研究基线

先审查原始规范、原始论文及上游源码；使用引用段落、章/节/案例 ID、版本或 commit 锁定结论。禁止只读搜索摘要后判定竞品缺失。

| 对照方向 | 核查重点 |
|---|---|
| AADP / Bound Permit | policy_version、mandate、currentness、status-checked、V17；区分冻结实现、草案规范和最新修订；区分 PDP 受信域与跨组织 recipient |
| AP2 | mandate 链、交易/结账内容绑定、issuer/holder、约束及 receipt，重点参考 AP2-02；AP2-07 属于原子预算接口的后续交叉研究 |
| ACP | ACP-15：认证结果与最终结账上下文绑定；仅在语义匹配时选用 |
| AAE | mutable state 与授权复算问题；仅核实与依赖图/当前性直接相关的部分 |
| Zanzibar（USENIX ATC 2019） | 一致性令牌、权限与对象状态的新旧关系、因果/外部一致性；防止把动态权限当前性本身误作新发现 |
| Macaroons（NDSS 2014） | 授权 caveat、第三方证明与上下文约束、关联/衰减；对照签发者同意及传递绑定 |
| Proof-Carrying Authentication（ACM CCS 1999） | 授权证明、规则推导、证明验证的先例 |
| 经典授权逻辑 / 认证数据结构 / TOCTOU / 线性化 | 研究最小承诺结构、依赖图和原子接受是否是已有技术的直接组合；检索并记录准确文献 |
| 其他近邻 | AgentEnvelope、Bounded Capability Receipts、CVA 等先前对话中提及的方向；只有找到可核实的一手资料后纳入，不把暂未核实名称作为既定事实 |

文献入口（固定版本与最新版本都需核对）：

- AADP: <https://datatracker.ietf.org/doc/html/draft-saha-aadp-04>；<https://datatracker.ietf.org/doc/html/draft-saha-aadp-bound-permit-00>
- AP2: <https://github.com/google-agentic-commerce/AP2>；公开 issue <https://github.com/google-agentic-commerce/AP2/issues/207>
- AAE: <https://datatracker.ietf.org/doc/html/draft-kroehl-agentic-trust-aae-03>（需复核版本与原文）
- Jiang et al., *A Formal Analysis of Agent Payment Protocols*: <https://arxiv.org/abs/2609.00060>（重点核查实际模型、案例、适用版本及证据类别）
- Zanzibar: <https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/>
- Macaroons: <https://research.google/pubs/macaroons-cookies-with-contextual-caveats-for-decentralized-authorization-in-the-cloud/>
- Appel & Felten, Proof-Carrying Authentication: <https://collaborate.princeton.edu/en/publications/proof-carrying-authentication/>

### B1. 对照矩阵必须包含

- 每种工作的威胁模型、可观察状态、认证对象、依赖是否由验证端独立推导、版本/撤销语义、判定与提交的排序、跨域信任、证据完整性、原生支持与增强支持。
- 对每个性质标注 `SUPPORTED / NOT_ESTABLISHED / OUT_OF_SCOPE / COUNTEREXAMPLE / UNKNOWN`，不得把未找到实现当作不存在。
- 先选与本轮最接近的两个 Agent 协议及至少一个经典方法作为主要对照；优先 AADP Bound Permit、AP2 及 Zanzibar 或 Macaroons（选择依据需记录）。其余作为负面新颖性检索。
- 若第三方论文模型或反例无法合法取得，记录来源/限制，用注明为“重建的对照抽象”的模型或已公开语义进行研究；不能冒充作者原始模型。

### G2 验收

完成带来源定位的 `LITERATURE.md` 与 `comparison_matrix.csv`，至少给出一个支持差异的候选命题和一个可能使其不成立的强对照或已有方法；如果无法得到明确差异，写 `NOVELTY_NOT_ESTABLISHED`，不阻碍验证本协议的安全性质。

## 7. 阶段 C｜从源码抽象最小认证关系图

### C1. 统一定义（候选形式，需依据源码修订）

设 `s` 为 W 权威逻辑状态；`a` 为完整冻结动作；`G` 为待验证的有类型认证对象图；`R*(s,a)` 为受信规则独立推导的有效依赖及其承重语义；`t_acc` 为新接受的逻辑序列点。

单个依赖的身份不能简化为一个版本号：

```
Dependency := (profile, namespace, key, revision, ref)
```

实际 scope、用途、类型、active、记录签名、时窗等作为关联验证条件，按源码定义保留，不强制所有字段都重复出现在每个 wire tuple 中。

节点区分：权威控制状态、来源事实、动作、Basis/Assessment、审批/复核、Permit、Challenge/Proof、COMMIT/Acceptance；必要时纳入角色资格、否决覆盖和 tool trust，依据其实际承重关系区分直接/传递依赖。不得把 COMMIT 中的 checked_deps、Acceptance 自身 body.deps 和其他输入消息 deps 混为一谈。

边区分：

- `authenticates`：角色、主体、用途及签名域认证；
- `binds_context`：动作、Profile、任务及相关上下文绑定；
- `refers_to`：具体对象的规范哈希引用；
- `depends_on`：当前性相关的状态引用；
- `requires`：由权威规则推导的必要依赖或审批用途；
- `precedes/consumes`：接受、发布、领取等事件的排序或消费关系。

认证引用可形成 DAG 的子图，但整体业务依赖/事件关系未必天然无环。若候选结构使用 DAG，证明或显式检查有向无环、引用可达性、类型和方向；不能以“所有节点哈希在图中”替代每个签名者的授权语义。

### C2. 主要性质及独立判定规格

| ID | 性质 | 精确研究目标与边界 |
|---|---|---|
| S0 | Executability | 存在 honest issue → prepare → accept；存在正常更新后重新授权并接受的轨迹。不同必要审批条件至少有可达正例 |
| S1 | Context agreement | 新接受蕴含相应诚实签发事件对同一完整动作、Profile、业务上下文的认证；只在诚实角色假设内成立 |
| S2 | Exact typed binding | 接受的授权、复核、许可、证明之间具备规范要求的准确、有类型、有用途引用关系；独立区分同语义替换与真实越权 |
| S3 | Dependency completeness | 有效依赖与 `R*(s,a)` 按定义匹配，缺失、冲突、过量/外域依赖的处理遵循规范；不能仅证明提交者自报子集正确 |
| S4 | Currentness at accept | 相关依赖在同一权威接受点为 active 且 revision/ref 对应当前对象；发布与接受发生竞争时按该域线性化顺序判定 |
| S5 | Fail closed | 必要来源/资格/时钟/否决覆盖未知或不完整时，不形成新接受；已接受幂等查询与新接受区分 |
| S6 | Atomic ordering | prepare、publish、accept 之间不允许以过时检查结果产生新接受；commit 使用同一权威快照并记录接受事件 |
| S7 | Evidence binding | COMMIT 冻结已检查的依赖和动作，合法 X 回执绑定原 COMMIT；不声称独立证明整个历史账本完整或现实真实性 |

S1–S5 是主要密码学关系目标，S6 是必要状态层支撑，S7 是边界衔接而非完整历史审计研究。`FreshAccept` 与 `ReturnExisting` 分离；不要因为旧授权的原接受可被查询而错误宣称当前性失败。

核心候选命题：

```
FreshAccept(a, E, t_acc)
  => AuthenticatedRelations(G, a)
     AND Coverage(EffectiveDeps(G), R*(s_at_accept, a))
     AND CurrentAt(EffectiveDeps(G), t_acc)
```

严格拆分“业务规则是否足够完整”“引用能否证实签名者同意”“当前状态是否真实”和“实现是否真的满足模型”。上述命题是待建模验证目标，不是用定义直接保证的证明。

### C3. 威胁模型矩阵

| 模式 | 能力 | 研究意义 |
|---|---|---|
| T0（核心） | Agent/网络恶意，可重放、重组、延迟合法对象；受信根及必要签名者诚实 | 核心主张，必须实际建模诚实签发规则和可达事件 |
| T1（扩展） | 一个受控业务签名者可认证本角色内不满足完整授权链的内容；其余可信 | 检验 W 独立验证的额外防御价值；不能把它与 T0 混合 |
| T2（状态异常） | 权威状态暂不可读、证据/否决覆盖未知、并发正常发布、资格撤销再授予 | 验证 fail-closed 和序列点语义；明确故障假设 |
| T3（边界） | C/W 或关键根完全恶意，签名密钥失陷、账本整体回滚等 | 默认不保证；若单独测试需标假设改变，不宣称全系统抗拜占庭 |

T0 下必须通过诚实签发规则产生可见对象；禁止直接把任意 `sign(m,sk_honest)` 交给攻击者。T1 下额外能力必须限于具体角色、密钥、用途和时间；如源代码/假设不支持该签发场景，标记为模型增强而非真实漏洞。模型禁止通过 restrict 所有 Accept 安全、禁止所有更新或禁止攻击者输入来制造证明。

### G3 验收

输出 `typed_graph.json`、可视化 Graphviz 源文件、字段—边—谓词—真实校验点映射表，并通过人工/独立角色复核至少一个正常链、一个更新竞争链和一个不匹配链；所有 S0–S7 各有清晰的前件、后件、信任条件和可证伪条件。

## 8. 阶段 D｜Tamarin：无界符号轨迹验证（核心）

### D1. 建模规范

使用 Tamarin 的多集重写与内建 signing/hashing 等符号理论，根据真实签名域与消息字段构造有类型的 term。保留以下语义：

- 按源码建立 `Init/Register/Publish/Issue/Prepare/Accept` 规则，角色资格、授权复核与 Permit 的签发前件必须来源可追溯；需要时加 `Claim` 与 `Receipt` 最小边界规则。
- C 更新通过可消费的线性状态事实与单调 successor/版本标识表达；历史对象可公开存留但不能当作 current。不可用状态单独建模。禁止把所有版本事实设为可任意选择的 persistent current。
- 接受事件在验证当前权威依赖和更新逻辑状态的同一抽象规则中产生；必须与真实事务映射，并在 TLA+ 中单独检查该排序假设。
- 把 C 的业务语义、完整依赖推导表达为透明可检验规则或明确参数/假设；不要使用未经证明的 `ValidAll` / `SafeAccept` 黑盒吞掉核心性质。
- 需要抽象的签名、哈希、时间、SQL、规范编码分别记录具体映射和丢失信息。Tamarin 的符号哈希模型不是 SHA-256 计算安全归约；签名理论不是 Ed25519 实现证明。

拟定义事件（名称可调整，不要求与源码类名一致）：

```
Publish(profile,key,rev,ref)
Revoke(profile,key,rev,ref)
Issued(role,ctx,bodyRef,depCommit)
Prepared(ctx,permitRef)
FreshAccept(ctx,permitRef,depCommit,seq)
CheckedDep(ctx,key,rev,ref,seq)
CommitFrozen(ctx,commitRef,depCommit,seq)
ReceiptIssued(ctx,commitRef)
```

为避免模型证明只依赖人为写入的 `CheckedDep` 标签，安全 lemma 要求独立的签发/发布/撤销事件及其时序证据；对当前性至少检查对应发布发生在接受之前、没有更晚的适用覆盖/撤销发生在二者之间。具体逻辑必须符合 Tamarin guarded trace formula 语法。

### D2. 必跑模型

1. `honest_min.spthy`：最小诚实流程，先 `exists-trace`，覆盖无更新和更新后重新签发；再证明 S1–S5 的核心子性质。
2. `direct_full.spthy`：以现有直接依赖声明为核心语义，保留必要的 Review、Permit、上下文、依赖和动态发布。允许拆分多个文件，但每个性质要标精确模型 SHA。
3. `mutants/`：有意义地单独去除或替换关系。至少 context、依赖完整性、accept-time currentness；对 exact ref 需构造不同授权语义的可达例，若不存在则报告该关系可能冗余/仅审计用途。
4. `transitive_candidate.spthy`：仅在 C/D 基线完成后建立，探索认证根或已有引用链的传递承诺；必须保留签名者同意、角色/用途、当前性和完整覆盖。
5. 如 S5 需引入否决/未知子模型，使用独立模型并明确它与主模型的组合限制，不能拼接局部定理宣称整体无界安全。

每个模型至少有可执行性 lemma；对新关系的删除/替换设与基线相同安全 lemma。严格审查全局 restrictions、axioms 与事件前件，注明哪些是原协议事实、哪些是环境假设。对无法证明的 lemma 使用 interactive mode 查看未闭合证明、sources lemmas 与反例，不把 unknown 当 proved。

### D3. 工具执行与记录

```bash
# 先检查实际安装版本支持的参数
tamarin-prover --help
# 示例，路径按实际模型生成位置
tamarin-prover --prove formal/tamarin/honest_min.spthy
tamarin-prover --prove formal/tamarin/direct_full.spthy
# 必要时交互式查看（只在 localhost 工作环境）
tamarin-prover interactive formal/tamarin
```

由脚本逐 lemma 或模型保存命令、stdout/stderr、资源开销、工具版本、模型 SHA256、证明状态；具体 CLI 以本机 help 为准。不能仅用命令退出码判断 lemma 是否证明。官方手册：<https://tamarin-prover.com/manual/master/book/007_property-specification.html>、<https://tamarin-prover.com/manual/master/book/010_modeling-issues.html>。优先 `exists-trace` 消除 vacuity，再进行 trace properties。所谓直接/传递“安全等价”是相同性质集合和观察边界下的比较，不随意把它宣称为 Tamarin observational equivalence（只有定义了可观察语义且确实验证该性质才使用该术语）。

### G4 形式化验收（状态必须逐 lemma）

- S0 无更新与更新后重新授权两个可达轨迹实际得到验证；必要复核正例存在。
- S1、S2、S3、S4、S5 各至少有一个非空、可追溯的主 lemma；覆盖/当前性必须有诚实签发版本、状态更新和未知/撤销边界记录。
- 每一主要 lemma 得到 `PROVED_SYMBOLIC / FALSIFIED / INCONCLUSIVE / BLOCKED` 之一，且有原始日志。只有全部主要目标实际证明且假设映射成立才标核心符号验证 PASS。
- 对 context/coverage/currentness 三种机制消融均实际运行。若反例可达，保存最短或经最小化的轨迹；若不出现反例，审查其必要性/模型限制，并记录证明或不确定性，不要求强制产生反例。
- 未解决 proof obligations、partial deconstructions、手工引入限制及假设一律公开记录。不能用有限枚举替代该阶段。

## 9. 阶段 E｜TLA+：动态状态、并发及线性化

### E1. 建模对象

TLA+ 模型不是复述 Tamarin，而是验证该模型中“current 与 accept 共用权威序列”是否在具体业务状态变化下合理。包含：

- current map、历史已签对象、必要依赖集合、active/revision/ref、已提交接受/意图、prepare 快照、状态可用性、否决覆盖状态；
- 2 个以上候选操作、不同任务/作用域、不同依赖、发布/撤销/重授权、prepare/accept/new claim；正常重试与已接受查询；
- 原子 `Publish`、`Accept` 以及一个明确的非原子变体（check/commit 分离）。将合法 C 更新导致的状态变化与 W 自身接受导致的变化区别开；领取 overlay 只作为最小边界检查，不扩大为全结算模型。
- 可达的失败与崩溃/未知状态按实际规范定义，至少覆盖 commit 前后、读取不可用；不能给系统添加未经实现支持的回滚行为。

主要安全不变量：

```
TypeOK
NoCrossContextAccept
NoIncompleteDependencyAccept
NoStaleFreshAccept
UnknownDoesNotCreateAcceptance
AcceptedWitnessFrozen
```

注意 `NoStaleFreshAccept` 应通过接受事件中保存的权威序列点/快照检查，不能用“当前所有历史已接受对象都必须是最新”的错误不变量。对接受后的撤销只验证规范已有的领取保证；已领取的外部效果不纳入即时撤销承诺。

### E2. 最小与扩大配置（提前冻结边界）

| 配置 | 操作/任务范围 | 依赖范围 | 版本/故障 |
|---|---|---|---|
| small | 2 个操作、2 个任务上下文 | TASK、POLICY、EVIDENCE 至少 3 类；允许共享依赖 | 每键 2 个版本，更新、撤销、不可用、正常接受均可达 |
| medium | 至少 3 个操作、2 个任务上下文 | 至少 4 个依赖身份，覆盖共享与不同 scope | 每键最多 3 个版本；加入复核条件变化、并发更新与提交 |

这里规定的是研究覆盖范围，不要求笛卡尔积全部展开。如果状态爆炸，先做有依据的对称性/分解，并保存每次具体边界、状态约束、未覆盖组合和可达性检查；不得任意压缩边界后仍宣称完成 medium。对有 liveness 的模型谨慎使用 symmetry；未经证明不使用不适配的状态缩减。死锁是发现还是合法终止要逐例解释，不一律关闭 deadlock check。

```bash
# 以 worktree 根目录运行，模型配置路径由实际文件确定
java -cp .research-tools/tla2tools.jar tla2sany.SANY path/to/RelationState.tla
java -Xmx4g -XX:+UseParallelGC -jar .research-tools/tla2tools.jar \
  -workers 2 -config path/to/Small.cfg path/to/RelationState.tla
```

记录 TLC 完整输出：generated / distinct states、depth、队列是否耗尽、violations、wall time、worker、heap、fingerprint/配置及限制。对故意拆分 check/commit 的 variant 捕捉 TOCTOU 反例，优先用可重放 JSON/文本轨迹保留最小调度。

### E3. 活性边界

本轮不把无限 UNKNOWN 或通信不恢复场景强行要求最终接受。若定义更新后可重授权、或有效请求最终得到处理，明确有限故障、状态稳定、调度公平等前提并单独验证；不以安全不变量代替活性。不修复交错结算仍要保留其已知边界。

### G5 验收

- SANY 解析通过；small 完整状态检查结束且覆盖正例、更新、撤销、未知和两个操作的竞争；每个性质有独立结果。
- medium 完整检查优先；未完成必须保留实际边界与 INCONCLUSIVE，不将部分搜索称作 exhaustive。
- 非原子 variant 实际执行并给出反例或不出现反例的解释；合法原子模式出现违反则判 FALSIFIED，保留反例并映射真实源码。
- 至少一条更新/接受竞争轨迹可映射真实 CommonW fixture；区分线性化顺序和真实时钟。

## 10. 阶段 F｜核心探索：最小必要关系与可替代性

这一阶段是本轮最有科研价值的部分。目标不是做一张更复杂的图，而是判断哪些认证关系确实承重，以及是否存在更简单且等效的结构。

### F1. 四类对照模型（先统一安全性质与可信边界）

| 组 | 结构 | 解释 |
|---|---|---|
| M0 | 单对象认证 / 局部授权 | 分析用弱基线，绝不标为原生 AADP 或 AP2 |
| M1 | 现有 ZJJ-CORE 直接关系结构 | 依据当前消息与 guard；不能给它新增未实现保证 |
| M2 | 传递引用/认证根候选 | 保留认证语义、独立推导及原子当前性，研究去重、局部验证和故障影响 |
| M3 | 成熟方法增强基线 | 以实际 AADP/AP2/授权逻辑/一致性方案语义合理增强，明确额外可信组件、信息与开销；不故意弱化对方 |

M2 至少探索两种路径：复用现有 `Basis/Ctx/Ref` 的传递承诺，以及统一依赖承诺（仅当源码图表明存在重复且不改变签名者同意含义时）。不要默认引入 Merkle tree、ZK、链上发布；简单规范 hash 若足够则优先。

### F2. 搜索方法

1. 将候选关系按 **语义组** 划分（上下文、具体审批引用、签发者依赖承诺、独立依赖推导、精确覆盖、认证状态当前性、接受点重验、证据绑定等）。不同语义组不得仅因共用字段而混为一边。
2. 初始冻结 6–10 个可消融/替换的关系组，允许按真实源码调整数量，但记录原因。对小规模关系空间进行枚举或有可检验依据的组合搜索，保留单组及组合消融。仅当验证过单调性才可使用单调剪枝；若没有单调性，报告未探索空间。
3. 使用独立 reference semantics（以事件、授权语义与权威状态推导决定）进行快速筛选。运行 positive/negative/unknown 的判定。不能把“关系存在”直接等同于“安全成立”。
4. 保存 Pareto 前沿：满足目标性质的候选，按关系组数量、重复字段/引用、wire 字节数、验签/哈希次数、状态读取/round trip、可信组件数量和故障可用性分别衡量。
5. 选最值得保留的 M1/M2 候选，用 Tamarin、TLC 重新验证关键性质；检查每个直接删去的语义组是否有可达反例，尤其签名者在历史授权时同意了什么。
6. 若仅能证明“删去任一单组会失效”，称为 **inclusion-minimal（相对于该模型与候选关系组的包含最小）**；只有对完整定义空间做穷举/严格下界证明，才能称为 cardinality-minimum/global minimum。不得从单组消融推出全局最小性。

### F3. 传递绑定等价的必要核查

考虑 `Permit -> Basis -> DepSet` 与 Permit 直接承诺 DepSet。要判断能否替代，检查：

- 每一引用是否通过规范编码、类型、域分离及抗碰撞承诺固定完整对象；是否有对象缺失、环、同键冲突、跨 Profile 复用；
- 每个签名者是否明确同意被引用的 Basis/DepSet 的业务意义，而不是只签一个无关标识；
- 接受者是否解析全部承重路径并独立重算 `R*(s,a)`；
- 签发端检查和接受端检查是否保留相同的角色、用途、审查、否决、当前性；
- 是否保留原来局部验证/跨角色访问所需的数据，是否引入新的中心可用性依赖或额外检索；
- 依赖变化时，哪些签名必须重新生成，哪些仍可作为历史证据存在；不能用“哈希不变”推出“状态仍然当前”。

可选一般命题（不是预设结论）：在有限、类型明确、所有承重节点可访问、每个签名者明确承诺完整传递语义、独立覆盖推导、正确解析和同一权威接受序列等条件下，直接承诺与传递承诺可满足相同的 S1–S5。若出现反例，说明哪项条件不足以及业务影响。

**Lean 启用条件：**仅当上述搜索产生一个可独立陈述、具有一般性（不只是在 2 个任务或固定节点数下）的结构定理，例如有类型认证 DAG 的承重依赖覆盖、传递承诺充分条件或关系数下界，且该定理有实际解释力时才启用。证明不能把待证结论作为假设；列明 `#print axioms` 结果，无 `sorry` / `admit` / 伪公理。其结论仍依赖真实认证及验证前提，不自动成为密码学计算安全证明。

### G6 验收

- 完成关系组定义、搜索空间大小、探索比例、剪枝依据、候选及 Pareto 前沿；至少 M0/M1/M2（若 M2 被证明不适用，允许有证据地淘汰）有可执行的同性质对比。
- 至少三类结构消融被独立验证，反例按真实可达/扩展签发假设/仅规格不符分级；exact-ref 的业务价值必须单列。
- 对 M2 给出 `EQUIVALENT_FOR_TESTED_PROPERTIES / NON_EQUIVALENT / INCONCLUSIVE`，明确仅有限、符号证明或一般定理的证据等级；在证据未充分时不改协议正文。
- 若不能证明 M1 的优势，必须保留负结果。研究验收不以“找到新创新”为强制要求。

## 11. 阶段 G｜真实实现回归、第三方反例映射及成本

### G1. 真实 CommonW 的测试矩阵

所有本轮新测试在隔离 harness/研究分支运行，使用本地模拟工具、独立测试密钥与临时账本。通过现有 signer broker/fixture 构造合法对象与受控负例，不把无真实签发路径的构造直接称为现有协议漏洞。正常、失败、未运行、环境失败及重跑均记录。

| 类别 | 最小测试要求（必须包含合法控制组） |
|---|---|
| 跨对象关系 | 跨 Task、Action payload、Profile/scope、审批用途/主体、有效但不同授权引用；检查正常配对确实接受 |
| 依赖覆盖 | 漏必需依赖、额外/冲突依赖、依赖状态不可用；与实际 `derive` 计算的闭包对照 |
| 动态版本 | 旧 Task/Policy/来源状态、更新后重新签发成功、撤销再授予、同 revision 不同 ref（若违反可信发布假设则另分组） |
| 竞争 | prepare 后更新再 accept；publish 与 accept 两种确定排序；两个候选共享依赖；至少在可控屏障下重放，不只用 sleep 试运气 |
| 未知与否决 | 缺失来源/否决覆盖、适用 DENY 后的正常批准、时间窗口不确定；区分 `F` / `U` 与代码的实际返回语义 |
| 接受证据 | COMMIT 的 checked_deps、原 ctx/refs、冻结回执绑定；已接受重试与新接受不同；不扩称任意历史完整验证 |

对拒绝检查是否新增 `w_operation`、resource reservation、intent、dispatch/attempt 等业务接受事实；不得要求原有 prepare/challenge/日志完全无变化，按源码区分业务效果与诊断记录。对合法结果检查确实进入真实接受链，不能用 mock 返回 `True` 代替。

真实用例数量以覆盖语义为主：至少 6 类、每类至少 1 个合法控制和 2 个实质不同的适用负例（目标至少 18 个可运行用例）；若某类负例不适用，说明并用等价值的适用变体替代，不能把不适用算通过。竞争至少两种确定调度，每种默认独立重复 10 次；机器受限则记录实际样本与原因。优先保证正确性，不用重复次数美化证据。

### G2. 独立 oracle 与差分

- Oracle 必须根据独立冻结规格、可信状态快照和签发事件计算预期；不能导入被测 `CommonGuard.verify`、`derive` 或原 guard 来给自己生成答案。允许规范编码等必要通用库共享，但需说明哪些层不能独立验证。
- 记录 `(scenario_id, threat_mode, source_commit, model_hash, initial_state, issued_refs, events, expected, observed, reject_reason, db_effects, replay_command)`。
- 对 Tamarin/TLC 的关键反例分类：真实可映射并已复现 / 不可达且有签发约束理由 / 抽象造成 / 环境阻塞 / 待调查。至少尝试映射 3 条不同语义的关键轨迹；无真实反例时同样重放消融反例与完整正常路径，不把消融的漏洞称为生产漏洞。
- 如果确有实际缺陷，优先留最小反例并写修正方案；若需改生产代码，默认只在研究分支的另一个明确实验提交中做候选修正，保留未修正基线、证明变更和对照；不要合并 main。

### G3. 外部反例复验（以协议语义为对象）

优先三个候选：

1. AADP Bound Permit V17 stale-policy：原生冻结版是否存在该缺口？最强现有 status-checked/一致性增强能否防止？内部 W 当前性与跨信任域 recipient 不同；分别标注。
2. AP2-02：最终 checkout 内容的绑定遗漏。忠实重建其攻击前提，检查我们的完整 ActionHash/关系闭包能否阻止对应的同类状态。若对方新版已修正，结论应是与修正方案对照，不称当前漏洞。
3. ACP-15 或 AP2 其他上下文绑定案例：根据原文选择与本轮真实结构最吻合且可复验的一项。

外部对照不要求真实第三方部署，不对公网服务进行探测或攻击；使用公开规范、本地开源参考实现、论文公开模型和隔离合成数据。记录竞品版本、原生结果、增强结果与 N/A；只有在同一安全目标、同等可信边界和输入信息下才计算差异。

### G4. 成本实验（仅在候选安全性成立后）

比较 M1 与 M2 的规范化消息 bytes、重复依赖承诺数、实际验签/哈希/状态读取次数、必要往返、缓存失效与证据体积。对实际原型进行同机器、同任务、同签名流程、同输入的配对基准；不能以简单字节数替代真实性能。

建议配置：依赖规模 2/4/8/16（符合实际消息/场景上限才使用），多个上下文、稳定状态与版本变化；每配置预热 10 次、默认至少 30 对有效计时，随机交错 A/B 顺序、串行运行，记录全部样本、median、IQR、p95 及配对差异/95% bootstrap CI（样本少不报告稳定 p99）。固定 seed、机器负载、Python/crypto 版本。若只实现了研究原型，报告为 prototype overhead，不外推真实 CommonW 性能。没有足够配对样本则标探索性。

### G7 验收

- 每个真实测试有可重放命令、可信签发方式、预期与观测及业务状态证据；实际错误拒绝、违规接受分别统计；所有不一致有归因或保留未解反例。
- 至少三类外部公开问题完成语义映射；可复验的实际原生/重建案例至少两类。受限时如实降级，不把阅读论文当复现。
- 如果候选结构有充分安全证据，报告其真实或原型成本；无充分证据时不要进行误导性速度对比。

## 12. 工具与研究证据的分级验收

### 12.1 性质结果代码（禁止混用）

| 结果 | 含义 |
|---|---|
| PROVED_SYMBOLIC | Tamarin 指定模型与假设下完成无界符号轨迹证明；需要原始 proof 结果 |
| VERIFIED_BOUNDED | TLC 或独立模型在声明的有限边界中完成检查，无违反；不是无界定理 |
| PROVED_THEOREM | Lean 等机械检查的具体数学定理通过且公理/假设审查完成 |
| IMPLEMENTATION_TESTED | 真实实现规定的具体回归及反例重放通过 |
| FALSIFIED | 有可达反例，附模型、假设、轨迹与重放；与未证明不同 |
| INCONCLUSIVE | 搜索未终止、未知、证明未闭合、对照不够或实际边界不充分 |
| BLOCKED | 工具/依赖/权限/平台阻塞；未运行或无法有效运行 |
| NOT_APPLICABLE | 性质不属于该模型或竞品的范围，必须解释 |
| NOT_RUN | 未进行该项 |

报告应允许同一性质同时拥有 `PROVED_SYMBOLIC`（某模型）和 `FALSIFIED`（另一真实实现/更强威胁模型）等不同层证据，不能以单个“总通过率”掩盖差异。

### 12.2 最终验收闸门

| 闸门 | 必需交付 | 完整达标条件 |
|---|---|---|
| G0 | 环境、smoke logs、版本/校验 | 两个核心证明工具真实可运行，能识别正常/反例 |
| G1 | 原模型复现、实际基线日志、威胁模型 | 原结果保留，源码和假设可审计 |
| G2 | 文献和强基线矩阵 | 有直接来源与反向新颖性检索 |
| G3 | 关系图、独立性质规格、源码映射 | S0–S7 可追踪、可证伪 |
| G4 | Tamarin 模型/lemma/日志 | 非空诚实轨迹、S1–S5 均完成符号验证；否则列 FALSIFIED / INCONCLUSIVE |
| G5 | TLA+ 模型、配置、状态/反例 | small 完整检查，medium 给出实际状态，原子性消融解释充分 |
| G6 | 结构搜索及等价/最小性结论 | 空间、边界、可达反例与候选证据完整；不强制得出正向结论 |
| G7 | 真实回归、外部对照、成本（适用时） | 真实运行及映射可复验，无未经解释的 mismatch；外部范围公平 |
| G8 | 最终报告、机器可读结果、复现脚本、分支推送 | 所有结果可追踪，研究结论与工程风险分别判定 |

**研究交付状态**和**安全主张状态**分开：

- `RESEARCH_COMPLETE`：G0–G8 的必要研究尝试、可追踪证据、失败分析和可复现文件齐全，无未记录阻塞；不要求假设全成立。若核心工具没有跑起来、关键尝试缺失或存在未调查重大问题，使用 `RESEARCH_PARTIAL`。
- `CORE_SECURITY_SUPPORTED`：S0 可达，S1–S5 在明确的符号模型中均得到证明，S6 在声明状态模型中得到验证，S7 及真实映射有相应证据；且真实回归未发现未解决的同范围违例。这个标签不能外推为整个协议认证。
- `CORE_SECURITY_FALSIFIED`：任何核心性质在其声称的信任假设/真实可达范围内被反例否定，必须收缩或修正主张。
- `CORE_SECURITY_INCONCLUSIVE`：不能完成所需证明/映射或存在未解析的差异。
- `STRUCTURAL_ADVANTAGE_SUPPORTED / NOT_ESTABLISHED / FALSIFIED`：单独评估 H3，不因为 H1 成立就声称 H3 成立。

第一阶段最值得争取的科研结果不是“所有门都绿”，而是一个明确的结论：**哪些密码学关系在什么条件下确实必要、哪些可以替代、哪些是既有技术、哪些是本协议仍需完善的真实边界。**

## 13. 过程自动化与机器可读产物

在 `scripts/` 形成一套可审计的运行入口（名称可调整但必须文档化）：

```
check_env.py
run_baseline.py
run_tamarin.py
run_tlc.py
run_relation_search.py
run_implementation_tests.py
run_benchmarks.py
collect_results.py
verify_manifest.py
```

要求运行入口不会默默使用 mock 或缺失工具时返回通过；每条任务保留命令、cwd 相对路径、启动/结束时间、exit code、timeout、工具输出、模型/源码 hash、配置/seed 和证据路径。运行失败不删除旧日志。`verify_manifest.py` 重新计算提交证据校验值，并检查结果中引用的路径存在；不把生成报告的脚本当作安全验证器。

`RESULTS.json` 最低结构（示例占位不是实际结果）：

```json
{
  "baseline_commit": "57ce184544a5e4f721bf6c716ad99826da548012",
  "run_id": null,
  "environment_manifest": "environment.json",
  "research_status": "NOT_RUN",
  "core_security_status": "CORE_SECURITY_INCONCLUSIVE",
  "structural_advantage_status": "NOT_ESTABLISHED",
  "properties": [
    {
      "id": "S1",
      "threat_mode": "T0",
      "model_id": null,
      "model_sha256": null,
      "method": "Tamarin",
      "status": "NOT_RUN",
      "assumptions": [],
      "evidence_paths": [],
      "limitations": []
    }
  ],
  "hypotheses": [],
  "gates": [],
  "counterexamples": [],
  "implementation": {"cases": 0, "not_run": 0},
  "external_comparison": [],
  "open_issues": []
}
```

每个反例建立唯一 `CE-ID`，记录是否为真实诚实签发可达、违反性质、简化轨迹、原始轨迹、业务效果、适用源码函数、重放命令和变更前后结果。尽可能保存机器可读的原始证据，而不是只有 AI 的自然语言总结。

## 14. GitHub 交付与数据卫生

目标仓库：<https://github.com/yumir3297/Cryptography-Technical-Competition>。本轮使用 `research/cryptographic-relational-closure` 分支；基线已在 main，不重复覆盖。

默认阶段提交建议：

```
research: freeze relational closure scope and environment
research: map authenticated dependencies and security properties
research: add symbolic models and counterexample evidence
research: verify update-accept ordering and finite-state traces
research: compare direct and transitive dependency structures
research: replay source-grounded cases and document limitations
research: publish reproducible phase1 findings
```

每阶段实际完成或明确阻塞后审查 diff，再提交；不为了凑 commit 人为切分。仓库此前为 public，提交前检查研究材料是否包含未授权披露、个人路径、真实医疗/支付数据、密钥、token、第三方不应重新分发的源码/全文或可被滥用的敏感细节。对敏感证据只提交经脱敏的合成最小轨迹和 hash；完整材料存授权本地位置，注明复现方式。不得从远端拉取未知脚本并直接以提权执行。

```bash
git status --short
git diff --stat
git diff --check
# 仅添加已审查的研究路径，不用 git add .
git add research/preprint-20261204/phase1/continuation
# 若实际增加了专用测试，单独列明并审查后添加
git diff --cached --stat
git commit -m "research: record verified phase1 findings"
git push -u origin research/cryptographic-relational-closure
git rev-parse HEAD
git ls-remote --heads origin research/cryptographic-relational-closure
```

每次推送后核对远端 SHA 与本地提交。若 push 失败保留本地提交，记 `PUSH_BLOCKED`，不强推、不改远端权限。若已存在分支且历史分叉，先审查差异。默认不提交 venv、二进制、TLC 状态缓存、完整第三方源码、临时密钥和大型重复日志。不得自作主张创建公开发布或合并到 main。

## 15. 最终科研报告必须回答的问题

`FINAL_REPORT.md` 不写成开发日报，按研究论文逻辑组织，至少回答：

1. **我们到底定义了什么性质？** 给出可检验的数学语义、攻击者与可信边界。
2. **已有结构是否满足？** 分开列 Tamarin 符号证明、TLC 有限结果、真实实现验证，不使用综合通过百分比。
3. **哪些关系真正必要？** 给出能在相应威胁模型发生的反例、等价关系或尚未排除的替代方法；区分审计绑定与业务安全。
4. **能否更简洁？** 现有结构与传递绑定的安全/语义/信任/成本比较，标明包含最小与全局最小的不同。
5. **相对于谁有增量？** 公平强基线、同等输入与可信域、原始来源，哪些问题可复用统一结构解决，哪些仍不成立或已被成熟方案解决。
6. **实际代码和模型是否一致？** 真实路径、回归结果、差异、未验证区域，及现存交错结算缺陷是否影响本轮结论。
7. **下一步应该干什么？** 最多提出三个基于证据的后续研究动作，按必要性排序。禁止从负结果直接跳到增加新组件。

报告开头给出一页中文摘要：`H1/H2/H3` 各自状态、最强正证据、最强反证据、是否建议修改协议、是否值得作为论文核心贡献、实际推送 commit。

另附 `REPRODUCE.md`（从干净 checkout 开始，一条条复现安装、建模、证明、反例、真实测试及结果校验）；`ACCEPTANCE.md`（逐闸门状态及证据链接）；`DECISIONS.md`（每次重要假设/配置/结构变更的理由和影响）。

## 16. 研究执行策略（适用于 Codex / OpenCode）

- 主执行者先建立规格与工作计划，并执行真实命令；如果支持多个 Agent 或多模型，使用一个独立审查者从反方检查假设、proof vacuity、诚实签发、源码对应、对照公平性。独立审查者不能与被审代码共享未说明的 oracle；若只有单模型，明确使用分离的审查任务及固定输入，不冒称独立专家审查。
- 高推理模型用于：定理陈述、符号建模、反例解释、文献对照。普通模型可协助整理日志、编写测试与自动化，但所有生成代码由真实运行验收。
- 每阶段先产出 1 页人话结论，再附技术证据；报告中不要只出现“模型通过”“优化完成”，必须写清结论能推出什么、不能推出什么。
- 执行顺序：A 与 B 可交叉 → C → D/E（16GB Mac 重型进程不并行）→ F → G → G8。若 H1 被证伪，先留反例和边界并做最小修正提案，再决定 F 的候选比较；若 H2/H3 被否定，不盲目追加新功能。
- 终止条件：各项必需工作已实际尝试且状态/证据记录完整，阶段输出已验证并推送，或达到资源预算且剩余任务明确标记。不能无限扩大搜索，也不能在只生成空模型/任务计划后提前声称研究完成。

**从现在开始执行 G0/A。** 先输出本机环境、冻结 SHA、工作树/分支状态及第一轮复现结果；然后严格按本任务书逐步执行，持续提交真实研究成果。不要要求用户重复已经提供的仓库、目标或上轮结论。

---

### 官方工具与方法参考（2026-12-04 查阅入口）

- Tamarin installation: <https://tamarin-prover.com/manual/master/book/002_installation.html>
- Tamarin modeling/property specification: <https://tamarin-prover.com/manual/master/book/005_protocol-specification-rules.html>；<https://tamarin-prover.com/manual/master/book/007_property-specification.html>
- Tamarin executability/modeling issues: <https://tamarin-prover.com/manual/master/book/010_modeling-issues.html>
- TLA+ command-line tools: <https://github.com/tlaplus/tlaplus/blob/master/USE.md>；<https://github.com/tlaplus/tlaplus/releases>
- TLC usage: <https://docs.tlapl.us/using:tlc:start>
- Lean installation / platform: <https://lean-lang.org/install/manual/>；<https://lean-lang.org/doc/reference/latest/>

本任务书根据线上冻结基线、已有研究报告和公开工具文档制定。安装、证明、反例搜索与新增真实代码实验尚需在用户本地实际执行；任务书中的验收目标、定理候选、资源预算和目录约定不构成已取得的研究结果。
