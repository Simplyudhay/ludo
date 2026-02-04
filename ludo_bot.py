import random
from collections import defaultdict
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler,
    CallbackQueryHandler, ContextTypes
)

TOKEN = "8451916354:AAHT_mL-2EqPiSymICHQ2M1PPNm-7QlGxtA"

TRACK_LEN = 52
HOME = 57
SAFE_SPOTS = {0, 8, 13, 21, 26, 34, 39, 47}

games = {}

# ---------- UTIL ----------
def new_player():
    return [-1, -1, -1, -1]

def game_text(game):
    txt = "🎲 LUDO GAME\n"
    for i,p in enumerate(game["players"]):
        pos = game["pos"][p]
        txt += f"\nP{i+1}: {pos}"
    txt += f"\n\nTurn: P{game['turn']+1}"
    return txt

def roll_kb():
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🎲 Roll", callback_data="roll")]]
    )

# ---------- NEW GAME ----------
async def newgame(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat.id

    games[chat] = {
        "players": [],
        "pos": {},
        "turn": 0,
        "started": False
    }

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("Join", callback_data="join")]
    ])

    await update.message.reply_text(
        "🎲 New Ludo Game!\nClick Join",
        reply_markup=kb
    )

# ---------- JOIN ----------
async def join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    chat = q.message.chat.id
    user = q.from_user.id

    g = games[chat]

    if g["started"]:
        return await q.answer("Already started")

    if user not in g["players"]:
        if len(g["players"]) >= 4:
            return await q.answer("Full")
        g["players"].append(user)
        g["pos"][user] = new_player()

    if len(g["players"]) >= 2:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("Start", callback_data="start")]
        ])
        await q.message.reply_text("Ready!", reply_markup=kb)

    await q.answer("Joined")

# ---------- START ----------
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    chat = q.message.chat.id

    games[chat]["started"] = True

    await q.message.reply_text(
        game_text(games[chat]),
        reply_markup=roll_kb()
    )

# ---------- ROLL ----------
async def roll(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    chat = q.message.chat.id
    uid = q.from_user.id

    g = games[chat]
    turn_uid = g["players"][g["turn"]]

    if uid != turn_uid:
        return await q.answer("Not your turn")

    dice = random.randint(1,6)
    pieces = g["pos"][uid]

    moved = False

    for i in range(4):
        if pieces[i] == -1 and dice == 6:
            pieces[i] = 0
            moved = True
            break
        elif pieces[i] >= 0 and pieces[i] + dice <= HOME:
            pieces[i] += dice
            moved = True
            break

    # ---------- CAPTURE ----------
    for op in g["players"]:
        if op == uid: continue
        for j in range(4):
            op_pos = g["pos"][op][j]
            if op_pos not in SAFE_SPOTS:
                if op_pos in pieces:
                    g["pos"][op][j] = -1

    # ---------- WIN ----------
    if all(p >= HOME for p in pieces):
        await q.message.reply_text("🏆 WINNER!")
        del games[chat]
        return

    # ---------- NEXT TURN ----------
    if dice != 6:
        g["turn"] = (g["turn"]+1) % len(g["players"])

    await q.message.reply_text(
        f"🎲 Rolled {dice}\n\n"+game_text(g),
        reply_markup=roll_kb()
    )

    await q.answer()

# ---------- MAIN ----------
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("newgame", newgame))
app.add_handler(CallbackQueryHandler(join, pattern="join"))
app.add_handler(CallbackQueryHandler(start, pattern="start"))
app.add_handler(CallbackQueryHandler(roll, pattern="roll"))

print("Bot running...")
app.run_polling()
