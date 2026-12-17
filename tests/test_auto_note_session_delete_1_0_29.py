import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from panel.app import PanelState, WahaApiError, init_db


class FakeClient:
    def __init__(self):
        self.remote_names = ["default", "sales"]
        self.deleted = []

    def get_health(self):
        return {"status": "ok"}

    def get_version(self):
        return {"version": "2026.9.2"}

    def get_sessions(self):
        return [{"name": name, "status": "WORKING"} for name in self.remote_names]

    def get_chats(self, _session, _limit, _offset):
        return [{"id": "8613800138000@c.us", "name": "客户 A"}]

    def delete_session(self, session_name):
        self.deleted.append(session_name)
        return {}

    def create_session(self, session_name, _config, _start=False):
        if session_name not in self.remote_names:
            self.remote_names.append(session_name)
        return {}


class AutoNoteSessionDeleteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        self.client = FakeClient()
        self.state = PanelState(
            self.database,
            self.client,
            "redacted",
            data_encryption_key="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
            sleep_fn=lambda _seconds: None,
            uniform_fn=lambda _low, _high: 0,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_auto_note_uses_country_and_waha_name(self):
        chat_id = "8613800138000@c.us"
        self.state._auto_note_for_incoming("default", chat_id, {}, {})
        self.assertEqual(
            self.state.chat._note_for_id("default", chat_id)["note"],
            "中国客户 A",
        )

    def test_phone_label_in_message_name_falls_back_to_last_four_digits(self):
        chat_id = "8613800138000@c.us"
        self.client.get_chats = lambda _session, _limit, _offset: []
        self.state._auto_note_for_incoming(
            "default",
            chat_id,
            {"notifyName": "tel:+86 13800138000 (mobile)"},
            {},
        )
        self.assertEqual(
            self.state.chat._note_for_id("default", chat_id)["note"],
            "中国8000",
        )

    def test_phone_label_in_waha_name_falls_back_to_last_four_digits(self):
        chat_id = "8613800138000@c.us"
        self.client.get_chats = lambda _session, _limit, _offset: [
            {"id": chat_id, "name": "tel:+86 13800138000 (mobile)"}
        ]
        self.state._auto_note_for_incoming("default", chat_id, {}, {})
        self.assertEqual(
            self.state.chat._note_for_id("default", chat_id)["note"],
            "中国8000",
        )

    def test_webhook_uses_contact_id_from_waha_metadata(self):
        chat_id = "8613800138000@c.us"
        body = {
            "event": "message.any",
            "session": "default",
            "payload": {
                "id": "false_message-metadata-id",
                "fromMe": False,
                "body": "新客户消息",
                "_data": {
                    "from": chat_id,
                    "notifyName": "客户 B",
                },
            },
        }
        self.state.handle_webhook(json.dumps(body).encode("utf-8"))
        self.assertEqual(
            self.state.chat._note_for_id("default", chat_id)["note"],
            "中国客户 B",
        )

    def test_webhook_uses_structured_sender_before_top_level_recipient(self):
        chat_id = "8613800138000@c.us"
        payload = {
            "event": "message.any",
            "session": "default",
            "payload": {
                "id": "metadata-sender-1",
                "to": "447700900000@c.us",
                "body": "你好",
                "_data": {"from": {"user": "8613800138000", "server": "c.us"}, "notifyName": "客户 B"},
            },
        }
        self.state.handle_webhook(json.dumps(payload).encode(), dispatch=False)
        self.assertEqual(self.state.chat._note_for_id("default", chat_id)["note"], "中国客户 B")
        self.assertEqual(self.state.chat._note_for_id("default", payload["payload"]["to"])["note"], "")

    def test_automatic_note_switch_is_independent_for_each_session(self):
        chat_id = "8613800138000@c.us"
        self.assertTrue(self.state.settings_payload("default").get("auto_customer_note_enabled"))
        saved = self.state.save_settings({"auto_customer_note_enabled": False}, "default")
        self.assertFalse(saved["auto_customer_note_enabled"])
        self.state._auto_note_for_incoming("default", chat_id, {"pushName": "客户"}, {})
        self.state._auto_note_for_incoming("sales", chat_id, {"pushName": "客户"}, {})
        self.assertEqual(self.state.chat._note_for_id("default", chat_id)["note"], "")
        self.assertEqual(self.state.chat._note_for_id("sales", chat_id)["note"], "中国客户")

    def test_listing_backfills_named_contacts_without_a_webhook_and_preserves_manual_notes(self):
        chat_id = "8613800138000@c.us"
        chats = self.state.chat_overview("default")["items"]
        self.assertEqual(chats[0]["note"], "中国客户 A")
        self.assertEqual(self.state.chat._note_for_id("default", chat_id)["note"], "中国客户 A")
        self.state.chat.save_note("default", chats[0]["chat_ref"], "手工备注")
        self.assertEqual(self.state.chat_overview("default")["items"][0]["note"], "手工备注")

    def test_listing_uses_the_syrian_country_code_in_a_customer_note(self):
        self.client.get_chats = lambda *_args: [{"id": "963900000001@c.us", "name": "测试客户"}]
        self.assertEqual(self.state.chat_overview("default")["items"][0]["note"], "叙利亚测试客户")

    def test_lid_requires_a_real_phone_number_for_country(self):
        lid = "44700000000001@lid"
        self.state._auto_note_for_incoming("default", lid, {"pushName": "真实客户"}, {})
        self.assertEqual(self.state.chat._note_for_id("default", lid)["note"], "")
        self.client.get_phone_for_lid = lambda _session, _lid: "8613800138000@c.us"
        self.state._auto_note_for_incoming("default", lid, {"pushName": "真实客户"}, {})
        self.assertEqual(self.state.chat._note_for_id("default", lid)["note"], "中国真实客户")

    def test_gows_group_status_never_creates_a_customer_note(self):
        chat_id = "8613800138000@c.us"
        payload = {
            "event": "message",
            "session": "default",
            "payload": {"id": "group-status-1", "from": chat_id, "body": "状态", "isGroupStatus": True},
        }
        self.state.handle_webhook(json.dumps(payload).encode(), dispatch=False)
        self.assertEqual(self.state.chat._note_for_id("default", chat_id)["note"], "")

    def test_gows_webhook_note_and_unread_use_the_phone_chat_when_sender_is_linked(self):
        linked = "987654321012345@lid"
        payload = {
            "event": "message.any",
            "session": "default",
            "payload": {
                "id": f"false_{linked}_ExampleGows",
                "from": linked,
                "fromMe": False,
                "body": "你好",
                "_data": {"Info": {
                    "Chat": linked, "SenderAlt": "8613800138000:4@s.whatsapp.net", "PushName": "客户 G",
                }},
            },
        }
        encoded = json.dumps(payload).encode()
        self.state.handle_webhook(encoded, dispatch=False)
        self.state.handle_webhook(encoded, dispatch=False)
        chat = self.state.chat_overview("default")["items"][0]
        self.assertEqual(chat["note"], "中国客户 G")
        self.assertEqual(chat["unread_count"], 1)
        _, events = self.state.chat.broker.wait("default", 0, timeout=0)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["chat_ref"], chat["chat_ref"])
        self.assertEqual(events[0]["incoming_ref"], chat["last_incoming_ref"])

    def test_deleted_session_stays_hidden_until_remote_disappears(self):
        self.state.sessions_payload()
        self.assertEqual(self.state.delete_session("sales"), {"deleted": True, "session": "sales"})
        self.assertEqual([item["name"] for item in self.state.sessions_payload()], ["default"])

        self.client.remote_names = ["default"]
        self.assertEqual([item["name"] for item in self.state.sessions_payload()], ["default"])
        connection = sqlite3.connect(self.database)
        try:
            self.assertIsNone(
                connection.execute(
                    "SELECT 1 FROM session_delete_tombstones WHERE session_name = ?",
                    ("sales",),
                ).fetchone()
            )
        finally:
            connection.close()

    def test_status_read_failure_keeps_tombstone(self):
        self.state.sessions_payload()
        self.state.delete_session("sales")

        def fail_get_sessions():
            raise WahaApiError(503, "temporary failure")

        self.client.get_sessions = fail_get_sessions
        self.state.status_payload("default")
        connection = sqlite3.connect(self.database)
        try:
            self.assertIsNotNone(
                connection.execute(
                    "SELECT 1 FROM session_delete_tombstones WHERE session_name = ?",
                    ("sales",),
                ).fetchone()
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
