# 上游同步记录

## 2026-12-31 起：定期 rebase

[Rebase Ado on Koodo](https://github.com/esphas/ado-reader/actions/workflows/rebase-upstream.yml) 每周一北京时间 04:17 检查 `koodo-reader/koodo-reader:dev`，不是 `master` 或最新发行标签。GitHub 可能延迟执行。源仓库和目标仓库分别固定，只有 `esphas/ado-reader:dev` 可以运行。

- **手动试跑**：在 Actions 里选择 Run workflow，保留 `dry_run`（默认开启）。上游没更新也会验证当前 `dev`；定时任务遇到相同基线则跳过构建。取消勾选才会写回。`probe_copilot` 额外用一段虚构冲突验证 Copilot 授权，消耗一次模型调用。
- **基线**：2026-12-03 的文件级同步没有建立祖先关系。首次以旧 `dev` `a7b4885ba` 相对 `ca0b18cfe` 的完整差异重建 Ado 补丁，重放到 `1b7b29b69`（上游 2.5.2）。旧历史保存在 `backup/dev-before-rebase-20261231`，已有发行标签不动。后续以首个补丁的 `Ado-Stack-Root:` 标记定位其父提交，逐个重放后续提交。**请保留此标记、使用线性提交，不要点 Sync fork 合并上游。** 上游重写已同步历史或 Ado 出现合并提交时停止，不猜测新基线。
- **解冲突**：优先用 Git；保留 Ado README、工作流和已移除的官方入口；对语言包、应用清单做逐键三方合并。上游版本改变时生成 `<上游版本>-ado.1`，不创建发行标签。仅剩余普通源码冲突才调用 Copilot CLI。每个文件最多一次，最多 8 个文件，每次限制 30 AI credits。只接受冲突块替换文本，不让模型执行命令或编辑仓库。默认使用 GitHub Actions 内置令牌；若账号不支持，可用仅有 **Copilot Requests** 权限的细粒度令牌设置 Actions secret `COPILOT_GITHUB_TOKEN`。不要赋予它代码写权限。
- **写回**：独立只读作业验证候选的应用身份、账号和官方入口、受保护的工作流及测试、类型、Vitest、构建、离线 Electron 回归。写入作业不执行候选代码。验证通过且两端未变时，用原子推送同时创建 `backup/dev-<旧 SHA 前 12 位>` 轻量标签和替换 `dev`；`--force-with-lease` 锁定触发时的完整 SHA。备份标签不会触发发行。任何步骤失败都不更新 `dev`，查看 Actions 日志，按需手工处理并重跑。重复运行请选 **Re-run all jobs**。

本地调试（只在**干净的临时克隆**中执行，完成后为分离 HEAD，不会推送）：

```sh
git fetch --no-tags https://github.com/koodo-reader/koodo-reader.git refs/heads/dev
python3 -B scripts/rebase_upstream.py FETCH_HEAD
python3 -B scripts/test_rebase_upstream.py
```

默认仅尝试规则解冲突。若需 AI，先安装 Copilot CLI 并在环境中设置 `COPILOT_GITHUB_TOKEN`，再加 `--copilot`。遇到未解决冲突时可手工修复、`git add` 对应文件、`git rebase --continue`，或 `git rebase --abort`。本地开发分支在远端 rebase 后会分叉；先保存未推送改动，再把自己的提交重放到 `origin/dev`，不要直接合并两段历史。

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
