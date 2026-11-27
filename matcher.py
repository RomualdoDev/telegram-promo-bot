"""Regras de busca: normalização de texto, palavras-chave e extração de preço."""
import re
import unicodedata

# Captura "R$ 1.799,90", "R$1799", "por 1.799", "por R$ 89,90"
PRICE_RE = re.compile(r"(?:r\$|\bpor)\s*(?:r\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?")

# Contextos em que o número NÃO é o preço do produto
INSTALLMENT_BEFORE = re.compile(r"\d+\s*x\s*(?:de\s*)?$")                # "10x de R$ 179,90"
DISCOUNT_BEFORE = re.compile(r"(?:cupom|desconto|cashback|frete|economize|economia)\s*(?:de\s*)?$")
DISCOUNT_AFTER = re.compile(r"^\s*(?:off|de desconto|de cashback|x\b)")  # "R$ 50 OFF", "por 12x"


def normalize(text: str) -> str:
    """Minúsculas e sem acentos: 'Promoção' -> 'promocao'."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


def parse_keywords(raw: str) -> list[str]:
    """'RTX 4060 -usado' -> ['rtx', '4060', '-usado']"""
    return [normalize(w) for w in raw.split() if w.strip("-")]


URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)+/\S*")


def _has_word(word: str, norm: str) -> bool:
    """A palavra precisa aparecer isolada: 'ddr5' casa 'DDR5' e 'DDR5-5600', mas não 'LPDDR5X'."""
    return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", norm) is not None


def matches(keywords: list[str], text: str) -> bool:
    """Todas as palavras precisam aparecer; palavras com '-' na frente excluem.
    Links são ignorados: só conta o que está escrito no texto do anúncio."""
    norm = URL_RE.sub(" ", normalize(text))
    for kw in keywords:
        if kw.startswith("-"):
            if _has_word(kw[1:], norm):
                return False
        elif not _has_word(kw, norm):
            return False
    return True


def extract_prices(text: str) -> list[float]:
    """Retorna todos os preços plausíveis encontrados na mensagem."""
    norm = normalize(text)
    prices = []
    for m in PRICE_RE.finditer(norm):
        before = norm[max(0, m.start() - 20):m.start()]
        after = norm[m.end():m.end() + 15]
        if INSTALLMENT_BEFORE.search(before) or DISCOUNT_BEFORE.search(before):
            continue
        if DISCOUNT_AFTER.search(after):
            continue
        reais = m.group(1).replace(".", "")
        cents = (m.group(2) or "0").ljust(2, "0")
        prices.append(float(f"{reais}.{cents}"))
    return prices


def offer_price(text: str) -> float | None:
    """Menor preço da mensagem (em 'de R$ 2.000 por R$ 1.799' pega 1.799)."""
    prices = extract_prices(text)
    return min(prices) if prices else None


if __name__ == "__main__":
    exemplos = [
        ("Placa de vídeo RTX 4060 de R$ 2.099 por R$ 1.799,90 🔥", 1799.90),
        ("Notebook Lenovo R$3499 ou 10x de R$ 349,90 sem juros", 3499.0),
        ("Fone JBL por 189 com cupom de R$ 20", 189.0),
        ("Air Fryer R$ 50 OFF! Agora R$ 299,9", 299.90),
        ("Promoção relâmpago sem preço no texto", None),
        ("Smart TV por 12x de R$ 199 - total R$ 2.388", 2388.0),
    ]
    ok = True
    for texto, esperado in exemplos:
        obtido = offer_price(texto)
        status = "OK " if obtido == esperado else "ERRO"
        ok &= obtido == esperado
        print(f"[{status}] {obtido!r:>8} (esperado {esperado!r}) <- {texto}")

    kws = parse_keywords("RTX 4060 -usado")
    assert matches(kws, "Placa RTX 4060 Ti nova")
    assert not matches(kws, "RTX 4060 usado, ótimo estado")
    assert not matches(kws, "RTX 3060 nova")
    assert matches(parse_keywords("promoção"), "PROMOCAO imperdível")
    assert not matches(parse_keywords("ddr5"), "16GB LPDDR5X 8.448MT/s")
    assert matches(parse_keywords("ddr5"), "Memória DDR5-5600 16GB")
    assert matches(parse_keywords("ddr5"), "Kit 32GB (DDR5) Kingston")
    assert not matches(parse_keywords("9070"), "Mesa 90x70 cm\nhttps://amzn.to/9070abc")
    assert not matches(parse_keywords("9070"), "Mesa 90x70 https://www.kabum.com.br/produto/9070/mesa")
    assert not matches(parse_keywords("9070"), "Mesa 90x70 mercadolivre.com.br/p/MLB-9070")
    assert matches(parse_keywords("9070"), "Placa RX 9070 XT https://amzn.to/abc")
    print("Palavras-chave: OK")
    print("Tudo certo!" if ok else "Há falhas na extração de preço.")
