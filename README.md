# Santé de la population par région au Canada

[English version](README.en.md)

**Un tableau de bord qui transforme 2 millions de lignes de Statistique Canada en réponses pour 102 régions : où va-t-on moins bien qu'au Canada, est-ce sûr, et où agir en premier ?**

![Évolution d'un indicateur en Outaouais, avec sa marge d'erreur](captures/evolution.png)

## Le problème

Une direction de santé publique doit choisir où placer ses efforts. Les chiffres existent, mais dans un fichier trop gros pour un tableur, et chacun a une marge d'erreur qu'on oublie facilement. L'application donne un **niveau de preuve** à chaque conclusion : solide, à confirmer ou non établi.

*Mise en situation : le client visé est la Direction de santé publique du CISSS de l'Outaouais.*

## Ce que l'application permet

| Onglet | Question |
|---|---|
| Portrait | Sur quels points la région va-t-elle mieux ou moins bien que le Canada ? Quel âge viser ? |
| Explorer les données | Où se situe la région, et quels indicateurs vont ensemble ? |
| Comparer | Comment se place-t-elle face à sa province et au Canada, avec la marge d'erreur ? |
| Évolution | La situation s'améliore-t-elle ? |
| Facteurs de risque | Combien de personnes de plus que si la région avait le taux canadien ? |
| Priorités d'intervention | Où renforcer les soins, où faire campagne ? |

## Les résultats

- **En Outaouais**, l'alcool excessif augmente nettement (17,2 % à 24,0 % depuis 2019/2020) et le sentiment d'appartenance recule (59,3 % à 50,3 %).
- **Les 18 à 34 ans** ne sont que 26 % des adultes de la région, mais 52 % de ceux qui ont déjà vapoté.
- **Un modèle à trois facteurs** (cannabis quotidien, hypertension, stress élevé) explique environ la moitié des écarts de santé entre régions : R² de 0,52 en validation croisée répétée. Le bruit du sondage plafonne tout modèle à environ 0,79.

## La rigueur derrière les chiffres

- **Aucune donnée inventée** : les valeurs manquantes sont retirées, jamais imputées, car Statistique Canada les a jugées non publiables.
- **Données vérifiées** : `verifier_donnees.py` compare les 134 686 pourcentages à la source officielle.
- **Décisions testées** : `verifier_stabilite.py` tire 1 000 fois chaque chiffre dans sa marge d'erreur. Les décisions restent les mêmes dans 84 à 94 % des cas en moyenne.
- **Un seul bon test ne suffit pas** : le premier découpage donnait un R² de 0,66. Sur 200 découpages, la médiane tombe à 0,51.
- **Application testée** : `pytest` ouvre chaque province, chaque période et chaque population.

## Les limites

- Un lien entre régions ne dit rien sur un individu et ne prouve pas une cause.
- La méthode de l'enquête a changé en 2022 : les comparaisons avant et après demandent de la prudence.
- Le rôle du stress n'apparaît que dans la période récente et reste à confirmer.

## Lancer l'application

Avec Python 3.10 ou plus récent :

```bash
pip install -r requirements.txt
streamlit run app.py
```

Pour les tests : `pip install pytest` puis `pytest` (`COMPLET=1 pytest` parcourt les 102 régions).

## Mettre à jour les données

Télécharger le fichier CSV complet du [tableau 13-10-0972-01](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=1310097201), puis :

```bash
python preparer_donnees.py 13100972-fra.zip
python verifier_donnees.py 13100972-fra.zip
```

## Contenu

| Élément | Rôle |
|---|---|
| `app.py` | Application Streamlit |
| `notebook/` | Analyse complète, en 7 étapes, avec les sorties |
| `rapport/rapport.pdf` | Synthèse illustrée |
| `preparer_donnees.py`, `verifier_donnees.py`, `verifier_stabilite.py` | Préparation et contrôles |
| `data/` | Données préparées |
| `tests/` | Tests de l'application |

## Contexte

Projet réalisé en équipe de trois, cours INF5103 (Concepts statistiques pour la science des données), Université du Québec en Outaouais, automne 2026. J'ai participé à toutes les étapes : dans l'équipe, chacun a travaillé sur l'ensemble du projet pour en maîtriser toute la chaîne.

Source : Statistique Canada, tableau 13-10-0972-01, Enquête sur la santé dans les collectivités canadiennes, reproduit et adapté selon la Licence ouverte de Statistique Canada. Cela ne constitue pas une approbation de ce produit par Statistique Canada.

**Compétences :** Python, pandas, Streamlit, Plotly, statistique inférentielle, régression, validation croisée, tests automatisés.
