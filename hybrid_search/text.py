"""Turn French text into comparable words.

Pages and queries go through the same functions, so both sides follow the same rules.
"""

from __future__ import annotations

import re
import unicodedata

# Function words only. Question words such as "quand" and "comment" are kept on purpose:
# "quand rempoter" and "comment rempoter" are two different searches.
STOP_WORDS = frozenset(
    """
    a ai aient ainsi ait alors apres as assez au aucun aucune aussi autre autres aux avant avec avez avoir avons
    bien car ce ceci cela celle celles celui ces cet cette ceux chaque chez comme dans de deja depuis des dois doit
    donc dont du elle elles en encore entre es est et etes etre eux faire fait faut il ils je jusqu jusque la le les
    leur leurs lorsqu lui ma mais me meme mes moi moins mon ne ni nos notre nous on ont ou par pas pendant peu peut
    plus pour puisqu qu que quel quelle quelles quels qui quoi quoiqu sa sans se ses si soi soit sommes son sont sous
    suis sur ta te tes toi ton tous tout toute toutes tres trop tu un une va vais vers vont vos votre vous y
    """.split()
)

_WORD = re.compile(r"[a-z0-9]+")


def plain(text: str) -> str:
    """Lower case, no accents: "Nœud d'été" becomes "noeud d'ete"."""
    decomposed = unicodedata.normalize("NFKD", text.lower().replace("œ", "oe").replace("æ", "ae"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def singular(word: str) -> str:
    """Drop a final s or x. Crude, but it is applied to both sides, so "cactus" still matches "cactus"."""
    return word[:-1] if len(word) > 3 and word[-1] in "sx" else word


def words(text: str) -> list[str]:
    """The words that carry meaning, in order, repeats included.

    An apostrophe cuts the word and single letters are dropped, so "l'eau" gives "eau".
    """
    found = _WORD.findall(plain(text))
    return [singular(word) for word in found if len(word) > 1 and word not in STOP_WORDS]
