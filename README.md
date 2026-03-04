# Telegram CRM Autofill Bot

Telegram bot that automatically fills CRM forms using browser automation.

The bot collects lead data in Telegram and automatically creates a record in a web CRM interface using Playwright.  
This project demonstrates integration between Telegram bots and web-based CRM systems that do not provide an API.

---## Demo

### Telegram Bot

![Telegram Bot](assets/telegram_bot.png)

### CRM Autofill

![CRM Autofill](assets/crm_autofill.png)

## Features

- Telegram bot built with **aiogram**
- Browser automation using **Playwright**
- Persistent login session (no need to login every time)
- Automatic CRM form filling
- Screenshot logging for debugging
- SQLite database for lead storage
- Login mode for manual CRM authentication
- Simple MVP architecture

---

## How It Works

1. A user submits lead data in the Telegram bot
2. The bot saves the lead in SQLite
3. A Playwright worker opens the CRM in a browser
4. The script switches to the **Agent** tab
5. Fields are filled automatically:
   - Full Name
   - Phone
   - Telegram
6. The script presses **Save**
7. Screenshots are saved for debugging

---

## Tech Stack

- Python
- Aiogram (Telegram Bot Framework)
- Playwright (Browser Automation)
- SQLite
- python-dotenv

---

## Project Structure

```
crm_bot/
│
├── app/
│   ├── bot.py           # Telegram bot logic
│   ├── config.py        # Configuration loader
│   ├── crm_fill.py      # CRM automation logic (Playwright)
│   ├── db.py            # SQLite database
│   └── models.py        # Data models
│
├── artifacts/           # Screenshots for debugging
├── user_data/           # Persistent browser session
│
├── requirements.txt
├── README.md
└── .env.example
```

---

## Installation

Clone the repository:

```
git clone https://github.com/YOUR_USERNAME/telegram-crm-autofill-bot.git
cd telegram-crm-autofill-bot
```

Create virtual environment:

```
python -m venv .venv
```

Activate it:

Windows:

```
.venv\Scripts\activate
```

Linux / Mac:

```
source .venv/bin/activate
```

Install dependencies:

```
pip install -r requirements.txt
```

Install Playwright browsers:

```
playwright install
```

---

## Environment Configuration

Create a `.env` file based on `.env.example`:

```
TELEGRAM_BOT_TOKEN=your_bot_token
CRM_URL=https://your-crm-url
HEADLESS=false
LOGIN_MODE=false
```

---

## First Login (Important)

Before running automation you must login into the CRM manually.

Set:

```
LOGIN_MODE=true
```

Run the bot and trigger a task.

A browser window will open and wait for manual login.  
After logging in, press **Enter in the terminal**.

The session will be saved in the `user_data` folder and reused in future runs.

---

## Running the Bot

Start the bot:

```
python -m app.bot
```

Then open Telegram and start interacting with the bot.

The bot will:

1. Ask for lead information
2. Store the data in SQLite
3. Automatically open CRM
4. Fill the form and save the lead

---

## Debugging

All automation screenshots are saved in:

```
artifacts/
```

Examples:

```
lead_1_before_fill.png
lead_1_after_fill.png
lead_1_after_save.png
lead_1_error.png
```

These help diagnose issues with selectors or UI changes.

---

## Security

Do **not** commit the following files to GitHub:

```
.env
user_data/
artifacts/
*.db
```

They may contain sensitive data or authentication sessions.

---

## Use Cases

This project demonstrates how to:

- Automate CRM systems without an API
- Integrate Telegram bots with browser automation
- Build automation pipelines using Python
- Create lightweight automation services for internal tools

---

## License

MIT License