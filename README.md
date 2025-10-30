# Telegram Calculator Bot

This project provides a simple Telegram bot that evaluates arithmetic expressions sent by users.  
It is designed to run with minimal dependencies and to be easily deployable on any machine that can reach the Telegram Bot API.

## Features

- Safe evaluation of arithmetic expressions with support for the operators `+`, `-`, `*`, `/`, `//`, `%`, and `**`
- Friendly `/start` and `/help` commands that explain how to use the bot
- Minimal implementation that talks to the Telegram Bot HTTP API without third‑party dependencies
- Configurable polling loop with graceful error handling

## Getting Started

1. Create a new bot using [@BotFather](https://t.me/botfather) and copy the token that is generated for you.
2. Export the token as an environment variable:
   ```bash
   export TELEGRAM_BOT_TOKEN="123456789:ABCDEF..."
   ```
3. Launch the bot:
   ```bash
   python -m telegram_bot_calculator
   ```

By default the bot runs an infinite long‑polling loop. You can use the `--once` flag to fetch a single batch of updates and exit immediately—this is useful for smoke testing.

## Command Line Options

```
python -m telegram_bot_calculator --help
```

Output:

```
usage: python -m telegram_bot_calculator [-h] [--token TOKEN] [--polling-timeout SECONDS]
                                         [--idle-sleep SECONDS] [--once]

optional arguments:
  -h, --help            show this help message and exit
  --token TOKEN         Telegram bot token (defaults to TELEGRAM_BOT_TOKEN env var)
  --polling-timeout SECONDS
                        Long polling timeout in seconds (default: 25)
  --idle-sleep SECONDS  Sleep duration between polling requests (default: 1.0)
  --once                Fetch a single batch of updates and exit
```

## Calculator Details

Expressions are parsed with Python's abstract syntax tree and evaluated in a controlled environment. Only numeric constants and safe arithmetic operators are supported.  
Examples of valid expressions:

- `2 + 2`
- `(6 - 1) * 8`
- `10 / 3`
- `2 ** 10`
- `15 % 4`

If the user submits an empty or unsupported expression, the bot returns an informative error message instead of executing arbitrary code.

## Folder Structure

```
telegram_bot_calculator/
├── __init__.py
├── __main__.py
├── bot.py
└── calculator.py
```

## License

This project is released under the MIT License. See [LICENSE](LICENSE) for details.
