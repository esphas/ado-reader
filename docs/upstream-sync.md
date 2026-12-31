# 上游同步记录

## 2026-12-31 起：定期 rebase

[Rebase Ado on Koodo](https://github.com/esphas/ado-reader/actions/workflows/rebase-upstream.yml) 每周一北京时间 04:17 检查 `koodo-reader/koodo-reader:dev`，不是 `master` 或最新发行标签。GitHub 可能延迟执行。源仓库和目标仓库分别固定，只有 `esphas/ado-reader:dev` 可以运行。

- **手动试跑**：选择 Run workflow，保留 `dry_run`（默认开启）。这只禁止写回分支，真实冲突仍可能消耗额度并保存解法。上游没更新也会验证当前 `dev`；定时任务遇到相同基线则跳过构建。`probe_copilot` 默认关闭；开启后在重放检查通过时额外发一次虚构冲突，计入本轮预算，不读写冲突缓存。
- **基线**：2026-12-03 的文件级同步没有建立祖先关系。首次以旧 `dev` `a7b4885ba` 相对 `ca0b18cfe` 的完整差异重建 Ado 补丁，重放到 `1b7b29b69`（上游 2.5.2）。旧历史保存在 `backup/dev-before-rebase-20261231`，已有发行标签不动。后续以首个补丁的 `Ado-Stack-Root:` 标记定位其父提交，逐个重放后续提交。**请保留此标记、使用线性提交，不要点 Sync fork 合并上游。** 上游重写已同步历史或 Ado 出现合并提交时停止，不猜测新基线。
- **解冲突**：优先用 Git；保留 Ado README、工作流和已移除的官方入口；对语言包、应用清单做逐键三方合并。上游版本改变时生成 `<上游版本>-ado.1`，不创建发行标签。每次 Git 停在一条补丁上，先检查整批冲突并复用相同解法。若有不支持的路径、无法合并的 JSON、超大的提示或未命中数超过剩余调用次数，**该批不调用模型**。还会预查已自动合并的代码是否带回官方入口，跳过待解决的冲突块和后续补丁还会改的路径。结束时再做完整检查。仅普通源码的冲突块交给 Copilot，不允许模型执行命令或编辑仓库。
- **写回**：先检查应用身份、账号和官方入口、受保护的工作流及测试，再由独立只读作业在 Ubuntu 24.04 上验证自动化脚本、类型、Vitest、构建及离线 Electron 回归。写入作业不执行候选代码。验证通过且两端未变时，用原子推送同时创建 `backup/dev-<旧 SHA 前 12 位>` 轻量标签和替换 `dev`；`--force-with-lease` 锁定触发时的完整 SHA。备份标签不会触发发行。

### 额度与复用

- 使用 [Actions 内置令牌](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/copilot-cli-in-github-actions)，个人仓库计入所有者的 Copilot 用量。无需个人令牌；若使用 `COPILOT_GITHUB_TOKEN`，只授予 Copilot Requests 权限，不授予代码写权限。
- **每轮最多 12 次 CLI 调用，合计 240 AI Credits 软预算**，跨补丁累计。一次处理同一文件的所有冲突块。每次启动前至少留出 30 点，CLI 也设置为 30 点。依据 `--usage-output-file` 的 `totalNanoAiu`（10 亿单位为 1 点）累计，缺失或不完整的报告在已知小计外再预留 30 点。缓存命中不扣预算。[进行中的响应可能超额](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/set-session-limit)，超过整轮预算则停止，不写回。每次重跑预算重新计算，这不是账户月度限额。
- 查看运行的 **Summary**：规则处理数、缓存命中和未命中数、CLI 调用数、已报告点数、未完整计量次数、含预留的预算占用和输入/输出 Token。点数以 GitHub 账单为准。手动运行或有更新时，`ado-resolutions-v1-<尝试序号>` 产物保存该轮数字及最多 48 条解法，保留 30 天；不存提示、原始 CLI 日志或令牌。公开仓库的产物按公开数据对待。
- 仅从本仓库 `dev` 上该工作流的重放作业恢复快照。按策略版本、CLI 版本、路径、三方冲突块和上下文组成的完整提示匹配，逐项重新校验，不跳过后续测试。普通失败也会尽量保留已经通过格式和内容检查的解法；取消、超时或上传失败时可能没有新快照。

### 失败和恢复

1. **网络、速率或额度问题**：先检查首个失败步骤和 Summary，等服务或额度恢复后选 **Re-run all jobs**（候选包按尝试序号隔离）。不要只重跑失败作业。任一端已前移则从最新 `dev` 发起新运行，勿绕过 lease。
2. **解法错误或快照损坏**：新建手动运行，勾选 `dry_run` 和 `bypass_cache`，忽略旧记录并创建新快照。确认通过后另起一次正常运行，取消这两个选项以复用结果并写回。缓存只保证相同输入，不保证语义正确。
3. **冲突太多、历史改变、功能或测试失败**：不要连续付费重试。日志中的 `Preflighting`、`Checking`、`Copilot` 标出补丁和路径。重放成功后可下载保留 7 天的 `ado-rebase-…` 候选包，在含原 `dev` 的临时克隆中 `git fetch --no-tags /path/to/ado.bundle HEAD`、`git diff <原始SHA> FETCH_HEAD`，检查后再手动修复并跑完整验证。重放或验证失败不会推送候选。
4. **长期无更新**：定时检查无更新且距最后一次推送满 45 天时，在 Actions 中提示。最后推送时间只是近似值，不是保活或独立通知。[公开仓库闲置 60 天可能被停用](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)，届时在 Actions 中重新启用，或运行 `gh workflow enable rebase-upstream.yml -R esphas/ado-reader`，再手动试跑。

本地调试（只在**干净的临时克隆**中执行，完成后为分离 HEAD，不会推送）：

```sh
git fetch --no-tags https://github.com/koodo-reader/koodo-reader.git refs/heads/dev
python3 -B scripts/rebase_upstream.py FETCH_HEAD
python3 -B scripts/test_rebase_upstream.py
```

默认仅尝试规则解冲突。若需 AI，先安装与工作流一致的 Copilot CLI 并在环境中设置 `COPILOT_GITHUB_TOKEN`，再加 `--copilot`。可选 `--state <仓库外的专用JSON路径>` 保存并复用可信的本地解法；不要指向已有的无关文件。遇到未解决冲突时可手工修复、`git add` 对应文件、`git rebase --continue`，或 `git rebase --abort`。本地开发分支在远端 rebase 后会分叉；先保存未推送改动，再把自己的提交重放到 `origin/dev`，不要直接合并两段历史。

## 2026-12-03

- fork 起点：`a161c082`（原 `dev`，工作区干净）。
- 同步目标：Koodo Reader `dev`，`ca0b18cfe49bf35a30c041083015728af548a493`。
- 上游历史被重写；原分叉提交 `1fd0cc7f` 对应新历史中的 `a0fe87142a37691b557acb313a7403db65b55fd0`。两者仅差阅读引擎产物 `src/assets/lib/kookit.min.js`。以此对应点计算三方文件合并，避免将几千条旧提交重复合入。
- 工作分支：`codex/sync-upstream-2026-12-03`，集成目标为 `dev`，发行标签为 `v2.4.9-ado.1`。本次采用文件级三方同步，不引入上游重写后的祖先链；该问题已在 2026-12-31 重新建立基线时处理。

采用上游 Vite、Vitest、React 19、Zustand 和函数组件；更新 Electron、阅读引擎、新格式支持、词典及字体处理、阅读和窗口修复。版本为 `2.4.9-ado.1`。

保留的 fork 决策：

- 无账号、会员订阅、官方通知、官方自动更新或 Koodo Sync。
- 本地和自备存储、AI、翻译、TTS、OCR 保留；官方 OAuth、多角色分析、自动词义解释、元数据检索仍为 TODO。
- 保留 Ado Reader 安装身份、独立 `ado-reader` 数据目录、本地应用锁、凭据隔离和 ZIP 迁移保护。
- 保留 fork 后续恢复的 `koodo-reader://` 协议兼容性及 GitHub 自动发行工作流，不覆盖为之前对话中的旧方案。
- 不接回官方资源下载目录；保留本地资源、内置第三方插件和自定义插件。

## 验证命令

```powershell
yarn install --frozen-lockfile
yarn typecheck
yarn test
yarn build
yarn playwright test
```

Playwright 测试启动隐藏的 Electron，使用 `test-results/` 内的独立配置目录，阻止并记录外部 HTTP 请求。不会注册系统协议或打开真实书库。

本机 Node 下载 Electron 时遇到 `ECONNRESET`；通过 curl 下载同一官方发行包，并按 npm 安装包附带的 SHA256 校验后使用本地缓存完成安装。未修改全局网络或 SSH 配置。

已添加 `upstream` HTTPS 远端，保留现有 `origin`。原有本地工具配置及开发约定保留，开发架构说明更新为当前工具链。

隔离桌面测试覆盖全部设置侧栏页面、遗留官方选择的启动清理、独立数据目录，以及旧 ZIP 的图书/笔记/设置恢复和源目录保留。测试期间外部 HTTP 请求与页面异常均为 0。签名/安装包、新增格式的逐格式阅读、真实远端存储和模型服务未全面验证。

验证结果：12 个 Vitest 文件、88 项测试通过；TypeScript 检查、Vite 生产构建和 Playwright Electron 回归通过。构建保留上游第三方依赖的 eval 提示及大 chunk 告警。Node 24 下可选的 `cpu-features` 编译失败未阻止安装；Electron 所需 `better-sqlite3` 与 `register-scheme` 已完成原生适配。
