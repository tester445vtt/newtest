"""Telegram bot implementation for the calculator."""
from __future__ import annotations

import json
import logging
import time
from typing import Callable, Dict, Iterable, Optional
from urllib import error, parse, request

from .calculator import CalculatorError, calculate

__all__ = ["TelegramAPIError", "TelegramCalculatorBot"]

logger = logging.getLogger(__name__)

DEFAULT_HELP_MESSAGE = (
    "👋 Hi! I'm a calculator bot.\n"
    "Send me an arithmetic expression and I will reply with the answer.\n"
    "Supported operators: +, -, *, /, //, %, **"
)


class TelegramAPIError(RuntimeError):
    """Raised when the Telegram API replies with an error."""


class TelegramCalculatorBot:
    """A minimal Telegram bot that evaluates arithmetic expressions."""

    def __init__(
        self,
        token: str,
        *,
        polling_timeout: int = 25,
        request_timeout: float = 30.0,
        idle_sleep: float = 1.0,
        error_sleep: float = 5.0,
        reply_builder: Callable[[str], str | None] = None,
    ) -> None:
        if not token or not token.strip():
            raise ValueError("A Telegram bot token must be provided.")

        self._token = token.strip()
        self._base_url = f"https://api.telegram.org/bot{self._token}"
        self._polling_timeout = max(int(polling_timeout), 0)
        self._request_timeout = float(request_timeout)
        self._idle_sleep = max(float(idle_sleep), 0.0)
        self._error_sleep = max(float(error_sleep), 0.0)
        self._reply_builder = reply_builder or self._default_reply_builder

    def _default_reply_builder(self, message_text: str) -> str:
        stripped = message_text.strip()
        if not stripped:
            return "⚠️ Please send a non-empty expression."

        if stripped.startswith(("/start", "/help")):
            return DEFAULT_HELP_MESSAGE

        try:
            result = calculate(stripped)
        except CalculatorError as exc:
            return f"⚠️ {exc}"

        return f"{stripped} = {result}"

    # --- Telegram API helpers -------------------------------------------------
    def _call_api(
        self,
        method: str,
        *,
        params: Optional[Dict[str, object]] = None,
        http_method: str = "GET",
    ) -> Dict[str, object]:
        url = f"{self._base_url}/{method}"
        data: Optional[bytes] = None
        headers: Dict[str, str] = {}
        filtered_params = {k: v for k, v in (params or {}).items() if v is not None}
        http_method_upper = http_method.upper()

        if http_method_upper == "POST":
            encoded_params = parse.urlencode(filtered_params).encode()
            data = encoded_params
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif filtered_params:
            url = f"{url}?{parse.urlencode(filtered_params)}"

        req = request.Request(url, data=data, headers=headers, method=http_method)

        timeout_value = self._request_timeout
        if http_method_upper == "GET" and "timeout" in filtered_params:
            try:
                timeout_candidate = float(filtered_params["timeout"])
            except (TypeError, ValueError):
                timeout_candidate = 0.0
            timeout_value = max(timeout_value, timeout_candidate + 5.0)

        try:
            with request.urlopen(req, timeout=timeout_value) as response:
                payload = response.read()
        except error.HTTPError as exc:
            raise TelegramAPIError(f"Telegram API HTTP error {exc.code}") from exc
        except error.URLError as exc:
            raise TelegramAPIError(f"Telegram API connection error: {exc.reason}") from exc

        try:
            json_payload = json.loads(payload.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise TelegramAPIError("Telegram API returned invalid JSON.") from exc

        if not isinstance(json_payload, dict) or not json_payload.get("ok"):
            description = None
            if isinstance(json_payload, dict):
                description = json_payload.get("description")
            raise TelegramAPIError(description or "Unexpected Telegram API response.")

        return json_payload

    def _get_updates(self, offset: Optional[int]) -> Iterable[Dict[str, object]]:
        response = self._call_api(
            "getUpdates",
            params={
                "timeout": self._polling_timeout,
                **({"offset": offset} if offset is not None else {}),
            },
        )
        result = response.get("result", [])
        if not isinstance(result, list):
            raise TelegramAPIError("Unexpected getUpdates payload.")
        return result

    def _send_message(self, chat_id: int, text: str) -> None:
        self._call_api(
            "sendMessage",
            params={"chat_id": chat_id, "text": text},
            http_method="POST",
        )

    # --- Update handling ------------------------------------------------------
    def build_reply(self, message_text: str) -> str | None:
        """Public hook: build a reply for the given text."""
        return self._reply_builder(message_text)

    def _handle_update(self, update: Dict[str, object]) -> None:
        message = update.get("message") or update.get("edited_message")
        if not isinstance(message, dict):
            return

        chat = message.get("chat")
        if not isinstance(chat, dict):
            return

        chat_id = chat.get("id")
        if not isinstance(chat_id, int):
            return

        text = message.get("text")
        if not isinstance(text, str):
            return

        reply = self.build_reply(text)
        if reply is None:
            return

        try:
            self._send_message(chat_id, reply)
        except TelegramAPIError:
            logger.exception("Failed to send message to chat %s", chat_id)

    # --- Polling loop ---------------------------------------------------------
    def poll_once(self, *, offset: Optional[int] = None) -> Optional[int]:
        next_offset = offset
        try:
            updates = list(self._get_updates(offset))
        except TelegramAPIError as exc:
            logger.warning("Polling failed: %s", exc)
            raise

        for update in updates:
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                if next_offset is None or update_id >= next_offset:
                    next_offset = update_id + 1
            self._handle_update(update)
        return next_offset

    def run_polling(self, *, max_cycles: Optional[int] = None) -> None:
        """Run the polling loop until interrupted."""
        offset: Optional[int] = None
        cycles = 0
        while True:
            try:
                offset = self.poll_once(offset=offset)
            except TelegramAPIError:
                logger.info("Retrying in %.1f seconds", self._error_sleep)
                time.sleep(self._error_sleep)
                continue

            cycles += 1
            if max_cycles is not None and cycles >= max_cycles:
                break

            if self._idle_sleep:
                time.sleep(self._idle_sleep)
