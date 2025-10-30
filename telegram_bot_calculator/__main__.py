"""Command line entrypoint for the Telegram calculator bot."""
from __future__ import annotations

import argparse
import logging
import os
import sys

from .bot import TelegramAPIError, TelegramCalculatorBot


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Telegram calculator bot.")
    parser.add_argument(
        "--token",
        default=os.environ.get("TELEGRAM_BOT_TOKEN"),
        help="Telegram bot token (defaults to TELEGRAM_BOT_TOKEN environment variable)",
    )
    parser.add_argument(
        "--polling-timeout",
        type=int,
        default=25,
        help="Long polling timeout in seconds (default: 25)",
    )
    parser.add_argument(
        "--request-timeout",
        type=float,
        default=30.0,
        help="HTTP request timeout in seconds (default: 30.0)",
    )
    parser.add_argument(
        "--idle-sleep",
        type=float,
        default=1.0,
        help="Sleep duration between polling requests in seconds (default: 1.0)",
    )
    parser.add_argument(
        "--error-sleep",
        type=float,
        default=5.0,
        help="Sleep duration after a polling error in seconds (default: 5.0)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Fetch a single batch of updates and exit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.token:
        parser.error("A bot token must be provided via --token or the TELEGRAM_BOT_TOKEN environment variable.")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    bot = TelegramCalculatorBot(
        args.token,
        polling_timeout=args.polling_timeout,
        request_timeout=args.request_timeout,
        idle_sleep=args.idle_sleep,
        error_sleep=args.error_sleep,
    )

    if args.once:
        try:
            bot.poll_once()
        except TelegramAPIError as exc:
            logging.error("Telegram API error: %s", exc)
            return 1
        return 0

    try:
        bot.run_polling()
    except KeyboardInterrupt:
        logging.info("Stopping bot (keyboard interrupt).")
    except TelegramAPIError as exc:
        logging.error("Telegram API error: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
