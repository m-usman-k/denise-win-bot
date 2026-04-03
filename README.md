# 🏆 Denise Win Tracker Bot

A Discord bot for tracking member wins across multiple games and automatically assigning reward roles based on win thresholds.

---

## ✨ Features

- Track wins per member, per game
- Automatically award reward roles when a member hits a win threshold
- Shows live progress (`current wins / next required`) on every win update
- JSON-based storage — no database required
- Token loaded securely from `.env`
- Admin-only `/help` command

---

## 📁 File Structure

```
Win Tracker/
├── wintrackerbot.py   # Main bot file
├── .env               # Bot token (not committed)
├── games.json         # Registered game types (auto-created)
├── wins.json          # Per-user win records (auto-created)
├── settings.json      # Reward role tiers (auto-created)
├── .gitignore
└── README.md
```

---

## ⚙️ Setup

1. **Install dependencies**
   ```bash
   pip install discord.py python-dotenv
   ```

2. **Configure your `.env` file**
   ```env
   BOT_TOKEN=your_bot_token_here
   ```

3. **Run the bot**
   ```bash
   python wintrackerbot.py
   ```

The JSON files (`games.json`, `wins.json`, `settings.json`) are created automatically on first run.

---

## 🤖 Commands

### 🎮 Game Management *(Admin only)*
| Command | Description |
|---|---|
| `/game add <name>` | Register a new game type |
| `/game remove <name>` | Remove a game and its win data |
| `/game overview` | List all registered games |

### 🏆 Win Management *(Manage Roles)*
| Command | Description |
|---|---|
| `/win add <member> <game> [amount]` | Add win(s) to a member |
| `/win remove <member> <game> [amount]` | Remove win(s) from a member |
| `/win_overview [member]` | View a member's win counts across all games |

### ⚙️ Reward Tiers *(Admin only)*
| Command | Description |
|---|---|
| `/setup <role> <threshold>` | Assign a reward role at a win threshold |

### 🛠️ Help *(Admin only)*
| Command | Description |
|---|---|
| `/help` | Show all admin commands (ephemeral) |

---

## 📊 Win Message Format

When a win is added, the bot posts:
```
🏆 Win added to @Username for game.
Total wins: 3/10
```
The second line shows **current wins / next required threshold**. Once all tiers are reached it shows `(max reached! 🎉)`.

---

## 🎖️ Reward Tiers

Roles are awarded automatically based on the **minimum wins across all games**. Example setup:

| Threshold | Role |
|---|---|
| 10 wins | Bronze Role |
| 25 wins | Silver Role |
| 35 wins | Gold Role |

Use `/setup <role> <threshold>` to configure tiers.

---

## 🔒 Security

- Bot token is stored in `.env` and excluded from version control via `.gitignore`
- JSON data files are also excluded from version control
