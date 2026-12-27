"""Turns a birthday (day + month) and one wish into a 2027 reading.

Real parts: moon dates, Mercury retrograde dates and Jupiter's position.
Everything else is optimism. New year? See "Another year" in the README. All wording lives in texts.toml.
"""

import random
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
YEAR = 2027
JUPITER_MOVES = "26 July"      # Jupiter: Leo until then, Virgo afterwards
RETROGRADES = ["10 Feb - 3 Mar", "11 Jun - 5 Jul", "7 Oct - 28 Oct"]
NEW_MOONS = ["6 February", "8 March", "7 April", "6 May"]  # deadline for the cosmic match

DAYS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
# (month, first day of the sign that STARTS in this month, index of that sign)
STARTS = [(1, 20, 10), (2, 19, 11), (3, 21, 0), (4, 20, 1), (5, 21, 2), (6, 21, 3),
          (7, 23, 4), (8, 23, 5), (9, 23, 6), (10, 23, 7), (11, 22, 8), (12, 22, 9)]


def load_texts(path=HERE / "texts.toml"):
    with open(path, "rb") as f:
        return tomllib.load(f)


def sign_index(day, month):
    _, first, idx = STARTS[month - 1]
    return idx if day >= first else (idx - 1) % 12


def theme_index(day, month):
    """Numerology 'personal year': add the digits until one is left (1-9)."""
    n = sum(int(c) for c in f"{day}{month}{YEAR}")
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n - 1


B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
MATCH_STEPS = [(4, "same"), (8, "same"), (2, "support"), (10, "support"), (6, "opposite")]


def make_reading(texts, day, month, wish_index, rnd=None):
    """Returns the texts for the receipt plus "code", the same reading as 12 characters.

    The web page rebuilds the reading from that code, so the Pi needs no internet.
    The code holds sign and theme, never the birthday.
    """
    rnd = rnd or random.Random()
    pick = lambda items: rnd.randrange(len(items))
    si, ti = sign_index(day, month), theme_index(day, month)
    sign, theme, wish, match = texts["signs"][si], texts["themes"][ti], texts["wishes"][wish_index], texts["match"]
    a1, a2, a3 = pick(theme["actions"]), pick(wish["actions"]), pick(texts["ai_actions"])
    m, by, q = pick(MATCH_STEPS), pick(NEW_MOONS), pick(match["questions"])
    bars = [rnd.randint(7, 10), rnd.randint(6, 10), rnd.randint(5, 9)]  # luck, courage, focus (web page)
    step, why = MATCH_STEPS[m]
    return {
        "code": "".join(B36[n] for n in (si, ti, wish_index, a1, a2, a3, m, by, q, *bars)),
        "sign": sign["name"], "title": sign["title"], "reading": sign["reading"], "traits": sign["traits"],
        "theme": theme["name"], "theme_line": theme["line"],
        "new_moon": sign["new_moon"], "start": theme["start"],
        "full_moon": sign["full_moon"], "harvest": theme["harvest"],
        "wish_line": wish["line"],
        "actions": [theme["actions"][a1], wish["actions"][a2], texts["ai_actions"][a3]],
        "match_sign": texts["signs"][(si + step) % 12]["name"], "match_why": match[why],
        "match_by": NEW_MOONS[by], "match_question": match["questions"][q],
    }
