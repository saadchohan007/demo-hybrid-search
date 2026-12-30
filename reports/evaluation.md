# Quel signal trouve la bonne page ?

50 requêtes dont la bonne page est connue, sur un site de 26 pages.
À score égal, la mauvaise page compte comme devant : une égalité n'est jamais une réussite.

| Signaux | Bonne page en tête | Dans les 3 premières | MRR |
| :-- | --: | --: | --: |
| BM25 seul | 66 % | 76 % | 0,73 |
| N-grammes seuls | 76 % | 88 % | 0,83 |
| Titre et adresse seuls | 48 % | 60 % | 0,56 |
| BM25 + n-grammes | 78 % | 84 % | 0,83 |
| Les trois ensemble | 78 % | 84 % | 0,83 |

MRR : 1 si la bonne page est toujours première, 0,5 si elle est toujours deuxième.

## Selon la forme de la requête

Nombre de requêtes dont la bonne page est en tête.

| Forme de la requête | Exemple | BM25 seul | N-grammes seuls | Titre et adresse seuls | BM25 + n-grammes | Les trois ensemble |
| :-- | :-- | --: | --: | --: | --: | --: |
| mots exacts | « pots percés » | 9/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| autre forme | « livrer une plante » | 5/10 | 7/10 | 5/10 | 7/10 | 7/10 |
| faute de frappe | « bouturer potos » | 9/10 | 9/10 | 7/10 | 10/10 | 10/10 |
| question longue | « combien de fois faut-il arroser un cactus en hiver ? » | 9/10 | 8/10 | 2/10 | 9/10 | 9/10 |
| synonyme | « arbuste qui se dégarnit » | 1/10 | 4/10 | 0/10 | 3/10 | 3/10 |

## L'écart est-il solide ?

Écart sur la part de requêtes dont la bonne page est en tête. L'intervalle vient d'un bootstrap : on tire de nouveau
les requêtes au sort, avec remise, 5 000 fois. S'il contient zéro, l'écart peut venir du seul choix des requêtes.

| Les trois ensemble, face à… | Lecture | Écart en points | Intervalle à 95 % |
| :-- | :-- | --: | --: |
| BM25 seul | écart net | +12 | +4 à +22 |
| N-grammes seuls | trop peu pour conclure | +2 | −8 à +12 |
| Titre et adresse seuls | écart net | +30 | +16 à +44 |
| BM25 + n-grammes | aucun écart | 0 | 0 à 0 |

## Les requêtes ratées

Avec les trois signaux ensemble.

| Requête | Forme | Page attendue | Page mise en tête | Place de la bonne page |
| :-- | :-- | :-- | :-- | --: |
| « floraison orchidée » | autre forme | `/guides/refleurir-orchidee` | `/boutique/engrais` | 2 |
| « humidifier l'air de la pièce » | autre forme | `/guides/humidite-air` | `/guides/plantes-piece-sombre` | 2 |
| « tuteurer un monstera » | autre forme | `/guides/entretien-monstera` | `/boutique/monstera` | 4 |
| « je pars deux semaines en août, comment faire pour que mes plantes aient assez d'eau ? » | question longue | `/guides/arrosage-vacances` | `/guides/bouturer-pothos` | 4 |
| « petites mouches noires dans la terre » | synonyme | `/guides/moucherons-terreau` | `/guides/engrais-plantes-vertes` | 4 |
| « garder ses plantes en vie pendant les congés » | synonyme | `/guides/arrosage-vacances` | `/guides/ficus-perd-feuilles` | 7 |
| « quand vais-je recevoir mon achat » | synonyme | `/infos/livraison` | `/guides/engrais-plantes-vertes` | 7 |
| « fertilisant pour plantes d'appartement » | synonyme | `/boutique/engrais` ou `/guides/engrais-plantes-vertes` | `/guides/quand-rempoter` | 6 |
| « dupliquer gratuitement une plante » | synonyme | `/guides/bouturer-pothos` | `/guides/cochenilles` | 25 |
| « arbuste qui se dégarnit » | synonyme | `/guides/ficus-perd-feuilles` | `/infos/plante-abimee` | 3 |
| « substrat aéré pour plantes d'appartement » | synonyme | `/guides/terreau-drainage` | `/boutique/plantes-grasses` | 18 |

---

Pages et requêtes inventées pour cette démonstration.
