"""Prépare les données de Statistique Canada pour l'application.

Utilisation :  python preparer_donnees.py 13100972-fra.zip
Le fichier se télécharge ici : https://www150.statcan.gc.ca/n1/tbl/csv/13100972-fra.zip
"""
import re
import sys
import zipfile

import pandas as pd

# Les 27 indicateurs du fichier (tous gardés) : code, nom affiché, thème, sens (+1 = plus c'est haut, mieux c'est)
INDICATEURS = {
    "Santé perçue, très bonne ou excellente": ("SANTE", "Se dit en très bonne santé", "État de santé", +1),
    "Santé perçue, passable ou mauvaise": ("SANTE_MAUVAISE", "Se dit en santé passable ou mauvaise", "État de santé", -1),
    "Santé mentale perçue, très bonne ou excellente": ("SANTE_MENTALE", "Se dit en très bonne santé mentale", "État de santé", +1),
    "Santé mentale perçue, passable ou mauvaise": ("SANTE_MENTALE_MAUVAISE", "Se dit en santé mentale passable ou mauvaise", "État de santé", -1),
    "Satisfaction à l'égard de la vie, satisfait(e) ou très satisfait(e)": ("SATISFACTION", "Satisfait de sa vie", "État de santé", +1),
    "Stress perçu dans la vie, la plupart des journées assez ou extrêmement stressantes": ("STRESS", "Stress élevé au quotidien", "État de santé", -1),
    "Arthrite": ("ARTHRITE", "Arthrite", "Maladies", -1),
    "Asthme": ("ASTHME", "Asthme", "Maladies", -1),
    "Diabète": ("DIABETE", "Diabète", "Maladies", -1),
    "Hypertension": ("HYPERTENSION", "Hypertension", "Maladies", -1),
    "Maladie pulmonaire obstructive chronique (MPOC; 35 ans et plus)": ("MPOC", "MPOC (maladie pulmonaire, 35 ans et plus)", "Maladies", -1),
    "Trouble de l'humeur": ("HUMEUR", "Trouble de l'humeur (ex. dépression)", "Maladies", -1),
    "Trouble d’anxiété": ("ANXIETE", "Trouble d'anxiété", "Maladies", -1),
    "Indice de masse corporelle autodéclaré corrigées,  embonpoint": ("EMBONPOINT", "Embonpoint", "Habitudes de vie", -1),
    "Indice de masse corporelle autodéclaré corrigées, obèse": ("OBESITE", "Obésité", "Habitudes de vie", -1),
    "Fume actuellement, tous les jours ou à l'occasion": ("TABAC", "Fumeurs", "Habitudes de vie", -1),
    "Fume actuellement, tous les jours": ("TABAC_QUOTIDIEN", "Fument tous les jours", "Habitudes de vie", -1),
    "Consommation abusive d'alcool": ("ALCOOL", "Consommation excessive d'alcool", "Habitudes de vie", -1),
    "Consommation de cannabis, 12 derniers mois": ("CANNABIS", "Cannabis (12 derniers mois)", "Habitudes de vie", -1),
    "Fréquence de consommation de cannabis au cours des 12 derniers mois, quotidiennement ou presque quotidiennement":
        ("CANNABIS_QUOTIDIEN", "Cannabis tous les jours ou presque", "Habitudes de vie", -1),
    "A déjà utilisé une e-cigarette ou un appareil de vapotage": ("VAPOTAGE_DEJA", "A déjà vapoté", "Habitudes de vie", -1),
    "A utilisé une e-cigarette ou un appareil de vapotage au cours des 30 derniers jours": ("VAPOTAGE", "Vapotage (30 derniers jours)", "Habitudes de vie", -1),
    "Consommation de fruits et légumes, 5 fois ou plus par jour": ("FRUITS_LEGUMES", "Fruits et légumes 5 fois par jour", "Habitudes de vie", +1),
    "Sentiment d'appartenance à la communauté locale, plutôt fort ou très fort": ("APPARTENANCE", "Fort sentiment d'appartenance", "Vie sociale et soins", +1),
    "Vaccination contre la grippe au cours des 12 derniers mois": ("VACCIN", "Vacciné contre la grippe", "Vie sociale et soins", +1),
    "Allaitement, a commencé à allaiter": ("ALLAITEMENT", "Allaitement commencé (mères)", "Vie sociale et soins", +1),
    "Allaitement exclusif, au moins 6 mois": ("ALLAITEMENT_EXCLUSIF", "Allaitement exclusif 6 mois (mères)", "Vie sociale et soins", +1),
}
# Les 9 caractéristiques (toutes gardées) : elles deviennent 9 colonnes
CARACTERISTIQUES = {
    "Pourcentage": "pct",
    "Limite inférieure de l'intervalle de confiance de 95 %, pourcentage": "pct_min",
    "Limite supérieure de l'intervalle de confiance de 95 %, pourcentage": "pct_max",
    "Nombre de personnes": "nombre",
    "Limite inférieure de l'intervalle de confiance de 95 %, nombre de personnes": "nombre_min",
    "Limite supérieure de l'intervalle de confiance de 95 %, nombre de personnes": "nombre_max",
    "Statistiquement différent du taux du Canada": "diff_canada",
    "Statistiquement différent du taux provincial": "diff_province",
    "Statistiquement différent de la période de référence précédente": "diff_periode",
}
PROVINCES = {"10": "Terre-Neuve-et-Labrador", "11": "Île-du-Prince-Édouard", "12": "Nouvelle-Écosse",
             "13": "Nouveau-Brunswick", "24": "Québec", "35": "Ontario", "46": "Manitoba", "47": "Saskatchewan",
             "48": "Alberta", "59": "Colombie-Britannique", "60": "Yukon", "61": "Territoires du Nord-Ouest", "62": "Nunavut"}


def code_geo(dguid):
    """Code géographique tiré du DGUID (certains DGUID du fichier sont tronqués : on les corrige)."""
    if dguid.endswith("A000011124"):
        return "CA"
    if "A0002" in dguid:
        return dguid[-2:]
    return dguid[-4:]


def nom_court(nom):
    nom = nom.rsplit(", ", 1)[0] if ", " in nom else nom
    for motif in [r"^Circonscription sanitaire (régionale )?(du comté et de la cité de |du comté et du district de |du district de |"
                  r"du district d'|du district |des comtés de |du comté de |de la cité de |de la cité d'|de l'|de la |du |des |de |d')?",
                  r"^Région sanitaire (de |du |d')?", r"^Région (de la |du |de l'|des |de )?", r" Health Service Delivery Area$"]:
        nom = re.sub(motif, "", nom)
    nom = nom.replace(" et du ", " et ").replace(" et de ", " et ")
    return nom[0].upper() + nom[1:]


def preparer(chemin_zip):
    """Nettoyage du fichier de Statistique Canada (voir la section 2.2 du rapport). Aucune ligne utile n'est retirée :
    tous les sexes, les 27 indicateurs et les 9 caractéristiques sont gardés."""
    # Op. 1 : lire tout en texte (garde les codes « .. », « x » et les DGUID intacts)
    # Op. 3 : ne lire que les 9 colonnes utiles (les 9 autres sont vides, constantes, en double ou des codes internes)
    colonnes = ["PÉRIODE DE RÉFÉRENCE", "GÉO", "DGUID", "Groupe d'âge", "Sexe", "Indicateurs", "Caractéristiques", "VALEUR", "STATUS"]
    with zipfile.ZipFile(chemin_zip) as z:
        with z.open("13100972.csv") as f:
            brut = pd.read_csv(f, sep=";", usecols=colonnes, dtype=str, encoding="utf-8-sig")
    print(f"Fichier brut : {len(brut):,} lignes".replace(",", " "))

    # Op. 2 : VALEUR en nombres ; chaque case vide doit avoir une raison (.., x ou F)
    brut["valeur"] = pd.to_numeric(brut["VALEUR"], errors="coerce")
    assert brut.loc[brut["valeur"].isna(), "STATUS"].isin(["..", "x", "F"]).all(), "case vide sans raison"

    # Toutes les lignes sont gardées (3 sexes, 27 indicateurs, 9 caractéristiques)
    df = brut.copy()
    assert set(df["Indicateurs"]) == set(INDICATEURS) and set(df["Caractéristiques"]) == set(CARACTERISTIQUES)
    df["caracteristique"] = df["Caractéristiques"].map(CARACTERISTIQUES)

    # Op. 4 : code de lieu tiré de la fin du DGUID (certains DGUID sont coupés au début) ; niveau, province, nom court
    df["geo_code"] = df["DGUID"].map(code_geo)
    df["niveau"] = df["geo_code"].map(lambda c: "Canada" if c == "CA" else "Province" if len(c) == 2 else "Région")
    df["province"] = df["geo_code"].map(lambda c: "Canada" if c == "CA" else PROVINCES[c[:2]])
    df["region"] = df.apply(lambda r: nom_court(r["GÉO"]) if r["niveau"] == "Région" else r["GÉO"], axis=1)
    assert df.groupby("geo_code")["GÉO"].nunique().max() == 1, "un code de lieu a plusieurs noms"

    # Op. 5 : aucun doublon sur la combinaison (période, lieu, âge, sexe, indicateur, caractéristique)
    assert not df.duplicated(subset=["PÉRIODE DE RÉFÉRENCE", "geo_code", "Groupe d'âge", "Sexe", "Indicateurs", "Caractéristiques"]).any(), "doublons"

    # Op. 6 : format long -> format large (une ligne par chiffre, 9 colonnes)
    cles = ["PÉRIODE DE RÉFÉRENCE", "geo_code", "niveau", "province", "region", "Groupe d'âge", "Sexe", "Indicateurs"]
    n_comb = len(df.drop_duplicates(cles))
    # (les combinaisons entièrement vides disparaissent ici : elles n'ont aucune valeur à ranger)
    large = df.pivot_table(index=cles, columns="caracteristique", values="valeur", aggfunc="first").reset_index()
    qualite = df[df["caracteristique"] == "pct"].set_index(cles)["STATUS"].fillna("OK").rename("qualite")
    large = large.merge(qualite.reset_index(), on=cles)
    large.columns.name = None
    print(f"Combinaisons : {n_comb:,} ; avec au moins une valeur : {len(large):,}".replace(",", " "))

    # Op. 7 : supprimer les combinaisons sans pourcentage (.., x, F), sans imputation
    large = large.dropna(subset=["pct"])
    print(f"Combinaisons supprimées (sans pourcentage) : {n_comb - len(large):,}".replace(",", " "))
    # Op. 8 : les chiffres « E » sont gardés (colonne qualite), l'application les signale

    # Op. 9 : noms clairs, thème et sens (+1 : plus haut = mieux ; -1 : plus haut = moins bien)
    info = large["Indicateurs"].map(INDICATEURS)
    large["code"] = info.str[0]
    large["indicateur"] = info.str[1]
    large["theme"] = info.str[2]
    large["sens"] = info.str[3]
    large = large.rename(columns={"PÉRIODE DE RÉFÉRENCE": "periode", "Groupe d'âge": "age", "Sexe": "sexe"})
    large = large[["periode", "niveau", "province", "region", "geo_code", "age", "sexe", "theme", "code", "indicateur", "sens",
                   "pct", "pct_min", "pct_max", "nombre", "nombre_min", "nombre_max", "qualite",
                   "diff_canada", "diff_province", "diff_periode"]]

    # Op. 10 : contrôles automatiques
    assert large["pct"].between(0, 100).all(), "pourcentage hors de 0-100"
    assert (large["pct_min"] <= large["pct_max"]).all(), "bornes inversées"
    assert ((large["pct_min"] <= large["pct"]) & (large["pct"] <= large["pct_max"])).all(), "pourcentage hors de sa marge d'erreur"
    assert not large.duplicated(subset=["periode", "geo_code", "age", "sexe", "code"]).any(), "plusieurs lignes pour une combinaison"
    return large.sort_values(["periode", "geo_code", "code", "age", "sexe"]).reset_index(drop=True)


if __name__ == "__main__":
    donnees = preparer(sys.argv[1] if len(sys.argv) > 1 else "13100972-fra.zip")
    donnees.to_csv("data/sante_regions.csv", index=False)
    print(f"Fichier préparé : {len(donnees):,} lignes -> data/sante_regions.csv".replace(",", " "))
