"""Country-name helpers for WhatsApp chat identifiers."""

import re


# Keep the map explicit so the matching behavior is deterministic and easy to
# extend.  Prefixes are checked from longest to shortest below.
_COUNTRY_CODES = {
    "961": "黎巴嫩",
    "962": "约旦",
    "963": "叙利亚",
    "964": "伊拉克",
    "971": "阿联酋",
    "966": "沙特阿拉伯",
    "880": "孟加拉国",
    "234": "尼日利亚",
    "86": "中国",
    "44": "英国",
    "91": "印度",
    "92": "巴基斯坦",
    "1": "美国/加拿大",
    "81": "日本",
    "61": "澳大利亚",
    "65": "新加坡",
    "60": "马来西亚",
    "62": "印度尼西亚",
    "66": "泰国",
    "84": "越南",
    "82": "韩国",
    "63": "菲律宾",
    "49": "德国",
    "33": "法国",
    "39": "意大利",
    "34": "西班牙",
    "55": "巴西",
    "52": "墨西哥",
    "7": "俄罗斯",
    "90": "土耳其",
    "27": "南非",
}

_PREFIXES = tuple(sorted(_COUNTRY_CODES, key=len, reverse=True))


def country_name_for_chat_id(chat_id: str) -> str:
    """Return the readable country name for a WhatsApp chat id.

    WhatsApp ids can contain a suffix such as ``@c.us`` and occasionally
    separators.  Matching therefore uses only the digits in the id.  Values
    that do not contain a plausible phone-number digit sequence return the
    stable unknown label instead of raising an exception.
    """

    if not isinstance(chat_id, str):
        return "未知国家"
    digits = "".join(re.findall(r"\d", chat_id))
    if len(digits) < 7:
        return "未知国家"
    for prefix in _PREFIXES:
        if digits.startswith(prefix):
            return _COUNTRY_CODES[prefix]
    return "未知国家"


def customer_note(country_name: str, customer_name: str) -> str:
    """Combine a country label and customer name into an automatic note."""

    country = str(country_name or "未知国家").strip() or "未知国家"
    name = str(customer_name or "").strip() or "未知客户"
    return f"{country}{name}"
