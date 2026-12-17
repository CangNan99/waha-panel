import base64
import tempfile
import threading
import unittest
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from cryptography.fernet import Fernet

from panel.app import PanelHandler, PanelState, init_db
from panel.chat_security import DataCipher, ReferenceCodec
from panel.chat_service import ChatEventBroker, ChatService


class MinimalClient:
    def get_sessions(self):
        return [
            {"name": "default", "status": "WORKING"},
            {"name": "sales", "status": "CONNECTED"},
        ]

    def get_chats(self, *_args):
        return []


class CrossSessionUnreadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        codec = ReferenceCodec(DataCipher(Fernet.generate_key().decode("ascii")))
        self.service = ChatService(self.database, MinimalClient(), codec, b"cross-session-test-secret" * 2)

    def tearDown(self):
        self.temp.cleanup()

    def test_session_unread_summary_aggregates_only_unread_messages(self):
        self.service.record_incoming("default", "10001@c.us", "default-1", 10)
        self.service.record_incoming("default", "10001@c.us", "default-2", 20)
        self.service.record_incoming("sales", "20002@c.us", "sales-1", 30)
        self.service.mark_read("default", self.service._encode_chat("default", "10001@c.us"), 1)
        self.assertEqual(self.service.session_unread_summary("default"), {
            "unread_count": 1, "unread_chats": 1, "last_incoming_at": 20,
        })
        self.assertEqual(self.service.session_unread_summary("sales"), {
            "unread_count": 1, "unread_chats": 1, "last_incoming_at": 30,
        })

    def test_session_unread_summary_returns_zero_without_chat_service_rows(self):
        self.assertEqual(self.service.session_unread_summary("default"), {
            "unread_count": 0, "unread_chats": 0, "last_incoming_at": 0,
        })

    def test_panel_session_payload_includes_unread_summary_for_each_account(self):
        state = PanelState(
            self.database, MinimalClient(), "fixture-key",
            data_encryption_key=Fernet.generate_key().decode("ascii"),
        )
        self.addCleanup(state.stop_background_services)
        state.chat.record_incoming("sales", "20002@c.us", "sales-1", 30)
        sessions = {item["name"]: item for item in state.sessions_payload()}
        self.assertEqual(sessions["default"]["unread"]["unread_count"], 0)
        self.assertEqual(sessions["sales"]["unread"], {
            "unread_count": 1, "unread_chats": 1, "last_incoming_at": 30,
        })


class CrossSessionEventBrokerTests(unittest.TestCase):
    def test_wait_all_has_one_global_cursor_across_accounts(self):
        broker = ChatEventBroker()
        broker.publish("default", {"type": "message", "from_me": False})
        broker.publish("sales", {"type": "message", "from_me": False})
        self.assertEqual(broker.wait_all(-1, timeout=0), (2, []))
        latest, events = broker.wait_all(0, timeout=0)
        self.assertEqual(latest, 2)
        self.assertEqual([event["session"] for event in events], ["default", "sales"])
        self.assertEqual(broker.wait_all(2, timeout=0), (2, []))


class GlobalEventRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "panel.sqlite3"
        init_db(self.database, seed_business=False)
        self.state = PanelState(
            self.database,
            MinimalClient(),
            "fixture-key",
            admin_username="admin",
            admin_password="fixture-password",
            data_encryption_key=Fernet.generate_key().decode("ascii"),
        )
        handler = type("GlobalEventHandler", (PanelHandler,), {"state": self.state})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.authorization = "Basic " + base64.b64encode(b"admin:fixture-password").decode("ascii")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
        self.state.stop_background_services()
        self.temp.cleanup()

    def request(self, path, authenticated=True):
        headers = {"Authorization": self.authorization} if authenticated else {}
        try:
            response = urlopen(Request(self.base + path, headers=headers), timeout=5)
        except HTTPError as error:
            response = error
        with closing(response):
            return response.status, response.headers, response.read().decode("utf-8")

    def test_global_event_stream_is_authenticated_and_keeps_one_cursor(self):
        status, _headers, body = self.request("/api/events?after=0&timeout=0", authenticated=False)
        self.assertEqual(status, 401)
        self.assertTrue(body)

        self.state.chat.broker.publish("default", {"type": "message", "from_me": False})
        self.state.chat.broker.publish("sales", {"type": "message", "from_me": False})
        status, headers, body = self.request("/api/events?after=0&timeout=0")
        self.assertEqual(status, 200)
        self.assertIn("text/event-stream", headers.get("Content-Type", ""))
        self.assertIn("id: 1\nevent: message", body)
        self.assertIn("id: 2\nevent: message", body)
        self.assertIn('"session":"default"', body)
        self.assertIn('"session":"sales"', body)

        status, _headers, body = self.request("/api/events?after=2&timeout=0")
        self.assertEqual(status, 200)
        self.assertIn("id: 2\nevent: heartbeat", body)


if __name__ == "__main__":
    unittest.main()
