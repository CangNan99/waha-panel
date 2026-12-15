"""Keep credentials from the retired integration out of AI and translation requests."""
import hashlib
import hmac
import re
import sqlite3
import threading
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, quote_plus


_PROVIDER = "activationpanel"
_ACCOUNT_TABLES = ("iptv_trials", "iptv_manual_cards")
_PROVIDER_TABLE = "iptv_provider_settings"
_CREDENTIAL_LINK = re.compile(r"https?://[^\s<>]*[?&](?:username|password)=[^\s<>]*", re.I)
_CREDENTIAL_MARKER = re.compile(r"username=|password=|\bPassword\s*:|密码\s*[:：]", re.I)
_HIDDEN = "[历史卡密已隐藏]"


class IptvCredentialError(RuntimeError):
    """Historical credentials could not be read safely."""


class IptvCredentialRedactor:
    """Read encrypted historical credentials without starting a provider or worker."""

    def __init__(self, database_path, cipher, hmac_secret):
        self.database_uri = Path(database_path).resolve().as_uri() + "?mode=ro"
        self.cipher = cipher
        self.hmac_secret = bytes(hmac_secret)
        self._lock = threading.Lock()
        self._cached_revision = None
        self._cached_secrets = ()

    def _connect(self):
        return closing(sqlite3.connect(self.database_uri, uri=True, timeout=10))

    @staticmethod
    def _tables(connection):
        return {name for (name,) in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN (?,?,?)",
            (*_ACCOUNT_TABLES, _PROVIDER_TABLE),
        )}

    @staticmethod
    def _account_secrets(account):
        return [str(account[field]) for field in ("url", "password", "username") if account.get(field)]

    @staticmethod
    def _redact(value, secrets):
        for secret in secrets:
            for form in dict.fromkeys((secret, quote(secret, safe=""), quote_plus(secret))):
                value = value.replace(form, _HIDDEN)
        return _CREDENTIAL_LINK.sub(_HIDDEN, value)

    def sanitize_context(self, chat_id, text, session=None):
        value = str(text or "")
        identity, _, domain = str(chat_id or "").lower().partition("@")
        if not identity or domain not in {"c.us", "s.whatsapp.net", "lid"}:
            return _CREDENTIAL_LINK.sub(_HIDDEN, value)
        identity = identity.split(":", 1)[0]
        source = ("lid:" if domain == "lid" else "phone:") + identity
        customer_key = hmac.new(
            self.hmac_secret, ("iptv-v1\0" + source).encode(), hashlib.sha256,
        ).hexdigest()
        try:
            with self._connect() as connection:
                tables = self._tables(connection)
                scope = " AND session_name=?" if session else ""
                params = (_PROVIDER, customer_key, str(session)) if session else (_PROVIDER, customer_key)
                latest = []
                for table in _ACCOUNT_TABLES:
                    if table not in tables:
                        continue
                    row = connection.execute(
                        f"SELECT updated_at,credentials_ciphertext FROM {table} "
                        f"WHERE provider=? AND customer_key=? AND credentials_ciphertext<>''{scope} "
                        "ORDER BY updated_at DESC LIMIT 1",
                        params,
                    ).fetchone()
                    if row:
                        latest.append(row)
            if latest:
                account = self.cipher.decrypt_json(max(latest, key=lambda row: row[0])[1])
                return self._redact(value, self._account_secrets(account))
        except Exception:
            if _CREDENTIAL_MARKER.search(value):
                return _HIDDEN
        return _CREDENTIAL_LINK.sub(_HIDDEN, value)

    def sanitize_external_text(self, text):
        value = str(text or "")
        try:
            with self._lock, self._connect() as connection:
                tables = self._tables(connection)
                account_tables = tuple(table for table in _ACCOUNT_TABLES if table in tables)
                revision = tuple(
                    (table, *connection.execute(
                        f"SELECT COUNT(*),MAX(rowid) FROM {table} WHERE credentials_ciphertext<>''",
                    ).fetchone())
                    for table in account_tables
                )
                if revision != self._cached_revision:
                    secrets = set()
                    for table in account_tables:
                        for (ciphertext,) in connection.execute(
                            f"SELECT credentials_ciphertext FROM {table} WHERE credentials_ciphertext<>''",
                        ):
                            secrets.update(self._account_secrets(self.cipher.decrypt_json(ciphertext)))
                    self._cached_secrets = tuple(sorted(secrets, key=len, reverse=True))
                    self._cached_revision = revision
                provider_key = ""
                if _PROVIDER_TABLE in tables:
                    config = connection.execute(
                        "SELECT config_ciphertext FROM iptv_provider_settings WHERE provider=?", (_PROVIDER,),
                    ).fetchone()
                    if config:
                        provider_key = str(self.cipher.decrypt_json(config[0]).get("api_key") or "")
                secrets = (provider_key, *self._cached_secrets) if provider_key else self._cached_secrets
        except Exception:
            raise IptvCredentialError("历史卡密脱敏暂不可用，已停止第三方请求") from None
        return self._redact(value, secrets)
