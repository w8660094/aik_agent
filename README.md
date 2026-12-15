# aik_agent

独立业务应用起始模板。核心库由 Git 子模块固定版本，应用通过自己的入口提供商品适配、规则与评测。模板只含合成样例。核心仓库和 Python 包统一使用 `public_agent`。开始本地业务开发前先断开 GitHub 远端。

## 内网开发

**[内网开发指南](docs/intranet.md)** 包含 GitHub 单向导入、内网镜像克隆、断开外网远端、离线验收、[内网 Agent 接手指令](docs/intranet.md#daily)和[核心升级与回滚](docs/intranet.md#upgrade)。

只需递归克隆 `aik_agent`。`core/` 是固定版本的 `public_agent` 子模块，由 `run.py` 从 `core/src/` 导入。业务代码放在应用层。工具、模型和质检优先使用插件及依赖注入。需要改动核心时，在内网维护独立的核心仓库。真实代码和数据仅在公司内网管理。

**内外网默认通过 `main` 单向同步。** 新环境从 `aik_agent/main` 递归克隆，自动检出随模板验收的 `public_agent/main` 提交。首次导入请按指南第 1 节核对远端。已有业务仓库从内网只读镜像取得上游提交，合并到内网核心分支，保留自己的定制。

### 修改核心后如何验收

在独立的内网开发副本中，先提交 `core/` 里的修改。根仓库保持干净，允许子模块指针尚未暂存。运行 `.venv/bin/python -I -B core_sync.py`，在临时副本中对比原版与候选。需要暂存经过验证的指针与锁文件时追加 `--stage`。引入上游更新时还需指定 `--upstream`，详见[定制与升级](docs/intranet.md#upgrade)。

`core.lock.yaml` 的 `upstream_sha` 是已引入的上游提交，`core_sha` 是实际运行的核心提交。未定制时两者相同。

## 离线验收

以下示例使用 macOS 或 Linux。在运行环境先准备好本地 wheel 目录，或使用获准的软件包镜像。仓库不包含 Python 解释器或第三方依赖包。示例锁定版本使用 Python 3.12 验证。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links ./wheelhouse -r requirements.lock
.venv/bin/python -I -B run.py check
.venv/bin/python -I -B run.py test
.venv/bin/python -I -B run.py demo
```

若使用已经配置好的受控包源，可将安装行换为 `.venv/bin/python -m pip install -r requirements.lock`。Windows 可使用 `.venv\Scripts\python.exe`。若特定平台需要额外依赖，在下游复验并维护独立依赖锁。版本清单的摘要用于检查文件变化，安装包的可信来源和完整性由导入方核验。

- `check` 检查子模块检出版本、Git 索引指针、源码变更、固定测试摘要、依赖版本和实际导入位置。
- `test` 运行 4 项来自上游的 v1 接入测试及 19 项模板测试。初始预期为 23 项通过。仅在收集冻结的 v1 测试时，`contracts/conftest.py` 临时映射旧导入名。应用代码直接导入 `public_agent`。
- `test-core` 单独执行核心测试。仅允许核心测试使用自己绑定的本机临时 HTTP 端口。
- `demo` 用两个合成商品执行真实批处理与规则检查。文本生成和模型裁判由本地模拟客户端响应。预期 1 项通过、1 项因 `DEMO_ONLY` 转人工、0 项失败、费用为零。结果放在 `var/<核心短 SHA>/demo-*/`，每次运行独立。
- 不需要 API key。演示入口没有真实服务模式，并通过 Python 审计钩子拒绝常用网络调用。此检查不能替代进程级网络隔离。

## 从哪里开始改

| 目录或文件 | 用途 |
| --- | --- |
| `core/` | 独立 Git 子模块，可在内网分支提交定制，升级时保留历史 |
| `core_sync.py` | 本地比较固定基线与候选，按需暂存双版本锁及子模块指针 |
| `judges/title_plugin.py` | v1 插件示例，阻止包含未填占位符的标题 |
| `contracts/v1/` | 固定的兼容测试。测试来源提交与核心提交分别记录在锁文件中 |
| `app/demo.py` | 组合运行入口、状态隔离、批次验收 |
| `adapters/` | 商品校验和模拟客户端 |
| `skills/demo/SKILL.md` | 模拟 SOP、工具白名单、标题禁用词 |
| `workflows/titles.py` | 显式的标题任务计划 |
| `judges/acceptance.py` | 检查本次状态、产物、费用与复核原因 |
| `benchmarks/demo.json` | 仅供离线测试的合成样本 |
| `tests/` | 下游回归测试 |

后续任务和交付边界见 [AGENTS.md](AGENTS.md)。模拟验收通过只能说明接入路径可用，业务质量、真实模型路由和生产隔离都需独立验证。
