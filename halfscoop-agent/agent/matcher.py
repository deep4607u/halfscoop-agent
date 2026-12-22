"""Deterministic product / variant matching. Conservative: ambiguous -> no match."""
import re

STOP = {"the", "and", "with", "for", "of", "by", "a", "pack", "new"}
_UNITS = {
    "kg": ("g", 1000), "g": ("g", 1), "gm": ("g", 1), "gms": ("g", 1),
    "lb": ("g", 453.592), "lbs": ("g", 453.592),
    "ml": ("ml", 1), "l": ("ml", 1000),
    "serving": ("serv", 1), "servings": ("serv", 1),
    "capsule": ("caps", 1), "capsules": ("caps", 1), "caps": ("caps", 1),
    "tablets": ("caps", 1), "tabs": ("caps", 1), "softgels": ("caps", 1),
}
_SIZE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|gms|gm|g|lbs|lb|ml|l|servings|serving|capsules|capsule|caps|tablets|tabs|softgels)\b",
    re.I,
)


def sizes(text):
    out = []
    for num, unit in _SIZE_RE.findall((text or "").lower()):
        base, mult = _UNITS[unit]
        out.append((base, float(num) * mult))
    return out


def sizes_compatible(a, b):
    """True / False if both mention comparable sizes, None if either has none."""
    sa, sb = sizes(a), sizes(b)
    if not sa or not sb:
        return None
    for ba, va in sa:
        for bb, vb in sb:
            if ba == bb and abs(va - vb) <= 0.03 * max(va, vb):
                return True
    return False


def tokens(text):
    t = _SIZE_RE.sub(" ", (text or "").lower())
    t = re.sub(r"[^a-z0-9% ]+", " ", t)
    return {w for w in t.split() if w not in STOP}


def containment(small, big):
    """Fraction of `small` tokens that appear in `big` (0 if small is empty)."""
    return len(small & big) / len(small) if small else 0.0


def parent_key(brand, base_name):
    return " ".join(sorted(tokens(f"{brand} {base_name}")))


def best_variant(variants, text, page_name="", min_tok=0.99):
    """Pick the single variant matching `text` (flavour/size words). None if ambiguous."""
    want = tokens(text)
    scored = []
    for v in variants:
        full = f"{v.name} {page_name}"
        comp = sizes_compatible(text, full)
        if comp is False:
            continue
        tok = containment(want, tokens(full)) if want else 1.0
        if tok < min_tok:
            continue
        if not want and comp is not True:
            continue  # nothing to go on
        scored.append((tok + (0.5 if comp else 0.0), v))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    if len(scored) > 1 and scored[1][0] > scored[0][0] - 0.2:
        return None
    return scored[0][1]


def exists_in_catalogue(brand, base_name, products, threshold=0.85):
    """Find an existing WooCommerce product with the same brand + product name."""
    b, want = tokens(brand), tokens(f"{brand} {base_name}")
    best, best_score = None, 0.0
    for p in products:
        have = tokens(p.get("name", ""))
        if b and not b <= have:
            continue
        s = containment(want, have)
        if s >= threshold and s > best_score:
            best, best_score = p, s
    return best
