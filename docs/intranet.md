# aik_agent 内网开发指南

这是内网开发者和 Agent 的共同入口。**日常只在 `aik_agent/` 工作。** 其中的 `core/` 是锁定版本的 `public_agent` 子模块。`run.py` 从 `core/src/public_agent/` 导入核心，无需再克隆一份或另装同名包。

<a id="handoff"></a>
## 每次开工，给内网 Agent 这段话

> 先读仓库里的 `AGENTS.md` 和 `docs/intranet.md`，再处理本次任务。按第 3 节检查应用和核心版本、远端、未提交改动与离线基线。保留已有业务代码和核心定制，只改本次任务相关内容。优先使用插件，改核心或引入上游时执行第 4 节。未经授权不要连接真实服务或发布，所有业务内容留在内网。完成后按第 5 节报告改动、验证结果、未验证项和回滚方法。
>
> 本次任务（可替换）　选一个品类，按第 3 节接入一条商品标题 SOP。先让模拟客户端跑通正常通过、违规转人工和无匹配规则三种情况，补齐回归测试。

| 现在的情况 | 从这里开始 |
| --- | --- |
| 首次使用，只有外网模板或公司 Git 地址 | [1. 选择一种导入方式](#setup)，再做[离线验收](#verify) |
| 已有业务代码，准备继续开发 | [3. 日常检查与业务开发](#daily)，跳过初始化和断开远端 |
| 需要改核心、合并外网更新或迁移旧版本 | [4. 定制与升级](#upgrade) |
| 交付、回滚或排查失败 | [5. 交付与回滚](#delivery) · [常见问题](#troubleshooting) |
| 只想获取新版指南 | [6. 单独更新指南](#guide-update)，无需升级核心 |

**外网只向内网单向交付。** 外网 Agent 维护通用框架和合成样例。内网 Agent 负责商品、SOP、模型、工作流、质检与真实评测。双方都通过各自的 `main` 交付。外网 `aik_agent/main` 的版本锁指定了验收过的上游核心，内网在此基础上保留自己的提交。

真实代码、商品、SOP、地址、凭证、日志、截图和评测结果只留在公司内网。不要回推 GitHub 或向外网发送业务内容。需要上游支持时，仅使用公司允许公开的独立合成案例。Git 忽略规则和本地推送配置不能替代公司的网络隔离。

<a id="setup"></a>
## 1. 首次导入

以下命令使用 Bash、Git 和 Python 3.12。若环境只提供 `python` 或 `python3`，先用 `-V` 确认版本。指向 3.12 时，可以用该命令替换下文的 `python3.12`。**只选 A、B 之一**，在空的父目录中操作。任一步失败先停下排查。除克隆外，下文均从 `aik_agent/` 根目录执行。

### A. 公司已提供内网仓库

将 `APP_GIT` 设为批准的内网应用仓库地址。使用模板默认的 [子模块配置](../.gitmodules) 时，内网需在同一父路径提供 `aik_agent.git` 和 `public_agent.git`，后者须包含应用锁定的提交及完整历史。

```bash
git clone --branch main --recurse-submodules "${APP_GIT:?请先设置内网应用仓库地址}" aik_agent
cd aik_agent
git remote -v
git -C core remote -v
git submodule status
```

确认拉取、推送都只指向获准的内网服务，子模块 SHA 前为空格。**保留这些内网远端，跳过 `detach.py`，进入第 2 节。**

### B. 通过获准的导入环境从 GitHub 获取模板

仅在公司允许访问 GitHub 的环境中执行。使用只读权限，不在 URL 中写凭证。导入副本不能含有业务资料。

```bash
git clone --branch main --recurse-submodules https://github.com/w8660094/aik_agent.git
cd aik_agent
python3.12 -I detach.py
git remote -v
git -C core remote -v
git config --local --get push.default
git -C core config --local --get push.default
git submodule status
git status --short
```

[detach.py](../detach.py) 只用于刚克隆的干净模板。两次 `remote -v` 应无输出，两次 `push.default` 都应显示 `nothing`，子模块 SHA 前应为空格，最后一条应无输出。核对后通过批准的方式导入内网，保留应用和核心的 Git 历史。单人离线开发可保持无远端。团队协作时先在内网建立第 4 节的仓库，团队成员再走 A 路径。

<a id="verify"></a>
## 2. 安装依赖与离线验收

**已经克隆并断开 GitHub 的副本，从这里继续。** 不用重新克隆或再运行 `detach.py`。Git 只带来源码和 [requirements.lock](../requirements.lock)，不包含 Python、第三方依赖包或 `wheelhouse/`。能拉取 Git 仓库也不能说明可以访问 Python 包源。

### 确认 Python 环境

以下命令在应用根目录执行。已创建 `.venv` 时，先检查实际的解释器和 pip，跳过创建步骤。

```bash
.venv/bin/python -V
.venv/bin/python -m pip --version
```

模板使用 Python 3.12 验证。若当前环境没有 `python3.12` 命令，先用 `python -V` 或 `python3 -V` 核实版本。若 `python` 指向 3.12，可用 `python -m venv .venv` 创建新环境。若版本不合适，通过公司批准的方式准备 Python 3.12，保留旧环境，在干净副本中创建。后续直接调用 `.venv/bin/python`，无需激活。

仅在尚未创建虚拟环境时执行以下命令。

```bash
python3.12 -m venv .venv
```

<a id="install"></a>
### 安装依赖，按条件二选一

**A. pip 已配置公司批准的包源**，且允许当前环境访问该源时，直接安装锁定依赖。不要加 `--no-index`，它会让 pip 忽略包索引。未确认包源时，先按公司规定配置，避免访问未批准的默认源。

```bash
.venv/bin/python -m pip install -r requirements.lock
```

**B. 目标机完全离线**，先在批准的备包环境使用同一版锁文件、相同的操作系统、CPU 架构及 Python 版本。备包环境需能访问获准的包源。已有完整且核验过的离线包时跳过下载。

```bash
python3.12 -m pip download --only-binary=:all: --dest ./wheelhouse -r requirements.lock
```

核验来源和完整性后，通过公司允许的方式把整个 `wheelhouse/` 目录导入目标机，放在 `requirements.lock` 同级。只创建空目录无法安装。**在离线目标机上**执行以下命令。

```bash
(
  set -e
  if ! .venv/bin/python -I -c 'from pathlib import Path; raise SystemExit(not any(Path("wheelhouse").glob("*.whl")))'; then
    echo "缺少离线包。请先导入 wheelhouse，或按 A 使用获准的包源。" >&2
    exit 1
  fi
  .venv/bin/python -m pip install --no-index --find-links ./wheelhouse -r requirements.lock
)
```

### 验收

安装成功后再运行以下命令。任一步失败先停下排查，尤其不能只根据 `pip check` 通过就判断依赖已经装齐。完整核心测试还要准备 Node.js，部分测试会启动本机临时 HTTP 服务。

```bash
.venv/bin/python -m pip check
```

下方四项中，日常执行前三项。首次接手、改核心或升级时再执行 `test-core`。这些命令不需要模型密钥。最后一条只给离线测试进程传入基础环境变量，避免模型配置和代理变量干扰模拟请求。只在公司批准的离线环境使用，保留网络隔离。

```bash
.venv/bin/python -I -B run.py check
.venv/bin/python -I -B run.py test
.venv/bin/python -I -B run.py demo
env -i PATH="$PATH" HOME="$HOME" LANG="${LANG:-C}" TMPDIR="${TMPDIR:-/tmp}" \
  .venv/bin/python -I -B run.py test-core
```

| 命令 | 怎么判断通过 |
| --- | --- |
| `check` | 显示 `synthetic-only`、运行与上游 SHA、插件 API。依赖、契约摘要、子模块指针和导入路径一致 |
| `test` | 当前初始模板 23 项通过，其中 [4 项 v1 固定契约](../contracts/v1/test_downstream_contract_v1.py) 必须实际通过。后续新增用例单独计入 |
| `demo` | 两件合成商品，餐垫通过，宠物碗因 `DEMO_ONLY` 转人工。失败 0 次，模拟调用 3 次，费用为零 |
| `test-core` | 核心测试无失败，单独记录跳过项、警告与环境限制 |

用 `check` 打印的核心 SHA 前 12 位和 `demo` 输出的 `run` 找到 `var/<核心短 SHA>/<run>/report.json`。同目录的 `outputs/batch_manifest.json` 记录批次明细。生成和模型裁判使用模拟客户端，离线通过只证明模板接入正常。

<a id="daily"></a>
## 3. 日常开发

### 先确认手中的版本

```bash
git status --short --branch
git remote -v
git rev-parse HEAD
git submodule status
git -C core status --short --branch
git -C core remote -v
git -C core rev-parse HEAD
cat core.lock.yaml
```

远端只能为空或指向获准的内网服务。若有未提交工作，先确认归属并保留，不能直接重置或更新子模块。干净副本按第 2 节记录基线，再从内网应用的已验收版本开任务分支。日常业务需求通常只修改应用层，无需更新 `core/`。

<a id="first-task"></a>
### 第一个任务可以从一条标题 SOP 开始

以下是内网要实现的业务路径。保留 [演示入口](../app/demo.py)、[合成样本](../benchmarks/demo.json) 和 `contracts/v1/`。在 `app/` 下新建独立业务入口，显式配置内网数据、规则目录和客户端。`run.py demo` 固定使用模拟数据，不会自动载入业务目录。

| 步骤 | 改哪里 | 验收标准 |
| --- | --- | --- |
| 1. 映射商品 | 参考 [adapters/catalog.py](../adapters/catalog.py) | 先映射 SKU、品类、标题和素材。空 ID、重复 SKU 在调用模型前拒绝 |
| 2. 接入 SOP | 参考 [skills/demo/SKILL.md](../skills/demo/SKILL.md) | 为一个品类声明允许的工具和标题规则。无匹配或多重匹配就停止或转人工 |
| 3. 编排与执行 | 参考 [workflows/titles.py](../workflows/titles.py) 和 [adapters/offline.py](../adapters/offline.py) | 先用模拟客户端跑通标题任务。确认超时、重试上限和费用预算，未知模型不自动回退 |
| 4. 质检 | 参考 [标题插件](../judges/title_plugin.py) 和 [结果验收](../judges/acceptance.py) | 正常标题通过，违规标题转人工。核对产物、原因、调用次数和费用 |
| 5. 回归 | 在 [tests/](../tests/) 添加用例 | 覆盖前述结果、模型失败及断点续跑，验证同一任务不会重复产生外部副作用 |

- 模型通过 `client=` 注入，`JsonModelProvider` 仅描述 JSON 文本调用。其他工具、图片和视频要分别核验授权、失败和回退路径。工具和质检优先用 `AgentPlugin(api_version=1, ...)` 注册，使用唯一名称和同步注册函数。插件在进程内运行，只加载可信代码。
- `data/`、`skills/private/`、`benchmarks/private/`、`var/` 默认由 Git 忽略。按内网规定单独管理数据和规则版本。密钥通过获准的凭证管理方式提供。
- 将商品族拆分为开发集、回归集和独立保留集。同一商品的变体放在同一组。开发集用于调试，回归集用于版本对照，保留集仅用于最终验收。真实服务需要单独授权和内网验证。

<a id="upgrade"></a>
## 4. 在内网定制和升级核心

### 仓库和版本

先确定本次是 A（只改内网核心）还是 B（引入上游）。两种情况都要做 C 的对照验收。仅修改应用代码时按第 3 节验证，然后直接进入第 5 节。

| 仓库 | 用途 |
| --- | --- |
| 内网只读上游镜像 | 通过获准流程接收外网 `public_agent/main`。可与内网核心仓库同源，地址和权限分开 |
| 内网 `public_agent.git` | 团队可写的核心仓库，保存上游历史和内网定制。应用子模块的 `origin` 只指向这里 |
| 内网 `aik_agent.git` | 保存业务代码、`core` 指针与版本锁。不要用外网模板覆盖已有业务代码 |

内网核心仓库从上游完整历史初始化一次。未定制时可以直接使用只读镜像。开始定制前先建立可写仓库，确认 `git -C core remote -v` 的拉取和推送地址都属于内网。使用相对路径时，将两个内网仓库放在同一父路径。不要在 GitHub 新建或推送内网 Fork。

| 锁文件字段 | 约定 |
| --- | --- |
| `upstream_sha` | 已验收并引入的上游主线提交 |
| `core_sha` | 实际运行的提交。与 Git 索引中的子模块指针、`git -C core rev-parse HEAD` 的结果 一致，包含上游版本和原有定制历史 |
| `extension_api` | 应用支持的插件接口版本，当前为 1 |

首次迁移旧版应用时先备份并运行旧版验收。旧锁只有 `core_sha` 时，根据历史找出实际的上游基线，不能将定制提交误记为上游。先在隔离副本合入支持扩展接口 v1 的核心，再按需移植新版启动器、校验工具、插件样例及测试。第一次需人工核对两个 SHA、版本字段和子模块指针，以旧契约复验，提交为新的基线。之后按以下流程升级。

### A. 只改内网核心

在干净的内网开发副本中，从应用已锁定的核心提交创建分支。若已有定制，确认当前指针包含它们。日常业务改动和新增回归用例应先在应用仓库提交。

```bash
.venv/bin/python -I -B run.py check
git -C core switch -c team/local-change
```

分支名仅为示例，每次使用新分支。修改核心并在 `core/` 内提交代码和回归测试，记录定制原因及何时可移除。保持两个工作区干净，只允许根仓库显示未暂存的 `core` 指针变化。直接执行 C 节的本地定制命令。

### B. 将新的上游版本合入内网定制

从应用当前锁定的核心提交出发。在本机将 `CORE_MIRROR` 设为**内网只读上游镜像**，`CORE_SHA` 设为批准的上游完整 SHA，可从已导入外网模板的 `upstream_sha` 核对。下面只从镜像的 main 拉取。每次使用新的内网分支名。

```bash
(
  set -e
  test -z "$(git status --porcelain)"
  test -z "$(git -C core status --porcelain)"
  .venv/bin/python -I -B run.py check
  git -C core fetch --no-tags "${CORE_MIRROR:?请设置内网只读镜像}" refs/heads/main:refs/remotes/upstream/main
  test "$(git -C core rev-parse --verify "${CORE_SHA:?请设置候选 SHA}^{commit}")" = "$CORE_SHA"
  git -C core merge-base --is-ancestor "$CORE_SHA" refs/remotes/upstream/main
  git -C core switch -c "team/sync-$CORE_SHA"
  git -C core merge --no-edit "$CORE_SHA"
)
```

**遇到冲突就停下。** 用 `git -C core status` 查看文件，逐项保留上游修复和内网定制，补回归测试。在子模块内逐个暂存解决的文件并执行 `git -C core merge --continue`。如果要放弃本次冲突合并，先核对并保留要留存的工作，再执行 `git -C core merge --abort`。不要覆盖整个目录、重写已发布历史或跳过验证。

### C. 自动对照验收

在应用根目录按场景选择一条命令。下面两条都带 `--stage`，两套检查全部通过后才暂存指针和锁文件。去掉 `--stage` 可以只验证。工具不会提交、推送或切换线上服务。

```bash
# A. 仅有内网定制
.venv/bin/python -I -B core_sync.py --stage
```

```bash
# B. 已合入上游
.venv/bin/python -I -B core_sync.py --upstream "$CORE_SHA" --stage
```

[core_sync.py](../core_sync.py) 只读取本地已提交的历史。它核验上游归属、原有定制的祖先关系、工作区和未完成合并。它在两个临时副本中使用同一个应用提交，分别对旧核心与候选运行 `check`、`test`、`demo`、`test-core`，并比较模拟状态、调用次数与成本。不会复制未提交的文件和仓库外数据。两次使用同一 Python 环境，需事先备好依赖与测试所需的 Node 等工具。核心测试允许本进程的本机临时 HTTP 服务，请在获准的隔离环境中运行。

通过后核对 `git diff --cached --submodule=short`。若旧版与新版需不同的依赖或业务适配，应在独立环境分别验证完整版本组合。合成测试和 Git 历史检查无法证明所有业务语义均兼容，尤其要检查冲突解决后的行为。

<a id="delivery"></a>
## 5. 交付与回滚

用同一批内网回归样本对照已验收版本（Baseline）与候选版本（Candidate）。隔离两次的输出、记忆、归档和审校记录。比较质量、转人工率、失败率和费用。`core_sync.py` 只做合成对照，不能替代这一步。

1. **先交付核心，再交付应用。** 如果改动了核心，将通过验收的核心提交合入内网核心仓库 `main`，确保其他机器能取到它。若合并产生了不同的运行提交，用干净应用副本切换至最终核心提交并重新执行第 4 节 C。避免压缩或重写定制历史。
2. 在内网应用分支检查实际差异。改过核心时，把 `core` 指针和 `core.lock.yaml` 一起提交，再按内网评审流程合入应用 `main`。其他人从干净副本检出应用提交，确认内网远端后执行 `git submodule update --init --recursive` 并复验。不要加 `--remote`。
3. 验证失败时保留原锁，候选分支留在本地供检查。若需回滚，先保留当前工作，在干净副本检出上一版应用提交，按锁初始化子模块，恢复对应的依赖和状态快照。复跑 `check`、`test` 和 `demo`，核对在途任务和已发生的费用，避免重复执行。

### 每轮结束，内网 Agent 按此格式交付

- **任务与改动**　改变了什么行为，涉及哪些文件，是否修改核心。
- **可复现版本**　应用提交、`upstream_sha`、`core_sha`、插件版本，以及内网保存的数据集与 SOP 版本。
- **验证结果**　列出实际执行的命令、通过、失败和跳过数量。区分模拟结果、真实业务验收和未验证项，说明与基线的差异。
- **风险与回滚**　遗留问题、上一可用版本、状态恢复步骤与下一步。全部记录只保存在内网。

<a id="troubleshooting"></a>
### 常见问题

| 现象 | 处理 |
| --- | --- |
| `core/` 为空，或 `git submodule status` 以 `-` 开头 | 先核实内网源和锁定提交是否齐全，再在干净副本初始化子模块 |
| 子模块前有 `+` 或 `U`，或提示版本不一致 | `+` 表示检出版本与索引不同，`U` 表示冲突。先保存改动，区分正在开发的候选与误切版本，按第 4 节处理 |
| `wheelhouse` 被忽略，随后出现 `No matching distribution` | 缺失或空目录配合 `--no-index` 会导致 pip 找不到任何候选包。按[安装说明](#install)选择包源或完整离线包。已有包时再核对版本和平台 |
| `No module named ...` | 先看上一次安装是否成功。用同一个 `.venv/bin/python` 通过 `-m pip` 安装完整锁文件，再运行 `run.py check`。例如 `yaml` 由 PyYAML 提供 |
| 包源缺少某个锁定版本或环境版本不一致 | 在内网核对 Python、平台与锁文件，按流程补齐指定版本。不要随意改版本或摘要 |
| 测试提示 SOCKS 代理依赖缺失 | 按第 2 节单独运行离线核心测试，检查进程环境。不要改系统代理或使用真实服务验证 |
| `core_sync.py` 拒绝候选 | 检查未提交文件、暂存区、未完成的合并、历史完整性和插件版本。查明原因前保留原版本 |

<a id="guide-update"></a>
## 6. 只更新内网指南

外网开发者在变更接入方式、命令、版本锁或验收标准时，同步更新 `aik_agent/main` 中的 `docs/intranet.md`。内网 Agent 日常以公司已评审并随应用交付的版本为准。公司专有配置和补充规则单独保存在内网。

已有业务项目只想看新版说明时，将 `TEMPLATE_MIRROR` 设为获准的 **`aik_agent` 模板内网只读镜像**，与第 4 节的核心镜像区分开。在应用根目录运行下列命令，仅抓取模板主线并比较文档，保留当前工作区、暂存区和核心版本。

```bash
(
  set -e
  git fetch --no-tags --no-recurse-submodules "${TEMPLATE_MIRROR:?请设置模板内网只读镜像}" \
    refs/heads/main:refs/remotes/template/main
  git diff HEAD refs/remotes/template/main -- docs/intranet.md
  git show refs/remotes/template/main:docs/intranet.md
)
```

在内网任务分支中合入适用的文档变化，保留本地约定，核对命令与当前脚本版本后再交付。没有镜像时，通过批准的导入流程取得这份 Markdown 文件再比对。不要直接用外网模板覆盖应用目录。
