import discord
import json
import os
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

# ── Load token from .env ──────────────────────────────────────────────────────
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

# ── JSON file paths ───────────────────────────────────────────────────────────
GAMES_FILE   = "games.json"
WINS_FILE    = "wins.json"
SETTINGS_FILE = "settings.json"

# ── JSON helpers ──────────────────────────────────────────────────────────────
def load_json(path: str, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ── Bot setup ─────────────────────────────────────────────────────────────────
intents = discord.Intents.all()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ── on_ready ──────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    # Ensure JSON files exist with defaults
    if not os.path.exists(GAMES_FILE):
        save_json(GAMES_FILE, [])
    if not os.path.exists(WINS_FILE):
        save_json(WINS_FILE, {})
    if not os.path.exists(SETTINGS_FILE):
        save_json(SETTINGS_FILE, [])

    await bot.tree.sync()
    print(f"Logged in as {bot.user} and commands synced.")

# ── Game helpers ──────────────────────────────────────────────────────────────
def get_game_list() -> list[str]:
    return load_json(GAMES_FILE, [])

async def game_autocomplete(interaction: discord.Interaction, current: str):
    games = get_game_list()
    return [
        app_commands.Choice(name=g, value=g)
        for g in games if current.lower() in g.lower()
    ][:25]

# ── Win helpers ───────────────────────────────────────────────────────────────
def get_wins() -> dict:
    return load_json(WINS_FILE, {})

def get_user_wins(user_id: int, game: str) -> int:
    wins = get_wins()
    return wins.get(str(user_id), {}).get(game.lower(), 0)

def update_user_wins(user_id: int, game: str, delta: int) -> int:
    wins = get_wins()
    uid = str(user_id)
    g = game.lower()
    if uid not in wins:
        wins[uid] = {}
    wins[uid][g] = max(0, wins[uid].get(g, 0) + delta)
    new_total = wins[uid][g]
    save_json(WINS_FILE, wins)
    return new_total

# ── Role reward helper ────────────────────────────────────────────────────────
async def check_and_update_roles(member: discord.Member, channel: discord.TextChannel = None):
    all_games = get_game_list()
    if not all_games:
        return

    wins = get_wins()
    uid = str(member.id)
    user_wins = wins.get(uid, {})
    counts = [user_wins.get(g, 0) for g in all_games]
    min_wins = min(counts) if counts else 0

    reward_tiers = load_json(SETTINGS_FILE, [])
    # tiers sorted descending by threshold
    reward_tiers_sorted = sorted(reward_tiers, key=lambda x: x["threshold"], reverse=True)

    eligible_role_id = None
    for tier in reward_tiers_sorted:
        if min_wins >= tier["threshold"]:
            eligible_role_id = tier["role_id"]
            break

    all_reward_role_ids = [t["role_id"] for t in reward_tiers]
    to_remove = []
    to_add = None

    for role_id in all_reward_role_ids:
        role = member.guild.get_role(role_id)
        if not role:
            continue
        if role_id == eligible_role_id:
            if role not in member.roles:
                to_add = role
        elif role in member.roles:
            to_remove.append(role)

    if to_remove:
        await member.remove_roles(*to_remove)

    if to_add:
        await member.add_roles(to_add)
        if channel:
            embed = discord.Embed(
                title="⭐ Rank Updated!",
                description=(
                    f"Congratulations {member.mention}! "
                    f"You've reached **{min_wins}** wins in all games and earned {to_add.mention}!"
                ),
                color=discord.Color.purple()
            )
            await channel.send(embed=embed)

# ── /setup ────────────────────────────────────────────────────────────────────
@bot.tree.command(name="setup", description="Add a reward tier and update all member roles")
@app_commands.default_permissions(administrator=True)
async def setup(interaction: discord.Interaction, role: discord.Role, threshold: int):
    await interaction.response.send_message(embed=discord.Embed(
        description=f"⚙️ Setting threshold for {role.mention} to **{threshold}**...",
        color=discord.Color.blue()
    ))

    tiers = load_json(SETTINGS_FILE, [])
    # Remove existing entry for this role if present
    tiers = [t for t in tiers if t["role_id"] != role.id]
    tiers.append({"role_id": role.id, "threshold": threshold})
    save_json(SETTINGS_FILE, tiers)

    await interaction.edit_original_response(embed=discord.Embed(
        description=f"✅ {role.mention} set to **{threshold}** wins.",
        color=discord.Color.green()
    ))

# ── /game group ───────────────────────────────────────────────────────────────
game_group = app_commands.Group(name="game", description="Manage game types")

@game_group.command(name="add", description="Add a new game type")
@app_commands.default_permissions(administrator=True)
async def game_add(interaction: discord.Interaction, name: str):
    games = get_game_list()
    name_lower = name.lower()
    if name_lower not in games:
        games.append(name_lower)
        save_json(GAMES_FILE, games)
    await interaction.response.send_message(embed=discord.Embed(
        description=f"✅ Added **{name_lower}**",
        color=discord.Color.green()
    ))

@game_group.command(name="remove", description="Remove a game type")
@app_commands.autocomplete(name=game_autocomplete)
@app_commands.default_permissions(administrator=True)
async def game_remove(interaction: discord.Interaction, name: str):
    games = get_game_list()
    if name in games:
        games.remove(name)
        save_json(GAMES_FILE, games)
        # Also remove wins for that game
        wins = get_wins()
        for uid in wins:
            wins[uid].pop(name, None)
        save_json(WINS_FILE, wins)
    await interaction.response.send_message(embed=discord.Embed(
        description=f"❌ Removed **{name}**",
        color=discord.Color.red()
    ))

@game_group.command(name="overview", description="List all game types")
async def game_overview(interaction: discord.Interaction):
    games = get_game_list()
    desc = "\n".join([f"• {g}" for g in games]) if games else "No games registered."
    await interaction.response.send_message(embed=discord.Embed(
        title="🎮 Games",
        description=desc,
        color=discord.Color.blue()
    ))

bot.tree.add_command(game_group)

# ── Next threshold helper ────────────────────────────────────────────────────
def get_next_threshold(current_wins: int) -> int | None:
    """Return the lowest threshold the user hasn't hit yet, or None if all done."""
    tiers = load_json(SETTINGS_FILE, [])
    thresholds = sorted(t["threshold"] for t in tiers)
    for t in thresholds:
        if current_wins < t:
            return t
    return None  # already at or past max tier

# ── /win group ────────────────────────────────────────────────────────────────
win_group = app_commands.Group(name="win", description="Manage win records")

@win_group.command(name="add", description="Give a win to a member")
@app_commands.autocomplete(game=game_autocomplete)
@app_commands.default_permissions(manage_roles=True)
async def win_add(interaction: discord.Interaction, member: discord.Member, game: str, amount: int = 1):
    new_total = update_user_wins(member.id, game, amount)
    next_t = get_next_threshold(new_total)
    progress = f"{new_total}/{next_t}" if next_t is not None else f"{new_total} (max reached! 🎉)"

    await interaction.response.send_message(
        f"🏆 Win added to {member.mention} for **{game}**.\n"
        f"Total wins: **{progress}**"
    )
    await check_and_update_roles(member, interaction.channel)

@win_group.command(name="remove", description="Remove a win from a member")
@app_commands.autocomplete(game=game_autocomplete)
@app_commands.default_permissions(manage_roles=True)
async def win_remove(interaction: discord.Interaction, member: discord.Member, game: str, amount: int = 1):
    new_total = update_user_wins(member.id, game, -amount)
    next_t = get_next_threshold(new_total)
    progress = f"{new_total}/{next_t}" if next_t is not None else f"{new_total} (max reached! 🎉)"

    await interaction.response.send_message(
        f"❌ Win removed from {member.mention} for **{game}**.\n"
        f"Total wins: **{progress}**"
    )

bot.tree.add_command(win_group)

# ── /win_overview ─────────────────────────────────────────────────────────────
@bot.tree.command(name="win_overview", description="View win counts for a member")
async def win_user_overview(interaction: discord.Interaction, member: discord.Member = None):
    member = member or interaction.user
    all_games = get_game_list()
    wins = get_wins()
    uid = str(member.id)
    user_wins = wins.get(uid, {})

    desc = "\n".join([f"**{game}**: {user_wins.get(game, 0)}" for game in all_games])
    await interaction.response.send_message(embed=discord.Embed(
        title=f"🏆 Win Overview: {member.display_name}",
        description=desc or "No games registered.",
        color=discord.Color.blue()
    ))

# ── /adminhelp ────────────────────────────────────────────────────────────────
@bot.tree.command(name="help", description="Show all admin commands for the Win Tracker bot")
@app_commands.default_permissions(administrator=True)
async def adminhelp(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🛠️ Win Tracker — Admin Help",
        description="Here are all available admin commands:",
        color=discord.Color.gold()
    )

    embed.add_field(
        name="🎮 Game Management",
        value=(
            "`/game add <name>` — Register a new game type\n"
            "`/game remove <name>` — Delete a game type and its win data\n"
            "`/game overview` — List all registered games"
        ),
        inline=False
    )
    embed.add_field(
        name="🏆 Win Management",
        value=(
            "`/win add <member> <game> [amount]` — Add win(s) to a member *(manage roles)*\n"
            "`/win remove <member> <game> [amount]` — Remove win(s) from a member *(manage roles)*\n"
            "`/win_overview [member]` — View a member's win counts"
        ),
        inline=False
    )
    embed.add_field(
        name="⚙️ Reward Tiers",
        value=(
            "`/setup <role> <threshold>` — Assign a reward role at a win threshold\n"
            "*(Roles are awarded automatically when a member hits the threshold in all games)*"
        ),
        inline=False
    )
    embed.set_footer(text="Win Tracker Bot • Admin only")
    await interaction.response.send_message(embed=embed, ephemeral=True)

# ── Run ───────────────────────────────────────────────────────────────────────
bot.run(TOKEN)