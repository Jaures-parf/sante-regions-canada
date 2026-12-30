# Population health by region in Canada

[Version française](README.md)

**A dashboard that turns 2 million rows from Statistics Canada into answers for 102 health regions: where are people worse off than the national average, how sure are we, and where should we act first?**

![Trend of one indicator in Outaouais, with its margin of error](captures/evolution.png)

## The problem

A public health department must decide where to focus. The figures exist, but in a file too large for a spreadsheet, and each one has a margin of error that is easily forgotten. The app gives every conclusion a **level of evidence**: solid, to be confirmed or not established.

*Scenario: the intended client is the public health department of the CISSS de l'Outaouais. The interface is in French.*

## What the app answers

| Tab | Question |
|---|---|
| Portrait | Where is the region better or worse off than Canada? Which age group to target? |
| Explorer les données | Where does the region stand, and which indicators move together? |
| Comparer | How does it compare with its province and Canada, margin of error included? |
| Évolution | Is the situation improving? |
| Facteurs de risque | How many more people are affected than at the national rate? |
| Priorités d'intervention | Where to strengthen care, where to run campaigns? |

## Findings

- **In Outaouais**, heavy drinking has clearly increased (17.2% to 24.0% since 2019/2020) and the sense of belonging has dropped (59.3% to 50.3%).
- **People aged 18 to 34** are only 26% of the region's adults, but 52% of those who have ever vaped.
- **A three-factor model** (daily cannabis use, hypertension, high stress) explains about half of the health differences between regions: R² of 0.52 in repeated cross-validation. Survey noise caps any model at about 0.79.

## The rigour behind the numbers

- **No invented data**: missing values are removed, never imputed, because Statistics Canada deemed them unfit to publish.
- **Verified data**: `verifier_donnees.py` checks all 134,686 percentages against the official source.
- **Tested decisions**: `verifier_stabilite.py` redraws each figure 1,000 times within its margin of error. Decisions stay the same 84 to 94% of the time on average.
- **One good test is not enough**: the first split gave an R² of 0.66. Over 200 splits, the median falls to 0.51.
- **Tested app**: `pytest` opens every province, survey period and population.

## Limitations

- A link between regions says nothing about individuals and does not prove causation.
- The survey method changed in 2022, so before-and-after comparisons call for caution.
- The role of stress appears only in the latest period and needs confirming.

## Run it

With Python 3.10 or later:

```bash
pip install -r requirements.txt
streamlit run app.py
```

For the tests: `pip install pytest`, then `pytest` (`COMPLET=1 pytest` covers all 102 regions).

## Update the data

Download the full CSV file of [table 13-10-0972-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1310097201) in French, then:

```bash
python preparer_donnees.py 13100972-fra.zip
python verifier_donnees.py 13100972-fra.zip
```

## Contents

| Item | Purpose |
|---|---|
| `app.py` | Streamlit app |
| `notebook/` | Full seven-step analysis with outputs (in French) |
| `rapport/rapport.pdf` | Illustrated summary (in French) |
| `preparer_donnees.py`, `verifier_donnees.py`, `verifier_stabilite.py` | Data preparation and checks |
| `data/` | Prepared data |
| `tests/` | App tests |

## Context

Team project (three people), Statistics for Data Science course INF5103, Université du Québec en Outaouais, fall 2026. I contributed to every stage: each team member worked across the whole project so that everyone would master the full workflow.

Source: Statistics Canada, Table 13-10-0972-01, Canadian Community Health Survey, reproduced and adapted under the Statistics Canada Open Licence. This does not constitute an endorsement by Statistics Canada of this product.

**Skills:** Python, pandas, Streamlit, Plotly, inferential statistics, regression, cross-validation, automated testing.
