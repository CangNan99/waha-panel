# 账号切换与跨会话未读提醒 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让工作台和聊天管理跨账号显示未读状态，并提供流畅的账号切换和其他账号新消息提醒。

**Architecture:** 使用现有 chat_incoming_messages 计算会话级未读汇总。ChatEventBroker 增加全局事件游标，PanelHandler 增加管理员鉴权的全局 SSE。工作台复用 /api/status 的 sessions 数据，聊天管理增加账号切换条并订阅全局事件。

**Tech Stack:** Python 3.12, SQLite, http.server, 内嵌 JavaScript, Node test runner, pytest.

**Spec:** docs/superpowers/specs/2026-12-17-account-unread-ui-design.md

## Global Constraints

- 保持现有单账号聊天 SSE 和未读读取水位兼容。
- 新事件只携带安全引用和必要展示字段。
- 切换账号时丢弃过期异步响应。
- 先写失败回归，再写生产代码。

## Review Focus

- 没有未读表或聊天服务未启用时的零值响应。
- 全局事件流重启、旧游标和重复事件。
- 其他账号入站消息不会改写当前聊天。
- 切换账号竞态不会恢复旧账号内容。
- 窄屏账号切换条不会遮挡消息区。

## Tasks

- [x] 为 ChatService.session_unread_summary() 和 ChatEventBroker.wait_all() 写失败测试。
- [x] 为 PanelState.sessions_payload() 和 /api/events 写会话未读聚合与鉴权测试。
- [x] 为工作台账号卡片和聊天管理账号切换条写前端合约及全局提醒测试。
- [x] 实现后端未读聚合、全局事件序号和全局事件接口。
- [x] 实现工作台未读徽标和聊天管理账号切换、全局提醒、过期响应保护。
- [x] 运行相关 Python、Node、前端语法和 UI 合约测试，检查差异与生产构建入口。

本地 Docker Desktop 未启动，镜像构建需在发布环境验证。相关测试和 `scripts/check_frontend_syntax.mjs` 已通过。
