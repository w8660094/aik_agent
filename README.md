# aik_agent

独立业务应用起始模板。核心库由 Git 子模块固定版本，应用通过自己的入口提供商品适配、规则与评测。模板只含合成样例。核心仓库和 Python 包统一使用 `public_agent`。导入真实业务内容前，确认应用和核心都没有外网远端。

## 内网从这里开始

**[内网开发指南](docs/intranet.md)** 是开发者和内网 Agent 共用的操作手册。每次派任务时，把[开工指令](docs/intranet.md#handoff)交给内网 Agent，替换其中的本次任务即可。

- 新环境按[首次导入](docs/intranet.md#setup)选择公司 Git 或获准的 GitHub 导入方式，再做[离线验收](docs/intranet.md#verify)。
- 已有业务项目从[日常检查](docs/intranet.md#daily)开始。需要时按指南[接入第一条 SOP](docs/intranet.md#first-task)、[定制和升级核心](docs/intranet.md#upgrade)或[单独更新指南](docs/intranet.md#guide-update)。

默认通过 `main` 单向交付。递归克隆 `aik_agent` 会同时取到已验收的 `public_agent` 版本。内网业务代码和核心定制只保存在公司内网。

## 离线验收

先按[第 2 节](docs/intranet.md#verify)确认 Python 环境，再按实际条件[选择安装方式](docs/intranet.md#install)。模板使用 Python 3.12 验证。仓库不附带第三方依赖包。

- pip 已配置获准的公司包源时，执行 `.venv/bin/python -m pip install -r requirements.lock`。
- 完全离线时，先在匹配平台准备并导入完整的 `wheelhouse/`，再按指南安装。缺少离线包时不要使用 `--no-index` 反复重试。

安装成功后在应用根目录执行以下命令。

```bash
.venv/bin/python -m pip check
.venv/bin/python -I -B run.py check
.venv/bin/python -I -B run.py test
.venv/bin/python -I -B run.py demo
```

Windows 可使用 `.venv\Scripts\python.exe`。若特定平台需要额外依赖，在下游复验并维护独立依赖锁。版本清单的摘要用于检查文件变化，安装包的可信来源和完整性由导入方核验。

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
