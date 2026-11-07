"""Carrega as configurações do arquivo .env."""
import os
import sys

from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        sys.exit(f"[erro] Variável {name} não definida no .env (veja .env.example)")
    return value


def _parse_chats(raw: str) -> list:
    chats = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        # IDs numéricos (ex: -1001234567890) viram int; o resto fica como @username
        try:
            chats.append(int(part))
        except ValueError:
            chats.append(part)
    return chats


API_ID = int(_required("API_ID"))
API_HASH = _required("API_HASH")
BOT_TOKEN = _required("BOT_TOKEN")
OWNER_ID = int(_required("OWNER_ID"))
CHATS = _parse_chats(os.getenv("CHATS", ""))
