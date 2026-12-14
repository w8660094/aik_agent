# 内网开发指南

**只拉取一次 `aik_agent`，并带上子模块。** 根目录是业务应用，`core/` 是 `public_agent` 在某次提交的检出副本。运行 `run.py` 时，Python 从 `core/src/public_agent/` 导入核心。同级目录无需再放一份 `public_agent`，也无需另装同名包。

| 位置 | 谁负责 | 开发内容 |
| --- | --- | --- |
| `public_agent` 上游 | 外网 Agent | 通用框架、接口、合成样例和离线测试 |
| 内网的 `aik_agent/` | 内网 Agent | 商品适配、业务 SOP、工作流、质检和业务回归 |
| `aik_agent/core/` | 内网按版本引入 | 日常只读，升级时更新 Git 子模块指针及 `core.lock.yaml` |

## 1. 首次导入

以下命令使用 Bash、Git 和 Python 3.12。首次导入使用空目录，遇到错误立即停止。**已有业务仓库请直接看[日常开发](#daily)和[升级](#upgrade)，不要重新初始化。**

### 可以从 GitHub 拉取模板

仅在公司允许访问 GitHub 的导入环境执行。使用已有只读权限，凭证不要写进 URL。先确定要引入哪个版本。

- [包名迁移 PR #1](https://github.com/w8660094/aik_agent/pull/1) 合入前，使用下面的 `origin/codex/public-agent-package`。
- 合入后，把下面的 `origin/codex/public-agent-package` 换成 `origin/main`。

```bash
git clone --recurse-submodules https://github.com/w8660094/aik_agent.git
cd aik_agent
git branch --no-track intranet/start origin/codex/public-agent-package
python3.12 -I detach.py
git switch --recurse-submodules intranet/start
```

`detach.py` 只接受干净的初始 `origin/main` 检出。上面先保存目标分支，断开外网远端后再切换。脚本会移除两个仓库的 `origin`，将默认推送设置为 `nothing`。不要直接用 `git clone -b` 检出 PR 后运行该脚本。

```bash
git remote -v
git -C core remote -v
git config --local --get push.default
git -C core config --local --get push.default
git submodule status
git status --short
```

前两条应无输出，接着两条都应显示 `nothing`。子模块 SHA 前应为空格，出现 `-`、`+` 或 `U` 时先排查。最后一条应无输出。**核对通过后才引入真实业务内容。** 这些设置只修改本地 Git 配置，网络隔离仍由公司环境负责。

如果需要团队协作，在通过第 2 节验收后，将根仓库关联到公司内部的应用仓库。内网仓库与只读核心镜像应位于同一父路径。不要恢复外网远端，后续只同步核心镜像。

### 只能访问内网 Git

由获准的导入流程将模板及核心提交带入内网。将选定的应用版本放到内网应用仓库，在同级提供 `public_agent.git` 只读镜像，并保留 `core.lock.yaml` 指定的提交。`.gitmodules` 的相对路径 `../public_agent.git` 会通过应用仓库地址解析。

在本机将 `APP_GIT` 设为批准的内网应用仓库地址，确认默认分支已包含要使用的版本，再执行以下命令。

```bash
git clone --recurse-submodules "${APP_GIT:?请先设置内网应用仓库地址}" aik_agent
cd aik_agent
git remote -v
git -C core remote -v
git submodule status
```

确认所有拉取和推送地址均指向获准的内网服务。此路径保留内网远端，跳过 `detach.py`。如镜像只同步了上游 `main`，可能缺少模板锁定的 PR 提交，请先补齐该提交，勿临时切到核心最新版。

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
| `test` | 15 项通过，其中 4 项为固定的 v1 验收测试 |
| `demo` | 两件合成商品中 1 件通过，1 件按规则转人工，失败和费用均为零 |

模拟结果位于 `var/<核心短 SHA>/demo-*/report.json`。此流程只验证接入和处理逻辑，真实服务权限、模型效果与成本需要在内网另测。

<a id="daily"></a>
## 3. 日常开发

在现有工作区先检查 `git status --short --branch`、`git remote -v` 和 `git -C core remote -v`。保留本地修改，发现外网远端时先停下核实。

把下面这段直接交给内网 Agent。

> 先读 README.md、AGENTS.md 和 docs/intranet.md，检查根仓库和 core 的版本、远端与未提交改动。按第 2 节跑通模板，保留 demo 和 contracts/v1。新增独立业务入口，先在 adapters/ 映射一个品类的商品字段，拒绝空 ID、重复 SKU 和无法唯一匹配的规则。在 skills/ 接入对应 SOP，在 workflows/ 编排任务，在 judges/ 增加验收规则，在 tests/ 补回归。先用模拟客户端，再按公司授权接入内网服务。不要改 core/，不要向外网推送或发消息。交付时在内网记录应用和核心 SHA、测试结果与回滚方式。

业务代码只提交到公司内部版本库。真实商品、SOP、密钥、日志、截图和评测结果均留在内网。`data/`、`skills/private/`、`benchmarks/private/` 和 `var/` 默认被 Git 忽略，需另行在内网受控存储中管理。需要上游改进时，仅用公司允许公开的独立合成样例描述问题。

<a id="upgrade"></a>
## 4. 升级或回滚核心

上游更新不会自动改变 `core/`。保留当前可用版本，在独立、干净的内网副本中验证候选。用 `CORE_MIRROR` 指定内网只读镜像，`CORE_REF` 指定已同步的分支或标签，`CORE_SHA` 填写事先核准的完整提交 SHA。

```bash
(
  set -e
  test -z "$(git status --porcelain)"
  test -z "$(git -C core status --porcelain)"
  git -C core fetch --no-tags "${CORE_MIRROR:?请设置内网核心镜像}" "${CORE_REF:?请设置候选引用}"
  test "$(git -C core rev-parse 'FETCH_HEAD^{commit}')" = "${CORE_SHA:?请设置核准的提交 SHA}"
  git -C core switch --detach "$CORE_SHA"
)
```

只有上一步成功后，才将 `core.lock.yaml` 的 `core_sha` 改成同一个完整 SHA。保持 `contracts/v1/` 和它的摘要不变。若候选要求变更依赖，先独立审查依赖锁和对应摘要。

```bash
git add core core.lock.yaml
git diff --cached --submodule=short
.venv/bin/python -I -B run.py check
.venv/bin/python -I -B run.py test
.venv/bin/python -I -B run.py demo
```

`check` 会读取 Git 暂存区中的子模块指针，所以先执行 `git add`。对旧版和候选版使用相同的固定回归集，分开保存输出、记忆和审校状态，比较质量、转人工率、失败率及成本。独立保留集只用于最终验收。

- **通过后**，将子模块指针与锁文件一起提交到内网应用仓库。其他人检出该应用版本后，从内网镜像执行 `git submodule update --init --recursive` 并复验。
- **未通过**，保留原工作副本继续使用。若已切换，先停止新任务，再从内网重新检出上一个通过验收的应用提交和它锁定的核心，恢复相配的依赖与状态快照。核对已发生的外部操作，避免重复执行。
