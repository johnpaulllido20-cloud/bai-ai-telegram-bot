# Telegram AI Bot (Gemini)

Async Telegram AI bot nga naay:
- **Multi-turn memory** per user (`/clear` para ma-reset)
- **Photo/image understanding** (send og litrato + optional caption)
- **Auto message splitting** para sa 4,096-character limit sa Telegram
- **Typing indicator** samtang naghuna-huna ang AI
- **Optional user allowlist** (`ALLOWED_USER_IDS`) kung gusto nimo private ra

## 1. Pagkuha og Keys
1. **Telegram Bot Token:** Ablihi ang `@BotFather` sa Telegram, i-send ang `/newbot`, ug kopyaha ang token.
2. **Gemini API Key:** Paghimo og API key sa [Google AI Studio](https://aistudio.google.com/apikey).

## 2. Setup ug Install
```bash
cd telegram-ai-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Ablihi ang `.env` ug ibutang ang imong `TELEGRAM_BOT_TOKEN` ug `GEMINI_API_KEY`.

> **Importante:** Ayaw i-commit o i-share ang imong `.env` file o tokens.

## 3. Pagdagan sa Bot
```bash
python3 bot.py
```

## 4. Commands sa Telegram
- `/start` — Sugod ug welcome message
- `/help` — Tan-awa unsay mahimo sa bot
- `/model` — Tan-awa ang active nga Gemini model
- `/clear` — I-reset ang memory sa conversation
