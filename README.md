# WhatsAPP AI管理面板

基于 WAHA + Docker 的 WhatsApp 多会话 AI 管理面板，支持 AI 自动回复、聊天管理、人工接管以及图片和文字发送。通过一键安装脚本即可完成环境准备、配置生成和服务启动。

## 界面预览

1.0.31 adds cross-account unread indicators, faster account switching, and live alerts for messages arriving on another WhatsApp account. It also removes the retired IPTV trial and provisioning controls. The screenshots below use demonstration data.

![状态概览](docs/assets/overview-1.0.15.png)

![白天聊天](docs/assets/chat-daylight-1.0.15.png)

![夜间聊天](docs/assets/chat-night-1.0.15.png)

![系统日志](docs/assets/logs-1.0.15.png)

## 一键搭建

### Linux/macOS

在终端执行以下命令，脚本会从 GitHub `main` 分支下载并启动面板：

```bash
curl -fsSL https://raw.githubusercontent.com/CangNan99/waha-panel/main/bootstrap.sh | bash
```

### Windows

请先安装 Docker Desktop 和 PowerShell 7，然后执行：

```powershell
git clone --branch main --depth 1 https://github.com/CangNan99/waha-panel.git waha-panel
Set-Location -LiteralPath .\waha-panel
pwsh -File .\install.ps1
```

首次安装会自动生成 WAHA API 密钥、webhook 密钥、面板数据加密密钥和管理员初始密码。初始管理员密码只在安装脚本的首次成功输出中显示；不要把 `.env` 或 `secrets/` 目录上传到公共仓库。

这是空白业务安装，不会带入现有 WhatsApp 会话、二维码、聊天、客户资料、AI 密钥、WooCommerce、PayPal、产品或订单数据。

## 安装完成后

1. 打开面板：<http://127.0.0.1:3003/>
2. 使用安装脚本首次输出的管理员账号和密码登录。
3. 创建 WhatsApp 会话并扫码连接。
4. 进入聊天管理，配置 AI 自动回复或进行人工接管。

首次认证成功后，同一浏览器配置文件会保持 7 天登录状态；关闭并重新打开浏览器不会立即要求重新登录。清除该站点 Cookie、换浏览器或换设备后需要重新认证。

面板和 WAHA 通过 Docker 内部网络连接。默认只绑定本机端口：面板为 `127.0.0.1:3003`，WAHA 为 `127.0.0.1:3002`。数据保存在命名 Docker 卷中，分别为会话、媒体和 SQLite 面板数据，没有额外数据库服务。

## 主要能力

- 多 WhatsApp 会话统一管理
- AI 自动回复、摘要和标签
- Administrator product image library with strict product-tag matching and direct AI sending
- 聊天列表、消息收发和人工接管
- 打开聊天时定位最新消息，新消息到达时自动跟随
- 图片、文字等消息发送
- Docker 卷持久化、备份和独立更新
- 本地端口部署，可配合 Nginx 反向代理和 HTTPS 使用

### Product image library and automatic sending

Use the “产品图片” administrator page to upload JPG, PNG, or WebP assets and bind product tags, caption templates, priorities, and primary-image state. The global automatic-send switch is enabled by default with a daily limit of 20 images; disabling it stops automatic image sending in every chat. The AI tool is allowed only when the customer’s current message explicitly contains the product tag. Missing tags, disabled assets, or multiple primary assets at the same priority fall back to text. Each customer message sends at most one image, and an unconfirmed WAHA result is stored as `UNKNOWN` without an automatic retry.

Image metadata and files live together in the `panel_data` volume. Backups and restores must include both SQLite and the `product-images/` directory. Management endpoints require administrator authentication, and previews are private no-store responses rather than public image URLs.

## 更新

更新检查按钮只读取 Docker Hub 的公开稳定标签，不会自动修改服务。宿主机执行以下命令即可单独更新：

```bash
./update.sh panel
./update.sh waha
```

PowerShell 7：

```powershell
pwsh -File .\update.ps1 -Component panel
pwsh -File .\update.ps1 -Component waha
```

脚本会保留另一个服务和所有持久化卷。WAHA 更新会重建 WAHA 容器，面板更新只重建面板容器。更新前会保留 `.env` 备份。

## 历次更新记录

后续版本按新到旧追加到表格顶部，完整说明见对应发布文档。

| 版本 | 更新内容 | 详细说明 |
| --- | --- | --- |
| 1.0.29 | Added automatic customer country/name notes, safe phone fallback, and reliable session deletion while preserving 1.0.28 image and marketing features. | [docs/releases/1.0.29.md](docs/releases/1.0.29.md) |
| 1.0.31 | Added cross-account unread badges, faster account switching, live cross-account alerts, and retired IPTV trial/provisioning controls. | [docs/releases/1.0.31.md](docs/releases/1.0.31.md) |
| 1.0.30 | Added WAHA metadata fallback for automatic customer notes and preserved 1.0.29 session deletion behavior. | [docs/releases/1.0.30.md](docs/releases/1.0.30.md) |
| 1.0.28 | Added product catalog image recognition, customer-image matching, policy-controlled chat and marketing image delivery, and the AI profile test-route fix. | [docs/releases/1.0.28.md](docs/releases/1.0.28.md) |
| 1.0.27 | Added account-scoped AI marketing scans with pause controls, daily caps, cooldowns, opt-out checks, and idempotent delivery on top of the 1.0.26 multimodal and chat-management release. | [docs/releases/1.0.27.md](docs/releases/1.0.27.md) |
| 1.0.26 | Added encrypted GLM capability profiles, customer-image auto-reply, vision reasoning, image generation preview/send, and bounded image delivery. | [docs/releases/1.0.26.md](docs/releases/1.0.26.md) |
| 1.0.25 | Added the administrator product image library, strict tag matching, direct AI image sending, daily limits, UNKNOWN no-retry handling, and coupled backups. | [docs/releases/1.0.25.md](docs/releases/1.0.25.md) |
| 1.0.24 | Made translation a persisted global on/off switch shared by every chat. | [docs/releases/1.0.24.md](docs/releases/1.0.24.md) |
| 1.0.23 | Prevented duplicate IPTV supplier requests while an automatic trial is still being created. | [docs/releases/1.0.23.md](docs/releases/1.0.23.md) |
| 1.0.22 | Improved IPTV short-message triggers and recovery for legacy unknown automatic trials. | [docs/releases/1.0.22.md](docs/releases/1.0.22.md) |
| 1.0.21 | Multimodal customer image recognition, customer-language IPTV follow-ups, short follow-up delays, human-takeover auto-resume, and the 1.0.20 IPTV reliability improvements. | [docs/releases/1.0.21.md](docs/releases/1.0.21.md) |
| 1.0.20 | IPTV multilingual intent, persistent retries, five manual card durations, and stable chat pagination refresh; shared playback-server validation retained. | [docs/releases/1.0.20.md](docs/releases/1.0.20.md) |
| 1.0.19 | Shared playback-server address support for successful IPTV links without a host, with stricter origin validation. | [docs/releases/1.0.19.md](docs/releases/1.0.19.md) |
| 1.0.18 | 新增翻译引擎手动切换、按聊天窗口限领的 IPTV 试用、只读系统标签、回复延迟滑杆和凭据保护。 | [docs/releases/1.0.18.md](docs/releases/1.0.18.md) |
| 1.0.16 | 自动回复仅处理当前启用与连接周期的新消息；修复会话卡片切换和异步串号，AI 无有效结果时跳过发送。 | [docs/releases/1.0.16.md](docs/releases/1.0.16.md) |
| 1.0.15 | 新增独立概览与日志、主菜单无刷新切换；修复二维码裁切、最新消息跟随与聊天背景，统一中文内部资料并增强异步草稿和日志脱敏保护。 | [docs/releases/1.0.15.md](docs/releases/1.0.15.md) |
| 1.0.14 | 按 Bento Grid 视觉规范重构状态、设置和聊天页面；主题收敛为白天与夜间，不改变业务功能。 | [docs/releases/1.0.14.md](docs/releases/1.0.14.md) |
| 1.0.13 | 修复全局翻译开关重新打开窗口后默认关闭但保留已完成译文；增加稳定消息身份缓存和旧缓存迁移，避免服务重启或安全引用轮换后重复翻译。 | [docs/releases/1.0.13.md](docs/releases/1.0.13.md) |
| 1.0.12 | 增加按客户动态记忆、阿里云当前聊天双行翻译、最近聊天滚动位置保持和翻译/人工接管状态呼吸动画。 | [docs/releases/1.0.12.md](docs/releases/1.0.12.md) |
| 1.0.11 | 过滤无内容空消息气泡；打开聊天定位最新消息并在底部跟随新消息；增加固定 7 天管理员登录状态、退出和会话撤销。 | [docs/releases/1.0.11.md](docs/releases/1.0.11.md) |
| 1.0.10 | 修复聊天消息实时更新时拖拽导致的频闪和滚动位置被旧请求覆盖；按消息引用复用列表节点；优化二维码待刷新状态的白色压花磨砂层、不可扫描虚化定位块和中心提示卡显影。 | [docs/releases/1.0.10.md](docs/releases/1.0.10.md) |
| 1.0.9 | 修复管理员新增账号失败；增加当前 WhatsApp 账号头像代理与缓存；修复移动端顶部布局、头像闪烁，并区分客服/客户翻译来源。 | [docs/releases/1.0.9.md](docs/releases/1.0.9.md) |
| 1.0.8 | 修复 WhatsApp CDN 头像加载；将二维码未刷新占位改为磨砂纹理层；更新 WAHA 至 `latest-2026.9.1`。 | [docs/releases/1.0.8.md](docs/releases/1.0.8.md) |
| 1.0.7 | 优化客户备注、标签和头像展示；增加双向上下文、媒体消息开关、移动端聊天布局与扫码/手机号配对动效；统一面板品牌。 | [docs/releases/1.0.7.md](docs/releases/1.0.7.md) |
| 1.0.6 | 修复并发认证导致 SQLite 锁定；合并相同凭据的并发认证请求，并增加有上限、带过期时间的摘要缓存。 | [docs/releases/1.0.6.md](docs/releases/1.0.6.md) |
| 1.0.5 | 面板内存上限提升至 512 MiB；增加 Argon2 并发控制和渐进式重哈希，降低多对话页面的瞬时内存压力。 | [docs/releases/1.0.5.md](docs/releases/1.0.5.md) |
| 1.0.4 | 面板容器增加 256 MiB 内存限制，修复低内存环境下 Argon2 管理员认证失败。 | [docs/releases/1.0.4.md](docs/releases/1.0.4.md) |
| 1.0.3 | 新增多会话聊天管理、跟进任务和二维码状态保护。 | [docs/releases/1.0.3.md](docs/releases/1.0.3.md) |

## 备份与数据

```bash
./backup.sh
```

```powershell
pwsh -File .\backup.ps1
```

备份结果位于 `backups/`，包含 panel SQLite, the `product-images/` directory, WAHA sessions, and media volumes, plus a panel-data manifest. Restore SQLite and `product-images/` together so metadata and files stay aligned. Backup directories may contain sensitive business data and should be access restricted.

## 详细文档

- [中文安装与运维文档](INSTALL.zh-CN.md)
- [GitHub 仓库](https://github.com/CangNan99/waha-panel)
- [Docker Hub：面板镜像](https://hub.docker.com/r/cangnan88/waha-panel)
- [Docker Hub：WAHA 镜像](https://hub.docker.com/r/devlikeapro/waha)

当前镜像版本：

- `devlikeapro/waha:latest-2026.9.1`
`docker.io/cangnan88/waha-panel:1.0.31`

如需域名访问，只反代到面板端口 `127.0.0.1:3003`。WAHA API 端口 `3002` 默认不应公开。请在反向代理层启用 HTTPS，并确保代理不会记录 `Authorization`、APIKey 或密码字段。
