from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

def norm_symbol(s):
    s = s.upper().replace("/", "").replace("-", "")
    aliases = {"GOLD":"XAUUSD", "SILVER":"XAGUSD", "XAUUSD=X":"XAUUSD", "XAGUSD=X":"XAGUSD"}
    return aliases.get(s, s)

class TelegramBot:
    def __init__(self, settings, store):
        self.settings = settings
        self.store = store
        self.app = Application.builder().token(settings.telegram_token).build()
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("help", self.help))
        self.app.add_handler(CommandHandler("status", self.status))
        self.app.add_handler(CommandHandler("watchlist", self.watchlist))
        self.app.add_handler(CommandHandler("entry", self.entry))
        self.app.add_handler(CommandHandler("exit", self.exit))

    async def allowed(self, update):
        if not self.settings.allowed_chat_id:
            return True
        return str(update.effective_chat.id) == str(self.settings.allowed_chat_id)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self.allowed(update): return
        await update.message.reply_text(
            "Trading Alert Bot is online.\n\n"
            "/watchlist - monitored markets\n"
            "/status - tracked manual entries\n"
            "/entry ADAUSDT long 0.2187 - record entry\n"
            "/exit ADAUSDT - clear entry\n"
            "/help - commands"
        )

    async def help(self, update, context):
        if not await self.allowed(update): return
        await update.message.reply_text(
            "/entry SYMBOL long PRICE\n"
            "/entry SYMBOL short PRICE\n"
            "/exit SYMBOL\n"
            "/status\n"
            "/watchlist"
        )

    async def watchlist(self, update, context):
        if not await self.allowed(update): return
        from config import CRYPTO_SYMBOLS, METAL_SYMBOLS
        await update.message.reply_text("Crypto:\n" + ", ".join(CRYPTO_SYMBOLS) +
                                        "\n\nMetals:\nXAUUSD, XAGUSD")

    async def status(self, update, context):
        if not await self.allowed(update): return
        e = self.store.entries()
        if not e:
            await update.message.reply_text("No manual entries are being tracked.")
            return
        lines = []
        for s, x in e.items():
            lines.append(f"{s}: {x['side'].upper()} @ {x['price']}")
        await update.message.reply_text("\n".join(lines))

    async def entry(self, update, context):
        if not await self.allowed(update): return
        if len(context.args) not in (2,3):
            await update.message.reply_text("Use: /entry ADAUSDT long 0.2187")
            return
        symbol = norm_symbol(context.args[0])
        side = context.args[1].lower()
        if side not in ("long","short"):
            await update.message.reply_text("Side must be long or short.")
            return
        if len(context.args) == 3:
            try: price = float(context.args[2])
            except ValueError:
                await update.message.reply_text("Price must be a number.")
                return
        else:
            await update.message.reply_text("Please include your actual entry price.")
            return
        self.store.set_entry(symbol, side, price)
        tp = price*1.05 if side=="long" else price*0.95
        await update.message.reply_text(
            f"Entry recorded\n{symbol} {side.upper()}\n"
            f"Entry: {price}\nTP (+5%): {tp:.8g}\n"
            "Manual exit only."
        )

    async def exit(self, update, context):
        if not await self.allowed(update): return
        if len(context.args) != 1:
            await update.message.reply_text("Use: /exit ADAUSDT")
            return
        symbol = norm_symbol(context.args[0])
        self.store.remove_entry(symbol)
        await update.message.reply_text(f"{symbol}: entry tracking cleared.")

    async def send(self, text):
        chat_id = self.settings.allowed_chat_id
        if not chat_id:
            raise RuntimeError("Set TELEGRAM_CHAT_ID in .env")
        await self.app.bot.send_message(chat_id=chat_id, text=text)

    def run(self):
        self.app.run_polling()
