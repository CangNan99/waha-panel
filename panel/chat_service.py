import base64
import hashlib
import io
import json
import re
import sqlite3
import threading
import time
import uuid
import warnings
import unicodedata
from collections import OrderedDict, defaultdict, deque
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, urlencode

from PIL import Image, UnidentifiedImageError

try:
    from .internal_language import validate_internal_chinese, InternalLanguageError
except ImportError:
    from internal_language import validate_internal_chinese, InternalLanguageError

try:
    from .chat_security import ReferenceError as SecureReferenceError, chat_key_hmac
except ImportError:
    from chat_security import ReferenceError as SecureReferenceError, chat_key_hmac


SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_MEDIA_PROXY_BYTES = 15 * 1024 * 1024
MAX_AVATAR_BYTES = 2 * 1024 * 1024
AVATAR_CACHE_LIMIT = 256
AVATAR_TTL_SECONDS = 24 * 60 * 60
AVATAR_NEGATIVE_TTL_SECONDS = 30
CHAT_REF_TTL = 24 * 60 * 60
MESSAGE_REF_TTL = 60 * 60
INCOMING_SYNC_INTERVAL = 15
INCOMING_SYNC_LOOKBACK = 8
INCOMING_SYNC_PAGE_SIZE = 100
INCOMING_SYNC_MAX_PAGES = 4
IMAGE_TYPES = {
    "JPEG": ("image/jpeg", {".jpg", ".jpeg"}),
    "PNG": ("image/png", {".png"}),
    "WEBP": ("image/webp", {".webp"}),
}
MEDIA_LABELS = {"image": "图片", "video": "视频", "audio": "音频", "file": "文件"}
CONTEXT_FIELD_LIMIT = 512
RETIRED_SYSTEM_LABEL = "IPTV测试过"
MARKETING_OPT_OUT_RE = re.compile(
    r"退订|取消订阅|不再联系|停止(?:营销|联系)|不要(?:再)?(?:发|联系)|别再发|别发了|"
    r"unsubscribe|stop(?:\s+messaging)?|do\s+not\s+contact|don't\s+contact|remove\s+me|no\s+more\s+messages",
    re.IGNORECASE,
)


def sanitize_context_content(value, limit=65535):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value or "")).strip()[:limit]


def format_media_context(direction, kind, filename="", mime="", caption="", size=None):
    safe_kind = kind if kind in MEDIA_LABELS else "file"
    actor = "客服" if direction == "outbound" else "客户"
    parts = [f"[{actor}发送{MEDIA_LABELS[safe_kind]}]"]
    if filename:
        parts.append("文件名=" + sanitize_context_content(filename, CONTEXT_FIELD_LIMIT))
    if mime:
        parts.append("MIME=" + sanitize_context_content(mime, 120))
    if isinstance(size, int) and 0 <= size <= 1024 * 1024 * 1024:
        parts.append(f"大小={size}")
    if caption:
        parts.append("说明=" + sanitize_context_content(caption, 4096))
    return " ".join(parts)


class ChatServiceError(RuntimeError):
    code = "CHAT_ERROR"

    def __init__(self, message, code=None):
        self.public_message = str(message)
        if code:
            self.code = str(code)
        super().__init__(self.public_message)


class ChatAccessError(ChatServiceError):
    code = "CHAT_ACCESS_DENIED"


class ChatSendError(ChatServiceError):
    code = "SEND_FAILED"

    def __init__(self, message, state="FAILED", code=None):
        self.state = state
        super().__init__(message, code)


class SendConflictError(ChatServiceError):
    code = "SEND_REQUEST_CONFLICT"


class ImageValidationError(ChatServiceError):
    code = "INVALID_IMAGE"


class ChatEventBroker:
    def __init__(self, clock=None, max_events=200):
        self.clock = clock or time.time
        self.max_events = max(10, int(max_events))
        self._condition = threading.Condition()
        self._sequences = defaultdict(int)
        self._events = defaultdict(lambda: deque(maxlen=self.max_events))
        self._global_sequence = 0
        self._global_events = deque(maxlen=self.max_events * 4)

    def publish(self, session, event):
        name = _session_name(session)
        if not isinstance(event, dict):
            raise ValueError("实时事件必须是对象")
        with self._condition:
            self._sequences[name] += 1
            event_id = self._sequences[name]
            self._global_sequence += 1
            safe = dict(event)
            safe.setdefault("session", name)
            safe["event_id"] = event_id
            safe["global_event_id"] = self._global_sequence
            safe.setdefault("published_at", int(self.clock()))
            self._events[name].append(safe)
            self._global_events.append(safe)
            self._condition.notify_all()
            return event_id

    def wait(self, session, after=0, timeout=25):
        name = _session_name(session)
        after_id = int(after or 0)
        wait_seconds = max(0.0, min(float(timeout or 0), 25.0))
        with self._condition:
            latest = self._sequences[name]
            if after_id < 0 or after_id > latest:
                return latest, []
            available = [item for item in self._events[name] if item["event_id"] > after_id]
            if not available and wait_seconds:
                self._condition.wait(wait_seconds)
                available = [item for item in self._events[name] if item["event_id"] > after_id]
            latest = self._sequences[name]
            return latest, [dict(item) for item in available]

    def wait_all(self, after=0, timeout=25):
        after_id = int(after or 0)
        wait_seconds = max(0.0, min(float(timeout or 0), 25.0))
        with self._condition:
            latest = self._global_sequence
            if after_id < 0 or after_id > latest:
                return latest, []
            available = [
                item for item in self._global_events
                if item["global_event_id"] > after_id
            ]
            if not available and wait_seconds:
                self._condition.wait(wait_seconds)
                available = [
                    item for item in self._global_events
                    if item["global_event_id"] > after_id
                ]
            latest = self._global_sequence
            return latest, [dict(item) for item in available]


def _session_name(value):
    name = str(value or "").strip()
    if not SESSION_RE.fullmatch(name):
        raise ChatAccessError("会话技术名称无效")
    return name


def _value_id(value):
    if isinstance(value, dict):
        return str(value.get("_serialized") or value.get("id") or "")
    return str(value or "")


def waha_chat_id(value):
    """Normalize a WAHA contact or chat JID, including structured WEBJS IDs."""
    if isinstance(value, dict):
        if value.get("_serialized"):
            value = value["_serialized"]
        elif value.get("user") and value.get("server"):
            value = f"{value['user']}@{value['server']}"
        else:
            value = value.get("id")
    if not isinstance(value, str):
        return ""
    value = value.strip()
    local, sep, server = value.partition("@")
    if server in {"c.us", "s.whatsapp.net", "lid"}:
        return local.split(":", 1)[0] + sep + ("c.us" if server == "s.whatsapp.net" else server)
    return value


def waha_message_info(message):
    if not isinstance(message, dict):
        return {}
    metadata = message.get("_data")
    info = metadata.get("Info") if isinstance(metadata, dict) else None
    return info if isinstance(info, dict) else {}


def waha_message_chats(message, from_me=False):
    metadata = message.get("_data")
    metadata = metadata if isinstance(metadata, dict) else {}
    info = waha_message_info(message)
    direction = "to" if from_me else "from"
    engine_chat = waha_chat_id(info.get("Chat"))
    chat_id = next((chat for chat in (
        engine_chat if engine_chat.endswith(("@g.us", "@broadcast", "@newsletter")) else "",
        waha_chat_id(message.get(direction)),
        waha_chat_id(metadata.get(direction)),
        waha_chat_id(message.get("chatId")),
        waha_chat_id(metadata.get("chatId")),
        engine_chat,
    ) if chat), "")
    alternate = waha_chat_id(info.get("RecipientAlt" if from_me else "SenderAlt"))
    if {chat_id.rpartition("@")[2], alternate.rpartition("@")[2]} != {"c.us", "lid"}:
        alternate = ""
    return chat_id, alternate


def _message_chat_id(message_id):
    direction, _, rest = message_id.partition("_")
    jid, sep, value = rest.partition("_")
    return waha_chat_id(jid) if direction in {"true", "false"} and sep and value and "@" in jid else ""


def _limited_text(value, limit):
    text = str(value or "").replace("\x00", "").strip()
    return text[:limit]


def _nonnegative_int(value, fallback=0):
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return fallback


def _avatar_url(value):
    """Return only a plain HTTP(S) avatar URL supplied by WAHA."""
    if isinstance(value, dict):
        value = value.get("url") or value.get("src") or value.get("profilePictureUrl")
    url = str(value or "").strip()
    if url.startswith(("https://", "http://")) and len(url) <= 2048:
        return url
    return ""


class ChatService:
    def __init__(self, database_path, client, codec, hmac_secret, logger=None,
                 clock=None, broker=None, outbound_recorder=None, takeover_changed=None,
                 takeover_lock=None, settings_loader=None):
        self.database_path = Path(database_path)
        self.client = client
        self.codec = codec
        self.hmac_secret = bytes(hmac_secret)
        self.logger = logger
        self.clock = clock or time.time
        self.broker = broker or ChatEventBroker(clock=self.clock)
        self.outbound_recorder = outbound_recorder
        self.takeover_changed = takeover_changed
        self.takeover_lock = takeover_lock or threading.RLock()
        self.settings_loader = settings_loader
        self._reference_lock = threading.Lock()
        self._chat_reference_cache = {}
        self._message_reference_cache = {}
        self._avatar_lock = threading.RLock()
        self._avatar_cache = OrderedDict()
        self._avatar_slots = threading.BoundedSemaphore(4)
        self._incoming_sync_lock = threading.Lock()
        self._incoming_sync_active = set()
        self._incoming_sync_next = {}
        self._incoming_sync_window = {}

    def _takeover_resume_delay_seconds(self, session):
        values = {}
        if callable(self.settings_loader):
            try:
                loaded = self.settings_loader(_session_name(session))
                if isinstance(loaded, dict):
                    values = loaded
            except Exception:
                values = {}
        return {
            "10m": 10 * 60,
            "30m": 30 * 60,
            "1h": 60 * 60,
            "5h": 5 * 60 * 60,
        }.get(str(values.get("human_takeover_resume_delay") or "5h").strip().lower(), 5 * 60 * 60)

    def _notify_outbound(self, session, chat_id, message_id, content, request_id, origin="unknown"):
        if not self.outbound_recorder:
            return
        try:
            payload = {
                "created_at": int(self.clock()),
                "request_id": request_id,
                "origin": origin,
            }
            try:
                self.outbound_recorder(session, chat_id, message_id, content, **payload)
            except TypeError:
                payload.pop("origin", None)
                self.outbound_recorder(session, chat_id, message_id, content, **payload)
        except Exception as error:
            if self.logger:
                self.logger("ERROR", "出站消息归档失败：" + sanitize_context_content(error, 300))

    def _avatar_cache_get(self, key, now):
        with self._avatar_lock:
            cached = self._avatar_cache.get(key)
            if not cached:
                return None
            if cached[0] <= now:
                self._avatar_cache.pop(key, None)
                return None
            self._avatar_cache.move_to_end(key)
            return cached

    def _avatar_cache_put(self, key, value):
        with self._avatar_lock:
            self._avatar_cache[key] = value
            self._avatar_cache.move_to_end(key)
            while len(self._avatar_cache) > AVATAR_CACHE_LIMIT:
                self._avatar_cache.popitem(last=False)

    @staticmethod
    def _validate_avatar_response(response):
        if not isinstance(response, tuple) or len(response) != 3:
            raise ValueError("头像响应格式不正确")
        status, content_type, body = response
        try:
            status = int(status)
        except (TypeError, ValueError) as error:
            raise ValueError("头像响应状态不正确") from error
        if status < 200 or status >= 300:
            raise ValueError("头像响应状态不正确")
        if not isinstance(body, bytes) or not body or len(body) > MAX_AVATAR_BYTES:
            raise ValueError("头像内容超过面板读取限制")
        media_type = str(content_type or "").split(";", 1)[0].strip().lower()
        if media_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise ValueError("头像不是受支持的图片格式")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(body)) as image:
                    image_format = str(image.format or "").upper()
                    if image_format not in {"JPEG", "PNG", "WEBP"}:
                        raise ValueError("头像不是受支持的图片格式")
                    image.verify()
        except (UnidentifiedImageError, Image.DecompressionBombError,
                Image.DecompressionBombWarning, OSError, ValueError) as error:
            raise ValueError("头像图片内容无法识别") from error
        return status, media_type, body

    def avatar(self, session, chat_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        key = (name, str(chat_id))
        now = int(self.clock())
        cached = self._avatar_cache_get(key, now)
        if cached:
            _expires_at, status, content_type, payload = cached
            if isinstance(payload, bytes):
                return status, content_type, payload
            raise ChatServiceError("客户头像暂不可用", "AVATAR_UNAVAILABLE")
        self._avatar_slots.acquire()
        try:
            # Another request may have filled the cache while this one waited.
            cached = self._avatar_cache_get(key, int(self.clock()))
            if cached:
                _expires_at, status, content_type, payload = cached
                if isinstance(payload, bytes):
                    return status, content_type, payload
                raise ChatServiceError("客户头像暂不可用", "AVATAR_UNAVAILABLE")
            try:
                response = self._validate_avatar_response(
                    self.client.get_chat_picture(name, chat_id)
                )
            except Exception as error:
                self._avatar_cache_put(
                    key,
                    (
                        int(self.clock()) + AVATAR_NEGATIVE_TTL_SECONDS,
                        None,
                        None,
                        "AVATAR_UNAVAILABLE",
                    ),
                )
                if isinstance(error, ChatServiceError):
                    raise
                raise ChatServiceError("客户头像暂不可用", "AVATAR_UNAVAILABLE") from error
            status, content_type, body = response
            self._avatar_cache_put(
                key,
                (int(self.clock()) + AVATAR_TTL_SECONDS, status, content_type, body),
            )
            return response
        finally:
            self._avatar_slots.release()

    def _chat_key(self, session, chat_id):
        return chat_key_hmac(self.hmac_secret, _session_name(session), str(chat_id))

    def _incoming_message_key(self, session, chat_id, message_id):
        message_id = str(message_id)
        return self._chat_key(session, f"message\x00{_message_chat_id(message_id) or chat_id}\x00{message_id}")

    def _incoming_row(self, session, chat_id, message_id, timestamp, alternate=""):
        # WAHA can return the same serialized message ID through both the
        # phone-number chat and its linked-ID chat.
        message_id = str(message_id)
        source = _message_chat_id(message_id)
        if source and source != chat_id and {source.rpartition("@")[2], chat_id.rpartition("@")[2]} == {"c.us", "lid"}:
            chat_id, alternate = source, chat_id
        return (
            session,
            self._chat_key(session, chat_id),
            self._chat_key(session, alternate) if alternate and alternate != chat_id else None,
            self._incoming_message_key(session, chat_id, message_id),
            _nonnegative_int(timestamp, int(self.clock())),
        )

    @staticmethod
    def _insert_incoming(connection, rows):
        inserted = connection.executemany(
            "INSERT INTO chat_incoming_messages "
            "(session_name,chat_key_hmac,alternate_chat_key_hmac,message_key_hmac,message_timestamp) VALUES (?,?,?,?,?) "
            "ON CONFLICT(session_name,message_key_hmac) DO NOTHING",
            rows,
        ).rowcount
        # A message read through a linked ID keeps its read flag when WAHA
        # later supplies the phone-number alias.
        aliases = [(alternate, session, key, alternate) for session, _, alternate, key, _ in rows if alternate]
        if aliases:
            connection.executemany(
                "UPDATE chat_incoming_messages SET alternate_chat_key_hmac=? "
                "WHERE session_name=? AND message_key_hmac=? AND alternate_chat_key_hmac IS NULL AND chat_key_hmac<>?",
                aliases,
            )
        return inserted

    def record_incoming(self, session, chat_id, message_id, timestamp=None, alternate=""):
        """Persist a single inbound message for unread tracking."""
        if not chat_id or not message_id:
            return False
        row = self._incoming_row(_session_name(session), chat_id, message_id, timestamp, alternate)
        with closing(sqlite3.connect(self.database_path)) as connection, connection:
            inserted = self._insert_incoming(connection, [row])
        return bool(inserted)

    def session_unread_summary(self, session):
        name = _session_name(session)
        with closing(sqlite3.connect(self.database_path)) as connection:
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' "
                "AND name='chat_incoming_messages'"
            ).fetchone()
            if table is None:
                return {"unread_count": 0, "unread_chats": 0, "last_incoming_at": 0}
            row = connection.execute(
                "SELECT COUNT(*), COUNT(DISTINCT chat_key_hmac), "
                "COALESCE(MAX(message_timestamp), 0) "
                "FROM chat_incoming_messages "
                "WHERE session_name=? AND is_unread=1",
                (name,),
            ).fetchone()
        return {
            "unread_count": int(row[0] or 0),
            "unread_chats": int(row[1] or 0),
            "last_incoming_at": int(row[2] or 0),
        }

    def _sync_incoming(self, session):
        """Recover recent messages when a WAHA callback has been missed."""
        fetch = getattr(self.client, "get_recent_incoming", None)
        if not callable(fetch):
            return
        now = int(self.clock())
        with self._incoming_sync_lock:
            if session in self._incoming_sync_active or now < self._incoming_sync_next.get(session, 0):
                return
            self._incoming_sync_active.add(session)
            self._incoming_sync_next[session] = now + INCOMING_SYNC_INTERVAL
        try:
            with closing(sqlite3.connect(self.database_path)) as connection:
                row = connection.execute(
                    "SELECT synced_through FROM chat_incoming_sync WHERE session_name=?", (session,),
                ).fetchone()
                if row is None:
                    with connection:
                        connection.execute(
                            "INSERT OR IGNORE INTO chat_incoming_sync (session_name,synced_through) VALUES (?,?)",
                            (session, now),
                        )
                    return
            previous = min(row[0], now)
            since = max(0, previous - INCOMING_SYNC_LOOKBACK)
            until = min(now, previous + self._incoming_sync_window.get(session, now - previous))
            rows = []
            complete = False
            for offset in range(0, INCOMING_SYNC_PAGE_SIZE * INCOMING_SYNC_MAX_PAGES, INCOMING_SYNC_PAGE_SIZE):
                messages = fetch(session, since, until, INCOMING_SYNC_PAGE_SIZE, offset)
                if messages is None:
                    self._incoming_sync_next[session] = now + 300
                    return
                for message in messages:
                    chat_id, alternate = waha_message_chats(message)
                    message_id = _value_id(message.get("id") or message.get("messageId"))
                    stamp = _nonnegative_int(message.get("timestamp"))
                    if (chat_id and message_id and message.get("fromMe") is False
                            and not message.get("isGroupStatus") and since <= stamp <= until
                            and not chat_id.endswith(("@broadcast", "@newsletter"))):
                        rows.append(self._incoming_row(session, chat_id, message_id, stamp, alternate))
                if len(messages) < INCOMING_SYNC_PAGE_SIZE:
                    complete = True
                    break
            with closing(sqlite3.connect(self.database_path)) as connection, connection:
                if rows:
                    self._insert_incoming(connection, rows)
                if complete:
                    connection.execute(
                        "UPDATE chat_incoming_sync SET synced_through=? WHERE session_name=? AND synced_through=?",
                        (until, session, row[0]),
                    )
                    self._incoming_sync_window.pop(session, None)
                else:
                    # Keep the cursor on the last complete interval and reduce
                    # the next request window when many messages have built up.
                    self._incoming_sync_window[session] = max(1, (until - previous) // 2)
        except (OSError, RuntimeError, ValueError):
            # Overview and webhooks still work while the optional endpoint is unavailable.
            return
        finally:
            with self._incoming_sync_lock:
                self._incoming_sync_active.discard(session)

    def _incoming_overview(self, session, chat_ids, observed):
        keys = {self._chat_key(session, chat_id): chat_id for chat_id in chat_ids}
        if not keys:
            return {}
        with closing(sqlite3.connect(self.database_path)) as connection:
            if observed:
                message_keys = [row[3] for row in observed]
                placeholders = ",".join("?" for _ in message_keys)
                known = {key: alias for key, alias in connection.execute(
                    "SELECT message_key_hmac, alternate_chat_key_hmac FROM chat_incoming_messages "
                    f"WHERE session_name=? AND message_key_hmac IN ({placeholders})",
                    (session, *message_keys),
                )}
                missing = [row for row in observed if row[3] not in known or (row[2] and not known[row[3]])]
                with connection:
                    if missing:
                        self._insert_incoming(connection, missing)
            key_rows = ",".join("(?,?)" for _ in keys)
            rows = connection.execute(
                f"WITH chat_keys(session_name,chat_key_hmac) AS (VALUES {key_rows}) "
                "SELECT scope.chat_key_hmac, latest.message_key_hmac, latest.message_timestamp, "
                " (SELECT COUNT(*) FROM chat_incoming_messages message "
                "  WHERE message.session_name=scope.session_name "
                "    AND (message.chat_key_hmac=scope.chat_key_hmac OR message.alternate_chat_key_hmac=scope.chat_key_hmac) "
                "    AND message.is_unread=1), "
                " EXISTS (SELECT 1 FROM chat_incoming_messages message "
                "  WHERE message.session_name=scope.session_name "
                "    AND (message.chat_key_hmac=scope.chat_key_hmac OR message.alternate_chat_key_hmac=scope.chat_key_hmac) "
                "    AND message.is_unread=0) "
                "FROM chat_keys scope JOIN chat_incoming_messages latest ON latest.id=("
                " SELECT message.id FROM chat_incoming_messages message "
                " WHERE message.session_name=scope.session_name "
                " AND (message.chat_key_hmac=scope.chat_key_hmac OR message.alternate_chat_key_hmac=scope.chat_key_hmac) "
                " ORDER BY message.message_timestamp DESC, message.id DESC LIMIT 1)",
                tuple(value for key in keys for value in (session, key)),
            ).fetchall()
        return {
            keys[chat_key]: (message_key, timestamp, unread, was_read)
            for chat_key, message_key, timestamp, unread, was_read in rows
        }

    def _read_through(self, session, chat_id, visible_keys):
        if not visible_keys:
            return 0
        placeholders = ",".join("(?)" for _ in visible_keys)
        chat_key = self._chat_key(session, chat_id)
        with closing(sqlite3.connect(self.database_path)) as connection:
            row = connection.execute(
                f"WITH rendered(message_key_hmac) AS (VALUES {placeholders}), "
                "matched AS ("
                " SELECT MAX(id) AS last_id, MAX(message_timestamp) AS last_timestamp "
                " FROM chat_incoming_messages JOIN rendered USING (message_key_hmac) "
                " WHERE session_name=? AND (chat_key_hmac=? OR alternate_chat_key_hmac=?)"
                "), unseen AS ("
                " SELECT MIN(id) AS first_id FROM chat_incoming_messages, matched "
                " WHERE session_name=? AND (chat_key_hmac=? OR alternate_chat_key_hmac=?) AND is_unread=1 "
                "   AND id <= matched.last_id AND message_timestamp >= matched.last_timestamp "
                "   AND message_key_hmac NOT IN (SELECT message_key_hmac FROM rendered)"
                ") SELECT COALESCE(MIN(last_id, COALESCE(first_id-1,last_id)), 0) FROM matched, unseen",
                (*visible_keys, session, chat_key, chat_key, session, chat_key, chat_key),
            ).fetchone()
        return row[0]

    def mark_read(self, session, chat_ref, read_through):
        """Mark all messages through a cursor from an already loaded chat page."""
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        if type(read_through) is not int or not 0 <= read_through < 2**63:
            raise ValueError("已读位置无效")
        key = self._chat_key(name, chat_id)
        with closing(sqlite3.connect(self.database_path)) as connection, connection:
            if read_through:
                connection.execute(
                    "UPDATE chat_incoming_messages SET is_unread=0 "
                    "WHERE session_name=? AND (chat_key_hmac=? OR alternate_chat_key_hmac=?) AND is_unread=1 AND id<=?",
                    (name, key, key, read_through),
                )
            unread = connection.execute(
                "SELECT COUNT(*) FROM chat_incoming_messages "
                "WHERE session_name=? AND (chat_key_hmac=? OR alternate_chat_key_hmac=?) AND is_unread=1",
                (name, key, key),
            ).fetchone()[0]
        return {"session": name, "chat_ref": chat_ref, "unread_count": unread}

    def _encode_chat(self, session, chat_id):
        name = _session_name(session)
        value = str(chat_id)
        key = (name, value)
        now = int(self.clock())
        with self._reference_lock:
            cached = self._chat_reference_cache.get(key)
            if cached and cached[1] > now:
                return cached[0]
            token = self.codec.encode("chat", name, value, CHAT_REF_TTL)
            self._chat_reference_cache[key] = (token, now + CHAT_REF_TTL)
            if len(self._chat_reference_cache) > 10_000:
                self._chat_reference_cache = {
                    item_key: item for item_key, item in self._chat_reference_cache.items()
                    if item[1] > now
                }
            return token

    def _decode_chat(self, session, chat_ref):
        try:
            return self.codec.decode(chat_ref, "chat", _session_name(session))
        except SecureReferenceError as error:
            raise ChatAccessError("聊天引用无效或已过期") from error

    def _encode_message(self, session, chat_id, message_id):
        name = _session_name(session)
        chat_value = str(chat_id)
        message_value = str(message_id)
        key = (name, chat_value, message_value)
        now = int(self.clock())
        with self._reference_lock:
            cached = self._message_reference_cache.get(key)
            if cached and cached[1] > now:
                return cached[0]
            value = json.dumps(
                {"chat_id": chat_value, "message_id": message_value},
                ensure_ascii=False,
                separators=(",", ":"),
            )
            token = self.codec.encode("message", name, value, MESSAGE_REF_TTL)
            self._message_reference_cache[key] = (token, now + MESSAGE_REF_TTL)
            if len(self._message_reference_cache) > 50_000:
                self._message_reference_cache = {
                    item_key: item for item_key, item in self._message_reference_cache.items()
                    if item[1] > now
                }
            return token

    def _decode_message(self, session, message_ref):
        try:
            raw = self.codec.decode(message_ref, "message", _session_name(session))
            value = json.loads(raw)
        except (SecureReferenceError, ValueError, json.JSONDecodeError) as error:
            raise ChatAccessError("消息引用无效或已过期") from error
        if not isinstance(value, dict) or not value.get("chat_id") or not value.get("message_id"):
            raise ChatAccessError("消息引用内容无效")
        return str(value["chat_id"]), str(value["message_id"])

    def _takeover_state_by_id(self, session, chat_id):
        key = self._chat_key(session, chat_id)
        connection = sqlite3.connect(self.database_path)
        try:
            row = connection.execute(
                "SELECT state, paused_at, resumed_at, updated_at, last_manual_sent_at, auto_resume_at FROM chat_takeovers "
                "WHERE session_name = ? AND chat_key_hmac = ?",
                (_session_name(session), key),
            ).fetchone()
        finally:
            connection.close()
        if not row:
            return {"state": "AI_ELIGIBLE", "paused_at": None, "resumed_at": None,
                    "last_manual_sent_at": None, "auto_resume_at": None}
        return {
            "state": row[0],
            "paused_at": row[1],
            "resumed_at": row[2],
            "updated_at": row[3],
            "last_manual_sent_at": row[4],
            "auto_resume_at": row[5],
        }

    def chat_identity(self, session, chat_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        return {"chat_id": chat_id, "chat_key_hmac": self._chat_key(name, chat_id)}

    def history_for_id(self, session, chat_id, limit=20):
        name = _session_name(session)
        value = str(chat_id or "").strip()
        if not value:
            raise ChatAccessError("聊天编号无效")
        page_limit = max(1, min(int(limit), 20))
        raw_items = self.client.get_messages(name, value, page_limit, 0, None, download_media=False)
        items = []
        for raw in raw_items:
            message_id = _value_id(raw.get("id") or raw.get("messageId"))
            if not message_id:
                continue
            body = _limited_text(raw.get("body") or raw.get("text"), 100000)
            items.append({"timestamp": int(raw.get("timestamp") or 0),
                          "from_me": bool(raw.get("fromMe")), "body": body,
                          "caption": _limited_text(raw.get("caption") or (body if raw.get("hasMedia") else ""), 100000),
                          "message_id": message_id})
        items.sort(key=lambda item: (item["timestamp"], item["message_id"]))
        return items[-page_limit:]

    def marketing_candidates(self, session, now, idle_days, limit=200):
        """Return internal-only idle private chats with recent message history.

        The caller is the background marketing worker; this method intentionally
        returns raw chat ids only inside the service boundary. HTTP handlers use
        ``overview`` instead, which always returns encrypted references.
        """
        name = _session_name(session)
        try:
            current = int(now)
        except (TypeError, ValueError):
            current = int(self.clock())
        try:
            days = max(1, min(365, int(idle_days)))
        except (TypeError, ValueError):
            days = 7
        maximum = max(1, min(int(limit), 500))
        cutoff = current - days * 24 * 60 * 60
        candidates = []
        offset = 0
        while len(candidates) < maximum and offset < 1000:
            page_size = min(100, maximum - len(candidates))
            try:
                raw_items = self.client.get_chats(name, page_size, offset)
            except Exception:
                break
            if not isinstance(raw_items, list):
                break
            if not raw_items:
                break
            for raw in raw_items:
                if not isinstance(raw, dict):
                    continue
                chat_id = _value_id(raw.get("id") or raw.get("chatId")).strip()
                if not chat_id or chat_id.endswith("@g.us"):
                    continue
                try:
                    history = self.history_for_id(name, chat_id, 20)
                except Exception:
                    continue
                if not history:
                    continue
                inbound = [
                    int(item.get("timestamp") or 0)
                    for item in history
                    if isinstance(item, dict) and not bool(item.get("from_me"))
                ]
                outbound = [
                    int(item.get("timestamp") or 0)
                    for item in history
                    if isinstance(item, dict) and bool(item.get("from_me"))
                ]
                last_inbound = max(inbound or [0])
                last_outbound = max(outbound or [0])
                latest_activity = max(last_inbound, last_outbound)
                if last_inbound <= 0 or latest_activity <= 0 or latest_activity > cutoff:
                    continue
                chat_key = self._chat_key(name, chat_id)
                labels = []
                label_connection = None
                try:
                    label_connection = sqlite3.connect(self.database_path)
                    labels = [str(item[0]) for item in label_connection.execute(
                        "SELECT label FROM customer_labels WHERE session_name=? AND chat_key_hmac=? "
                        "UNION ALL SELECT label FROM customer_system_labels "
                        "WHERE session_name=? AND chat_key_hmac=? AND label<>?",
                        (name, chat_key, name, chat_key, RETIRED_SYSTEM_LABEL),
                    ).fetchall()]
                except sqlite3.Error:
                    labels = []
                finally:
                    try:
                        if label_connection is not None:
                            label_connection.close()
                    except Exception:
                        pass
                candidates.append({
                    "chat_id": chat_id,
                    "chat_key_hmac": chat_key,
                    "last_inbound_at": last_inbound,
                    "last_outbound_at": last_outbound,
                    "labels": labels,
                    "history": history,
                })
                if len(candidates) >= maximum:
                    break
            offset += len(raw_items)
            if len(raw_items) < page_size:
                break
        return candidates

    def is_marketing_opted_out(self, session, chat_id, history=None):
        """Return true for explicit opt-out labels or recent opt-out text."""
        name = _session_name(session)
        value = str(chat_id or "").strip()
        if not value:
            return True
        key = self._chat_key(name, value)
        connection = sqlite3.connect(self.database_path)
        try:
            rows = connection.execute(
                "SELECT label FROM customer_labels WHERE session_name=? AND chat_key_hmac=? "
                "UNION ALL SELECT label FROM customer_system_labels WHERE session_name=? AND chat_key_hmac=? AND label<>?",
                (name, key, name, key, RETIRED_SYSTEM_LABEL),
            ).fetchall()
        finally:
            connection.close()
        for (label,) in rows:
            normalized = unicodedata.normalize("NFKC", str(label or "")).strip()
            if MARKETING_OPT_OUT_RE.search(normalized):
                return True
        for item in list(history or []):
            if not isinstance(item, dict) or bool(item.get("from_me")):
                continue
            text = unicodedata.normalize(
                "NFKC", str(item.get("body") or item.get("caption") or "")
            ).strip()
            if MARKETING_OPT_OUT_RE.search(text):
                return True
        return False

    def has_inbound_since(self, session, chat_id, since_timestamp):
        name = _session_name(session); chat_id = str(chat_id)
        cutoff = int(since_timestamp or 0)
        connection = sqlite3.connect(self.database_path)
        try:
            row = connection.execute("SELECT last_incoming_at FROM conversation_activity WHERE session_name=? AND chat_id=?", (name, chat_id)).fetchone()
        finally:
            connection.close()
        if row and int(row[0]) > cutoff:
            return True
        offset = 0
        for _ in range(10):
            raw_items = self.client.get_messages(name, chat_id, 20, offset, None, download_media=False)
            if not raw_items:
                break
            found_older = False
            for raw in raw_items:
                timestamp = int(raw.get("timestamp") or 0)
                if timestamp <= cutoff:
                    found_older = True
                if timestamp > cutoff and not bool(raw.get("fromMe")):
                    return True
            if found_older or len(raw_items) < 20:
                break
            offset += len(raw_items)
        return False

    def marketing_stop_reason(self, session, chat_id, since_timestamp=0, history=None):
        """Return a redacted stop-condition code for campaign scheduling.

        This helper keeps takeover, opt-out and reply checks in the chat service,
        where raw chat identifiers are already available. Marketing tables only
        receive the caller's HMAC key.
        """
        name = _session_name(session)
        value = str(chat_id or "").strip()
        if not value or value.endswith("@g.us"):
            return "INVALID_CHAT"
        if self.is_human_takeover(name, value):
            return "HUMAN_TAKEOVER"
        if self.is_marketing_opted_out(name, value, history=history):
            return "OPT_OUT"
        try:
            cutoff = int(since_timestamp or 0)
        except (TypeError, ValueError):
            cutoff = 0
        if cutoff > 0 and self.has_inbound_since(name, value, cutoff):
            return "CUSTOMER_REPLIED"
        return ""

    def _note_for_id(self, session, chat_id):
        name = _session_name(session)
        key = self._chat_key(name, chat_id)
        connection = sqlite3.connect(self.database_path)
        try:
            row = connection.execute(
                "SELECT note, updated_at FROM chat_notes WHERE session_name = ? AND chat_key_hmac = ?",
                (name, key),
            ).fetchone()
        finally:
            connection.close()
        return {"note": row[0] if row else "", "updated_at": row[1] if row else None}

    def note(self, session, chat_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        return {"session": name, "chat_ref": chat_ref, **self._note_for_id(name, chat_id)}

    def save_note(self, session, chat_ref, note):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        try:
            value = validate_internal_chinese(note, 'note')
        except InternalLanguageError as error:
            raise ChatServiceError(str(error), 'NOTE_LANGUAGE_INVALID') from error
        key = self._chat_key(name, chat_id)
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        try:
            if value:
                connection.execute(
                    "INSERT INTO chat_notes(session_name, chat_key_hmac, note, updated_at) VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(session_name, chat_key_hmac) DO UPDATE SET note=excluded.note, updated_at=excluded.updated_at",
                    (name, key, value, now),
                )
            else:
                connection.execute(
                    "DELETE FROM chat_notes WHERE session_name = ? AND chat_key_hmac = ?",
                    (name, key),
                )
            connection.commit()
        finally:
            connection.close()
        return {"session": name, "chat_ref": chat_ref, "note": value, "updated_at": now}

    def save_auto_note(self, session, chat_id, note):
        """Insert an automatic note only when the chat has no existing note."""
        name = _session_name(session)
        value = _limited_text(note, 1000)
        if not value:
            current = self._note_for_id(name, chat_id)
            return {"session": name, "chat_id": str(chat_id), **current}
        key = self._chat_key(name, chat_id)
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "INSERT OR IGNORE INTO chat_notes(session_name, chat_key_hmac, note, updated_at) "
                "SELECT ?, ?, ?, ? WHERE NOT EXISTS ("
                "SELECT 1 FROM session_settings WHERE session_name=? AND key='auto_customer_note_enabled' AND value='0'"
                ")",
                (name, key, value, now, name),
            )
            connection.commit()
            row = connection.execute(
                "SELECT note, updated_at FROM chat_notes WHERE session_name = ? AND chat_key_hmac = ?",
                (name, key),
            ).fetchone()
        finally:
            connection.close()
        return {
            "session": name,
            "chat_id": str(chat_id),
            "note": row[0] if row else "",
            "updated_at": row[1] if row else None,
        }

    def is_human_takeover(self, session, chat_id):
        return self._takeover_state_by_id(session, chat_id)["state"] == "HUMAN_TAKEOVER"

    def pause(self, session, chat_id):
        with self.takeover_lock:
            result = self._pause(session, chat_id)
            if self.takeover_changed:
                self.takeover_changed(_session_name(session), chat_id)
            return result

    def _pause(self, session, chat_id):
        name = _session_name(session)
        now = int(self.clock())
        key = self._chat_key(name, chat_id)
        prior = self._takeover_state_by_id(name, chat_id)
        clear_manual = prior["state"] != "HUMAN_TAKEOVER"
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "INSERT INTO chat_takeovers(session_name, chat_key_hmac, state, paused_at, resumed_at, updated_at, last_manual_sent_at, auto_resume_at) "
                "VALUES (?, ?, 'HUMAN_TAKEOVER', ?, NULL, ?, NULL, ?) "
                "ON CONFLICT(session_name, chat_key_hmac) DO UPDATE SET "
                "state='HUMAN_TAKEOVER', paused_at=excluded.paused_at, resumed_at=NULL, updated_at=excluded.updated_at, "
                "auto_resume_at=excluded.auto_resume_at, last_manual_sent_at="
                + ("NULL" if clear_manual else "chat_takeovers.last_manual_sent_at"),
                (name, key, now, now, now + self._takeover_resume_delay_seconds(name)),
            )
            connection.commit()
        finally:
            connection.close()
        return self._takeover_state_by_id(name, chat_id)

    def takeover_state(self, session, chat_ref):
        chat_id = self._decode_chat(session, chat_ref)
        return self._takeover_state_by_id(session, chat_id)

    def takeover(self, session, chat_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        return self.pause(name, chat_id)

    def resume_ai(self, session, chat_ref):
        with self.takeover_lock:
            result = self._resume_ai(session, chat_ref)
            if self.takeover_changed:
                self.takeover_changed(_session_name(session), self._decode_chat(session, chat_ref))
            return result

    def _resume_ai(self, session, chat_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        key = self._chat_key(name, chat_id)
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "INSERT INTO chat_takeovers(session_name, chat_key_hmac, state, paused_at, resumed_at, updated_at, last_manual_sent_at, auto_resume_at) "
                "VALUES (?, ?, 'AI_ELIGIBLE', NULL, ?, ?, NULL, NULL) "
                "ON CONFLICT(session_name, chat_key_hmac) DO UPDATE SET "
                "state='AI_ELIGIBLE', resumed_at=excluded.resumed_at, updated_at=excluded.updated_at, auto_resume_at=NULL",
                (name, key, now, now),
            )
            connection.commit()
        finally:
            connection.close()
        return self._takeover_state_by_id(name, chat_id)

    def _overview_metadata(self, session, chat_ids):
        name = _session_name(session)
        unique_ids = [str(chat_id) for chat_id in dict.fromkeys(chat_ids) if str(chat_id)]
        if not unique_ids:
            return {}
        keys = {chat_id: self._chat_key(name, chat_id) for chat_id in unique_ids}
        placeholders = ",".join("?" for _ in keys)
        values = [keys[chat_id] for chat_id in unique_ids]
        metadata = {
            chat_id: {"key": key, "note": "", "labels": []}
            for chat_id, key in keys.items()
        }
        connection = sqlite3.connect(self.database_path)
        try:
            note_rows = connection.execute(
                "SELECT chat_key_hmac,note FROM chat_notes "
                f"WHERE session_name=? AND chat_key_hmac IN ({placeholders})",
                [name, *values],
            ).fetchall()
            by_key = {key: chat_id for chat_id, key in keys.items()}
            for chat_key, note in note_rows:
                chat_id = by_key.get(chat_key)
                if chat_id is not None:
                    metadata[chat_id]["note"] = _limited_text(note, 1000)
            label_rows = connection.execute(
                "SELECT id,chat_key_hmac,source,label FROM customer_labels "
                f"WHERE session_name=? AND chat_key_hmac IN ({placeholders}) "
                "ORDER BY CASE source WHEN 'MANUAL' THEN 0 ELSE 1 END, id",
                [name, *values],
            ).fetchall()
            for label_id, chat_key, source, label in label_rows:
                chat_id = by_key.get(chat_key)
                if chat_id is None:
                    continue
                metadata[chat_id]["labels"].append({
                    "id": int(label_id),
                    "source": "manual" if source == "MANUAL" else "ai",
                    "label": _limited_text(label, 100),
                })
            system_label_rows = connection.execute(
                "SELECT id,chat_key_hmac,label FROM customer_system_labels "
                f"WHERE session_name=? AND chat_key_hmac IN ({placeholders}) AND label<>? "
                "ORDER BY updated_at, id",
                [name, *values, RETIRED_SYSTEM_LABEL],
            ).fetchall()
            for label_id, chat_key, label in system_label_rows:
                chat_id = by_key.get(chat_key)
                if chat_id is None:
                    continue
                metadata[chat_id]["labels"].append({
                    "id": int(label_id),
                    "source": "system",
                    "label": _limited_text(label, 100),
                })
        finally:
            connection.close()
        return metadata

    def overview(self, session, limit=30, offset=0, search="", unread_only=False, auto_note=None):
        name = _session_name(session)
        page_limit = max(1, min(int(limit), 100))
        page_offset = max(0, int(offset))
        client_overview = getattr(self.client, "get_chats_overview", None)
        get_chats = client_overview if callable(client_overview) else self.client.get_chats
        raw_items = get_chats(name, page_limit, page_offset)
        self._sync_incoming(name)
        needle = str(search or "").strip().casefold()
        chats = []
        observed = []
        for raw in raw_items:
            if not isinstance(raw, dict):
                continue
            chat_id = waha_chat_id(raw.get("id") or raw.get("chatId"))
            if not chat_id:
                continue
            details = raw.get("_chat") if isinstance(raw.get("_chat"), dict) else raw
            last = raw.get("lastMessage") if isinstance(raw.get("lastMessage"), dict) else {}
            message_id = _value_id(last.get("id") or last.get("messageId"))
            if (message_id and last.get("fromMe") is False and not last.get("isGroupStatus")
                    and not chat_id.endswith(("@broadcast", "@newsletter"))):
                source, alternate = waha_message_chats(last)
                related = alternate if source == chat_id else source
                if {chat_id.rpartition("@")[2], related.rpartition("@")[2]} != {"c.us", "lid"}:
                    related = ""
                observed.append(self._incoming_row(name, chat_id, message_id, last.get("timestamp"), related))
            chats.append((chat_id, raw, details, last))
        chat_ids = [chat_id for chat_id, _, _, _ in chats]
        metadata = self._overview_metadata(name, chat_ids)
        incoming = self._incoming_overview(name, chat_ids, observed)
        items = []
        for chat_id, raw, details, last in chats:
            contact_name = _limited_text(
                raw.get("name") or raw.get("title") or raw.get("pushName") or chat_id.split("@", 1)[0],
                120,
            )
            display_id = chat_id.split("@", 1)[0]
            last_text = _limited_text(
                last.get("body") or last.get("text") or last.get("caption") or raw.get("lastMessageText")
                or ("[媒体消息]" if last.get("hasMedia") else ""),
                300,
            )
            message_key, message_timestamp, unread, was_read = incoming.get(chat_id, ("", 0, 0, False))
            if not was_read:
                unread = max(unread, _nonnegative_int(details.get("unreadCount", details.get("unread"))))
            timestamp = max(message_timestamp, _nonnegative_int(
                last.get("timestamp") or details.get("conversationTimestamp")
                or raw.get("messageTimestamp") or raw.get("timestamp")
            ))
            chat_metadata = metadata[chat_id]
            note = chat_metadata["note"]
            if not note and callable(auto_note):
                note = auto_note(name, chat_id, raw) or ""
            if unread_only and unread == 0:
                continue
            if needle and needle not in f"{contact_name} {display_id} {last_text} {note}".casefold():
                continue
            state = self._takeover_state_by_id(name, chat_id)
            chat_ref = self._encode_chat(name, chat_id)
            labels = chat_metadata.get("labels", [])
            visible_labels = labels[:4]
            items.append({
                "chat_ref": chat_ref,
                "name": contact_name,
                "avatar_url": (
                    f"/api/chat/sessions/{quote(name, safe='')}/avatar?"
                    + urlencode({"chat_ref": chat_ref})
                ),
                "note": note,
                "labels": visible_labels,
                "label_overflow": max(0, len(labels) - len(visible_labels)),
                "display_id": display_id,
                "is_group": chat_id.endswith("@g.us"),
                "unread_count": unread,
                "last_incoming_ref": message_key,
                "last_incoming_timestamp": message_timestamp,
                "timestamp": timestamp,
                "last_message": last_text,
                "takeover_state": state["state"],
            })
        return {
            "session": name,
            "items": items,
            "limit": page_limit,
            "offset": page_offset,
            "next_offset": page_offset + len(raw_items),
            "has_more": len(raw_items) >= page_limit,
        }

    def messages(self, session, chat_ref, limit=50, offset=0, before=None):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        page_limit = max(1, min(int(limit), 100))
        page_offset = max(0, int(offset))
        raw_items = self.client.get_messages(
            name, chat_id, page_limit, page_offset, before, download_media=False
        )
        items = []
        visible_incoming = set()
        for raw in raw_items:
            message_id = _value_id(raw.get("id") or raw.get("messageId"))
            if not message_id:
                continue
            media = raw.get("media") if isinstance(raw.get("media"), dict) else {}
            body = _limited_text(raw.get("body") or raw.get("text"), 100000)
            caption = _limited_text(raw.get("caption") or (body if raw.get("hasMedia") else ""), 100000)
            has_media = bool(raw.get("hasMedia") or media)
            if not body and not caption and not has_media:
                continue
            if not raw.get("fromMe") and not raw.get("isGroupStatus"):
                visible_incoming.add(self._incoming_message_key(name, chat_id, message_id))
            items.append({
                "message_ref": self._encode_message(name, chat_id, message_id),
                "timestamp": int(raw.get("timestamp") or 0),
                "from_me": bool(raw.get("fromMe")),
                "body": body,
                "caption": caption,
                "has_media": has_media,
                "media_type": _limited_text(media.get("mimetype") or raw.get("type"), 80),
                "filename": _limited_text(media.get("filename"), 255),
                "ack": raw.get("ack"),
                "ack_name": _limited_text(raw.get("ackName"), 40),
            })
        items.sort(key=lambda item: (item["timestamp"], item["message_ref"]))
        return {
            "session": name,
            "chat_ref": chat_ref,
            "items": items,
            "limit": page_limit,
            "offset": page_offset,
            "next_offset": page_offset + len(raw_items),
            "has_more": len(raw_items) >= page_limit,
            "read_through": self._read_through(name, chat_id, visible_incoming)
            if page_offset == 0 and before is None else 0,
            "takeover": self._takeover_state_by_id(name, chat_id),
        }

    def media(self, session, chat_ref, message_ref):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        message_chat, message_id = self._decode_message(name, message_ref)
        if not __import__("hmac").compare_digest(chat_id, message_chat):
            raise ChatAccessError("消息不属于当前聊天")
        message = self.client.get_message(name, chat_id, message_id, download_media=True)
        media = message.get("media") if isinstance(message, dict) and isinstance(message.get("media"), dict) else {}
        media_url = media.get("url") or (message.get("mediaUrl") if isinstance(message, dict) else None)
        if not media_url:
            raise ChatAccessError("消息没有可读取的媒体")
        status, content_type, body = self.client.get_media_bytes(media_url)
        if len(body) > MAX_MEDIA_PROXY_BYTES:
            raise ImageValidationError("媒体文件超过面板读取限制")
        if not str(content_type).lower().startswith("image/"):
            raise ImageValidationError("当前媒体不是可显示图片")
        return status, content_type, body

    def image_for_ai(self, session, chat_ref, message_ref):
        """Read and validate one image message for a server-side AI request."""
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        message_chat, message_id = self._decode_message(name, message_ref)
        if not __import__("hmac").compare_digest(chat_id, message_chat):
            raise ChatAccessError("消息不属于当前聊天")
        message = self.client.get_message(name, chat_id, message_id, download_media=True)
        media = message.get("media") if isinstance(message, dict) and isinstance(message.get("media"), dict) else {}
        media_url = media.get("url") or (message.get("mediaUrl") if isinstance(message, dict) else None)
        if not media_url:
            raise ChatAccessError("消息没有可读取的媒体")
        _status, content_type, body = self.client.get_media_bytes(media_url)
        declared_type = str(content_type or media.get("mimetype") or "").lower().split(";", 1)[0].strip()
        extensions = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
        if declared_type not in extensions:
            raise ImageValidationError("当前媒体不是受支持的图片")
        filename = "ai-image" + extensions[declared_type]
        _safe_name, normalized_type = self._validated_image(filename, declared_type, body)
        return {"filename": filename, "mime_type": normalized_type, "data": body}

    @staticmethod
    def _request_id(value):
        try:
            parsed = uuid.UUID(str(value or ""))
        except (ValueError, AttributeError) as error:
            raise ChatSendError("发送请求编号无效", "FAILED", "INVALID_REQUEST_ID") from error
        return str(parsed)

    @staticmethod
    def _automated_request_id(value):
        """Accept UUIDs and legacy stable automation keys safely.

        Browser initiated sends still require UUIDs. Follow-up tasks created by
        older releases used stable names for some automated follow-ups;
        those keys are already protected by the automated-send ledger and must
        remain reusable after an upgrade.
        """
        request_id = str(value or "").strip()
        if (
            not request_id
            or len(request_id) > 200
            or any(ord(char) < 32 or ord(char) == 127 for char in request_id)
        ):
            raise ChatSendError("发送请求编号无效", "FAILED", "INVALID_REQUEST_ID")
        try:
            return str(uuid.UUID(request_id))
        except (ValueError, AttributeError):
            return request_id

    @staticmethod
    def _payload_hash(kind, *values):
        digest = hashlib.sha256()
        digest.update(str(kind).encode("utf-8"))
        for value in values:
            digest.update(b"\x00")
            digest.update(value if isinstance(value, bytes) else str(value).encode("utf-8"))
        return digest.hexdigest()

    def _begin_send(self, session, chat_id, request_id, kind, payload_hash):
        with self.takeover_lock:
            result = self._begin_send_locked(session, chat_id, request_id, kind, payload_hash)
            if result is None and self.takeover_changed:
                self.takeover_changed(_session_name(session), chat_id)
            return result

    def _begin_send_locked(self, session, chat_id, request_id, kind, payload_hash):
        name = _session_name(session)
        chat_key = self._chat_key(name, chat_id)
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT * FROM manual_send_requests WHERE client_request_id = ?", (request_id,)
            ).fetchone()
            if existing:
                if (
                    existing["session_name"] != name
                    or existing["chat_key_hmac"] != chat_key
                    or existing["kind"] != kind
                    or existing["payload_hash"] != payload_hash
                ):
                    raise SendConflictError("发送请求编号已用于其他内容")
                connection.commit()
                return dict(existing)
            connection.execute(
                "INSERT INTO chat_takeovers(session_name, chat_key_hmac, state, paused_at, resumed_at, updated_at) "
                "VALUES (?, ?, 'HUMAN_TAKEOVER', ?, NULL, ?) "
                "ON CONFLICT(session_name, chat_key_hmac) DO UPDATE SET "
                "state='HUMAN_TAKEOVER', paused_at=excluded.paused_at, resumed_at=NULL, updated_at=excluded.updated_at",
                (name, chat_key, now, now),
            )
            connection.execute(
                "INSERT INTO manual_send_requests(client_request_id, session_name, chat_key_hmac, kind, "
                "payload_hash, state, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'PENDING', ?, ?)",
                (request_id, name, chat_key, kind, payload_hash, now, now),
            )
            connection.commit()
            return None
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _finish_send(self, request_id, state, message_id=None, error_code=None, session=None, chat_id=None):
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "UPDATE manual_send_requests SET state = ?, waha_message_id = ?, error_code = ?, updated_at = ? "
                "WHERE client_request_id = ?",
                (state, message_id, error_code, now, request_id),
            )
            if state == "SENT" and session is not None and chat_id is not None:
                key = self._chat_key(session, chat_id)
                connection.execute(
                    "UPDATE chat_takeovers SET last_manual_sent_at=?, auto_resume_at=?, updated_at=? "
                    "WHERE session_name=? AND chat_key_hmac=?",
                    (now, now + self._takeover_resume_delay_seconds(session), now, _session_name(session), key),
                )
            connection.commit()
        finally:
            connection.close()

    def _stored_send_result(self, row, session, chat_id):
        result = {
            "request_id": row["client_request_id"],
            "state": row["state"],
            "kind": row["kind"],
        }
        if row.get("error_code"):
            result["error_code"] = row["error_code"]
        if row.get("waha_message_id"):
            result["message_ref"] = self._encode_message(session, chat_id, row["waha_message_id"])
        return result

    @staticmethod
    def _error_state(error):
        if isinstance(error, (TimeoutError, ConnectionError, OSError)) or getattr(error, "status", None) == 0:
            return "UNKNOWN", "WAHA_SEND_UNKNOWN"
        return "FAILED", "WAHA_SEND_FAILED"

    def send_text(self, session, chat_ref, text, client_request_id):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        message = str(text or "").strip()
        if not message:
            raise ChatSendError("请输入要发送的文字", "FAILED", "EMPTY_TEXT")
        if len(message) > 65535:
            raise ChatSendError("文字消息过长", "FAILED", "TEXT_TOO_LONG")
        request_id = self._request_id(client_request_id)
        payload_hash = self._payload_hash("text", message)
        existing = self._begin_send(name, chat_id, request_id, "text", payload_hash)
        if existing:
            return self._stored_send_result(existing, name, chat_id)
        try:
            response = self.client.send_text(name, chat_id, message)
            message_id = _value_id(response.get("id") if isinstance(response, dict) else response)
            self._finish_send(request_id, "SENT", message_id or None, session=name, chat_id=chat_id)
            self._notify_outbound(name, chat_id, message_id, message, request_id, origin="manual")
            result = {"request_id": request_id, "state": "SENT", "kind": "text"}
            if message_id:
                result["message_ref"] = self._encode_message(name, chat_id, message_id)
            return result
        except Exception as error:
            state, code = self._error_state(error)
            self._finish_send(request_id, state, error_code=code)
            raise ChatSendError("文字消息发送失败，请先刷新聊天记录确认状态", state, code) from error

    def send_automated_text(self, session, chat_id, text, client_request_id):
        name = _session_name(session)
        chat_id = str(chat_id or "").strip()
        if not chat_id:
            raise ChatAccessError("聊天编号无效")
        message = str(text or "").strip()
        if not message:
            raise ChatSendError("请输入要发送的文字", "FAILED", "EMPTY_TEXT")
        if len(message) > 65535:
            raise ChatSendError("文字消息过长", "FAILED", "TEXT_TOO_LONG")
        request_id = self._automated_request_id(client_request_id)
        payload_hash = self._payload_hash("automated_text", message)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM automated_send_requests WHERE client_request_id=?", (request_id,)
            ).fetchone()
            if row:
                if (row["session_name"], row["chat_id"], row["payload_hash"]) != (name, chat_id, payload_hash):
                    raise SendConflictError("发送请求编号已用于其他内容")
                connection.commit()
                if row["state"] == "SENT":
                    result = {"request_id": request_id, "state": "SENT", "kind": "text"}
                    if row["waha_message_id"]:
                        result["message_ref"] = self._encode_message(name, chat_id, row["waha_message_id"])
                    return result
                state = "UNKNOWN" if row["state"] == "PENDING" else row["state"]
                raise ChatSendError("文字消息发送失败，请先刷新聊天记录确认状态", state, row["error_code"] or "WAHA_SEND_UNKNOWN")
            connection.execute(
                "INSERT INTO automated_send_requests(client_request_id,session_name,chat_id,payload_hash,state,waha_message_id,error_code,updated_at) VALUES (?,?,?,?,?,?,?,?)",
                (request_id, name, chat_id, payload_hash, "PENDING", None, None, int(self.clock())),
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally: connection.close()
        try:
            response = self.client.send_text(name, chat_id, message)
            message_id = _value_id(response.get("id") if isinstance(response, dict) else response)
            result = {"request_id": request_id, "state": "SENT", "kind": "text"}
            if message_id:
                result["message_ref"] = self._encode_message(name, chat_id, message_id)
            connection = sqlite3.connect(self.database_path)
            try:
                connection.execute("UPDATE automated_send_requests SET state='SENT',waha_message_id=?,updated_at=? WHERE client_request_id=?", (message_id or None,int(self.clock()),request_id)); connection.commit()
            finally: connection.close()
            self._notify_outbound(name, chat_id, message_id, message, request_id, origin="automation")
            return result
        except Exception as error:
            state, code = self._error_state(error)
            connection = sqlite3.connect(self.database_path)
            try:
                connection.execute("UPDATE automated_send_requests SET state=?,error_code=?,updated_at=? WHERE client_request_id=?", (state,code,int(self.clock()),request_id)); connection.commit()
            finally: connection.close()
            raise ChatSendError("文字消息发送失败，请先刷新聊天记录确认状态", state, code) from error

    def send_automated_image(
        self,
        session,
        chat_id,
        filename,
        declared_type,
        data,
        caption,
        client_request_id,
        origin="product_image",
    ):
        """Send a validated image without changing human-takeover state.

        Product-image orchestration owns its product-specific ledger.  This
        method only uses the existing generic automated-send ledger to make a
        WAHA request safe against repeated calls while the request is in
        flight or after a terminal result.
        """
        name = _session_name(session)
        chat_id = str(chat_id or "").strip()
        if not chat_id:
            raise ChatAccessError("聊天编号无效")
        safe_name, mimetype = self._validated_image(filename, declared_type, data)
        safe_caption = str(caption or "").strip()
        if len(safe_caption) > 4096:
            raise ImageValidationError("图片说明文字过长")
        request_id = self._request_id(client_request_id)
        payload_hash = self._payload_hash("automated_image", safe_name, mimetype, data, safe_caption)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT * FROM automated_send_requests WHERE client_request_id=?", (request_id,)
            ).fetchone()
            if row:
                if (row["session_name"], row["chat_id"], row["payload_hash"]) != (
                    name,
                    chat_id,
                    payload_hash,
                ):
                    raise SendConflictError("发送请求编号已用于其他内容")
                connection.commit()
                if row["state"] == "SENT":
                    result = {"request_id": request_id, "state": "SENT", "kind": "image"}
                    if row["waha_message_id"]:
                        result["message_ref"] = self._encode_message(
                            name, chat_id, row["waha_message_id"]
                        )
                    return result
                state = "UNKNOWN" if row["state"] == "PENDING" else row["state"]
                raise ChatSendError(
                    "图片发送失败，请先刷新聊天记录确认状态",
                    state,
                    row["error_code"] or "WAHA_SEND_UNKNOWN",
                )
            connection.execute(
                "INSERT INTO automated_send_requests(client_request_id,session_name,chat_id,payload_hash,state,waha_message_id,error_code,updated_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (request_id, name, chat_id, payload_hash, "PENDING", None, None, int(self.clock())),
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        try:
            encoded = base64.b64encode(data).decode("ascii")
            response = self.client.send_image(name, chat_id, safe_name, mimetype, encoded, safe_caption)
            message_id = _value_id(response.get("id") if isinstance(response, dict) else response)
            connection = sqlite3.connect(self.database_path)
            try:
                connection.execute(
                    "UPDATE automated_send_requests SET state='SENT',waha_message_id=?,updated_at=? WHERE client_request_id=?",
                    (message_id or None, int(self.clock()), request_id),
                )
                connection.commit()
            finally:
                connection.close()
            self._notify_outbound(
                name,
                chat_id,
                message_id,
                format_media_context(
                    "outbound",
                    "image",
                    filename=safe_name,
                    mime=mimetype,
                    caption=safe_caption,
                ),
                request_id,
                origin=origin,
            )
            result = {"request_id": request_id, "state": "SENT", "kind": "image"}
            if message_id:
                result["message_ref"] = self._encode_message(name, chat_id, message_id)
            return result
        except Exception as error:
            state, code = self._error_state(error)
            connection = sqlite3.connect(self.database_path)
            try:
                connection.execute(
                    "UPDATE automated_send_requests SET state=?,error_code=?,updated_at=? WHERE client_request_id=?",
                    (state, code, int(self.clock()), request_id),
                )
                connection.commit()
            finally:
                connection.close()
            raise ChatSendError("图片发送失败，请先刷新聊天记录确认状态", state, code) from error

    @staticmethod
    def _label_value(value):
        value = re.sub(r"[\x00-\x1f\x7f]", "", str(value or "")).strip()
        if not value or len(value) > 100:
            raise ChatServiceError("标签长度必须为 1-100 个字符", "INVALID_LABEL")
        return value

    def add_system_label_by_chat_id(self, session, chat_id, label):
        name = _session_name(session)
        value = str(chat_id or "").strip()
        if not value:
            raise ChatServiceError("聊天编号无效", "INVALID_CHAT_ID")
        label_value = self._label_value(label)
        key = self._chat_key(name, value)
        now = int(self.clock())
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "INSERT OR IGNORE INTO customer_system_labels "
                "(session_name,chat_key_hmac,label,created_at,updated_at) VALUES (?,?,?,?,?)",
                (name, key, label_value, now, now),
            )
            connection.commit()
        finally:
            connection.close()

    def customer_labels(self, session, chat_ref):
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        connection = sqlite3.connect(self.database_path)
        try:
            rows = connection.execute("SELECT source,label FROM customer_labels WHERE session_name=? AND chat_key_hmac=? ORDER BY id", (name, key)).fetchall()
            system_rows = connection.execute(
                "SELECT label FROM customer_system_labels "
                "WHERE session_name=? AND chat_key_hmac=? AND label<>? ORDER BY updated_at,id",
                (name, key, RETIRED_SYSTEM_LABEL),
            ).fetchall()
        finally: connection.close()
        result = {"manual": [], "ai": [], "system": []}
        for source, label in rows: result["manual" if source == "MANUAL" else "ai"].append(label)
        result["system"] = [label for (label,) in system_rows]
        return result

    def customer_label_records(self, session, chat_ref):
        """Return labels with stable numeric IDs for HTTP resource identity."""
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        connection = sqlite3.connect(self.database_path)
        try:
            rows = connection.execute(
                "SELECT id,source,label FROM customer_labels "
                "WHERE session_name=? AND chat_key_hmac=? ORDER BY id",
                (name, key),
            ).fetchall()
            system_rows = connection.execute(
                "SELECT id,label FROM customer_system_labels "
                "WHERE session_name=? AND chat_key_hmac=? AND label<>? ORDER BY updated_at,id",
                (name, key, RETIRED_SYSTEM_LABEL),
            ).fetchall()
        finally:
            connection.close()
        result = {"manual": [], "ai": [], "system": []}
        for label_id, source, label in rows:
            result["manual" if source == "MANUAL" else "ai"].append(
                {"id": int(label_id), "label": label}
            )
        result["system"] = [{"id": int(label_id), "label": label} for label_id, label in system_rows]
        return result

    def add_manual_label(self, session, chat_ref, label, source="MANUAL"):
        if str(source or "").upper() != "MANUAL":
            raise ChatServiceError("只能修改人工标签", "INVALID_LABEL_SOURCE")
        return self._label_mutation(session, chat_ref, label, "add")

    def update_manual_label(self, session, chat_ref, old_label, new_label=None, source="MANUAL"):
        if str(source or "").upper() != "MANUAL":
            raise ChatServiceError("只能修改人工标签", "INVALID_LABEL_SOURCE")
        return self._label_mutation(session, chat_ref, new_label, "update", old_label)

    def delete_manual_label(self, session, chat_ref, label, source="MANUAL"):
        if str(source or "").upper() != "MANUAL":
            raise ChatServiceError("只能修改人工标签", "INVALID_LABEL_SOURCE")
        return self._label_mutation(session, chat_ref, label, "delete")

    @staticmethod
    def _label_id(value):
        try:
            label_id = int(str(value).strip())
        except (TypeError, ValueError) as error:
            raise ChatServiceError("标签编号无效", "INVALID_LABEL_ID") from error
        if label_id <= 0:
            raise ChatServiceError("标签编号无效", "INVALID_LABEL_ID")
        return label_id

    def update_manual_label_by_id(self, session, chat_ref, label_id, new_label, source="MANUAL"):
        if str(source or "").upper() != "MANUAL":
            raise ChatServiceError("只能修改人工标签", "INVALID_LABEL_SOURCE")
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        value = self._label_value(new_label)
        label_id = self._label_id(label_id)
        connection = sqlite3.connect(self.database_path); now = int(self.clock())
        try:
            changed = connection.execute(
                "UPDATE customer_labels SET label=?,updated_at=? WHERE id=? AND session_name=? "
                "AND chat_key_hmac=? AND source='MANUAL'",
                (value, now, label_id, name, key),
            ).rowcount
            if not changed:
                raise ChatServiceError("标签不存在", "LABEL_NOT_FOUND")
            connection.commit()
        finally:
            connection.close()
        return self.customer_label_records(name, chat_ref)

    def delete_manual_label_by_id(self, session, chat_ref, label_id, source="MANUAL"):
        if str(source or "").upper() != "MANUAL":
            raise ChatServiceError("只能修改人工标签", "INVALID_LABEL_SOURCE")
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        label_id = self._label_id(label_id)
        connection = sqlite3.connect(self.database_path)
        try:
            changed = connection.execute(
                "DELETE FROM customer_labels WHERE id=? AND session_name=? AND chat_key_hmac=? "
                "AND source='MANUAL'",
                (label_id, name, key),
            ).rowcount
            if not changed:
                raise ChatServiceError("标签不存在", "LABEL_NOT_FOUND")
            connection.commit()
        finally:
            connection.close()
        return self.customer_label_records(name, chat_ref)

    def _label_mutation(self, session, chat_ref, label, action, old_label=None):
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        value = self._label_value(label)
        connection = sqlite3.connect(self.database_path); now = int(self.clock())
        try:
            if action == "add":
                connection.execute("INSERT OR IGNORE INTO customer_labels(session_name,chat_key_hmac,source,label,created_at,updated_at) VALUES (?,?, 'MANUAL',?,?,?)", (name,key,value,now,now))
            elif action == "delete":
                connection.execute("DELETE FROM customer_labels WHERE session_name=? AND chat_key_hmac=? AND source='MANUAL' AND label=?", (name,key,value))
            else:
                old = self._label_value(old_label)
                connection.execute("UPDATE customer_labels SET label=?,updated_at=? WHERE session_name=? AND chat_key_hmac=? AND source='MANUAL' AND label=?", (value,now,name,key,old))
            connection.commit()
        finally: connection.close()
        return self.customer_labels(name, chat_ref)

    def _summary_ciphertext(self, summary):
        cipher = getattr(self.codec, "cipher", None)
        if cipher is None or not hasattr(cipher, "encrypt_json"):
            raise ChatServiceError("摘要加密服务不可用", "SUMMARY_ENCRYPTION_UNAVAILABLE")
        return cipher.encrypt_json(summary)

    def _summary_plaintext(self, value):
        cipher = getattr(self.codec, "cipher", None)
        if cipher is None or not hasattr(cipher, "decrypt_json"):
            raise ChatServiceError("摘要加密服务不可用", "SUMMARY_ENCRYPTION_UNAVAILABLE")
        return cipher.decrypt_json(value)

    def current_summary(self, session, chat_ref):
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id)
        connection = sqlite3.connect(self.database_path)
        try: row = connection.execute("SELECT summary_ciphertext,updated_at FROM conversation_summaries WHERE session_name=? AND chat_key_hmac=?", (name,key)).fetchone()
        finally: connection.close()
        if not row:
            return None
        summary = self._summary_plaintext(row[0])
        if not isinstance(summary, dict):
            raise ChatServiceError("摘要格式无效", "INVALID_SUMMARY")
        result = dict(summary)
        result["updated_at"] = int(row[1])
        return result

    def save_summary_and_ai_labels(self, session, chat_ref, summary, ai_labels):
        if not isinstance(summary, dict): raise ChatServiceError("摘要格式无效", "INVALID_SUMMARY")
        if ai_labels is not None and (not isinstance(ai_labels,(list,tuple)) or len(ai_labels)>10):
            raise ChatServiceError('AI 标签必须为 0 至 10 个中文标签', 'INVALID_AI_LABELS')
        try:
            summary = {key: validate_internal_chinese(value, 'summary') if key in {
                'summary','customer_need','intent','confirmed_items','unresolved_items','next_action'
            } else value for key,value in summary.items()}
            ai_labels = [validate_internal_chinese(value, 'label') for value in (ai_labels or [])]
        except InternalLanguageError as error:
            raise ChatServiceError(str(error), 'SUMMARY_LANGUAGE_INVALID') from error
        name = _session_name(session); chat_id = self._decode_chat(name, chat_ref); key = self._chat_key(name, chat_id); now = int(self.clock())
        labels = [self._label_value(item) for item in (ai_labels or [])]
        encrypted = self._summary_ciphertext(summary)
        fingerprint = hashlib.sha256(json.dumps(summary, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute("BEGIN")
            connection.execute("INSERT INTO conversation_summaries(session_name,chat_key_hmac,summary_ciphertext,message_fingerprint,model_fingerprint,created_at,updated_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(session_name,chat_key_hmac) DO UPDATE SET summary_ciphertext=excluded.summary_ciphertext,message_fingerprint=excluded.message_fingerprint,updated_at=excluded.updated_at", (name,key,encrypted,fingerprint,"",now,now))
            connection.execute("DELETE FROM customer_labels WHERE session_name=? AND chat_key_hmac=? AND source='AI'", (name,key))
            connection.executemany("INSERT OR IGNORE INTO customer_labels(session_name,chat_key_hmac,source,label,created_at,updated_at) VALUES (?,?, 'AI',?,?,?)", [(name,key,label,now,now) for label in labels])
            connection.commit()
        except Exception:
            connection.rollback(); raise
        finally: connection.close()
        return self.current_summary(name, chat_ref)

    @staticmethod
    def _validated_image(filename, declared_type, data):
        if not isinstance(data, bytes) or not data:
            raise ImageValidationError("请选择图片文件")
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageValidationError("图片不能超过 10MB", "IMAGE_TOO_LARGE")
        original_name = str(filename or "").replace("\x00", "")
        safe_name = Path(original_name).name
        if not safe_name or safe_name != original_name or len(safe_name) > 255:
            raise ImageValidationError("图片文件名无效")
        extension = Path(safe_name).suffix.lower()
        supplied_type = str(declared_type or "").lower().strip()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as image:
                    image_format = str(image.format or "").upper()
                    width, height = image.size
                    if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                        raise ImageValidationError("图片像素尺寸超过限制", "IMAGE_DIMENSIONS_TOO_LARGE")
                    image.verify()
        except ImageValidationError:
            raise
        except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning,
                OSError, ValueError) as error:
            raise ImageValidationError("图片内容无法识别") from error
        expected = IMAGE_TYPES.get(image_format)
        if not expected or supplied_type != expected[0] or extension not in expected[1]:
            raise ImageValidationError("图片格式、扩展名与文件内容不一致")
        return safe_name, expected[0]

    def send_image(self, session, chat_ref, filename, declared_type, data, caption,
                   client_request_id):
        name = _session_name(session)
        chat_id = self._decode_chat(name, chat_ref)
        safe_name, mimetype = self._validated_image(filename, declared_type, data)
        safe_caption = str(caption or "").strip()
        if len(safe_caption) > 4096:
            raise ImageValidationError("图片说明文字过长")
        request_id = self._request_id(client_request_id)
        payload_hash = self._payload_hash("image", data, safe_caption)
        existing = self._begin_send(name, chat_id, request_id, "image", payload_hash)
        if existing:
            return self._stored_send_result(existing, name, chat_id)
        encoded = base64.b64encode(data).decode("ascii")
        try:
            response = self.client.send_image(
                name, chat_id, safe_name, mimetype, encoded, safe_caption
            )
            message_id = _value_id(response.get("id") if isinstance(response, dict) else response)
            self._finish_send(request_id, "SENT", message_id or None, session=name, chat_id=chat_id)
            self._notify_outbound(
                name,
                chat_id,
                message_id,
                format_media_context(
                    "outbound",
                    "image",
                    filename=safe_name,
                    mime=mimetype,
                    caption=safe_caption,
                ),
                request_id,
                origin="manual",
            )
            result = {"request_id": request_id, "state": "SENT", "kind": "image"}
            if message_id:
                result["message_ref"] = self._encode_message(name, chat_id, message_id)
            return result
        except Exception as error:
            state, code = self._error_state(error)
            self._finish_send(request_id, state, error_code=code)
            raise ChatSendError("图片发送失败，请先刷新聊天记录确认状态", state, code) from error
