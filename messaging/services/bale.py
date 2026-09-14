import json
from urllib.error import (
    HTTPError,
    URLError,
)
from urllib.parse import urlencode
from urllib.request import (
    Request,
    urlopen,
)

from django.conf import settings


class BaleError(Exception):
    pass


def split_bale_text(
    text,
    limit=3500,
):
    text = str(text or "").strip()

    if not text:
        raise BaleError(
            "متن پیام خالی است."
        )

    parts = []
    current = ""

    for line in text.splitlines():
        candidate = (
            f"{current}\n{line}"
            if current
            else line
        )

        if len(candidate) <= limit:
            current = candidate
            continue

        if current:
            parts.append(current)

        while len(line) > limit:
            parts.append(
                line[:limit]
            )
            line = line[limit:]

        current = line

    if current:
        parts.append(current)

    return parts


def send_bale_text(
    *,
    chat_id,
    text,
):
    token = settings.BALE_BOT_TOKEN

    if not token:
        raise BaleError(
            "BALE_BOT_TOKEN تنظیم نشده است."
        )

    chat_id = str(
        chat_id or ""
    ).strip()

    if not chat_id:
        raise BaleError(
            "شناسه بله ثبت نشده است."
        )

    parts = split_bale_text(text)

    url = (
        f"{settings.BALE_API_BASE}"
        f"{token}/sendMessage"
    )

    for part in parts:
        payload = urlencode({
            "chat_id": chat_id,
            "text": part,
        }).encode("utf-8")

        request = Request(
            url,
            data=payload,
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=(
                    settings
                    .BALE_REQUEST_TIMEOUT
                ),
            ) as response:
                body = response.read().decode(
                    "utf-8",
                    errors="replace",
                )

                if not (
                    200
                    <= response.status
                    < 300
                ):
                    raise BaleError(
                        "ارسال پیام بله ناموفق بود."
                    )

                if body:
                    try:
                        result = json.loads(body)
                    except json.JSONDecodeError:
                        result = None

                    if (
                        isinstance(result, dict)
                        and result.get("ok")
                        is False
                    ):
                        raise BaleError(
                            result.get(
                                "description",
                                "ارسال پیام بله ناموفق بود.",
                            )
                        )

        except HTTPError as exc:
            raise BaleError(
                f"بله خطای HTTP {exc.code} برگرداند."
            ) from exc

        except URLError as exc:
            raise BaleError(
                "ارتباط با سرور بله برقرار نشد."
            ) from exc

    return len(parts)