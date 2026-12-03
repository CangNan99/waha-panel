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
