# Telegram AI Bot (Gemini)

Async Telegram AI bot with:
- **Multi-turn memory** per user (`/clear` to reset)
- **Photo/image understanding** (send a photo with an optional caption)
- **Auto message splitting** for Telegram's 4,096-character limit
- **Typing indicator** while the AI generates a response
- **Optional user allowlist** (`ALLOWED_USER_IDS`) for private access
- **Optional health-check server** (automatically binds to `PORT` for cloud hosts like Render)

## 1. Get Your API Keys
1. **Telegram Bot Token:** Open `@BotFather` on Telegram, send `/newbot`, and copy the token.
2. **Gemini API Key:** Create an API key in [Google AI Studio](https://aistudio.google.com/apikey).

## 2. Setup and Install
```bash
cd telegram-ai-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and fill in your `TELEGRAM_BOT_TOKEN` and `GEMINI_API_KEY`.

> **Important:** Never commit or share your `.env` file, API keys, or bot token.

## 3. Run the Bot
```bash
python3 bot.py
```

## 4. Deploy to Render
1. Create a new **Web Service** on [Render](https://render.com) connected to this repository.
2. Set **Build Command** to `pip install -r requirements.txt` and **Start Command** to `python bot.py`.
3. Add `TELEGRAM_BOT_TOKEN` and `GEMINI_API_KEY` under **Environment Variables**.
4. Deploy.

## 5. Telegram Commands
- `/start` — Start and welcome message
- `/help` — See what the bot can do
- `/model` — View the active Gemini model
- `/clear` — Reset conversation memory
