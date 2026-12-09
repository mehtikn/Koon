# bot.py — Super Telegram Group Bot (aiogram 3)
import os, asyncio, logging, re, datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ChatPermissions
from aiogram.enums import ChatMemberStatus

API_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]

bot = Bot(token=API_TOKEN)
dp = Dispatcher()
logging.basicConfig(level=logging.INFO)

SPAM_WORDS = ["idiot", "fuck", "کصکش"]
LINK_RE = re.compile(r"(https?://\S+|t\.me/\S+|\S+\.(com|net|ir|org)/\S*)")
warns = {}
muted = {}
banned = set()
flood = {}
captcha = {}
ON = set()

def is_admin(m):
    if m.from_user.id in ADMIN_IDS: return True
    try:
        cm = bot.get_chat_member(m.chat.id, m.from_user.id)
        return cm.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
    except Exception:
        return False

@dp.message(Command("start", "help"))
async def help(m: Message):
    await m.reply(
        "🤖 ربات سوپر:\n"
        "/rules — قوانین\n/warn — اخطار\n/ban /unban /kick\n"
        "/mute /unmute\n/purge n — پاک‌کردن پیام\n/link off|on — ضدلینک\n"
        "/captcha on|off\n/stats — آمار\n/id — شناسه\n/admin — منوی مدیریت")

@dp.message(Command("rules"))
async def rules(m: Message):
    await m.reply("📜 قوانین: احترام، بدون اسپم، بدون تبلیغ، حفظ احترام بقیه.")

@dp.message(Command("id"))
async def uid(m: Message):
    await m.reply(f"🆔 کاربر: {m.from_user.id}\nگروه: {m.chat.id}")

@dp.message(Command("stats"))
async def stats(m: Message):
    await m.reply(f"📊 اعضا: {await bot.get_chat_member_count(m.chat.id)}\n"
                  f"هشدار: {len(warns.get(m.chat.id, {}))}\nمیوت: {len(muted.get(m.chat.id, set()))}")

@dp.message(Command("link"))
async def antilink(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    arg = (m.text or "").split()[-1].lower()
    if arg == "on": ON.add(m.chat.id)
    else: ON.discard(m.chat.id)
    await m.reply("✅ ضدلینک " + ("روشن شد." if arg == "on" else "خاموش شد."))

@dp.message(Command("captcha"))
async def captcha_cmd(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    arg = (m.text or "").split()[-1].lower()
    if arg == "on":
        captcha[m.chat.id] = {}
        await m.reply("✅ کپچا روشن شد — ۶۰ ثانیه وقت داری پیام بدی، وگرنه بن می‌شی.")
    else:
        captcha.pop(m.chat.id, None)
        await m.reply("✅ کپچا خاموش شد.")

@dp.message(Command("warn"))
async def warn(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if not m.reply_to_message: return await m.reply("به یک پیام ریپلای کن.")
    t = m.reply_to_message.from_user.id
    c = warns.setdefault(m.chat.id, {})
    c[t] = c.get(t, 0) + 1
    if c[t] >= 3:
        banned.add(t)
        await bot.ban_chat_member(m.chat.id, t)
        await m.reply(f"🚫 {t} بن شد (۳ اخطار).")
    else:
        await m.reply(f"⚠️ اخطار {c[t]}/3 برای {t}.")

@dp.message(Command("ban"))
async def ban(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if m.reply_to_message:
        u = m.reply_to_message.from_user.id
        banned.add(u)
        await bot.ban_chat_member(m.chat.id, u)
        await m.reply(f"🚫 {u} بن شد.")

@dp.message(Command("unban"))
async def unban(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if m.reply_to_message:
        u = m.reply_to_message.from_user.id
        banned.discard(u)
        await bot.unban_chat_member(m.chat.id, u)
        await m.reply(f"✅ {u} آنبن شد.")

@dp.message(Command("kick"))
async def kick(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if m.reply_to_message:
        u = m.reply_to_message.from_user.id
        await bot.ban_chat_member(m.chat.id, u)
        await bot.unban_chat_member(m.chat.id, u)
        await m.reply(f"👢 {u} کیک شد.")

@dp.message(Command("mute"))
async def mute(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if m.reply_to_message:
        u = m.reply_to_message.from_user.id
        muted.setdefault(m.chat.id, set()).add(u)
        await bot.restrict_chat_member(m.chat.id, u, permissions=None)
        await m.reply(f"🔇 {u} میوت شد.")

@dp.message(Command("unmute"))
async def unmute(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    if m.reply_to_message:
        u = m.reply_to_message.from_user.id
        muted.get(m.chat.id, set()).discard(u)
        await bot.restrict_chat_member(m.chat.id, u, permissions=ChatPermissions(
            can_send_messages=True, can_send_media_messages=True))
        await m.reply(f"🔊 {u} آنمیوت شد.")

@dp.message(Command("purge"))
async def purge(m: Message):
    if not await is_admin(m): return await m.reply("❌ فقط مدیر.")
    try: n = int((m.text or "").split()[-1])
    except Exception: n = 10
    n = min(n, 100)
    ids = [x.message_id for x in await bot.get_chat_history(m.chat.id, limit=n + 1)]
    if ids: await bot.delete_messages(m.chat.id, ids)
    await m.reply(f"🧹 {n} پیام پاک شد.")

@dp.message(F.new_chat_members)
async def welcome(m: Message):
    u = m.new_chat_members[0]
    await m.reply(f"👋 خوش اومدی {u.first_name}! /rules")
    if m.chat.id in captcha:
        captcha[m.chat.id][u.id] = datetime.datetime.now().timestamp() + 60
        await m.reply(f"⏳ {u.first_name} ۶۰ ثانیه وقت داری پیام بدی، وگرنه بن می‌شی.")

@dp.message(F.text)
async def guard(m: Message):
    cid, uid_ = m.chat.id, m.from_user.id
    if uid_ in banned: return
    if cid in captcha and uid_ in captcha.get(cid, {}):
        if datetime.datetime.now().timestamp() > captcha[cid][uid_]:
            banned.add(uid_)
            await bot.ban_chat_member(cid, uid_)
            return await m.reply("⛔️ کپچا تموم شد.")
        return
    if uid_ in muted.get(cid, set()): return
    now = datetime.datetime.now().timestamp()
    last, count = flood.get(uid_, (0, 0))
    flood[uid_] = (now, count + 1) if now - last < 1 else (now, 1)
    if flood[uid_][1] > 5:
        muted.setdefault(cid, set()).add(uid_)
        await bot.restrict_chat_member(cid, uid_, permissions=None)
        return await m.reply("🚨 اسپم زدی، میوت شدی.")
    low = (m.text or "").lower()
    if any(w in low for w in SPAM_WORDS):
        await m.delete_message(m.chat.id, m.message_id)
        return await m.reply("🧹 پیامت پاک شد.")
    if cid in ON and LINK_RE.search(m.text or ""):
        await m.delete_message(m.chat.id, m.message_id)
        return await m.reply("🔗 لینک مجاز نیست.")

if __name__ == "__main__":
    dp.run_polling(bot, allowed_updates=dp.resolve_used_update_types())
