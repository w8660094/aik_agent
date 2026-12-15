# 内网开发指南

**只拉取一次 `aik_agent`，并带上子模块。** 根目录是业务应用，`core/` 是 `public_agent` 在某次提交的检出副本。运行 `run.py` 时，Python 从 `core/src/public_agent/` 导入核心。同级目录无需再放一份 `public_agent`，也无需另装同名包。

| 位置 | 谁负责 | 开发内容 |
| --- | --- | --- |
| `public_agent` 上游 | 外网 Agent | 通用框架、接口、合成样例和离线测试 |
| 内网的 `aik_agent/` | 内网 Agent | 商品适配、业务 SOP、工作流、质检和业务回归 |
| `aik_agent/core/` | 内网按版本引入 | 可在公司内网分支修改，合并上游主线并保留定制 |

**默认通过 `main` 单向交付。** 外网先把通用改动合入 `public_agent/main`，再用通过验收的提交更新 `aik_agent/main` 的子模块和锁文件。内网以模板 `main` 记录的核心 SHA 为准。即使核心 `main` 又有更新，也保持已验收的版本，直到下一次升级。

## 1. 首次导入

以下命令使用 Bash、Git 和 Python 3.12。首次导入使用空目录，遇到错误立即停止。**已有业务仓库请直接看[日常开发](#daily)和[升级](#upgrade)，不要重新初始化。**

### 可以从 GitHub 拉取模板

仅在公司允许访问 GitHub 的导入环境执行。使用已有只读权限，凭证不要写进 URL。

```bash
git clone --branch main --recurse-submodules https://github.com/w8660094/aik_agent.git
cd aik_agent
python3.12 -I detach.py
```

`detach.py` 仅用于刚克隆、干净的 `origin/main` 副本。它会移除根仓库和 `core/` 的 GitHub 远端，并将默认推送设置为 `nothing`。在引入业务内容前检查结果。

```bash
git remote -v
git -C core remote -v
git config --local --get push.default
git -C core config --local --get push.default
git submodule status
git status --short
```

前两条应无输出，接着两条都应显示 `nothing`。子模块 SHA 前应为空格，出现 `-`、`+` 或 `U` 时先排查。最后一条应无输出。**核对通过后才引入真实业务内容。** 这些设置只修改本地 Git 配置，网络隔离仍由公司环境负责。

如果需要团队协作，在通过第 2 节验收后，将根仓库关联到公司内部的应用仓库。内网应用仓库与内网可写的核心仓库应位于同一父路径。单独维护只读上游镜像。不要恢复外网远端。

### 只能访问内网 Git

由获准的导入流程将模板及核心提交带入内网。将选定的应用版本放到内网应用仓库，在同级提供 `public_agent.git` 内网核心仓库，并保留 `core.lock.yaml` 指定的提交。`.gitmodules` 的相对路径 `../public_agent.git` 会通过应用仓库地址解析。

在本机将 `APP_GIT` 设为批准的内网应用仓库地址，确认内网 `main` 已包含要使用的版本，再执行以下命令。

```bash
git clone --branch main --recurse-submodules "${APP_GIT:?请先设置内网应用仓库地址}" aik_agent
cd aik_agent
git remote -v
git -C core remote -v
git submodule status
```

确认所有拉取和推送地址均指向获准的内网服务。此路径保留内网远端，跳过 `detach.py`。如果缺少锁定的核心提交，请先核实内网核心仓库已接收该提交及完整历史，再初始化子模块。不要手动切到核心分支的最新提交。

## 2. 离线验收

在 `aik_agent` 根目录准备与系统、CPU 架构和 Python 3.12 匹配的获准依赖包，放入 `wheelhouse/`。无需模型密钥。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links ./wheelhouse -r requirements.lock
.venv/bin/python -m pip check
.venv/bin/python -I -B run.py check
.venv/bin/python -I -B run.py test
.venv/bin/python -I -B run.py demo
```

| 验收项 | 初始模板的预期结果 |
| --- | --- |
| `check` | 打印 `synthetic-only` 和锁定 SHA，子模块、依赖、契约与导入位置校验通过 |
| `test` | 23 项通过，其中 4 项为固定的 v1 验收测试 |
| `demo` | 两件合成商品中 1 件通过，1 件按规则转人工，失败和费用均为零 |

模拟结果位于 `var/<核心短 SHA>/demo-*/report.json`。此流程只验证接入和处理逻辑，真实服务权限、模型效果与成本需要在内网另测。

<a id="daily"></a>
## 3. 日常开发

在现有工作区先检查 `git status --short --branch`、`git remote -v` 和 `git -C core remote -v`。保留本地修改，发现外网远端时先停下核实。

把下面这段直接交给内网 Agent。

> 先读 README.md、AGENTS.md 和 docs/intranet.md，检查根仓库和 core 的版本、远端与未提交改动。按第 2 节跑通模板，保留 demo 和 contracts/v1。新增独立业务入口，先在 adapters/ 映射一个品类的商品字段，拒绝空 ID、重复 SKU 和无法唯一匹配的规则。在 skills/ 接入对应 SOP，在 workflows/ 编排任务，在 judges/ 增加验收规则，在 tests/ 补回归。先用模拟客户端，再按公司授权接入内网服务。优先用插件和依赖注入。如果需修改 core/，先确认其远端仅限内网，再在内网专用分支提交，按第 4 节验收。禁止向外网推送或发消息。交付时在内网记录应用和核心 SHA、测试结果与回滚方式。

业务代码只提交到公司内部版本库。真实商品、SOP、密钥、日志、截图和评测结果均留在内网。`data/`、`skills/private/`、`benchmarks/private/` 和 `var/` 默认被 Git 忽略，需另行在内网受控存储中管理。需要上游改进时，仅用公司允许公开的独立合成样例描述问题。

### 优先使用扩展接口

- [模型适配](../adapters/offline.py)实现 `JsonModelProvider`，通过 `client=` 注入。该协议仅描述 JSON 文本请求。图片、视频及其他工具需独立验证服务范围和失败处理。
- [标题插件](../judges/title_plugin.py)通过 `AgentPlugin(api_version=1, ...)` 注册确定性否决规则。参见[应用入口](../app/demo.py)。工具和图文视频质检使用独立的插件名与算子名，注册函数同步执行。插件是受信任代码，不提供进程隔离。
- 只有扩展点不足时才直接改核心。为每项定制记录用途、测试和移除条件。把业务专用配置、密钥和真实样本留在内网受控目录。

<a id="upgrade"></a>
## 4. 在内网定制和升级核心

### 仓库和版本

| 仓库 | 用途 |
| --- | --- |
| 内网只读上游镜像 | 通过获准流程接收外网 `public_agent/main`。可与内网核心仓库同源，地址和权限分开 |
| 内网 `public_agent.git` | 团队可写的核心仓库，保存上游历史和内网定制。应用子模块的 `origin` 只指向这里 |
| 内网 `aik_agent.git` | 保存业务代码、`core` 指针与版本锁。不要用外网模板覆盖已有业务代码 |

内网核心仓库从上游完整历史初始化一次。未定制时可以直接使用只读镜像。开始定制前先建立可写仓库，确认 `git -C core remote -v` 的拉取和推送地址都属于内网。使用相对路径时，将两个内网仓库放在同一父路径。不要在 GitHub 新建或推送内网 Fork。

| 锁文件字段 | 约定 |
| --- | --- |
| `upstream_sha` | 已验收并引入的上游主线提交 |
| `core_sha` | 实际运行的提交。与 Git 索引中的子模块指针、`core/HEAD` 一致，包含上游版本和原有定制历史 |
| `extension_api` | 应用支持的插件接口版本，当前为 1 |

首次迁移旧版应用时先备份并运行旧版验收。旧锁只有 `core_sha` 时，根据历史找出实际的上游基线，不能将定制提交误记为上游。先在隔离副本合入支持扩展接口 v1 的核心，再按需移植新版启动器、校验工具、插件样例及测试。第一次需人工核对两个 SHA、版本字段和子模块指针，以旧契约复验，提交为新的基线。之后按以下流程升级。

### A. 只改内网核心

在干净的内网开发副本中，从应用已锁定的核心提交创建分支。若已有定制，确认当前指针包含它们。日常业务改动和新增回归用例应先在应用仓库提交。

```bash
.venv/bin/python -I -B run.py check
git -C core switch -c team/local-change
```

修改核心并在 `core/` 内提交，保持两个工作区干净，只允许根仓库显示未暂存的 `core` 指针变化。直接执行 C 节的本地定制命令。不要在游离 HEAD 上长期开发。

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

在应用根目录按场景选择一条命令。默认仅验证。加 `--stage` 会在两套检查全部通过后暂存指针和锁文件，不会提交、推送或切换线上服务。

```bash
# A. 仅有内网定制
.venv/bin/python -I -B core_sync.py --stage
```

```bash
# B. 已合入上游
.venv/bin/python -I -B core_sync.py --upstream "$CORE_SHA" --stage
```

工具只读取本地已提交的历史。它核验上游归属、原有定制的祖先关系、工作区和未完成合并。它在两个临时副本中使用同一个应用提交，分别对旧核心与候选运行 `check`、`test`、`demo`、`test-core`，并比较模拟状态、调用次数与成本。不会复制未提交的文件和仓库外数据。两次使用同一 Python 环境，需事先备好依赖与测试所需的 Node 等工具。核心测试允许本进程的本机临时 HTTP 服务，请在获准的隔离环境中运行。

通过后核对 `git diff --cached --submodule=short`。若旧版与新版需不同的依赖或业务适配，应在独立环境分别验证完整版本组合。合成测试和 Git 历史检查无法证明所有业务语义均兼容，尤其要检查冲突解决后的行为。用相同的内网回归集比较质量、转人工率、失败率和费用，分开输出、记忆及审校状态。保留集只用于最终验收。

### D. 交付和回滚

1. 先将通过验收的核心提交交付到**内网**核心仓库 main，确保能从内网获取。若合并产生了不同的运行提交，切换到最终提交并重新验收。避免压缩或重写定制历史。
2. 再将 `core` 指针和 `core.lock.yaml` 作为一次应用提交交付到内网应用仓库 main。其他人检出该应用版本后执行 `git submodule update --init --recursive` 并复验。不要用 `--remote` 跟随上游最新分支。
3. 验证失败时原应用锁保持不变，候选分支留在本地供检查。若需回滚，先保留当前工作，从干净副本检出上一版应用提交，按锁初始化子模块，恢复相应依赖和状态快照。先跑 `check`、`test` 和 `demo`，再核对在途任务和已发生的费用，避免重复执行。
