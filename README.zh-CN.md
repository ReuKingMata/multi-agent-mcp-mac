# Multi-Agent MCP for macOS

[English](README.md) · **简体中文** · [下载 Mac 版](https://github.com/ReuKingMata/multi-agent-mcp-mac/releases) · [版本记录](CHANGELOG.md) · [MIT 许可](LICENSE)

在 Mac 上给 Codex、Claude Code、Gemini 和 DeepSeek 分配编程任务，查看执行结果、提出修改意见并签收。看板显示各模型的配额、任务消耗的 Token 和执行器报告的费用。桌面窗口通过标准输入输出连接本地 MCP 调度器，无需常驻网络端口。

**第一次使用**　Apple 芯片用户可从 [Releases](https://github.com/ReuKingMata/multi-agent-mcp-mac/releases) 下载以 `macos-arm64.zip` 结尾的应用包。需要 macOS 12.3 或更高版本、本机 Python、Git 及至少一个已配置的执行器。下载包采用本地签名，未经 Apple 公证。如果系统阻止打开，建议检查源码后[在本机构建](#从源码构建与验证)。

![Mac 版任务看板，显示模拟的跨模型审查、配额和用量](docs/images/macos-monitor.png)

*截图使用离线模拟数据。费用仅覆盖有报价的任务，完整账单以服务商为准。*

本项目基于 [RyanQuin7846/multi-agent-mcp](https://github.com/RyanQuin7846/multi-agent-mcp) 的 [9411cef](https://github.com/RyanQuin7846/multi-agent-mcp/commit/9411ceff995c9aded8f550dbad1f7218f9c6f043)，保留上游许可、MCP 工具和 Windows 脚本。Mac 版新增独立桌面窗口、命令行启动器和本地验证脚本。

- [Mac 版快速开始](#mac-版快速开始)
- [环境要求](#环境要求)
- [安装](#安装)
- [配置](#配置)
- [快速开始](#快速开始)
- [功能](#功能)
- [教程：在多个 Agent 之间同步技能与全局规则](#教程在多个-agent-之间同步技能与全局规则)
- [文档](#文档)
- [测试](#测试)

## Mac 版快速开始

### 在桌面直接使用

解压下载包，双击 `Multi-Agent MCP.app`。从源码构建时，应用位于 `build/`。也可以把这个应用复制到“应用程序”文件夹。它自带调度器和原版看板，通过标准输入输出通信，无需安装 Antigravity 或启动网页服务。Mac 版采用本地签名，未做 Apple 公证。需要本机有 Python 和 Git，建议用 Python 3.11 以上版本。启动器也能使用 Apple 命令行工具随附的 Python 3.9.6。

1. 点击右上角 **New task**，选择可用的执行器。选 **Choose** 指定项目文件夹，首次建议用小型测试项目。保留 **Read only**，模型名称留空时沿用执行器的默认设置。
2. 在指令框输入“阅读 README，列出项目入口、运行环境和一项需要确认的风险。只读，不修改任何文件。”点击 **Dispatch**。真实任务会把指令和执行器选取的上下文发送给相应服务，可能占用订阅额度或产生费用。请勿选择包含未授权材料的文件夹。
3. 查看任务卡片，点击打开结果、日志和用量。需要其他模型复核时，用 **New task** 选择另一执行器，指定同一项目和待审查内容。并发写代码时，请为各任务准备单独的 Git 工作树。
4. 点 **Revise** 选择可续接的任务，输入审查意见。返工沿用原目录和原权限。核验结果后点 **Sign off** 签收。取消需在发起任务的客户端操作。桌面任务结束前请保持窗口打开。

看板汇总最近 25 条普通任务，包括返工轮次。Token 总数为输入加输出，缓存读取已计入输入。金额只合计执行器明确报告的美元用量，同时注明有报价的任务数。订阅额度、估算费用和实际账单分别查看。仅有周额度的 Codex 账号会在 5 小时栏显示 **No data**。Claude 若仅有钥匙串登录信息，可能只显示本地日志用量。桌面不会为自动续期而发送 Claude 模型请求。

### 接入模型与 MCP 客户端

在源码根目录运行下列命令。使用已装到“应用程序”的版本时，可将 `./bin/magent` 替换为 `"/Applications/Multi-Agent MCP.app/Contents/Resources/bin/magent"`。启动器会查找系统、Homebrew、用户目录，以及 Codex 和 ChatGPT 应用附带的 Codex CLI。可通过 `MAGENT_PYTHON` 指定 Python 的绝对路径。

```sh
./bin/magent workers
./bin/magent config codex
./bin/magent stats --last 25
```

- `workers` 检查可执行文件或 API 密钥是否存在。使用 CLI 前须单独完成登录。可用的执行器包括 `codex`、`claude`、`agy`（Gemini）及设置了 `DEEPSEEK_API_KEY` 的 DeepSeek。终端临时设置的环境变量通常不会传递给访达启动的应用。要沿用当前终端的设置，可直接运行 `"./build/Multi-Agent MCP.app/Contents/MacOS/MultiAgentMCP"`。请勿把密钥写进源码、任务指令或共享压缩包。
- `config` 只打印配置，不修改任何客户端。可选宿主为 `codex`、`gemini`、`claude`、`local`。按客户端格式填写绝对路径命令 `bin/magent`、参数 `mcp` 和环境变量 `MULTI_AGENT_HOST_CLIENT`。Codex 作为宿主时会自动排除 Codex 执行器，只有 Codex 时可直接用独立窗口。自动编排、Git 工作树、角色预设和盲测保留在 MCP 工具中。
- 桌面和 `bin/magent mcp` 共享 `~/Library/Application Support/Multi-Agent MCP/state`。这里保存任务、输出及日志，请按项目资料妥善保管。可用 `MULTI_AGENT_STATE_DIR` 改成另一个绝对路径。裸跑 `server.py` 仍用原版的 `.state`。有历史任务后即可用 `stats` 查看汇总。

### 从源码构建与验证

安装 Apple 命令行工具后运行下列命令。启动和打包均使用仓库随附的监控页面，无需下载 npm 依赖。完整测试需要 Git 工作区、Python 3.11+ 和支持 TypeScript 的 Node（本机验证为 24）。

```sh
git clone https://github.com/ReuKingMata/multi-agent-mcp-mac.git
cd multi-agent-mcp-mac
python3 scripts/build_macos.py
open "build/Multi-Agent MCP.app"
```

需要复测时，从源码根目录运行以下命令。

```sh
python3 scripts/smoke_macos.py
python3 scripts/smoke_desktop.py
python3 scripts/verify_macos.py
```

两项 smoke 测试使用临时目录、模拟执行器和模拟额度。桌面测试会短暂打开两个测试窗口，将模拟界面预览保存到 `build/offline-preview.png`。测试记录不会混入日常任务。

## 环境要求

以下各节保留上游通用 MCP 接入与 Windows 使用说明。Mac 独立窗口可直接按上方步骤运行。

- Python 3.10 或更高版本。服务端和 `magent` 只使用 Python 标准库。
- Git，用于克隆仓库、管理工作树，以及运行 `magent` 的仓库命令。
- 支持 stdio MCP 的客户端。本文介绍的 Agent Monitor 集成使用 Antigravity。
- 派发任务需要至少一个执行器。登录 Claude Code（`claude`）、Codex（`codex`）或 Antigravity CLI（`agy`），也可以提供 DeepSeek API 密钥。
- Windows 安装脚本和完整发布验证需要 Windows PowerShell。

## 安装

```sh
git clone https://github.com/ReuKingMata/multi-agent-mcp-mac.git
```

在 Windows 上，从克隆后的仓库目录运行安装脚本。

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

> [!WARNING]
> 安装脚本会替换整个 `multi-agent-dispatcher` 配置项（包括您自行添加的 `env` 设置）及其安装的同名技能目录。未指定密钥时，脚本会复用已有的、以 `sk-` 开头的非占位 DeepSeek 密钥。如果无法解析 `mcp_config.json`，脚本会备份该文件并写入新配置。

安装脚本会将 `magent` 启动脚本所在目录添加到用户 PATH，并运行 `tests/test_dispatcher.py`。请打开新终端使用 `magent`。配置和启动脚本都引用当前仓库路径，安装后请保留该目录。

安装脚本不会设置 `MULTI_AGENT_HOST_CLIENT`，请在安装后按[宿主客户端与可用执行器](#宿主客户端与可用执行器)一节添加。

## 配置

本仓库的安装脚本会写入 Antigravity 的 `~/.gemini/config/mcp_config.json`。手动安装时，将 `multi-agent-dispatcher` 条目合并到客户端的 MCP 配置。将 `command` 设为 Python 可执行文件，将 `args` 设为仅包含 `server.py` 绝对路径的数组。Windows 下请填写 Python 可执行文件的实际路径，避开 WindowsApps 别名。[MCP 配置示例](mcp_config.example.json)

使用 DeepSeek 时，在该服务端条目的 `env` 中设置 `DEEPSEEK_API_KEY`。可执行文件不在 PATH 中时，可用 `CLAUDE_BIN`、`CODEX_BIN`、`AGY_BIN`（Gemini 执行器与额度查询）或 `COLAB_BIN`（Colab 余额）指定路径。

### 宿主客户端与可用执行器

将 `MULTI_AGENT_HOST_CLIENT` 设为运行本服务的客户端，避免它把任务派给自己。[执行器选择源码](dispatcher/workers/base.py)

| 宿主 | 取值 | 排除的执行器 |
| --- | --- | --- |
| Antigravity | `gemini` 或 `antigravity` | `gemini` |
| Claude Code | `claude` 或 `anthropic` | `claude` |
| Codex | `codex`、`openai` 或 `chatgpt` | `codex` |
| 本地模型 | `local` | 无 |

- `MULTI_AGENT_DISABLED_WORKERS` 用于停用执行器，多个名称以逗号分隔，例如 `codex,deepseek`。
- 未设置 `MULTI_AGENT_HOST_CLIENT` 时，Gemini 执行器默认停用，除非设置 `MULTI_AGENT_ENABLE_GEMINI_WORKER=1`。将该变量设为 `0` 则始终停用。
- `agent_doctor` 会列出识别到的宿主、已启用和已停用的执行器。

### 额度阈值

Claude、Codex 和 Gemini 的额度检查会从服务端的 `env` 读取以下可选设置。默认情况下，剩余额度低于 20% 时发出警告，降至 10% 或以下时判定为严重不足。[额度检查源码](dispatcher/quota.py)

| 额度周期 | 警告阈值（20%） | 严重不足阈值（10%） |
| --- | --- | --- |
| 5 小时 | `QUOTA_WARN_PERCENT` | `QUOTA_CRITICAL_PERCENT` |
| 7 天 | `QUOTA_WARN_PERCENT_7D` | `QUOTA_CRITICAL_PERCENT_7D` |

DeepSeek 按余额判断：`DEEPSEEK_WARN_CNY`（默认 10）和 `DEEPSEEK_CRITICAL_CNY`（默认 2）。

### 其他设置

| 变量 | 作用 |
| --- | --- |
| `MULTI_AGENT_MAX_CONCURRENT_TASKS` | 并发任务上限，默认 3；设为 0 或负数则不限制。 |
| `MULTI_AGENT_ENFORCE_FANOUT` | 设为 `1` 时拒绝超出上限的派单；默认只返回警告。 |
| `MULTI_AGENT_PRESETS_FILE` | 用于覆盖内置角色预设字段的 JSON 文件。 |
| `MULTI_AGENT_STATE_DIR` | 任务状态目录，默认为仓库中的 `.state`。 |
| `MULTI_AGENT_COMPACT_MODE` | 设为 `1` 时缩短工具定义，并禁用包括 `open_monitor` 在内的监控工具。 |

如需手动安装 Antigravity 技能，请从 [`skill/`](skill/) 将整个技能目录复制到 `~/.gemini/config/skills/`，以保留随附的参考资料。

## 快速开始

重启 Antigravity 或重新加载客户端的 MCP 配置。先调用 `agent_doctor` 检查 Python、Git 和执行器配置，再用以下参数调用 `dispatch_task`。`working_dir` 填写本地仓库的绝对路径。若配置了其他执行器，将 `worker` 改为 `claude`、`codex` 或 `gemini`。

```json
{
  "worker": "deepseek",
  "prompt": "概述 server.py 注册的 MCP 工具。",
  "working_dir": "/path/to/multi-agent-mcp",
  "sandbox_mode": "read-only",
  "wait_seconds": 0
}
```

将返回的 `task_id` 传给 `check_task`，在任务完成后读取结果。核对结果后，用 `task_id` 和当前轮次 `round` 调用 `ack_task` 签收，也可以在 Agent Monitor 中签收。

### magent CLI

在要开展协作的 Git 仓库根目录初始化共享白板，然后查看仓库状态。

```powershell
magent board init
magent --json doctor
```

`board init` 会在白板尚不存在时创建 `.agent/BOARD.md`。`doctor` 报告包含白板、`.agent/rejected.md`、Git 状态和工作树信息，发现问题时退出码为 1。

| 命令 | 用途 |
| --- | --- |
| `magent doctor` | 检查白板、否决记录、Git 状态和工作树。 |
| `magent board init` | 从模板创建白板，可重复运行。 |
| `magent board show --limit 60` | 显示白板末尾的内容。 |
| `magent board append --owner TeamLead --text "..."` | 追加一行带时间戳的记录，最多 200 个字符。 |
| `magent board archive --keep 10` | 将较早的记录移至 `.agent/archive/BOARD-YYYYMMDD.md`。 |
| `magent reject add --id R-001 --title "..." --location "..." --reason "..."` | 记录被否决的方案，可用 `--reopen` 注明重新讨论的条件。 |
| `magent reject list` | 列出被否决的方案。 |
| `magent diff-summary --base main` | 显示简短的 Git 状态和变更摘要。 |
| `magent preset list`、`magent preset show reviewer` | 查看角色预设及其对应的模型和推理强度。 |
| `magent stats --last 10` | 汇总近期任务的通过率、返工轮次、耗时、token 用量和费用。 |
| `magent why <task_id>` | 说明任务最近一轮的状态、额度决策、并发决策、用量和失败类别。 |

所有命令都支持 `--json` 和 `--repo PATH`，`stats` 和 `why` 还支持 `--state-dir PATH`。手动安装时，可用 Python 运行 [`scripts/magent.py`](scripts/magent.py) 并传入相同参数。

## 功能

| MCP 工具 | 用途 |
| --- | --- |
| `agent_doctor`、`get_quotas` | 检查运行环境和执行器配置，或查询带缓存的额度和 DeepSeek 余额。 |
| `worktree_create`、`worktree_diff`、`worktree_cleanup` | 创建独立 Git 工作树、检查改动，并在结束后移除工作树。 |
| `dispatch_task`、`check_task`、`revise_task`、`cancel_task` | 派发任务、检查单个任务或批量等待、向可恢复的执行器会话发送反馈，或取消运行中的任务。 |
| `ack_task` | 签收已结束的任务，或用 `acked=false` 撤销签收。 |
| `blind_benchmark`、`check_benchmark` | 在同一提示词下对执行器配置进行匿名盲评，随后查看结果或分类排名。 |
| `open_monitor` | 在 Antigravity 中打开 Agent Monitor。 |

Agent Monitor 另用六个应用专用工具处理快照、任务详情、变更摘要、签收、盲测详情和取消操作。[MCP 工具定义](server.py)

### 派单预检

`dispatch_task` 会在启动执行器前检查请求。[派单源码](dispatcher/manager.py)

| 检查项 | 结果 |
| --- | --- |
| `model` 为空或包含冒号 | 拒绝。请分别传入模型和 `reasoning_effort`。 |
| `working_dir`、`read_only_dirs` 或 `context_files` 不存在或不可读 | 拒绝。无效的参考目录和上下文文件会一并列出。 |
| 对 `deepseek` 设置 `requires_shell=true` | 拒绝。请改用其他执行器。 |
| DeepSeek 提示词似乎要求运行命令或测试 | 放行，并在 `preflight_warnings` 中提示。 |
| `full-access` 模式下的参考路径疑似原始文稿，例如位于 OneDrive 目录 | 放行，并建议改用副本。 |

### 角色预设

用 `role` 代替 `worker` 即可使用预设。显式传入的 `worker`、`model` 或 `reasoning_effort` 优先于预设。[预设源码](dispatcher/presets.py)

| 角色 | 默认执行器 | 档位 | 沙箱 |
| --- | --- | --- | --- |
| `architect` | `claude` | S3 | `workspace-write` |
| `implementer` | `codex` | S2 | `workspace-write` |
| `reviewer` | `claude` | S2 | `read-only` |
| `scout` | `deepseek` | S1 | `read-only` |

派单不能超出角色的沙箱上限，因此 `reviewer` 和 `scout` 始终只读。

### 额度降级与恢复

档位从 S3（最强）到 S1（最省）。`auto_downgrade` 默认开启：额度触发警告时任务降一档，严重不足时直接降到 S1，已在 S1 的任务保持不变。额度恢复后，下一次派单或返工会用回最初请求的模型和推理强度。额度完全用尽时，调用会返回 `quota_exhausted`、重置时间，以及仍有余量的其他执行器。

盲测不会自动降级。额度严重不足时，除非传入 `confirm_critical_quota=true`，否则盲测不会启动。

### 汇报格式与验收项

[AGENTS.md](AGENTS.md) 为所有执行器规定了统一的汇报格式：七个字段、顺序固定、不超过 25 行，并以 `结论:` 开头。

| 字段 | 内容 |
| --- | --- |
| `结论` | 一句话结论 |
| `状态` | 状态、任务 ID、轮次和基线提交 |
| `做了什么` | 完成的工作 |
| `改动文件` | 改动的文件 |
| `验收证据` | 实际运行的命令、退出码和范围核对 |
| `遗留问题` | 尚未解决的问题 |
| `待裁决` | 需要决定的事项 |

通过 `acceptance` 最多可传入八个验收项，提示词末尾会附上编号为 `[AC-1]` 至 `[AC-n]` 的清单。`check_task` 随后返回 `ac_gate`，指出哪些编号没有在同一行注明 `exit <码>` 或 `未执行`。

> [!IMPORTANT]
> `ac_gate` 只检查汇报格式。退出码由执行器自行填写，签收前请重新运行验收命令。

### 签收与恢复

- **签收只对当前轮次有效。** `ack_task` 要求传入当前轮次，且不接受运行中的任务。用 `revise_task` 开始新一轮后，之前的签收会被清除。
- **中断的任务附带恢复提示。** 如果服务端在任务运行期间停止，`check_task` 会提示先检查工作目录。会话可恢复时建议使用 `revise_task`，否则建议重新派单。

### 凭证脱敏

提示词、反馈、显示的日志和白板记录都会经过过滤，涵盖私钥、`KEY`/`TOKEN`/`SECRET`/`PASSWORD` 赋值、常见 API 密钥前缀和 Bearer 令牌。以 `_API_KEY`、`_TOKEN`、`_SECRET` 或 `_PASSWORD` 结尾的环境变量不会传给执行器子进程。过滤依靠模式匹配，请勿在提示词中写入密钥，只写环境变量名。[脱敏源码](dispatcher/credentials.py)

### Agent Monitor

- **界面：** 遵循 Apple 人机界面指南（HIG），浮动层采用 Liquid Glass 效果，支持浅色和深色主题，并适配减弱动态效果、降低透明度和提高对比度的系统设置。
- **任务看板：** 任务分为 Running、Needs Decision、To Review 和 Done 四列。在较窄的侧边栏中，Needs Decision 与 To Review 合并为“待办”筛选。
- **一键签收：** To Review 和 Needs Decision 中的卡片带有签收按钮。任务详情还可显示工作目录的变更摘要。
- **额度时间参考线：** 5 小时和 7 天额度条上的竖线表示该周期还剩多少时间。额度条短于竖线位置，说明额度消耗快于时间流逝。
- **Colab 计算单元（CU）：** 安装 `colab` CLI 后，Gemini 卡片会显示余额。有活跃会话或正在消耗 CU 时会显示告警。监控面板只读取数据，不能停止会话。
- **自动隐藏：** 未安装或未登录的服务不会显示。

## 教程：在多个 Agent 之间同步技能与全局规则

每个 Agent 客户端都从各自的目录读取技能和全局规则。时间一长，不同客户端、不同电脑上的副本就会不一致。本教程介绍如何在一处统一维护。

> [!NOTE]
> 这是一套可复用的方法，不是本仓库的功能。`sync_skills`、`sync_rules` 以及 `agy-sync/` 下的文件均未包含在本仓库中，您可以把下文描述的行为当作自行编写脚本的规格。

### 1. 建立单一事实来源

将所有内容放在一个云盘同步目录中，例如 OneDrive 下的 `agy-sync/`。下文以 `~/agy-sync/` 为例，在 Windows 上即 `%USERPROFILE%\agy-sync\`。

```text
agy-sync/
├── skills/                      # 每个技能一个目录
│   └── <skill-name>/SKILL.md
└── config/
    ├── AGENTS.md                # 通用全局规则模板
    ├── codex-AGENTS.md          # Codex 规则模板
    ├── claude-CLAUDE.md         # Claude Code 托管块的内容
    └── sync_skills.config.json  # 各客户端接收哪些技能
```

只编辑这里的文件，各客户端目录中的副本一律视为生成结果。

### 2. 用 Junction 接入 Antigravity

让 `~/.gemini/config/skills` 指向共享的 `skills/` 目录。此后，Antigravity 新建或更新的全局技能会直接保存到云盘目录，无需复制。

1. 如果 `~/.gemini/config/skills` 已存在，将其中的内容移至 `agy-sync/skills/`，再删除空目录。
2. 创建 NTFS Junction。

   ```powershell
   cmd /c mklink /J "%USERPROFILE%\.gemini\config\skills" "%USERPROFILE%\agy-sync\skills"
   ```

3. 确认 `skills` 显示为 `<JUNCTION>`。

   ```powershell
   cmd /c dir /AL "%USERPROFILE%\.gemini\config"
   ```

> [!WARNING]
> 创建 Junction 后，本仓库的 `install.ps1` 会经由它写入，并替换云盘目录中的三个同名技能。它还会将 `meeting-room-worker` 直接复制到 `~/.claude/skills/` 和 `~/.codex/skills/`，同步脚本可能会将其报告为本地修改。

### 3. 按组分发技能

Claude Code 和 Codex 需要的技能各不相同，因此采用复制方式分发。`sync_skills` 从 `sync_skills.config.json` 读取分发范围。以下技能名称仅为占位示例。

```json
{
  "groups": {
    "dev": ["code-review-helper", "test-runner"],
    "research": ["literature-search"],
    "game": ["game-runtime"],
    "antigravity_only": ["orchestrator"]
  },
  "target_groups": {
    "claude": ["dev", "research"],
    "codex": ["dev", "game"]
  },
  "exclude_all": ["draft-skill"],
  "exclude_by_target": {
    "codex": ["literature-search"]
  }
}
```

| 键 | 用途 |
| --- | --- |
| `groups` | 命名的技能分组。`antigravity_only` 中的技能不会被复制，因为 Antigravity 通过 Junction 直接读取。 |
| `target_groups` | 分发到 `~/.claude/skills/` 和 `~/.codex/skills/` 的分组。 |
| `exclude_all` | 不向任何客户端复制的技能。 |
| `exclude_by_target` | 针对单个客户端的排除项。 |

脚本应遵循以下规则：

- **记录写入的内容。** 在 `.agy-sync-state.json` 中保存每个已复制技能的 SHA-256。计算前将 CRLF 转换为 LF，并忽略 `__pycache__` 和 `.pyc` 文件，避免把换行符和缓存误判为修改。
- **跳过来源不明的修改。** 目标与记录的哈希不符，或从未登记过，就报告冲突并保持原样。
- **不影响其他技能。** 不覆盖内置的 `.system` 和 `synced` 目录，也不覆盖某个客户端独有的技能。
- **支持预览和强制覆盖。** `-DryRun` 列出计划执行的改动，`-Force` 在您核对后覆盖冲突内容。

### 4. 用模板生成全局规则

`sync_rules` 将每个模板渲染为对应客户端读取的规则文件。

**渲染为字面路径。** 在模板中使用 `{{USERPROFILE}}`，同步时替换为本机用户目录，并使用正斜杠。命令中出现 `$env:USERPROFILE` 或 `%USERPROFILE%` 时，可能无法匹配客户端已放行的命令前缀，字面路径则可以匹配。

```text
模板：    & "{{USERPROFILE}}/tools/python.exe" -m unittest
渲染后：  & "C:/Users/<you>/tools/python.exe" -m unittest
```

**用三个哈希检测冲突。** 对 `AGENTS.md`，保存上次同步时的 `template_hash` 和 `rendered_hash`，再与当前本地文件的哈希 `local_hash` 比较。

| 上次同步后的模板 | 上次同步后的本地文件 | 处理方式 |
| --- | --- | --- |
| 未变 | 未变 | 无需操作。 |
| 已变 | 未变 | 渲染并写入新版本。 |
| 未变 | 已变 | 停止，并报告本地修改。 |
| 已变 | 已变 | 停止，并报告冲突。 |

| 选项 | 行为 |
| --- | --- |
| `-DryRun` | 只显示结果，不写入任何内容。 |
| `-AdoptLocal` | 将本地修改写回模板。先还原占位符，再重新渲染，只有结果与本地文件完全一致时才保存。 |
| `-Force` | 将本地文件备份到 `~/.agy-sync-backup/` 后覆盖，保留最近 5 份备份。 |

每次运行时，还应检查是否存在 OneDrive 冲突副本，以及技能目录的 Junction 是否完好。

**对 `CLAUDE.md` 使用托管块。** `~/.claude/CLAUDE.md` 中常有仅适用于本机的私有规则。只更新以下标记之间的内容，标记外的内容全部保留。

```markdown
<!-- agy-sync:begin -->
由 claude-CLAUDE.md 生成的共享规则
<!-- agy-sync:end -->

仅适用于本机的私有规则
```

### 5. 日常流程

1. 在 `agy-sync/` 中编辑技能或模板，等待云盘同步完成。
2. 用 `-DryRun` 运行 `sync_skills` 和 `sync_rules`，核对改动。
3. 去掉 `-DryRun` 再次运行。
4. 逐个处理冲突。保留本地规则修改用 `-AdoptLocal`，放弃则用 `-Force`。
5. 重启客户端或新建会话，使改动生效。

在另一台电脑上，先等云盘目录下载完成，创建 Junction，然后从第 2 步开始。

## 文档

- [协作规则](AGENTS.md)涵盖写入范围、签收和汇报格式。
- [主控协作技能](skill/multi-agent-orchestrator/SKILL.md)涵盖工作树、跨模型评审与盲测。
- [会议室模板](skill/multi-agent-orchestrator/references/meeting_room_templates.md)提供派单、汇报和交接示例。
- [离线主控技能](skill/multi-agent-offline/SKILL.md)适用于使用小上下文的本地模型做调度。
- [执行器协作技能](skill/meeting-room-worker/SKILL.md)涵盖共享白板、否决记录和评审反馈。
- [Windows 自动更新脚本](scripts/setup_auto_update.ps1)用于管理可选的每日快进更新任务。

## 测试

从克隆后的仓库目录运行测试套件。

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

在 Windows 上，从克隆后的仓库目录运行发布验证。

```powershell
python scripts/verify_release.py
```

四项检查依次运行测试套件，验证主控与执行器协作技能，检查 `install.ps1 -TestRoot` 的隔离安装布局，以及在 Git 仓库内外对 `magent.cmd` 进行冒烟测试。`--gates` 接受逗号分隔的检查编号。选择第 4 项时请同时选择第 3 项。`--keep` 会保留临时目录。[发布验证脚本](scripts/verify_release.py)

## 致谢

感谢 [RyanQuin7846](https://github.com/RyanQuin7846) 和上游贡献者。[第三方许可说明](THIRD_PARTY_NOTICES.md)列出了看板依赖。

在上游项目中，Google Gemini 负责集成验收。OpenAI GPT / Codex 参与后端和发布验证，Anthropic Claude 参与架构、安装和文档，DeepSeek 参与 `magent` 和边界审查。

## 许可证

[MIT](LICENSE)
