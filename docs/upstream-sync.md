# 上游同步记录

## 2026-12-03

- fork 起点：`a161c082`（原 `dev`，工作区干净）。
- 同步目标：Koodo Reader `dev`，`ca0b18cfe49bf35a30c041083015728af548a493`。
- 上游历史被重写；原分叉提交 `1fd0cc7f` 对应新历史中的 `a0fe87142a37691b557acb313a7403db65b55fd0`。两者仅差阅读引擎产物 `src/assets/lib/kookit.min.js`。以此对应点计算三方文件合并，避免将几千条旧提交重复合入。
- 工作分支：`codex/sync-upstream-2026-12-03`，集成目标为 `dev`，发行标签为 `v2.4.9-ado.1`。本次采用文件级三方同步，不引入上游重写后的祖先链；后续同步须结合本记录中的目标提交，不能直接依赖旧 merge-base。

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
