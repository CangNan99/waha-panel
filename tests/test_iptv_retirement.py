import base64
import hashlib
import hmac
import io
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet

from panel import app as panel_app
from panel.app import PanelHandler, PanelState, init_db, settings_page
from panel.chat_page import chat_management_page
from panel.iptv_service import IptvCredentialError


PHONE = "14155550110@c.us"


class FixtureClient:
    def get_sessions(self):
        return [{"name": "default", "status": "WORKING"}]

    def get_chats(self, *_args):
        return [{"id": PHONE, "name": "Test customer"}]


class IptvRetirementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        self.key = Fernet.generate_key().decode()
        self.state = PanelState(
            self.database, FixtureClient(), "fixture-key",
            admin_username="fixture", admin_password="fixture-only",
            data_encryption_key=self.key,
        )

    def add_legacy_config(self):
        migration_dir = Path(panel_app.__file__).with_name("migrations")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript((migration_dir / "010_iptv_trials.sql").read_text(encoding="utf-8"))
            db.executescript((migration_dir / "014_iptv_manual_cards.sql").read_text(encoding="utf-8"))
            db.execute(
                "INSERT INTO iptv_provider_settings VALUES (?,?,?)",
                ("activationpanel", self.state.data_cipher.encrypt_json({"api_key": "stored-fixture-token"}), 1),
            )
            db.execute("INSERT INTO iptv_session_settings VALUES ('default',1,'all',1)")

    def test_chat_and_settings_html_have_no_iptv_controls(self):
        self.assertNotIn("manualIptv", chat_management_page("default"))
        self.assertNotIn("iptvPanel", settings_page())
        self.assertIn("autoCustomerNoteEnabled", settings_page())

    def test_old_iptv_routes_cannot_reach_provider_or_change_settings(self):
        self.add_legacy_config()
        handler = type("FixtureHandler", (PanelHandler,), {"state": self.state})
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            run = threading.Thread(target=server.serve_forever, daemon=True)
            run.start()
            self.addCleanup(run.join, 2)

            def http(route, data=None):
                auth = base64.b64encode(b"fixture:fixture-only").decode()
                headers = {"Authorization": f"Basic {auth}", "X-CSRF-Token": self.state.csrf_token}
                request = Request(f"http://127.0.0.1:{server.server_port}{route}", headers=headers,
                                  data=json.dumps(data).encode() if data is not None else None)
                try:
                    response = urlopen(request, timeout=5)
                except HTTPError as error:
                    response = error
                with response:
                    return response.status, response.read()

            try:
                self.assertEqual(http("/api/iptv/trials")[0], 404)
                self.assertEqual(http("/api/iptv/check", {})[0], 404)
                card = {"chat_ref": self.state.chat._encode_chat("default", PHONE), "client_request_id": "old-ui"}
                for duration in ("99", "1", "3", "6", "12"):
                    status, _ = http("/api/chat/sessions/default/iptv/manual-card", dict(card, subscription=duration))
                    self.assertIn(status, (400, 404))
                _, settings = http("/api/settings", {"iptv": {"enabled": False}, "auto_customer_note_enabled": False})
                self.assertNotIn("iptv", json.loads(settings))
                self.assertFalse(json.loads(settings)["auto_customer_note_enabled"])
            finally:
                server.shutdown()
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT enabled FROM iptv_session_settings").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM iptv_manual_cards").fetchone()[0], 0)

    def test_enabled_old_config_can_neither_advertise_nor_accept_an_iptv_tool_call(self):
        self.add_legacy_config()
        self.state.save_settings({
            "ai_base_url": "https://model.invalid/v1", "ai_model": "fixture", "ai_api_key": "fixture-only",
        })
        captured = []

        def response(request, timeout):
            captured.append(json.loads(request.data))
            return io.BytesIO(json.dumps({"choices": [{"finish_reason": "tool_calls", "message": {
                "tool_calls": [{"function": {"name": "create_iptv_trial", "arguments": '{"language":"en"}'}}],
            }}]}).encode())

        with patch("panel.app.urlopen", side_effect=response):
            _, outcome = self.state._ai_reply(self.state._settings(), "Can I get a trial?", include_tools=True)
        self.assertEqual(outcome, "ai_invalid_tool")
        self.assertNotIn("create_iptv_trial", json.dumps(captured))

    def test_legacy_card_follow_up_does_not_run_or_display(self):
        chat_ref = self.state.chat._encode_chat("default", PHONE)
        self.state.automation.create_task(
            "default", chat_ref, "12h", "FIXED", "历史测试任务", client_request_id="iptv-manual-follow-up:old",
        )
        self.state.automation.create_task(
            "default", chat_ref, "12h", "FIXED", "普通跟进任务", client_request_id="ordinary",
        )
        found = self.state.automation._claim_due_task(int(self.state.clock()) + 86400)
        self.assertEqual(found["client_request_id"], "ordinary")
        records = self.state.automation.list_tasks("default", chat_ref)
        self.assertEqual(len(records["items"]), 1)

    def test_retired_system_label_is_hidden_and_other_system_labels_are_kept(self):
        chat_ref = self.state.chat._encode_chat("default", PHONE)
        for label in ("IPTV测试过", "高意向"):
            self.state.chat.add_system_label_by_chat_id("default", PHONE, label)
        labels = self.state.chat.customer_labels("default", chat_ref)
        self.assertEqual(labels["system"], ["高意向"])
        self.assertEqual(self.state.chat.overview("default")["items"][0]["labels"][0]["label"], "高意向")
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM customer_system_labels WHERE label='IPTV测试过'").fetchone()[0], 1)

    def add_legacy_credentials(self):
        self.add_legacy_config()
        number = PHONE.split("@")[0]
        hmac_key = hashlib.sha256(("waha-panel-chat-hmac-v1\x00" + self.key).encode()).digest()
        identity = hmac.new(hmac_key, ("iptv-v1\0phone:" + number).encode(), hashlib.sha256).hexdigest()
        account = {"url": "https://stream.invalid/?username=fixture-customer", "username": "fixture-customer",
                   "password": "fixture-private-password"}
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute(
                "INSERT INTO iptv_trials(id,provider,customer_key,session_name,message_key,state,credentials_ciphertext,created_at,updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                ("old", "activationpanel", identity, "default", "old-message", "sent",
                 self.state.data_cipher.encrypt_json(account), 1, 1),
            )
        return "historic: fixture-customer fixture-private-password stored-fixture-token"

    def test_archived_credential_is_still_filtered_from_ai_transport(self):
        raw = self.add_legacy_credentials()
        self.state.save_settings({
            "ai_base_url": "https://model.invalid/v1", "ai_model": "fixture", "ai_api_key": "model-fixture-key",
        })
        bodies = []

        def response(request, timeout):
            bodies.append(request.data.decode())
            return io.BytesIO(b'{"choices":[{"message":{"content":"OK"}}]}')

        with patch("panel.app.urlopen", side_effect=response):
            self.state._ai_reply(self.state._settings(), raw, conversation_context=raw)
        self.assertEqual(len(bodies), 1)
        for secret in ("fixture-customer", "fixture-private-password", "stored-fixture-token"):
            self.assertNotIn(secret, bodies[0])

    def test_historical_credentials_are_filtered_before_translation_sdk_is_called(self):
        raw = self.add_legacy_credentials()
        captured = []

        class TranslationSDK:
            def translate_with_options(self, request, _runtime):
                captured.append(request.source_text)
                return {"body": {"Code": 200, "Data": {"Translated": "历史内容", "DetectedLanguage": "en"}}}

        service = self.state.aliyun_translation
        service.sdk_client_factory = lambda _settings: TranslationSDK()
        service.save_settings({"access_key_id": "fixture-id", "access_key_secret": "fixture-secret"})
        result = service.translate_batch("default", "a" * 64, [{"message_ref": "old-message", "text": raw}])
        self.assertEqual(result["items"][0]["status"], "READY")
        self.assertEqual(len(captured), 1)
        for secret in ("fixture-customer", "fixture-private-password", "stored-fixture-token"):
            self.assertNotIn(secret, captured[0])

    def test_new_install_does_not_need_retired_tables_for_text_redaction(self):
        with closing(sqlite3.connect(self.database)) as db:
            tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'iptv_%'").fetchall()
        self.assertEqual(tables, [])
        redactor = self.state.credential_redactor
        self.assertEqual(redactor.sanitize_external_text("ordinary history"), "ordinary history")
        self.assertNotIn("password=fixture", redactor.sanitize_external_text("https://stream.invalid/?password=fixture"))

    def test_unreadable_historical_credentials_fail_closed(self):
        self.add_legacy_config()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("UPDATE iptv_provider_settings SET config_ciphertext='invalid-fixture-ciphertext'")
        with self.assertRaises(IptvCredentialError):
            self.state.credential_redactor.sanitize_external_text("historical context")
