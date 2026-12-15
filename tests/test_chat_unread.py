import tempfile
import unittest
from pathlib import Path

from cryptography.fernet import Fernet

from panel.app import WahaApiError, WahaClient, init_db
from panel.chat_security import DataCipher, ReferenceCodec
from panel.chat_service import ChatEventBroker, ChatService


CHAT = "10000000001@c.us"
LID = "987654321012345@lid"
STAMP = 1796000000


def incoming(number, timestamp=STAMP):
    return {
        "id": f"false_10000000001@c.us_Example{number}",
        "timestamp": timestamp,
        "fromMe": False,
        "from": CHAT,
        "to": "10000000002@c.us",
        "body": f"Message {number}",
        "hasMedia": False,
    }


def incoming_from_lid(number, timestamp=STAMP, *, alternate=True):
    return dict(
        incoming(number, timestamp),
        id=f"false_{LID}_Example{number}",
        **{"from": LID, "_data": {"Info": {
            "Chat": LID,
            "SenderAlt": "10000000001:3@s.whatsapp.net" if alternate else "",
        }}},
    )


class GowsClient:
    def __init__(self):
        self.last = incoming(1)
        self.history = [self.last]

    def get_chats(self, _session, _limit, _offset):
        return [{"id": CHAT, "name": "Example", "conversationTimestamp": STAMP}]

    def get_chats_overview(self, _session, _limit, _offset):
        return [{
            "id": CHAT, "name": "Example", "picture": None, "lastMessage": self.last,
            "_chat": {"id": CHAT, "name": "Example", "conversationTimestamp": STAMP},
        }]

    def get_messages(self, _session, _chat_id, limit, offset, _before, download_media=False):
        return self.history[offset:offset + limit]


class ChatUnreadTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "panel.sqlite3"
        init_db(self.path, seed_business=False)
        self.client = GowsClient()
        self.codec = ReferenceCodec(DataCipher(Fernet.generate_key().decode("ascii")))
        self.now = STAMP
        self.service = self.new_service()

    def new_service(self):
        return ChatService(self.path, self.client, self.codec, b"test-only" * 4, clock=lambda: self.now)

    def get_chat(self, session="sales"):
        return self.service.overview(session)["items"][0]

    def test_gows_overview_supplies_preview_and_unread_without_webhook(self):
        item = self.get_chat()
        self.assertEqual(item["last_message"], "Message 1")
        self.assertEqual(item["timestamp"], STAMP)
        self.assertEqual(item["unread_count"], 1)
        self.assertTrue(item["last_incoming_ref"])
        self.assertEqual(self.service.overview("sales", unread_only=True)["items"], [item])

    def test_legacy_list_preserves_conversation_timestamp(self):
        self.client.get_chats_overview = None
        self.assertEqual(self.get_chat()["timestamp"], STAMP)

    def test_duplicate_delivery_does_not_change_unread_and_read_survives_restart(self):
        item = self.get_chat()
        self.assertFalse(self.service.record_incoming("sales", CHAT, self.client.last["id"], STAMP))
        self.assertEqual(self.get_chat()["unread_count"], 1)
        history = self.service.messages("sales", item["chat_ref"])
        self.assertGreater(history["read_through"], 0)
        self.service.mark_read("sales", item["chat_ref"], history["read_through"])
        self.service = self.new_service()
        self.assertEqual(self.get_chat()["unread_count"], 0)
        self.assertEqual(self.service.overview("sales", unread_only=True)["items"], [])
        self.assertEqual(self.get_chat("other-session")["unread_count"], 1)

    def test_read_cursor_preserves_a_message_received_after_history_was_loaded(self):
        chat_ref = self.get_chat()["chat_ref"]
        seen = self.service.messages("sales", chat_ref)["read_through"]
        self.assertTrue(self.service.record_incoming("sales", CHAT, incoming(2)["id"], STAMP))
        self.service.mark_read("sales", chat_ref, seen)
        self.assertEqual(self.get_chat()["unread_count"], 1)

    def test_read_cursor_waits_when_a_new_message_is_missing_from_the_waha_history(self):
        newer = incoming(2, STAMP + 1)
        self.assertTrue(self.service.record_incoming("sales", CHAT, newer["id"], newer["timestamp"]))
        chat_ref = self.get_chat()["chat_ref"]
        unseen = self.service.messages("sales", chat_ref)["read_through"]
        self.service.mark_read("sales", chat_ref, unseen)
        self.assertEqual(self.get_chat()["unread_count"], 2)
        self.client.history.insert(0, newer)
        seen = self.service.messages("sales", chat_ref)["read_through"]
        self.service.mark_read("sales", chat_ref, seen)
        self.assertEqual(self.get_chat()["unread_count"], 0)

    def test_outgoing_latest_message_does_not_count_as_unread(self):
        self.client.last = dict(self.client.last, fromMe=True)
        self.assertEqual(self.get_chat()["unread_count"], 0)

    def test_polling_recovers_two_linked_id_messages_when_latest_is_outgoing(self):
        earlier = incoming_from_lid(1, STAMP - 20)
        messages = [
            earlier, incoming_from_lid(2, STAMP + 2), incoming_from_lid(3, STAMP + 3),
        ]
        self.client.last = dict(self.client.last, fromMe=True)
        self.client.get_recent_incoming = lambda _, since, until, limit, offset: [
            msg for msg in messages if since <= msg["timestamp"] <= until
        ][offset:offset + limit]
        self.assertEqual(self.get_chat()["unread_count"], 0)
        self.now += 20
        chat = self.get_chat()
        self.assertEqual(chat["unread_count"], 2)
        self.client.history = list(reversed(messages))
        history = self.service.messages("sales", chat["chat_ref"])
        self.assertGreater(history["read_through"], 0)
        self.service.mark_read("sales", chat["chat_ref"], history["read_through"])
        self.now += 20
        self.service = self.new_service()
        self.assertEqual(self.get_chat()["unread_count"], 0)

    def test_overview_attaches_phone_alias_to_existing_webhook_message(self):
        msg = incoming_from_lid(7, alternate=False)
        self.assertTrue(self.service.record_incoming("sales", LID, msg["id"], STAMP))
        self.client.last = msg
        self.client.history = [msg]
        chat = self.get_chat()
        self.assertEqual(chat["unread_count"], 1)
        history = self.service.messages("sales", chat["chat_ref"])
        self.service.mark_read("sales", chat["chat_ref"], history["read_through"])
        self.assertEqual(self.get_chat()["unread_count"], 0)
        self.assertFalse(self.service.record_incoming("sales", LID, msg["id"], STAMP))

    def test_failed_message_sync_retries_the_window_without_losing_messages(self):
        self.client.last = dict(self.client.last, fromMe=True)
        older = incoming_from_lid(4, STAMP + 1)
        failed = False

        def fetch(_, since, until, limit, offset):
            if failed:
                raise WahaApiError(503, "temporary")
            return [older] if since <= older["timestamp"] <= until else []

        self.client.get_recent_incoming = fetch
        self.get_chat()
        self.now += 20
        failed = True
        self.assertEqual(self.get_chat()["unread_count"], 0)
        self.now += 20
        failed = False
        self.assertEqual(self.get_chat()["unread_count"], 1)

    def test_waha_uses_scoped_message_poll_with_time_filters_and_no_media(self):
        from urllib.parse import parse_qs, urlsplit

        client = WahaClient("http://unused.test", "test-only")
        paths = []
        client.request_json = lambda path: paths.append(path) or [incoming(1)]
        self.assertEqual(client.get_recent_incoming("sales", 100, 200, 25, 50), [incoming(1)])
        request = urlsplit(paths[0])
        self.assertEqual(request.path, "/api/sales/chats/all/messages")
        self.assertEqual(parse_qs(request.query), {
            "limit": ["25"], "offset": ["50"], "downloadMedia": ["false"],
            "filter.fromMe": ["false"], "filter.timestamp.gte": ["100"], "filter.timestamp.lte": ["200"],
        })


class ChatEventBrokerTests(unittest.TestCase):
    def test_initial_subscription_returns_current_id_without_replaying_old_messages(self):
        broker = ChatEventBroker()
        broker.publish("sales", {"type": "message"})
        self.assertEqual(broker.wait("sales", -1, timeout=0), (1, []))

    def test_cursor_ahead_of_restarted_broker_returns_new_watermark(self):
        broker = ChatEventBroker()
        broker.publish("sales", {"type": "message"})
        self.assertEqual(broker.wait("sales", 8, timeout=0), (1, []))
        self.assertEqual(broker.wait("sales", 0, timeout=0)[1][0]["event_id"], 1)
