# Recherche hybride : quelle page répond, quelles pages se gênent ?

Un petit moteur de recherche en Python, sans aucune bibliothèque à installer, sur un site inventé de 26 pages.
Il répond à trois questions de SEO et de GEO (visibilité dans les réponses des moteurs IA) :

1. **Quelle page, et quel passage, répond à une requête ?** Un moteur IA reprend souvent un passage, pas une page entière.
2. **Quel signal aide vraiment ?** Mots exacts (BM25), orthographe proche (n-grammes de lettres) ou titre : chacun est
   mesuré seul, puis avec les autres.
3. **Quelles pages se font concurrence ?** Le rapport repère les pages d'un même site qui visent la même requête
   (cannibalisation) et propose une piste pour chaque paire.

*[Short version in English](#in-english)*

## Résultat

### Quel signal trouve la bonne page ?

50 requêtes de test, écrites avec leur bonne page avant le premier calcul. Aucun réglage ensuite.

| Signaux | Bonne page en tête | Dans les 3 premières | MRR |
| :-- | --: | --: | --: |
| BM25 seul | 66 % | 76 % | 0,73 |
| N-grammes seuls | 76 % | 88 % | 0,83 |
| Titre et adresse seuls | 48 % | 60 % | 0,56 |
| BM25 + n-grammes | 78 % | 84 % | 0,83 |
| Les trois ensemble | 78 % | 84 % | 0,83 |

MRR : 1 si la bonne page est toujours première, 0,5 si elle est toujours deuxième.

- **BM25 ne suffit pas.** Les trois signaux ensemble mettent la bonne page en tête pour 78 % des requêtes, contre 66 % avec
  BM25 seul. Intervalle à 95 % de l'écart, par bootstrap : +4 à +22 points.
- **Le gain vient des n-grammes.** Ils rapprochent « bouturage » de « bouturer », ce que BM25 ne voit pas. Seuls, ils font
  presque aussi bien que les trois ensemble : 2 points d'écart, trop peu pour conclure.
- **Le titre n'ajoute rien ici.** Seul, il réussit les 10 requêtes en mots exacts. Ajouté aux deux autres signaux, il ne
  change pas le total.
- **Les synonymes restent le point faible** : 3 bonnes réponses sur 10, dont une par chance (« inoffensifs » partage
  quatre lettres avec « dieffenbachia »). Rien ne relie « fertilisant » à « engrais ». Ce serait le travail d'un modèle
  d'embeddings, laissé de côté pour que tout tourne hors ligne.

### Quelles pages se gênent ?

Extrait du rapport, sur 34 requêtes cibles :

| Pages | Piste | Pourquoi |
| :-- | :-- | :-- |
| `/guides/arroser-monstera`<br>`/guides/frequence-arrosage-monstera` | **Fusionner** | Deux versions du même guide, au coude à coude sur 5 requêtes. |
| `/guides/comment-rempoter`<br>`/guides/quand-rempoter` | **Préciser** | Même sujet, mais deux questions. |
| `/boutique/monstera`<br>`/guides/frequence-arrosage-monstera` | **Garder les deux** | L'une vend, l'autre explique. À surveiller : le guide d'arrosage fait jeu égal avec la boutique sur « acheter un monstera ». |

Les rapports complets, produits par le code : [ce que chaque signal apporte](reports/evaluation.md) et
[les pages qui se font concurrence](reports/competition.md).

## Essayer

Python 3.10 ou plus récent (testé avec 3.14). Rien à installer.

```bash
git clone https://github.com/saadchohan007/demo-hybrid-search
cd demo-hybrid-search
python -m hybrid_search search "feuilles jaunes monstera"
python -m hybrid_search evaluate
python -m hybrid_search compete
python -m unittest
```

La première commande affiche les pages, le détail des signaux et le passage retenu :

```text
1. /guides/feuilles-jaunes  0,83  (mots 0,99 · orthographe 0,84 · titre 0,67)
   [Que faire des feuilles jaunes] Une feuille jaune ne redevient pas verte. Coupez-la à la base, corrigez la …
2. /guides/frequence-arrosage-monstera  0,64  (mots 0,59 · orthographe 1,00 · titre 0,33)
   [Monstera : à quelle fréquence l'arroser ?] Faut-il arroser un monstera chaque semaine ? Cela dépend de la …
3. /guides/pourquoi-feuilles-jaunissent  0,63  (mots 0,78 · orthographe 0,76 · titre 0,33)
   [Pourquoi les feuilles de mes plantes jaunissent-elles ?] Vos plantes ont des feuilles jaunes ? Dans la …
```

Avec vos propres pages, un dossier de fichiers `.html` et une liste de requêtes, une par ligne :

```bash
python -m hybrid_search --site mon_dossier compete --queries mes_requetes.txt
```

## Comment ça marche

| Étape | Choix | Fichier |
| :-- | :-- | :-- |
| Découper | Un passage par intertitre. Menus et pieds de page sont ignorés. | [`pages.py`](hybrid_search/pages.py) |
| Nettoyer | Accents, élisions (« l'eau »), pluriels, mots vides. | [`text.py`](hybrid_search/text.py) |
| Noter | BM25 écrit à la main, n-grammes de 3 à 5 lettres (TF-IDF, cosinus), part des mots présents dans le titre. | [`signals.py`](hybrid_search/signals.py) |
| Réunir | Moyenne simple des trois notes, de 0 à 1. Une page vaut son meilleur passage. | [`engine.py`](hybrid_search/engine.py) |
| Mesurer | Place de la bonne page, MRR, bootstrap. À égalité, la mauvaise page compte comme devant. | [`evaluation.py`](hybrid_search/evaluation.py) |
| Comparer | Pages au coude à coude sur une requête, puis ressemblance de leurs textes. | [`competition.py`](hybrid_search/competition.py) |

Deux choix à connaître :

- **Une moyenne, pas une fusion par rangs (RRF).** Pour dire que deux pages se gênent, il faut la distance entre elles.
  Les rangs l'effacent.
- **« Quand » et « comment » restent dans la requête.** « Quand rempoter » et « comment rempoter » sont deux intentions,
  donc deux pages.

## Limites

- Pages et requêtes sont inventées. Ces chiffres montrent une méthode, ils ne prédisent rien sur un vrai site.
- La part de fautes de frappe et de synonymes est choisie (10 requêtes de chaque forme), pas observée. Elle pèse sur le total.
- Les notes sont relatives : la première page reçoit une note élevée même quand aucune ne répond vraiment.
- Les seuils du rapport de concurrence sont réglés à la main sur ce petit site.
- Une piste n'est pas une décision : avant de fusionner deux pages, il faut regarder leurs clics et leurs liens.

## Qui écrit le code

Le code, les pages et les requêtes sont écrits avec un agent de code IA (Claude Code). Je fixe le périmètre, les règles
et les contrôles. Les tests vérifient les calculs, les données d'exemple et les chiffres de cette page.

## In English

A small search engine in plain Python, with nothing to install, on an invented French site of 26 pages. It ranks pages
and passages with three signals (hand-written BM25, character n-grams, title words), measures what each one brings on 50
test queries, and lists the pages that compete for the same query, with a lead for each pair: merge, clarify or keep both.

Together, the three signals put the right page first for 78% of the queries, against 66% for BM25 alone (95% bootstrap
interval of the gap: +4 to +22 points). Character n-grams alone do almost as well (76%). Synonyms remain the weak spot,
because none of these signals understands meaning. The data is made up: the figures show a method, not what to expect on
a real site.

The code is written with an AI coding agent (Claude Code). I set the scope, the rules and the checks.

## Licence

[MIT](LICENSE)
