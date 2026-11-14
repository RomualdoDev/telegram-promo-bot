"""
Monitor de promoções no Telegram.

- Cliente "user": sua conta (userbot) lê as mensagens novas dos canais/grupos.
- Cliente "bot": bot do @BotFather que te avisa e recebe comandos (/add, /list...).
"""
import asyncio
import hashlib
import html
import re
from pathlib import Path

from telethon import TelegramClient, events
from telethon.tl.types import Channel

import config
from matcher import matches, normalize, offer_price, parse_keywords
from storage import Storage

BASE = Path(__file__).parent
storage = Storage()

HELP = (
    "<b>Monitor de promoções</b>\n\n"
    "/add <i>palavras</i> | <i>preço máx</i>: adiciona um produto\n"
    "   ex: <code>/add rtx 4060 -usado | 1800</code>\n"
    "   (o preço é opcional; palavras com <code>-</code> excluem)\n"
    "/list: lista os produtos monitorados\n"
    "/remove <i>id</i>: remove um produto\n"
    "/canais: mostra os canais/grupos monitorados\n"
    "/help: esta ajuda"
)


def parse_price(raw: str) -> float | None:
    """Aceita '1800', '1.799,90', '1799.90', 'R$ 1.800'."""
    raw = raw.lower().replace("r$", "").strip()
    if not raw:
        return None
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    return float(raw)


def fmt_brl(value: float) -> str:
    return "R$ " + f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def message_link(chat, msg_id: int) -> str | None:
    username = getattr(chat, "username", None)
    if username:
        return f"https://t.me/{username}/{msg_id}"
    if isinstance(chat, Channel):  # canal ou supergrupo privado
        return f"https://t.me/c/{chat.id}/{msg_id}"
    return None  # grupo básico não tem link


def register_monitor(user: TelegramClient, bot: TelegramClient):
    @user.on(events.NewMessage(chats=config.CHATS or None))
    async def on_message(event):
        if event.is_private or not event.raw_text:
            return
        text = event.raw_text
        try:
            for item in list(storage.items):
                if not matches(item["keywords"], text):
                    continue
                price = offer_price(text)
                max_price = item.get("max_price")
                if max_price is not None and price is not None and price > max_price:
                    continue

                digest = hashlib.sha1(normalize(text).encode()).hexdigest()[:16]
                key = f"{item['id']}:{digest}"
                if storage.already_seen(key):
                    continue
                storage.mark_seen(key)

                chat = await event.get_chat()
                title = getattr(chat, "title", None) or "chat"
                link = message_link(chat, event.id)
                price_txt = fmt_brl(price) if price is not None else "preço não identificado"
                snippet = text if len(text) <= 700 else text[:700] + "…"

                msg = (
                    f"🔔 <b>{html.escape(' '.join(item['keywords']))}</b> encontrado!\n"
                    f"📢 {html.escape(title)}\n"
                    f"💰 {price_txt}"
                    + (f" (limite {fmt_brl(max_price)})" if max_price is not None else "")
                    + f"\n\n{html.escape(snippet)}"
                    + (f"\n\n🔗 <a href=\"{link}\">Abrir mensagem</a>" if link else "")
                )
                await bot.send_message(config.OWNER_ID, msg, parse_mode="html", link_preview=False)
                print(f"[alerta] {' '.join(item['keywords'])} em '{title}' ({price_txt})")
        except Exception as e:  # um erro numa mensagem não pode derrubar o monitor
            print(f"[erro] ao processar mensagem: {e!r}")


def register_commands(user: TelegramClient, bot: TelegramClient):
    # Só responde ao dono (OWNER_ID); mensagens de outras pessoas são ignoradas
    def cmd(name: str):
        return events.NewMessage(
            from_users=config.OWNER_ID, pattern=rf"^/{name}(?:@\w+)?(?:\s+(.*))?$"
        )

    @bot.on(cmd("start"))
    @bot.on(cmd("help"))
    async def on_help(event):
        await event.reply(HELP, parse_mode="html")

    @bot.on(cmd("add"))
    async def on_add(event):
        arg = (event.pattern_match.group(1) or "").strip()
        words, _, price_raw = arg.partition("|")
        keywords = parse_keywords(words)
        if not keywords:
            await event.reply("Uso: <code>/add rtx 4060 | 1800</code>", parse_mode="html")
            return
        try:
            max_price = parse_price(price_raw)
        except ValueError:
            await event.reply(f"Preço inválido: {html.escape(price_raw.strip())}", parse_mode="html")
            return
        item = storage.add(keywords, max_price)
        limite = f" até {fmt_brl(max_price)}" if max_price is not None else ""
        await event.reply(f"✅ #{item['id']} adicionado: <b>{html.escape(' '.join(keywords))}</b>{limite}",
                          parse_mode="html")

    @bot.on(cmd("list"))
    async def on_list(event):
        if not storage.items:
            await event.reply("Nenhum produto. Use /add para adicionar.")
            return
        lines = []
        for i in storage.items:
            limite = fmt_brl(i["max_price"]) if i.get("max_price") is not None else "sem limite"
            lines.append(f"#{i['id']}: <b>{html.escape(' '.join(i['keywords']))}</b> ({limite})")
        await event.reply("\n".join(lines), parse_mode="html")

    @bot.on(cmd("remove"))
    async def on_remove(event):
        arg = (event.pattern_match.group(1) or "").strip().lstrip("#")
        if not arg.isdigit():
            await event.reply("Uso: /remove 3 (veja os ids com /list)")
            return
        ok = storage.remove(int(arg))
        await event.reply("🗑️ Removido." if ok else "Id não encontrado.")

    @bot.on(cmd("canais"))
    async def on_canais(event):
        if config.CHATS:
            names = [str(c) for c in config.CHATS]
        else:
            names = [d.name async for d in user.iter_dialogs() if d.is_channel or d.is_group]
        body = "\n".join(f"• {html.escape(n)}" for n in names[:100])
        extra = f"\n… e mais {len(names) - 100}" if len(names) > 100 else ""
        await event.reply(f"Monitorando {len(names)} chats:\n{body}{extra}", parse_mode="html")


async def main():
    user = TelegramClient(str(BASE / "user"), config.API_ID, config.API_HASH)
    bot = TelegramClient(str(BASE / "bot"), config.API_ID, config.API_HASH)

    print("Conectando sua conta (no primeiro uso vai pedir telefone e código)...")
    await user.start()
    await bot.start(bot_token=config.BOT_TOKEN)

    register_monitor(user, bot)
    register_commands(user, bot)

    if config.CHATS:
        total = len(config.CHATS)
    else:
        total = sum(1 async for d in user.iter_dialogs() if d.is_channel or d.is_group)
    me = await bot.get_me()
    print(f"Monitorando {total} chats. Bot: @{me.username}. Produtos: {len(storage.items)}.")
    print("Pressione Ctrl+C para parar.")

    try:
        await bot.send_message(config.OWNER_ID, f"🤖 Monitor iniciado ({total} chats). Envie /help.")
    except Exception:
        print(f"[aviso] Não consegui te mandar mensagem. Abra @{me.username} no Telegram, "
              "envie /start e confira o OWNER_ID no .env.")

    await asyncio.gather(user.run_until_disconnected(), bot.run_until_disconnected())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Encerrado.")
