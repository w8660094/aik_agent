# aik_agent

独立业务应用起始模板。核心库由 Git 子模块固定版本，应用通过自己的入口提供商品适配、规则与评测。模板只含合成样例。核心仓库和 Python 包统一使用 `public_agent`。开始本地业务开发前先断开 GitHub 远端。

## 首次获取

需要 Git、Python 3.12 和对本私有仓库的读取权限。仅在获准访问 GitHub 的导入环境执行。使用组织镜像时，同级目录下需同时镜像 `aik_agent.git` 和 `public_agent.git`，并保留锁定的核心提交。请勿在 URL 中写入令牌。

```bash
git clone --recurse-submodules https://github.com/w8660094/aik_agent.git
cd aik_agent
git submodule status
python3 -I detach.py
git remote -v
git -C core remote -v
```

最后两条命令都应无输出。`detach.py` 仅针对刚克隆的原始模板，检查工作区和两个仓库地址后移除 GitHub 的 origin，并设置 `push.default=nothing`。已有本地业务版本库或组织镜像请自行按组织策略管理远端。保留 `.gitmodules` 中的相对路径，后续可绑定获准的同级镜像。该脚本只处理 Git 配置，网络访问仍由运行环境控制。

如果需反复同步，另保留一份只读的上游副本。业务改动只进入下游应用版本库。更新核心时先核验新提交，在隔离目录更新子模块指针、`core.lock.yaml` 和必要的依赖，再运行原有契约与业务回归。保留上一组合以便回滚。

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
- `test` 运行 4 项来自上游的 v1 接入测试及 11 项模板测试。初始预期为 15 项通过。仅在收集冻结的 v1 测试时，`contracts/conftest.py` 临时映射旧导入名。应用代码直接导入 `public_agent`。
- `demo` 用两个合成商品执行真实批处理与规则检查。文本生成和模型裁判由本地模拟客户端响应。预期 1 项通过、1 项因 `DEMO_ONLY` 转人工、0 项失败、费用为零。结果放在 `var/<核心短 SHA>/demo-*/`，每次运行独立。
- 不需要 API key。演示入口没有真实服务模式，并通过 Python 审计钩子拒绝常用网络调用。此检查不能替代进程级网络隔离。

## 从哪里开始改

| 目录或文件 | 用途 |
| --- | --- |
| `core/` | 锁定的核心库。保持只读，升级时单独验收 |
| `contracts/v1/` | 固定的兼容测试。测试来源提交与核心提交分别记录在锁文件中 |
| `app/demo.py` | 组合运行入口、状态隔离、批次验收 |
| `adapters/` | 商品校验和模拟客户端 |
| `skills/demo/SKILL.md` | 模拟 SOP、工具白名单、标题禁用词 |
| `workflows/titles.py` | 显式的标题任务计划 |
| `judges/acceptance.py` | 检查本次状态、产物、费用与复核原因 |
| `benchmarks/demo.json` | 仅供离线测试的合成样本 |
| `tests/` | 下游回归测试 |

后续任务和交付边界见 [AGENTS.md](AGENTS.md)。模拟验收通过只能说明接入路径可用，业务质量、真实模型路由和生产隔离都需独立验证。
