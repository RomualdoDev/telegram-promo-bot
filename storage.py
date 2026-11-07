"""Persistência simples da lista de produtos (watchlist) em data.json."""
import json
from pathlib import Path

DATA_FILE = Path(__file__).with_name("data.json")
MAX_SEEN = 5000  # quantos alertas antigos lembrar para evitar duplicados


class Storage:
    def __init__(self, path: Path = DATA_FILE):
        self.path = path
        self.items: list[dict] = []
        self.seen: list[str] = []
        self._load()

    def _load(self):
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = data.get("items", [])
            self.seen = data.get("seen", [])

    def _save(self):
        data = {"items": self.items, "seen": self.seen[-MAX_SEEN:]}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def add(self, keywords: list[str], max_price: float | None) -> dict:
        next_id = max((i["id"] for i in self.items), default=0) + 1
        item = {"id": next_id, "keywords": keywords, "max_price": max_price}
        self.items.append(item)
        self._save()
        return item

    def remove(self, item_id: int) -> bool:
        before = len(self.items)
        self.items = [i for i in self.items if i["id"] != item_id]
        if len(self.items) != before:
            self._save()
            return True
        return False

    def already_seen(self, key: str) -> bool:
        return key in self.seen

    def mark_seen(self, key: str):
        self.seen.append(key)
        self._save()
