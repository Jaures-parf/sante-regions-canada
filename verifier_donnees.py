"""Vérifie la fiabilité des données de l'application (section 3.1 du rapport).

Utilisation :  python verifier_donnees.py 13100972-fra.zip

1. Reproductibilité : refait le nettoyage et compare au fichier data/sante_regions.csv.
2. Exactitude : relit le fichier officiel de Statistique Canada, indépendamment du nettoyage, et compare
   chaque pourcentage, ses bornes, le nombre de personnes et le verdict « différent du Canada ».
3. Cohérence : somme des provinces = Canada ; somme des régions = province ; pourcentages dans leurs bornes.
"""
import sys
import zipfile

import numpy as np
import pandas as pd

import preparer_donnees as pdn

chemin_zip = sys.argv[1] if len(sys.argv) > 1 else "13100972-fra.zip"
final = pd.read_csv("data/sante_regions.csv", dtype={"geo_code": str})

# 1. Reproductibilité
refait = pdn.preparer(chemin_zip).reset_index(drop=True)
refait = pd.read_csv(pd.io.common.StringIO(refait.to_csv(index=False)), dtype={"geo_code": str})
print("1. Nettoyage refait identique au fichier de l'application :", refait.equals(final))

# 2. Exactitude : comparaison avec le fichier officiel, ligne par ligne
CAR = {"Pourcentage": "pct", "Limite inférieure de l'intervalle de confiance de 95 %, pourcentage": "pct_min",
       "Limite supérieure de l'intervalle de confiance de 95 %, pourcentage": "pct_max", "Nombre de personnes": "nombre",
       "Statistiquement différent du taux du Canada": "diff_canada"}
with zipfile.ZipFile(chemin_zip) as z, z.open("13100972.csv") as f:
    brut = pd.read_csv(f, sep=";", dtype=str, encoding="utf-8-sig",
                       usecols=["PÉRIODE DE RÉFÉRENCE", "DGUID", "Groupe d'âge", "Sexe", "Indicateurs", "Caractéristiques", "VALEUR"])
brut = brut[brut["Caractéristiques"].isin(CAR)]
brut = brut.assign(car=brut["Caractéristiques"].map(CAR), geo_code=brut["DGUID"].map(pdn.code_geo),
                   code=brut["Indicateurs"].map({k: v[0] for k, v in pdn.INDICATEURS.items()}),
                   v=pd.to_numeric(brut["VALEUR"], errors="coerce"))
large = brut.pivot_table(index=["PÉRIODE DE RÉFÉRENCE", "geo_code", "Groupe d'âge", "Sexe", "code"], columns="car", values="v", aggfunc="first")
large.index.names = ["periode", "geo_code", "age", "sexe", "code"]
j = final.set_index(["periode", "geo_code", "age", "sexe", "code"]).join(large, rsuffix="_officiel")
print(f"2. Lignes de l'application retrouvées dans le fichier officiel : {j['pct_officiel'].notna().sum()} / {len(j)}")
for c in CAR.values():
    egal = ((j[c] - j[c + "_officiel"]).abs() < 1e-9) | (j[c].isna() & j[c + "_officiel"].isna())
    print(f"   {c:12s} identiques : {egal.sum()} / {len(j)}")

# 3. Cohérence interne
print("3. Pourcentages dans leur marge d'erreur :", f"{100 * ((final.pct >= final.pct_min) & (final.pct <= final.pct_max)).mean():.1f} %")
q = final[(final.periode == "2023/2024") & (final.age == "Total, 18 ans et plus") & (final.sexe == "Les deux sexes")]
ca = q[q.niveau == "Canada"].set_index("code")["nombre"]
pr = q[q.niveau == "Province"].groupby("code")["nombre"].agg(["sum", "count"])
r = (pr.loc[pr["count"] == 13, "sum"] / ca).dropna()
print(f"   Somme des 13 provinces / Canada : de {r.min():.4f} à {r.max():.4f} ({len(r)} indicateurs)")
nreg = final[(final.periode == "2023/2024") & (final.niveau == "Région")].groupby("province")["geo_code"].nunique()
rg = q[q.niveau == "Région"].groupby(["province", "code"])["nombre"].agg(["sum", "count"])
rg = rg[rg["count"] == rg.index.get_level_values(0).map(nreg)]
rr = (rg["sum"] / q[q.niveau == "Province"].set_index(["province", "code"])["nombre"]).dropna()
print(f"   Somme des régions / province : de {rr.min():.3f} à {rr.max():.3f} ({len(rr)} cas)")
