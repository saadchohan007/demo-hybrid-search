"""Write the results in French Markdown, for a reader who will not open the code."""

from __future__ import annotations

from collections.abc import Sequence
from textwrap import shorten

from .competition import CLARIFY, CLOSE, KEEP_BOTH, MERGE, Pair, find_pairs
from .engine import Engine, Result
from .evaluation import HYBRID, Question, evaluate, interval, mean_reciprocal_rank, share_in_top

ADVICE = {
    MERGE: "garder `{keep}`, y reprendre le meilleur de l'autre page, puis rediriger celle-ci (301).",
    CLARIFY: "donner à chaque page sa propre question, dans le titre et les intertitres, puis les relier.",
    KEEP_BOTH: "deux rubriques, deux intentions. Les relier et rendre la différence visible dans les titres.",
}


def percent(share: float) -> str:
    return f"{100 * share:.0f} %"


def decimal(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def signed(share: float) -> str:
    rounded = round(100 * share)
    return f"{rounded:+d}".replace("-", "−") if rounded else "0"


def quoted(text: str) -> str:
    return f"«\u00a0{text}\u00a0»"  # no line break between the marks and the words


def table(header: Sequence[str], rows: Sequence[Sequence[str]], text_columns: int = 1) -> str:
    """Markdown table: the first columns hold text (left), the others hold figures (right)."""
    align = [":--" if column < text_columns else "--:" for column in range(len(header))]
    lines = [header, align, *([cell.replace("|", "\\|") for cell in row] for row in rows)]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


# ---------------------------------------------------------------- search


def search_report(results: Sequence[Result], top: int = 3) -> str:
    if not results:
        return "Aucune page ne répond à cette requête."
    lines = []
    for place, result in enumerate(results[:top], start=1):
        details = " · ".join(f"{name} {decimal(value)}" for name, value in result.details.items())
        lines.append(f"{place}. {result.page.path}  {decimal(result.score)}  ({details})")
        lines.append("   " + shorten(f"[{result.passage.heading}] {result.passage.text}", 110, placeholder=" …"))
    return "\n".join(lines)


# ---------------------------------------------------------------- evaluation


def summary_table(ranks: dict[str, list[int | None]]) -> str:
    rows = []
    for name, places in ranks.items():
        first, top3 = share_in_top(places, 1), share_in_top(places, 3)
        rows.append([name, percent(first), percent(top3), decimal(mean_reciprocal_rank(places))])
    return table(["Signaux", "Bonne page en tête", "Dans les 3 premières", "MRR"], rows)


def kind_table(questions: Sequence[Question], ranks: dict[str, list[int | None]]) -> str:
    rows = []
    for kind in dict.fromkeys(question.kind for question in questions):
        chosen = [index for index, question in enumerate(questions) if question.kind == kind]
        hits = [f"{sum(places[index] == 1 for index in chosen)}/{len(chosen)}" for places in ranks.values()]
        example = min((questions[index].query for index in chosen), key=len)
        rows.append([kind, quoted(example), *hits])
    return table(["Forme de la requête", "Exemple", *ranks], rows, text_columns=2)


def gap_table(ranks: dict[str, list[int | None]]) -> str:
    rows = []
    for name, places in ranks.items():
        if name == HYBRID:
            continue
        gaps = [(ours == 1) - (theirs == 1) for ours, theirs in zip(ranks[HYBRID], places)]
        low, high = interval(gaps)
        if low > 0 or high < 0:
            reading = "écart net"
        else:
            reading = "trop peu pour conclure" if any(gaps) else "aucun écart"
        rows.append([name, reading, signed(sum(gaps) / len(gaps)), f"{signed(low)} à {signed(high)}"])
    return table([f"{HYBRID}, face à…", "Lecture", "Écart en points", "Intervalle à 95 %"], rows, text_columns=2)


def miss_table(engine: Engine, questions: Sequence[Question], places: Sequence[int | None]) -> str:
    rows = []
    for question, place in zip(questions, places):
        if place != 1:
            results = engine.search(question.query)
            first = f"`{results[0].page.path}`" if results else "aucune"
            expected = " ou ".join(f"`{path}`" for path in sorted(question.expected))
            rows.append([quoted(question.query), question.kind, expected, first, str(place or "absente")])
    if not rows:
        return "Aucune."
    header = ["Requête", "Forme", "Page attendue", "Page mise en tête", "Place de la bonne page"]
    return table(header, rows, text_columns=4)


def evaluation_report(engine: Engine, questions: Sequence[Question]) -> str:
    ranks = evaluate(engine, questions)
    return f"""# Quel signal trouve la bonne page ?

{len(questions)} requêtes dont la bonne page est connue, sur un site de {len(engine.pages)} pages.
À score égal, la mauvaise page compte comme devant : une égalité n'est jamais une réussite.

{summary_table(ranks)}

MRR : 1 si la bonne page est toujours première, 0,5 si elle est toujours deuxième.

## Selon la forme de la requête

Nombre de requêtes dont la bonne page est en tête.

{kind_table(questions, ranks)}

## L'écart est-il solide ?

Écart sur la part de requêtes dont la bonne page est en tête. L'intervalle vient d'un bootstrap : on tire de nouveau
les requêtes au sort, avec remise, 5 000 fois. S'il contient zéro, l'écart peut venir du seul choix des requêtes.

{gap_table(ranks)}

## Les requêtes ratées

Avec les trois signaux ensemble.

{miss_table(engine, questions, ranks[HYBRID])}
"""


# ---------------------------------------------------------------- competing pages


def pair_row(pair: Pair) -> list[str]:
    pages = f"`{pair.keep.path}`<br>`{pair.other.path}`"
    advice = f"**{pair.advice}** : {ADVICE[pair.advice].format(keep=pair.keep.path)}"
    return [pages, advice, str(len(pair.queries)), decimal(pair.similarity)]


def competition_report(engine: Engine, queries: Sequence[str]) -> str:
    pairs = find_pairs(engine, queries)
    head = f"""# Quelles pages se font concurrence ?

{len(queries)} requêtes cibles, sur un site de {len(engine.pages)} pages. Deux pages sont en concurrence sur une
requête quand leurs scores atteignent tous les deux {percent(CLOSE)} du meilleur. La première page citée passe devant
au moins aussi souvent que l'autre.
"""
    if not pairs:
        return head + "\nAucune paire à signaler.\n"
    details = []
    for pair in pairs:
        rows = [[quoted(row.query), decimal(row.keep_score), decimal(row.other_score)] for row in pair.queries]
        title = f"### `{pair.keep.path}` et `{pair.other.path}`"
        details.append(f"{title}\n\n{table(['Requête', 'Première', 'Seconde'], rows)}")
    header = ["Pages", "Piste", "Requêtes partagées", "Ressemblance des textes"]
    detail = "\n\n".join(details)
    return f"""{head}
{table(header, [pair_row(pair) for pair in pairs], text_columns=2)}

Ce sont des pistes, pas des décisions. Avant de fusionner deux pages, regarder dans Search Console laquelle reçoit
les clics, et vérifier les liens qui pointent vers chacune.

## Le détail, requête par requête

{detail}
"""
