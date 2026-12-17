import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class TelegramNotConfigured(Exception):
    pass


class TelegramDeliveryError(Exception):
    pass


def send_telegram_notification(
    chat_id: str | None,
    visitor_name: str,
    visitor_email: str,
    message: str,
) -> None:
    """Send a plain-text lead notification without exposing bot credentials."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not chat_id:
        raise TelegramNotConfigured
    text = (
        "New LinkQaz inquiry\\n"
        f"From: {visitor_name}\\n"
        f"Email: {visitor_email}\\n"
        f"Message: {message}"
    )
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not result.get("ok"):
            raise TelegramDeliveryError("Telegram rejected the notification.")
    except TelegramDeliveryError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, TypeError) as exc:
        raise TelegramDeliveryError("Telegram notification delivery failed.") from exc
