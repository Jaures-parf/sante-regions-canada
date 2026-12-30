"""Mesure la stabilité des décisions de l'onglet « Priorités d'intervention » (section 3.2 du rapport).

Utilisation :  python verifier_stabilite.py

Chaque pourcentage (et chaque nombre de personnes) est tiré au hasard à l'intérieur de sa marge d'erreur
(loi normale, erreur standard = largeur de l'intervalle de confiance à 95 % / 3,92), 1 000 fois.
À chaque tirage, l'indice de besoin et la décision de chaque région sont recalculés avec les mêmes règles que
l'application ; on compte la part des tirages qui redonnent la décision d'origine.
"""
import numpy as np
import pandas as pd

TIRAGES = 1000
d = pd.read_csv("data/sante_regions.csv", dtype={"geo_code": str})
SENS = d.drop_duplicates("code").set_index("code")["sens"].to_dict()
ORDRE = list(d.drop_duplicates("code")["code"])
DECISIONS = {"soins": ["DIABETE", "HYPERTENSION", "ARTHRITE", "HUMEUR", "ANXIETE", "ASTHME", "MPOC", "SANTE_MAUVAISE", "SANTE_MENTALE_MAUVAISE"],
             "prevention": ["TABAC", "TABAC_QUOTIDIEN", "VAPOTAGE", "VAPOTAGE_DEJA", "ALCOOL", "CANNABIS_QUOTIDIEN", "OBESITE"]}
r = d[(d.niveau == "Région") & (d.age == "Total, 18 ans et plus") & (d.periode == "2023/2024") & (d.sexe == "Les deux sexes")].copy()
r["es"] = (r.pct_max - r.pct_min) / 3.92
r["es_n"] = (r.nombre_max - r.nombre_min) / 3.92
rng = np.random.default_rng(1)


def classer(type_, P, N, n_pire, codes):
    Z = (P - P.mean()) / P.std(ddof=1) * pd.Series({c: -SENS[c] for c in codes})
    ok = Z.notna().sum(axis=1) >= int(np.ceil(2 * len(codes) / 3))
    ind = Z[ok].mean(axis=1)
    cas = N.reindex(ind.index).sum(axis=1, min_count=1)
    med_i, q75, med_c = ind.median(), ind.quantile(0.75), cas.median()
    if type_ == "soins":
        cl = np.where((ind >= med_i) & (cas >= med_c), "clinique", np.where(ind >= med_i, "mobile", np.where(cas >= med_c, "capacite", "aucun")))
    else:
        npr = n_pire.reindex(ind.index).fillna(0)
        cl = np.where((ind >= q75) | (npr >= 2), "prioritaire", np.where(ind >= med_i, "ciblee", "habituelle"))
    return pd.Series(cl, index=ind.index)


lignes = []
for portee in ["Québec", "Canada"]:
    b = r if portee == "Canada" else r[r.province == portee]
    publies, n_reg = b.groupby("code")["pct"].count(), b.geo_code.nunique()
    dispo = [c for c in ORDRE if publies.get(c, 0) >= max(4, 0.6 * n_reg)]
    for type_, defaut in DECISIONS.items():
        codes = [c for c in defaut if c in dispo]
        bb = b[b.code.isin(codes)]
        tab = lambda col: bb.pivot_table(index="geo_code", columns="code", values=col).reindex(columns=codes)
        P0 = tab("pct"); E = tab("es").reindex(P0.index).fillna(0).values
        N0 = tab("nombre").reindex(P0.index); EN = tab("es_n").reindex(P0.index).fillna(0).values
        n_pire = bb.assign(p=(bb.diff_canada * bb.code.map(SENS)) < 0).groupby("geo_code")["p"].sum()
        base = classer(type_, P0, N0, n_pire, codes)
        meme = np.mean([(classer(type_, P0 + rng.standard_normal(P0.shape) * E, N0 + rng.standard_normal(N0.shape) * EN, n_pire, codes)
                         .reindex(base.index) == base).values for _ in range(TIRAGES)], axis=0)
        meme = pd.Series(meme, index=base.index)
        lignes.append({"territoire": portee, "décision": type_, "régions": len(base), "même décision (moyenne)": f"{100 * meme.mean():.1f} %",
                       "régions stables à 90 % ou plus": f"{100 * (meme >= 0.9).mean():.0f} %", "Outaouais": f"{100 * meme.get('2407', np.nan):.1f} %"})
print(pd.DataFrame(lignes).to_string(index=False))
