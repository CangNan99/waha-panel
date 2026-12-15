import base64
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from panel.app import PanelHandler, PanelState, WahaClient, html_page, init_db, multi_session_html_page
from panel.chat_page import chat_management_page
from panel.chat_service import ChatService
from panel.commerce_page import commerce_page
from panel.update_service import UpdateService


PROFILE_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class ReferenceCodec:
    def __init__(self):
        self.values = {}

    def encode(self, kind, session, value, _ttl):
        token = f"{kind}:{session}:{len(self.values)}"
        self.values[token] = value
        return token

    def decode(self, token, kind, session):
        expected = f"{kind}:{session}:"
        if not str(token).startswith(expected):
            raise ValueError("invalid reference")
        return self.values[token]


class ChatClient:
    def get_chats(self, _session, _limit, _offset):
        return [{
            "id": "8613800138000@c.us",
            "name": "客户 A",
            "profilePictureUrl": "https://waha.example/avatar.jpg",
            "lastMessage": {"body": "hello", "timestamp": 20},
        }]


class SessionClient:
    def __init__(self):
        self.deleted = []
        self.profile_calls = []
        self.avatar_calls = []

    def get_health(self):
        return {"status": "ok"}

    def get_version(self):
        return {"version": "2026.9.1"}

    def get_sessions(self):
        return [
            {"name": "default", "status": "WORKING"},
            {"name": "sales", "status": "WORKING"},
        ]

    def get_profile(self, session_name):
        self.profile_calls.append(session_name)
        return {"name": "客服账号", "picture": "https://pps.whatsapp.net/profile.jpg"}

    def get_avatar_bytes(self, media_url, max_bytes=None):
        self.avatar_calls.append((media_url, max_bytes))
        return 200, "image/png", PROFILE_PNG

    def delete_session(self, session_name):
        self.deleted.append(session_name)
        return {}


class ChatFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        self.codec = ReferenceCodec()
        self.service = ChatService(self.database, ChatClient(), self.codec, b"t" * 32)
        self.item = self.service.overview("default")["items"][0]

    def tearDown(self):
        self.temp.cleanup()

    def test_avatar_and_customer_note_are_session_scoped(self):
        self.assertTrue(
            self.item["avatar_url"].startswith(
                "/api/chat/sessions/default/avatar?chat_ref="
            )
        )
        self.assertNotIn("waha.example", self.item["avatar_url"])
        self.assertEqual(self.item["note"], "")
        saved = self.service.save_note("default", self.item["chat_ref"], "VIP 客户")
        self.assertEqual(saved["note"], "VIP 客户")
        self.assertEqual(self.service.note("default", self.item["chat_ref"])["note"], "VIP 客户")
        self.assertEqual(self.service.overview("default")["items"][0]["note"], "VIP 客户")

    def test_note_is_deleted_when_cleared(self):
        self.service.save_note("default", self.item["chat_ref"], "临时备注")
        self.service.save_note("default", self.item["chat_ref"], "")
        self.assertEqual(self.service.note("default", self.item["chat_ref"])["note"], "")


class WahaDeleteTests(unittest.TestCase):
    def test_client_uses_delete_session_endpoint(self):
        requests = []

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b"{}"

        def opener(request, timeout=0):
            requests.append((request.method, urlparse(request.full_url).path, timeout))
            return Response()

        WahaClient("http://waha:3000", "redacted", opener=opener).delete_session("sales")
        self.assertEqual(requests[0][:2], ("DELETE", "/api/sessions/sales"))


class WahaProfileTests(unittest.TestCase):
    def test_client_uses_session_profile_endpoint(self):
        requests = []

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"picture":"https://pps.whatsapp.net/profile.jpg"}'

        def opener(request, timeout=0):
            requests.append((request.method, urlparse(request.full_url).path, timeout))
            return Response()

        profile = WahaClient("http://waha:3000", "redacted", opener=opener).get_profile("sales")
        self.assertEqual(profile["picture"], "https://pps.whatsapp.net/profile.jpg")
        self.assertEqual(requests[0][:2], ("GET", "/api/sales/profile"))


class SessionRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        self.client = SessionClient()
        self.state = PanelState(self.database, self.client, "redacted")

    def tearDown(self):
        self.temp.cleanup()

    def test_status_payload_exposes_sessions_for_multi_session_rendering(self):
        payload = self.state.status_payload("sales")
        self.assertEqual(payload["errors"], [])
        self.assertEqual(payload["selected_session"], "sales")
        self.assertEqual([item["name"] for item in payload["sessions"]], ["default", "sales"])

        page = multi_session_html_page()
        self.assertIn("function renderSessions()", page)
        self.assertIn("fetch('/api/status?session='", page)
        self.assertIn("const list = $('sessionList'); const markup = items.length", page)

    def test_session_control_exposes_local_avatar_and_caches_profile_download(self):
        detail = self.state.session_detail("sales")
        self.assertEqual(detail["avatar_url"], "/api/sessions/sales/avatar")
        first = self.state.session_avatar("sales")
        second = self.state.session_avatar("sales")
        self.assertEqual(first, (200, "image/png", PROFILE_PNG))
        self.assertEqual(second, first)
        self.assertEqual(self.client.profile_calls, ["sales"])
        self.assertEqual(self.client.avatar_calls[0][0], "https://pps.whatsapp.net/profile.jpg")

    def test_session_avatar_route_returns_only_the_cached_local_media(self):
        handler = object.__new__(PanelHandler)
        responses = []
        handler.require_admin_auth = lambda: None
        handler.state = self.state
        handler.send_media = lambda *payload: responses.append(payload)

        handler.send_session_get("/api/sessions/sales/avatar")

        self.assertEqual(responses[0], (200, "image/png", PROFILE_PNG))

    def test_delete_session_removes_a_nonfinal_session(self):
        self.state.sessions_payload()
        result = self.state.delete_session("sales")
        self.assertEqual(result, {"deleted": True, "session": "sales"})
        self.assertEqual(self.client.deleted, ["sales"])
        self.assertEqual([item["session_name"] for item in self.state.managed_session_rows()], ["default"])


class QrAndReleaseTests(unittest.TestCase):
    def test_qr_placeholder_is_frosted_non_scannable_and_stateful(self):
        page = multi_session_html_page()
        self.assertIn(".qr-frosted", page)
        self.assertRegex(page, r"(?:backdrop-)?filter:\s*blur\(")
        self.assertIn("@supports not", page)
        self.assertIn("prefers-reduced-transparency", page)
        self.assertIn("刷新二维码", page)
        self.assertIn("正在获取二维码", page)
        self.assertIn("二维码获取失败", page)
        for state in ("idle", "loading", "error"):
            self.assertIn(f"setQrState('{state}'", page)
        self.assertIn("qr-decoration", page)
        self.assertIn("qrImageLayer", page)
        self.assertIn('aria-busy', page)
        self.assertNotIn("data:image/", page)

    def test_qr_image_replaces_placeholder_only_after_image_response(self):
        page = multi_session_html_page()
        content_type_guard = "if (!response.ok || !type.startsWith('image/'))"
        self.assertIn(content_type_guard, page)
        self.assertIn("$('qrImageLayer').replaceChildren(image)", page)
        load_qr = page[page.index("async function loadQr()"):]
        self.assertLess(load_qr.index(content_type_guard), load_qr.index("await revealQrImage"))

    def test_qr_placeholder_uses_embossed_white_glass_contract(self):
        page = multi_session_html_page()
        self.assertIn('id="qrGhost"', page)
        self.assertIn("feDisplacementMap", page)
        self.assertRegex(page, r'baseFrequency="\.012 \.018"')
        self.assertRegex(page, r"backdrop-filter:blur\(18px\) saturate\(90%\)")
        self.assertIn("-webkit-backdrop-filter:blur(18px) saturate(90%)", page)
        self.assertIn("background:rgba(255,255,255,.46)", page)
        self.assertIn("border:1px solid rgba(255,255,255,.72)", page)
        self.assertIn("qr-frosted::after", page)
        self.assertIn("@keyframes qr-glass-breathe", page)
        self.assertRegex(page, r'qr-wrap\[data-state="ready"\] \.qr-ghost')
        self.assertIn("$('qrButton').addEventListener('click', loadQr)", page)
        self.assertIn("opacity:.18", page)
        self.assertIn("mix-blend-mode:multiply", page)
        self.assertIn("width:min(82%,320px)", page)
        self.assertIn("filter:blur(10px) contrast(1.18)", page)
        self.assertIn("qr-frosted-copy", page)
        self.assertIn("width:min(82%,520px)", page)

    def test_panel_brand_and_qr_motion_contract(self):
        pages = (html_page(), multi_session_html_page())
        commerce = commerce_page()
        for page in pages:
            self.assertIn("WhatsAPP AI管理面板", page)
            self.assertIn("WAHA 服务", page)
            self.assertIn("data-state=", page)
            self.assertIn("420ms ease-out", page)
            self.assertIn("prefers-reduced-motion", page)
            self.assertNotIn("data:image/", page)
        self.assertIn("WhatsAPP AI管理面板", commerce)

    def test_release_metadata_uses_panel_1_0_26_and_product_image_backup_contract(self):
        root = Path(__file__).resolve().parents[1]
        release = json.loads((root / "panel-release.json").read_text(encoding="utf-8"))
        compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
        env_example = (root / ".env.example").read_text(encoding="utf-8")
        install_sh = (root / "install.sh").read_text(encoding="utf-8")
        install_ps1 = (root / "install.ps1").read_text(encoding="utf-8")
        install_docs = (root / "INSTALL.zh-CN.md").read_text(encoding="utf-8")
        release_plan = (root / "docs" / "superpowers" / "plans" / "2026-09-18-chat-engagement.md").read_text(encoding="utf-8")
        release_design = (root / "docs" / "superpowers" / "specs" / "2026-09-18-chat-engagement-design.md").read_text(encoding="utf-8")
        readme = (root / "README.md").read_text(encoding="utf-8")
        readme_zh = (root / "README.zh-CN.md").read_text(encoding="utf-8")

        self.assertEqual(release["tag"], "1.0.30")
        self.assertEqual(release["version"], "1.0.30")
        self.assertIn("${PANEL_IMAGE:-docker.io/cangnan88/waha-panel:1.0.30}", compose)
        self.assertIn("${PANEL_VERSION:-1.0.30}", compose)
        self.assertIn('os.environ.get("PANEL_VERSION", "1.0.30")', (root / "panel" / "app.py").read_text(encoding="utf-8"))
        self.assertIn("mem_limit: 512m", compose)
        for installer in (env_example, install_sh, install_ps1):
            self.assertIn("PANEL_IMAGE=docker.io/cangnan88/waha-panel:1.0.30", installer)
            self.assertIn("PANEL_VERSION=1.0.30", installer)
            self.assertNotIn("PANEL_IMAGE=docker.io/cangnan88/waha-panel:1.0.2\n", installer)
            self.assertNotIn("PANEL_VERSION=1.0.2\n", installer)
        self.assertIn("docker.io/cangnan88/waha-panel:1.0.30", install_docs)
        self.assertIn("1.0.2", release_plan)
        self.assertIn("1.0.2", release_design)
        self.assertIn("docker.io/cangnan88/waha-panel:1.0.30", readme)
        self.assertIn("docker.io/cangnan88/waha-panel:1.0.30", readme_zh)
        for backup in ((root / "backup.sh").read_text(encoding="utf-8"), (root / "backup.ps1").read_text(encoding="utf-8")):
            self.assertIn("product-images", backup)
            self.assertIn("panel_data", backup)
        release_notes = (root / "docs" / "releases" / "1.0.25.md").read_text(encoding="utf-8")
        self.assertIn("product-images", release_notes)
        self.assertIn("1.0.24", release_notes)
        self.assertIn("UNKNOWN", release_notes)
        self.assertTrue((root / "panel" / "migrations" / "014_product_image_library.sql").exists())
        self.assertIn("${WAHA_IMAGE:-devlikeapro/waha:latest-2026.9.1}", compose)
        self.assertIn("${WAHA_IMAGE_TAG:-latest-2026.9.1}", compose)
        self.assertIn("${WAHA_BIND_ADDRESS:-127.0.0.1}:${WAHA_PORT:-3002}:3000", compose)
        self.assertIn("${PANEL_BIND_ADDRESS:-127.0.0.1}:${PANEL_PORT:-3003}:3001", compose)
        self.assertIn("- internal", compose)
        self.assertIn("(INSTALL.zh-CN.md)", readme)
        self.assertIn("(INSTALL.zh-CN.md)", readme_zh)

    def test_update_service_defaults_to_panel_1_0_26(self):
        self.assertEqual(UpdateService().current["panel"], "1.0.30")
        self.assertEqual(UpdateService().current["waha"], "latest-2026.9.1")


class AvatarProxyTests(unittest.TestCase):
    def test_waha_avatar_downloads_whatsapp_cdn_without_api_key(self):
        requests = []
        png = b"\x89PNG\r\n\x1a\n"

        class Headers:
            def __init__(self, content_type):
                self.content_type = content_type

            def get_content_type(self):
                return self.content_type

        class Response:
            status = 200

            def __init__(self, body):
                self.body = body
                content_type = "application/json" if body.lstrip().startswith(b"{") else "image/png"
                self.headers = Headers(content_type)

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, *_args):
                return self.body

        def opener(request, timeout=0):
            requests.append(request)
            if request.full_url.endswith("/picture"):
                return Response(b'{"url":"https://pps.whatsapp.net/avatar.jpg"}')
            return Response(png)

        client = WahaClient("http://waha:3000", "secret-api-key", opener=opener)
        status, content_type, body = client.get_chat_picture("default", "12345@c.us")
        self.assertEqual((status, content_type, body), (200, "image/png", png))
        self.assertEqual(requests[0].full_url, "http://waha:3000/api/default/chats/12345%40c.us/picture")
        self.assertNotIn("X-Api-Key", requests[1].headers)
        self.assertEqual(requests[1].host, "pps.whatsapp.net")

    def test_qr_placeholder_uses_frosted_texture_layers(self):
        page = multi_session_html_page()
        self.assertIn("feTurbulence", page)
        self.assertIn("grid-area:1 / 1", page)
        self.assertNotIn("repeating-conic-gradient", page)


class ChatPageRegressionTests(unittest.TestCase):
    def test_page_contains_persistent_chat_controls(self):
        page = chat_management_page("default")
        self.assertIn("scrollToBottom", page)
        self.assertIn("translationByMessage", page)
        self.assertIn("handlePaste", page)
        self.assertIn("handleDrop", page)
        self.assertIn("客户备注", page)
        self.assertIn("sessionSelect", page)

    def test_page_contains_protected_customer_image_preview_controls(self):
        page = chat_management_page("default")
        for control_id in (
            "imagePreviewDialog",
            "imagePreviewZoomIn",
            "imagePreviewZoomOut",
            "imagePreviewReset",
            "imagePreviewClose",
        ):
            self.assertIn(f'id="{control_id}"', page)
        for helper in ("openMessageImage", "closeMessageImage"):
            self.assertIn(f"function {helper}", page)
        self.assertIn("message-image", page)
        self.assertIn("/media?", page)
        self.assertIn("event.key==='Escape'", page)
        self.assertIn("pointermove", page)
        self.assertIn("deltaY", page)

    def test_page_contains_chat_engagement_controls(self):
        page = chat_management_page("default")
        for control_id in ("followUpButton", "labelButton", "summaryButton", "followUpDialog", "labelDialog", "summaryDialog"):
            self.assertIn(f'id="{control_id}"', page)
        self.assertIn("手动", page)
        self.assertIn("AI", page)
        self.assertIn('id="followUpDelay"', page)
        self.assertIn('type="range"', page)
        for delay in ("1h", "2h", "3h", "6h", "12h", "24h", "3d", "7d", "15d"):
            self.assertIn(delay, page)
        for label in ("1 小时", "2 小时", "3 小时", "6 小时", "12 小时", "24 小时", "3 天", "7 天", "15 天"):
            self.assertIn(label, page)
        self.assertIn("renderFollowUpDelay", page)
        for mode in ("AI", "FIXED"):
            self.assertIn(f'value="{mode}"', page)
        self.assertIn("当前总结", page)

    def test_current_chat_machine_translation_and_separate_aliyun_settings_contract(self):
        page = chat_management_page("default")
        for token in (
            'id="translationToggle"',
            "translationEnabled",
            "translationAbort",
            "translationRequestId",
            "machine-translations",
            "客户原文",
            "中文翻译",
            'id="aliyunTranslationEndpoint"',
            'id="aliyunTranslationRegion"',
            'id="aliyunAccessKeyId"',
            'id="aliyunAccessKeySecret"',
            "/api/translation/aliyun/settings",
            "/api/translation/aliyun/test",
        ):
            self.assertIn(token, page)
        self.assertIn('aria-pressed="false"', page)
        self.assertNotIn("translationEnabledByChat", page)
        self.assertNotIn("/api/translation/translate',", page[page.index("translationToggle"):])

    def test_system_labels_are_read_only(self):
        page = chat_management_page("default")
        self.assertIn('id="systemLabels"', page)
        self.assertIn("系统标签为只读", page)
        self.assertIn("state.labels.system", page)
        self.assertIn("source:'system'", page)
        self.assertNotIn("/system-labels", page)

    def test_global_translation_provider_switch_contract(self):
        page = chat_management_page("default")
        for token in (
            'id="translationProvider"',
            "阿里云机器翻译专业版",
            "AI 模型翻译",
            "/api/translation/preferences",
            "translationProvider",
            "providerAwareTranslationKey",
            "loadTranslationPreferences",
            "stopMachineTranslation",
        ):
            self.assertIn(token, page)
        self.assertIn("切换翻译引擎后", page)

    def test_global_translation_toggle_is_persisted_and_shared_across_chats(self):
        page = chat_management_page("default")
        self.assertIn("function translationIsEnabled(){return state.translationEnabled===true}", page)
        self.assertIn("json:{enabled:next}", page)
        self.assertIn("state.translationEnabled=Boolean(data.enabled)", page)
        self.assertIn("开启后所有聊天", page)

    def test_translation_and_takeover_controls_have_breathing_motion_contract(self):
        page = chat_management_page("default")
        self.assertIn("breathing-toggle", page)
        self.assertIn("@keyframes toggle-breathe", page)
        self.assertIn("prefers-reduced-motion", page)
        self.assertIn("setTranslationToggle", page)
        self.assertIn("aria-pressed", page)
        self.assertIn("请先配置", page)
        self.assertIn("if(!state.translationProviders[state.translationProvider]||!translationIsEnabled()", page)

    def test_window_reload_restores_completed_translations_with_persisted_global_toggle(self):
        page = chat_management_page("default")
        self.assertIn("machine-translations/cache", page)
        self.assertIn("function loadCachedTranslations", page)
        self.assertIn("loadCachedTranslations().catch(()=>{})", page)
        self.assertIn("offset+=30", page)
        self.assertIn("loadFollowUps().catch(()=>{});loadCachedTranslations().catch(()=>{});", page)
        self.assertNotIn("loadFollowUps().catch(()=>{});translateCurrentChat().catch(()=>{});", page)
        self.assertIn("saved?.status==='READY'", page)
        self.assertIn("loadTranslationPreferences", page)
        self.assertIn("providerAwareTranslationKey", page)
        self.assertIn("state.translationEnabled=Boolean(data.enabled)", page)

    def test_cached_translation_remains_visible_when_toggle_is_off(self):
        page = chat_management_page("default")
        self.assertIn("if(!translationIsEnabled()&&saved?.status!=='READY')return;", page)
        self.assertIn("const next=!translationIsEnabled();if(next&&!state.translationProviders[state.translationProvider])", page)

    def test_chat_list_refresh_restores_visible_anchor_and_scroll_offset(self):
        page = chat_management_page("default")
        self.assertIn("const previousScrollTop=list.scrollTop", page)
        self.assertIn("const anchorRef", page)
        self.assertIn("list.scrollTop=previousScrollTop", page)
        self.assertIn("loadChats({resetScroll:true})", page)
        self.assertIn("renderChats(Boolean(options.resetScroll))", page)

    def test_chat_engagement_script_has_state_aware_handlers(self):
        page = chat_management_page("default")
        for function_name in ("loadLabels", "saveManualLabel", "loadSummary", "generateSummary", "loadFollowUps", "createFollowUp", "cancelFollowUp"):
            self.assertIn(f"function {function_name}", page)
        self.assertIn("state.selected.chat_ref", page)
        self.assertIn("$('messageStack').replaceChildren", page)
        self.assertNotIn("$('messageStack').replaceChildren($('labelDialog'))", page)

    def test_message_refresh_reuses_rows_and_guards_scroll_restore(self):
        page = chat_management_page("default")
        self.assertRegex(page, r"function syncMessageRows\(")
        self.assertIn("messageNodeByRef", page)
        self.assertIn("messageScrollGeneration", page)
        self.assertIn("const scrollGeneration=messageScrollGeneration", page)
        self.assertIn("const scrollChanged=scrollGeneration!==messageScrollGeneration", page)
        self.assertIn("else if(!scrollChanged&&isConversationVisible()&&(open||(wasAtBottom&&messageFollowLatest)))scrollToBottom()", page)
        self.assertNotRegex(page, r"area\.scrollTop=Math\.min\(previousScrollTop")

    def test_message_rendering_skips_empty_non_media_rows(self):
        page = chat_management_page("default")
        self.assertIn("function isDisplayableMessage(message)", page)
        self.assertIn("if(!isDisplayableMessage(message))continue", page)

    def test_chat_open_and_live_updates_follow_latest_message_without_breaking_history_reading(self):
        page = chat_management_page("default")
        self.assertIn('id="latestMessageButton"', page)
        self.assertIn("function isMessageNearBottom(area)", page)
        self.assertIn("function showLatestMessageNotice(visible)", page)
        self.assertIn("loadMessages({background:Boolean(cached),open:true})", page)
        self.assertIn("const newerMessage=!older", page)
        self.assertIn("!item.from_me&&!knownRefs.has(item.message_ref)", page)
        self.assertIn("if(newIncoming&&!wasAtBottom)showLatestMessageNotice(true)", page)

    def test_chat_engagement_state_and_accessibility_guards(self):
        page = chat_management_page("default")
        for dialog_id in ("labelDialog", "summaryDialog", "followUpDialog"):
            self.assertIn(f'aria-labelledby="{dialog_id}Title"', page)
            self.assertIn(f'aria-describedby="{dialog_id}Description"', page)
        self.assertIn('role="radiogroup"', page)
        self.assertIn('data-task-id', page)
        self.assertIn("requestedChatRef", page)
        self.assertIn("requestGeneration", page)
        self.assertIn("updated_at", page)
        self.assertNotIn("Math.floor(Date.now()/1000)", page)

    def test_mobile_header_and_session_avatar_contracts_are_present(self):
        page = chat_management_page("default")
        self.assertIn(".app.has-chat > .topbar{display:none", page)
        self.assertIn("node.dataset.avatarUrl", page)
        session_page = multi_session_html_page()
        self.assertIn('id="identityAvatar"', session_page)
        self.assertIn("function renderIdentityAvatar(item)", session_page)
        self.assertIn("/api/sessions/", session_page)

    def test_translation_card_labels_customer_and_agent_sources(self):
        page = chat_management_page("default")
        self.assertIn("消息来源", page)
        self.assertIn("speaker_intent_zh", page)
        self.assertIn("客服表达目的", page)


if __name__ == "__main__":
    unittest.main()
