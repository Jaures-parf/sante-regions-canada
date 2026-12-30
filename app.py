"""Santé de la population par région sociosanitaire au Canada — tableau de bord pour la santé publique.

Lancement : streamlit run app.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Santé des régions", layout="wide")

# ---------------------------------------------------------------------------
# Couleurs et style
# ---------------------------------------------------------------------------
BLEU, ROUGE, GRIS, ORANGE, VERT = "#2a78d6", "#d03b3b", "#a9a79f", "#eb6834", "#1baf7a"
FONCE, TEXTE, DOUX, CLAIR = "#0b4f6c", "#16212b", "#5b6670", "#c9cfd6"
# Bouton « télécharger en image » en haute définition (3 fois la taille affichée), sans les autres boutons
CONFIG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 3},
          "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d",
                                     "resetScale2d", "hoverClosestCartesian", "hoverCompareCartesian", "toggleSpikelines"]}


# ---------------------------------------------------------------------------
# Compatibilité : l'application doit marcher avec les anciennes et les nouvelles versions de Streamlit et de Plotly
# ---------------------------------------------------------------------------
def _version(texte):
    return tuple(int(n) for n in re.findall(r"\d+", texte)[:2])


V_ST, V_PLOTLY = _version(st.__version__), _version(plotly.__version__)
LARGEUR = {"width": "stretch"} if V_ST >= (1, 50) else {"use_container_width": True}   # pleine largeur
CLIC = V_ST >= (1, 35)                     # clic sur un graphique pour choisir une région
COINS = V_PLOTLY >= (5, 19)                # barres aux coins arrondis


def coins(rayon=4):
    return {"cornerradius": rayon} if COINS else {}


def relancer():
    (st.rerun if hasattr(st, "rerun") else st.experimental_rerun)()


def tableau(df, **options):
    """Tableau pleine largeur, quelle que soit la version de Streamlit."""
    st.dataframe(df, **LARGEUR, **options)

st.markdown(f"""
<style>
.block-container {{padding-top: 1.2rem; max-width: 1280px;}}
.bandeau {{background: {FONCE}; color: white; border-radius: 14px; padding: 22px 28px; margin-bottom: 14px;}}
.bandeau h1 {{color: white; font-size: 1.9rem; margin: 0 0 4px 0; padding: 0;}}
.bandeau p {{color: #d6e6f2; margin: 0; font-size: 1rem;}}
.question {{color: {FONCE}; font-size: 1.15rem; font-weight: 600; margin: 6px 0 2px 0;}}
.methode {{color: {DOUX}; font-size: .9rem; margin-bottom: 12px;}}
.resume {{background: #eef4fb; border-radius: 12px; padding: 14px 20px; font-size: 1.05rem; line-height: 1.6; margin: 4px 0 16px 0;}}
.alerte {{background: #fdf1e9; border-radius: 12px; padding: 12px 18px; font-size: .98rem; line-height: 1.5; margin: 4px 0 14px 0;}}
.carte {{background: white; border: 1px solid #e3e8ee; border-radius: 12px; padding: 14px 16px; height: 100%;
        box-shadow: 0 1px 3px rgba(16,33,43,.06); margin-bottom: 10px;}}
.carte .titre {{color: {DOUX}; font-size: .9rem; margin-bottom: 4px; min-height: 1.2em;}}
.carte .valeur {{font-size: 1.9rem; font-weight: 700; color: {TEXTE}; line-height: 1.15;}}
.carte .ref {{color: {DOUX}; font-size: .86rem; margin: 4px 0 6px 0;}}
.petite .valeur {{font-size: 1.35rem;}}
.badge {{display: inline-block; border-radius: 20px; padding: 3px 12px; font-size: .85rem; font-weight: 600;}}
.mieux {{background: #e1edfb; color: #184f95;}}
.moins {{background: #fbe3e3; color: #9b2525;}}
.pareil {{background: #eeede9; color: #52514e;}}
.aide {{color: {DOUX}; font-size: .9rem;}}
.pistes {{background: #eaf7f1; border-left: 5px solid #1baf7a; border-radius: 10px; padding: 12px 18px; margin: 8px 0 16px 0; line-height: 1.55;}}
.pistes .t {{font-weight: 700; color: #0f6b4a; font-size: 1.05rem;}}
.etape {{background: #f4f7fa; border-radius: 12px; padding: 12px 14px; height: 100%; border-top: 4px solid {BLEU};}}
.etape b {{color: {FONCE};}}
.cm td, .cm tr, .cm {{border: none !important;}}
.niv {{display: inline-block; border-radius: 4px; padding: 0 7px; font-size: .78rem; font-weight: 700; letter-spacing: .02em;
       text-transform: uppercase; vertical-align: 1px;}}
.niv.ok {{background: #dcefe6; color: #0f6b4a;}} .niv.att {{background: #fbeed9; color: #8a5a00;}} .niv.non {{background: #eceef0; color: #4a5560;}}
h3 {{color: {FONCE};}}
</style>
""", unsafe_allow_html=True)


def nb(x, d=1):
    """Nombre au format français (virgule décimale, espace pour les milliers) ; « — » si la valeur manque."""
    if x is None or pd.isna(x):
        return "—"
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def de_(mot):
    """« de » ou « d' » devant un nom de lieu (de Montréal, d'Outaouais)."""
    return ("d'" if str(mot)[:1].lower() in "aeiouyhéèêàâîôû" else "de ") + str(mot)


def pts(v):
    """« point » ou « points » selon la valeur (accord à partir de 2)."""
    return "points" if abs(v) >= 2 else "point"


def pc(x, d=1):
    return "—" if x is None or pd.isna(x) else nb(x, d) + " %"


def carte(titre, valeur, ref="", badge=None, petite=False):
    b = f"<span class='badge {badge[0]}'>{badge[1]}</span>" if badge else ""
    return (f"<div class='carte{' petite' if petite else ''}'><div class='titre'>{titre}</div><div class='valeur'>{valeur}</div>"
            f"<div class='ref'>{ref}</div>{b}</div>")


def entete(question, methode):
    st.markdown(f"<div class='question'>{question}</div><div class='methode'>{methode}</div>", unsafe_allow_html=True)


def mise_en_page(fig, hauteur=420):
    """Style commun ; garde les marges et la position de légende déjà choisies pour un graphique (titre, annotations)."""
    m, lg = fig.layout.margin, fig.layout.legend
    fig.update_layout(height=hauteur, margin=dict(l=m.l if m.l is not None else 10, r=m.r if m.r is not None else 20,
                                                  t=m.t if m.t is not None else 30, b=m.b if m.b is not None else 10),
                      plot_bgcolor="white", paper_bgcolor="white", font=dict(color=TEXTE, size=13),
                      legend=dict(orientation="h", y=lg.y if lg.y is not None else 1.0, yanchor="bottom", x=0, title=None),
                      hoverlabel=dict(bgcolor="white"), separators=", ")
    fig.update_xaxes(gridcolor="#eef0f2", zeroline=False)
    fig.update_yaxes(gridcolor="#eef0f2", zeroline=False)
    return fig


def graphique(fig, hauteur=420, cle=None, cliquable=False):
    """Affiche un graphique pleine largeur. S'il est cliquable, renvoie la sélection (clic sur une région)."""
    fig = mise_en_page(fig, hauteur)
    if cliquable and CLIC:
        return st.plotly_chart(fig, **LARGEUR, config=CONFIG, on_select="rerun", selection_mode="points", key=cle)
    st.plotly_chart(fig, **LARGEUR, config=CONFIG)
    return None


# ---------------------------------------------------------------------------
# Données
# ---------------------------------------------------------------------------
@st.cache_data
def charger():
    d = pd.read_csv(Path(__file__).parent / "data" / "sante_regions.csv", dtype={"geo_code": str})
    # erreur standard tirée de l'intervalle de confiance à 95 % : IC = p ± 1,96 × ES
    d["es"] = (d["pct_max"] - d["pct_min"]) / (2 * 1.96)
    return d


d = charger()
PERIODES = sorted(d["periode"].unique())
TOUS = "Total, 18 ans et plus"
AGES = ["18 à 34 ans", "35 à 49 ans", "50 à 64 ans", "65 ans et plus"]
ind = d[["code", "indicateur", "theme", "sens"]].drop_duplicates("code")
NOM = dict(zip(ind["code"], ind["indicateur"]))
SENS = dict(zip(ind["code"], ind["sens"]))
THEMES = ["État de santé", "Maladies", "Habitudes de vie", "Vie sociale et soins"]
ORDRE = list(ind.assign(t=ind["theme"].map(THEMES.index)).sort_values(["t", "indicateur"])["code"])
CIBLE = "SANTE"                 # « se dit en très bonne santé » : sert à mesurer le lien de chaque facteur avec la santé


# Actions de santé publique associées à chaque indicateur (pour les pistes de décision)
ACTIONS = {
    "TABAC": "aide à l'arrêt du tabac",
    "TABAC_QUOTIDIEN": "aide à l'arrêt du tabac",
    "VAPOTAGE": "prévention du vapotage chez les jeunes adultes",
    "VAPOTAGE_DEJA": "prévention du vapotage chez les jeunes adultes",
    "ALCOOL": "campagnes sur l'alcool, intervention brève",
    "CANNABIS": "information et réduction des méfaits",
    "CANNABIS_QUOTIDIEN": "prévention et services en dépendance",
    "OBESITE": "saine alimentation et activité physique",
    "EMBONPOINT": "saine alimentation et activité physique",
    "FRUITS_LEGUMES": "accès aux fruits et légumes",
    "HYPERTENSION": "dépistage et suivi de la tension",
    "DIABETE": "dépistage et prévention du diabète",
    "STRESS": "soutien psychosocial",
    "SANTE_MENTALE": "services de santé mentale de proximité",
    "SANTE_MENTALE_MAUVAISE": "services de santé mentale de proximité",
    "ANXIETE": "accès aux services en santé mentale",
    "HUMEUR": "accès aux services en santé mentale",
    "SATISFACTION": "soutien au bien-être",
    "APPARTENANCE": "liens communautaires (organismes, loisirs, accueil)",
    "VACCIN": "accès à la vaccination antigrippale",
    "ALLAITEMENT": "soutien à l'allaitement",
    "ALLAITEMENT_EXCLUSIF": "soutien à l'allaitement exclusif",
    "ASTHME": "suivi respiratoire et qualité de l'air",
    "MPOC": "suivi respiratoire et arrêt du tabac",
    "ARTHRITE": "activité physique adaptée",
    "SANTE": "agir sur les facteurs de risque",
    "SANTE_MAUVAISE": "agir sur les facteurs de risque",
}


SOLIDE = "<span class='niv ok'>Solide</span>"
ACONF = "<span class='niv att'>À confirmer</span>"
NONET = "<span class='niv non'>Non établi</span>"


def action(code):
    return ACTIONS.get(code, "examiner les causes localement")


def pistes(lignes, titre="Pistes de décision"):
    """Encadré de suggestions calculées à partir des chiffres affichés."""
    if not lignes:
        return
    items = "".join(f"<li>{l}</li>" for l in lignes)
    st.markdown(f"<div class='pistes'><div class='t'>{titre}</div><ul style='margin:6px 0 4px 0'>{items}</ul>"
                f"<span class='aide'>Calculé pour {nom} ({periode}, {sexe.lower()}). À valider avec l'équipe de santé publique.</span></div>",
                unsafe_allow_html=True)


VERDICT = {1: "plus haut", -1: "plus bas", 0: "pareil"}


def verdict(diff, sens):
    """Verdict publié par Statistique Canada (−1 = plus bas, 0 = pas de différence nette, +1 = plus haut), traduit en mieux / moins bien."""
    if pd.isna(diff) or diff == 0:
        return "pareil", "Comparable au Canada"
    return ("mieux", "Mieux que le Canada") if diff * sens > 0 else ("moins", "Moins bien que le Canada")


# ---------------------------------------------------------------------------
# Barre latérale
# ---------------------------------------------------------------------------
provinces = d[d["niveau"] == "Province"].drop_duplicates("geo_code").sort_values("geo_code")
LISTE_PROV = list(provinces["province"])
NOM_GEO = d.drop_duplicates("geo_code").set_index("geo_code")["region"].to_dict()
TOUTE = " (toute la province)"


def regions_de(province, per):
    r = d[(d["niveau"] == "Région") & (d["province"] == province) & (d["periode"] == per)].drop_duplicates("geo_code")
    return r.sort_values("region")


def choix_regions(province, per):
    return [province + TOUTE] + list(regions_de(province, per)["region"])


def region_par_defaut(province, per):
    ch = choix_regions(province, per)
    return "Outaouais" if "Outaouais" in ch else (ch[1] if len(ch) > 1 else ch[0])


# Valeurs de départ, puis navigation demandée par un clic sur un graphique (avant de créer les menus).
# Le menu des régions a une clé propre à chaque province (« f_region_Québec », « f_region_Ontario »…) :
# quand on change de province, c'est un nouveau menu qui s'affiche, avec la bonne liste et une région par défaut.
ss = st.session_state
ss.setdefault("f_periode", PERIODES[-1])
ss.setdefault("f_prov", "Québec")
ss.setdefault("f_sexe", "Les deux sexes")
if "aller_a" in ss:
    cible = ss.pop("aller_a")
    p_cible = d.loc[d["geo_code"] == cible, "province"].iloc[0]
    ss["f_prov"] = p_cible
    ss["f_region_" + p_cible] = NOM_GEO[cible]

with st.sidebar:
    st.markdown("## Santé des régions")
    st.caption("Tableau de bord pour les directions de santé publique")
    st.markdown("**1. Choisissez le territoire**")
    prov = st.selectbox("Province ou territoire", LISTE_PROV, key="f_prov")
    cle_region = "f_region_" + prov
    choix = choix_regions(prov, ss["f_periode"])
    if ss.get(cle_region) not in choix:
        ss[cle_region] = region_par_defaut(prov, ss["f_periode"])
    nom_choisi = st.selectbox("Région sociosanitaire", choix, key=cle_region,
                              help="« Toute la province » = la province entière.")
    st.markdown("**2. Précisez au besoin**")
    periode = st.selectbox("Période de l'enquête", PERIODES, key="f_periode",
                           help="Deux années d'enquête par période.")
    sexe = st.selectbox("Population", ["Les deux sexes", "Femmes", "Hommes"], key="f_sexe")
    st.divider()
    legende_barre = st.empty()          # rempli plus bas, quand les chiffres de la région sont calculés

regions = regions_de(prov, periode)
if nom_choisi.endswith(TOUTE) or nom_choisi not in set(regions["region"]):
    geo = provinces.loc[provinces["province"] == prov, "geo_code"].iloc[0]
    nom = prov
else:
    geo = regions.loc[regions["region"] == nom_choisi, "geo_code"].iloc[0]
    nom = nom_choisi
code_prov = geo[:2]
est_region = geo != code_prov
avec_prov = est_region and nom != prov          # la province apporte une comparaison différente de la région


def aller_vers(evenement):
    """Clic sur une région dans un graphique : on la choisit dans le panneau de gauche."""
    try:
        points = evenement.selection.points if evenement else []
    except AttributeError:
        points = []
    if points:
        code = points[0].get("customdata")
        code = code[0] if isinstance(code, (list, tuple)) else code
        if code and code != geo and code in NOM_GEO:
            ss["aller_a"] = code
            relancer()


ds = d[d["sexe"] == sexe]                       # le sexe choisi dans le panneau de gauche
dp = ds[(ds["periode"] == periode) & (ds["age"] == TOUS)]
region = dp[dp["geo_code"] == geo].set_index("code")
canada = dp[dp["geo_code"] == "CA"].set_index("code")
province = dp[dp["geo_code"] == code_prov].set_index("code")

niveau_txt = f"Région sociosanitaire ({prov})" if est_region else "Province ou territoire"
st.markdown(f"<div class='bandeau'><h1>Santé de la population — {nom}</h1>"
            f"<p>{niveau_txt} · période {periode} · adultes de 18 ans et plus · {sexe.lower()} · "
            f"{len(region)} indicateurs publiés</p></div>", unsafe_allow_html=True)

# Comparaison avec le Canada (utilisée par plusieurs onglets)
t = region.join(canada[["pct", "pct_min", "pct_max"]], rsuffix="_ca", how="inner")
t["ecart"] = t["pct"] - t["pct_ca"]
t["classe"] = [verdict(v, s_)[0] for v, s_ in zip(t["diff_canada"], t["sens"])]
t["lecture"] = [verdict(v, s_)[1] for v, s_ in zip(t["diff_canada"], t["sens"])]
t = t.reindex([c for c in ORDRE if c in t.index])
n_m, n_b, n_p = int((t["classe"] == "mieux").sum()), int((t["classe"] == "moins").sum()), int((t["classe"] == "pareil").sum())

# Légende de la barre latérale, avec les chiffres du territoire choisi
with legende_barre.container():
    st.markdown(f"**Les couleurs pour {nom}**")
    st.markdown(f"<span class='badge mieux'>Mieux : {n_m}</span> <span class='badge moins'>Moins bien : {n_b}</span> "
                f"<span class='badge pareil'>Comparable : {n_p}</span>", unsafe_allow_html=True)
    st.markdown(f"<span class='aide'>{len(t)} indicateurs comparés au Canada ({periode}). "
                "Mieux / moins bien = écart plus grand que la marge d'erreur.</span>", unsafe_allow_html=True)
    st.caption(f"Données : Statistique Canada, tableau 13-10-0972-01 · {len(d):,} chiffres · Streamlit {st.__version__}".replace(",", " "))

autres_reg = regions_de(prov, periode)
exemple = next((r_ for r_ in autres_reg["region"] if r_ != nom), None)
with st.expander(f"Mode d'emploi ({nom}, {periode}, {sexe.lower()})", expanded=False):
    etapes_aide = [
        f"**Territoire** : {nom}" + (f" ({prov} : {len(autres_reg)} régions)" if est_region and len(autres_reg) > 1 else "")
        + ". Changez-le à gauche : tout se recalcule.",
        f"**Encadré bleu** : l'essentiel. Ici, {n_m} indicateurs mieux que le Canada, {n_b} moins bien.",
        "**Encadré vert** : les décisions suggérées.",
        "**Niveau de preuve** : " + SOLIDE + " · " + ACONF + " · " + NONET + ".",
    ]
    if exemple and CLIC:
        etapes_aide.append(f"**Astuce** : cliquez sur une région dans un graphique (ex. {exemple}) pour l'afficher.")
    st.markdown("\n".join(f"{i}. {e}" for i, e in enumerate(etapes_aide, 1)))

if region.empty or t.empty:
    dispo_p = sorted(ds.loc[(ds["geo_code"] == geo) & (ds["age"] == TOUS), "periode"].unique())
    dispo_s = sorted(d.loc[(d["geo_code"] == geo) & (d["periode"] == periode) & (d["age"] == TOUS), "sexe"].unique())
    st.warning(f"Aucun chiffre comparable au Canada pour {nom} ({sexe.lower()}, {periode}). "
               + (f"Périodes disponibles : {', '.join(dispo_p)}. " if dispo_p else "")
               + (f"Populations disponibles : {', '.join(x_.lower() for x_ in dispo_s)}." if dispo_s else ""))
    st.stop()

onglets = st.tabs(["Portrait", "Explorer les données", "Comparer", "Évolution",
                   "Facteurs de risque", "Priorités d'intervention"])

def executer(onglet, fonction, titre):
    """Affiche un onglet. Si un chiffre indispensable manque pour ce choix de filtres, on l'explique au lieu d'afficher une erreur."""
    with onglet:
        try:
            fonction()
        except Exception as e:      # les signaux internes de Streamlit (relance, arrêt) doivent passer
            if "streamlit" in type(e).__module__ or type(e).__name__ in ("RerunException", "StopException"):
                raise
            import traceback
            traceback.print_exc()
            st.markdown(f"<div class='alerte secours'>« {titre} » : chiffre non publié pour <b>{nom}</b> ({periode}, {sexe.lower()}). "
                        "Essayez une autre période, « Les deux sexes » ou un autre territoire.</div>", unsafe_allow_html=True)



# ---------------------------------------------------------------------------
# 1. Portrait
# ---------------------------------------------------------------------------
def onglet_0():
    forts = t[t["classe"] == "mieux"].sort_values("ecart", key=abs, ascending=False)
    faibles = t[t["classe"] == "moins"].sort_values("ecart", key=abs, ascending=False)
    phrase = f"Sur {len(t)} indicateurs, {nom} fait <b>mieux que le Canada pour {n_m}</b>, <b>moins bien pour {n_b}</b>, pareil pour {n_p}."
    if len(forts):
        phrase += "<br><b>Points forts :</b> " + ", ".join(f"{NOM[c].lower()} ({pc(r.pct)} / Canada {pc(r.pct_ca)})" for c, r in forts.head(3).iterrows()) + "."
    if len(faibles):
        phrase += "<br><b>À surveiller :</b> " + ", ".join(f"{NOM[c].lower()} ({pc(r.pct)} / Canada {pc(r.pct_ca)})" for c, r in faibles.head(3).iterrows()) + "."
    st.markdown(f"<div class='resume'>{phrase}</div>", unsafe_allow_html=True)
    lp = []
    for c, r in faibles.head(3).iterrows():
        prec = " (chiffre « E », à confirmer)" if r.qualite == "E" else ""
        lp.append(f"<b>Priorité — {NOM[c].lower()}</b> : {action(c)}{prec}.")
    if len(forts):
        c0 = forts.index[0]
        lp.append(f"<b>À préserver — {NOM[c0].lower()}</b> : maintenir ce qui fonctionne.")
    if not len(faibles):
        lp.append("Aucun point faible net : <b>maintenir la surveillance</b> (voir « Évolution »).")
    pistes(lp)

    # Les 4 chiffres clés changent avec le territoire : la santé générale, puis les plus grands écarts avec le Canada
    cles = [c for c in ["SANTE"] if c in t.index]
    for c in list(faibles.index[:2]) + list(forts.index[:2]) + list(t["ecart"].abs().sort_values(ascending=False).index):
        if c not in cles:
            cles.append(c)
    cols = st.columns(4)
    for col, code in zip(cols, cles[:4]):
        if code in t.index:
            r = t.loc[code]
            pers = f" · {nb(r.nombre, 0)} pers." if pd.notna(r.nombre) else ""
            col.markdown(carte(NOM[code], pc(r.pct), f"Canada : {pc(r.pct_ca)}{pers}<br>Marge : {nb(r.pct_min)} à {nb(r.pct_max)}",
                               (r.classe, r.lecture)), unsafe_allow_html=True)

    st.markdown(f"### Les {len(t)} indicateurs {de_(nom)} comparés au Canada")
    st.markdown(f"<div class='methode'>{periode} · {sexe.lower()} · trait noir = Canada.</div>", unsafe_allow_html=True)
    g = t[::-1]
    lab_g = [NOM[c] for c in g.index]
    fig = go.Figure()
    for cl, coul, txt in [("mieux", BLEU, "Mieux que le Canada"), ("moins", ROUGE, "Moins bien que le Canada"), ("pareil", GRIS, "Pas de différence nette")]:
        m = (g["classe"] == cl).to_numpy()
        if not m.any():
            continue
        gg = g[m]
        fig.add_bar(y=[NOM[c] for c in gg.index], x=gg["pct"], orientation="h", marker=dict(color=coul, **coins(4)),
                    name=f"{txt} ({int(m.sum())})", text=[pc(v) for v in gg["pct"]], textposition="inside", insidetextanchor="start",
                    textfont=dict(color="white", size=13), customdata=np.c_[gg["pct_min"], gg["pct_max"], gg["pct_ca"]],
                    hovertemplate="<b>%{y}</b><br>" + nom + " : %{x:.1f} % (marge d'erreur : %{customdata[0]:.1f} à %{customdata[1]:.1f})"
                                  "<br>Canada : %{customdata[2]:.1f} %<extra></extra>")
    fig.add_scatter(y=lab_g, x=g["pct_ca"], mode="markers", name="Canada",
                    marker=dict(symbol="line-ns", size=20, line=dict(width=3, color=TEXTE)),
                    hovertemplate="Canada : %{x:.1f} %<extra></extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=lab_g, automargin=True)
    fig.update_xaxes(title="% des adultes", range=[0, min(100, max(g["pct"].max(), g["pct_ca"].max()) + 5)])
    fig.update_layout(barmode="overlay", bargap=0.25)
    graphique(fig, 40 * len(g) + 110)
    sans_ca = [f"{NOM[c].lower()} ({pc(region.loc[c, 'pct'])})" for c in region.index if c not in t.index and c in NOM]
    if sans_ca:
        st.markdown(f"<span class='aide'>Non comparés (pas de valeur canadienne) : {', '.join(sans_ca)}.</span>", unsafe_allow_html=True)
    peu_precis = [NOM[c] for c in t.index if t.loc[c, "qualite"] in ("E", "F")]
    if peu_precis:
        st.markdown(f"<div class='alerte'><b>Moins précis (« E »)</b> : {', '.join(peu_precis).lower()}.</div>", unsafe_allow_html=True)

    ages_dispo = ds[(ds["periode"] == periode) & (ds["geo_code"] == geo) & ds["age"].isin(AGES)]
    liste_p = [c for c in ORDRE if c in t.index]
    if ss.get("age_ind") not in liste_p:
        # par défaut : le point faible le plus marqué de la région (sinon le vapotage)
        ss["age_ind"] = faibles.index[0] if len(faibles) else ("VAPOTAGE_DEJA" if "VAPOTAGE_DEJA" in liste_p else liste_p[0])
    st.markdown("### Selon l'âge : qui viser en priorité ?")
    code_p = st.selectbox("Indicateur", liste_p, format_func=NOM.get, key="age_ind")
    st.markdown("<div class='methode'>Taux = P(concerné | âge) · Part des concernés = P(âge | concerné), par Bayes.</div>",
                unsafe_allow_html=True)
    a = ages_dispo[ages_dispo["code"] == code_p].set_index("age").reindex(AGES)
    taille = (ages_dispo["nombre"] / (ages_dispo["pct"] / 100)).groupby(ages_dispo["age"]).median().reindex(AGES)
    if a["pct"].notna().all() and taille.notna().all():
        pa = taille / taille.sum()                       # P(âge) : part de chaque groupe d'âge
        pf_a = a["pct"] / 100                            # P(concerné | âge)
        pa_f = pf_a * pa / (pf_a * pa).sum()             # Bayes : P(âge | concerné)
        haut, grand = pf_a.idxmax(), pa_f.idxmax()
        mauvais = SENS[code_p] < 0                       # indicateur défavorable (tabac…) ou favorable (satisfaction…)
        cible_a = haut if mauvais else pf_a.idxmin()     # groupe à viser : taux le plus haut d'un problème, le plus bas d'un atout
        # l'écart est net si la marge d'erreur du groupe visé ne touche celle d'aucun autre groupe
        if mauvais:
            net = all(a.loc[cible_a, "pct_min"] > a.loc[g, "pct_max"] for g in AGES if g != cible_a)
        else:
            net = all(a.loc[cible_a, "pct_max"] < a.loc[g, "pct_min"] for g in AGES if g != cible_a)
        c1, c2 = st.columns([1.3, 1])
        with c1:
            if net:
                txt = (f"{SOLIDE} Les <b>{cible_a.lower()}</b> se distinguent ({pc(100 * pf_a[cible_a])}, marges séparées) : "
                       "<b>groupe prioritaire</b>.")
            else:
                txt = (f"{NONET} Taux le plus {'haut' if mauvais else 'bas'} chez les {cible_a.lower()} ({pc(100 * pf_a[cible_a])}), "
                       "mais les marges se chevauchent : <b>aucun âge ne se distingue</b>.")
            st.markdown(f"<div class='resume'>{txt}</div>", unsafe_allow_html=True)
            if net:
                pistes([f"<b>Cibler d'abord les {cible_a.lower()}</b> : {action(code_p)}."])
            else:
                pistes([f"<b>Viser tous les adultes</b> : {action(code_p)}."])
            tb = pd.DataFrame({"Âge": AGES, "Part des adultes": [pc(100 * v) for v in pa],
                               "Taux": [pc(100 * v) for v in pf_a],
                               "Marge (IC 95 %)": [f"{nb(lo)} – {nb(hi)}" for lo, hi in zip(a["pct_min"], a["pct_max"])],
                               "Part des concernés": [pc(100 * v) for v in pa_f]})
            tableau(tb, hide_index=True)
        with c2:
            fig = go.Figure()
            fig.add_bar(x=AGES, y=100 * pf_a, name="Taux dans le groupe d'âge (avec marge d'erreur)", marker=dict(color=BLEU, **coins(4)),
                        error_y=dict(type="data", symmetric=False, array=a["pct_max"] - a["pct"], arrayminus=a["pct"] - a["pct_min"], color=TEXTE, width=4))
            fig.add_bar(x=AGES, y=100 * pa_f, name="Part des personnes concernées", marker=dict(color=ORANGE, **coins(4)),
                        text=[pc(100 * v, 0) for v in pa_f], textposition="outside", cliponaxis=False)
            fig.update_yaxes(title="%", range=[0, max(a["pct_max"].max(), 100 * pa_f.max()) * 1.2])
            graphique(fig, 340)
        # Lecture pour le gestionnaire : ce que disent le taux et la part des concernés, avec les chiffres affichés
        ecart_rep = 100 * (pa_f - pa)                    # poids parmi les concernés − poids dans la population
        sur = ecart_rep.idxmax()
        nom_i = NOM[code_p].lower()
        lignes = [
            f"<b>Taux</b> : sur 100 adultes de chaque âge, combien sont concernés par « {nom_i} ». "
            f"Le plus élevé : les {haut.lower()}, <b>{nb(100 * pf_a[haut], 0)} sur 100</b>.",
            f"<b>Part des concernés</b> : sur 100 personnes concernées, combien ont cet âge. "
            f"Le plus grand groupe : les {grand.lower()}, <b>{nb(100 * pa_f[grand], 0)} sur 100</b> "
            f"(ils font {pc(100 * pa[grand], 0)} des adultes).",
        ]
        if ecart_rep[sur] >= 1:
            lignes.append(f"Les {sur.lower()} pèsent plus parmi les concernés ({pc(100 * pa_f[sur], 0)}) que dans la population "
                          f"({pc(100 * pa[sur], 0)}) : ils sont <b>surreprésentés</b>.")
        else:
            lignes.append("Chaque âge pèse à peu près autant parmi les concernés que dans la population : "
                          "<b>tous les âges sont touchés de la même façon</b>.")
        if mauvais:
            lignes.append("<b>Pour décider</b> : le taux dit quel âge est <b>le plus à risque</b> ; la part dit <b>où se trouvent "
                          "le plus de personnes à aider</b>"
                          + (f". Ici, c'est le même groupe : les {haut.lower()}." if haut == grand else
                             f". Ici : les {haut.lower()} pour le risque, les {grand.lower()} pour le nombre."))
        else:
            lignes.append(f"<b>Pour décider</b> : c'est un indicateur favorable ; le groupe à soutenir est celui au taux le plus bas, "
                          f"les <b>{pf_a.idxmin().lower()}</b> ({nb(100 * pf_a.min(), 0)} sur 100).")
        st.markdown("<div class='alerte'><b>Comment lire ces chiffres</b><ul style='margin:4px 0 0 0'>"
                    + "".join(f"<li>{l_}</li>" for l_ in lignes) + "</ul></div>", unsafe_allow_html=True)
    elif a["pct"].notna().any():
        dispo_a = a[a["pct"].notna()]
        manque = [a_ for a_ in AGES if a_ not in dispo_a.index]
        st.markdown(f"<div class='resume'>Non publié pour : {', '.join(m_.lower() for m_ in manque)} (trop peu de répondants). "
                    "Part des concernés non calculable.</div>", unsafe_allow_html=True)
        tableau(pd.DataFrame({"Âge": dispo_a.index, "Taux": [pc(v) for v in dispo_a["pct"]],
                                   "Marge (IC 95 %)": [f"{nb(lo)} – {nb(hi)}" for lo, hi in zip(dispo_a["pct_min"], dispo_a["pct_max"])]}),
                hide_index=True)
    else:
        avec_age = [NOM[c_].lower() for c_ in liste_p if ages_dispo.loc[ages_dispo["code"] == c_, "pct"].notna().sum() == 4][:5]
        st.markdown(f"<div class='resume'>« {NOM[code_p]} » non publié par âge pour {nom}. "
                    + (f"Publiés pour les 4 âges : {', '.join(avec_age)}." if avec_age else
                       "Aucun indicateur publié par âge : choisissez un territoire plus grand.")
                    + "</div>", unsafe_allow_html=True)

    # Exporter les chiffres de la région (s'ouvre dans Excel)
    st.divider()
    tout = d[d["geo_code"] == geo]
    col_x = ["periode", "region", "sexe", "age", "theme", "indicateur", "pct", "pct_min", "pct_max", "nombre", "qualite",
             "diff_canada", "diff_province", "diff_periode"]
    nom_f = re.sub(r"[^A-Za-z0-9]+", "_", nom.encode("ascii", "ignore").decode()).strip("_").lower() or "region"
    st.download_button(f"Télécharger tous les chiffres {de_(nom)} (CSV, {nb(len(tout), 0)} lignes, toutes périodes)",
                       tout[[c_ for c_ in col_x if c_ in tout.columns]].to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=f"sante_{nom_f}.csv", mime="text/csv")


executer(onglets[0], onglet_0, "Portrait")


# ---------------------------------------------------------------------------
# 2. Explorer les données : statistique descriptive
# ---------------------------------------------------------------------------
def onglet_1():
    st.markdown(f"<div class='question'>Où se situe {nom} parmi les régions ?</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([2, 1])
    n_par_ind = dp.loc[(dp["niveau"] == "Région") & dp["pct"].notna(), "code"].value_counts()
    liste_c = [c for c in ORDRE if c in canada.index and n_par_ind.get(c, 0) >= 5]      # au moins 5 régions pour décrire
    if ss.get("exp_ind") not in liste_c:
        ss["exp_ind"] = "SANTE" if "SANTE" in liste_c else liste_c[0]
    code_c = c1.selectbox("Indicateur", liste_c, format_func=NOM.get, key="exp_ind")
    toutes = dp[(dp["code"] == code_c) & (dp["niveau"] == "Région")]
    n_prov = int((toutes["geo_code"].str[:2] == code_prov).sum())
    if n_prov >= 4:
        portee = c2.radio("Régions comparées", [f"Régions de la province ({prov})", "Toutes les régions du Canada"], key=f"portee_{prov}")
    else:
        portee = "Toutes les régions du Canada"
        c2.markdown(f"<span class='aide'>{prov} : {n_prov} région{'s' if n_prov > 1 else ''}, comparaison avec tout le Canada.</span>",
                    unsafe_allow_html=True)
    s = toutes if portee.startswith("Toutes") else toutes[toutes["geo_code"].str[:2] == code_prov]
    s = s.sort_values("pct")
    x = s["pct"]
    portee_txt = f"de {prov}" if not portee.startswith("Toutes") else "du Canada"
    st.markdown(f"<div class='methode'>{len(s)} régions {portee_txt} · {periode} · {sexe.lower()}</div>", unsafe_allow_html=True)
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    iqr = q3 - q1
    bas_t, haut_t = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    moy, et, asy = x.mean(), x.std(ddof=1), x.skew()
    cv = 100 * et / moy if moy else np.nan
    mieux_haut = SENS[code_c] > 0
    lp = []
    if geo in set(s["geo_code"]):
        v_reg = float(s.loc[s["geo_code"] == geo, "pct"].iloc[0])
        rang = int((x > v_reg).sum() if mieux_haut else (x < v_reg).sum()) + 1   # 1er = la meilleure situation
        quart = ("premier quart" if rang <= len(s) / 4 else "dernier quart" if rang > 3 * len(s) / 4 else "dans la moyenne")
        phrase = (f"<b>{nom} : {pc(v_reg)}</b>, {rang}<sup>{'re' if rang == 1 else 'e'}</sup> sur {len(s)} "
                  f"(1<sup>re</sup> = meilleure) : <b>{quart}</b>. ")
        classe_ca = t.loc[code_c, "classe"] if code_c in t.index else "pareil"
        if rang > 3 * len(s) / 4 and classe_ca == "moins":
            lp.append(f"<b>Priorité</b> (dernier quart et moins bien que le Canada) : {action(code_c)}.")
        elif rang > 3 * len(s) / 4:
            lp.append(f"<b>Priorité modérée</b> : dernier quart, mais {'mieux que le' if classe_ca == 'mieux' else 'comparable au'} Canada.")
        elif rang <= len(s) / 4:
            lp.append("<b>Point fort</b> : documenter ce qui fonctionne et le partager.")
        else:
            lp.append("<b>Pas d'urgence</b> : suivre l'évolution.")
        if v_reg < bas_t or v_reg > haut_t:
            lp.append("<b>Valeur hors norme</b> : vérifier les causes locales.")
    else:
        phrase = f"{len(s)} régions décrites. "
    phrase += (f"Moitié des régions entre <b>{pc(q1)}</b> et <b>{pc(q3)}</b> : "
               f"{'très différentes' if cv > 30 else 'assez différentes' if cv > 15 else 'assez semblables'}.")
    st.markdown(f"<div class='resume'>{phrase}</div>", unsafe_allow_html=True)
    pistes(lp)

    g1, g2 = st.columns([1.5, 1])
    with g1:
        noms = s["region"] + np.where(portee.startswith("Toutes"), " (" + s["province"].str[:3] + ".)", "")
        fig = go.Figure(go.Bar(y=noms, x=x, orientation="h", customdata=s["geo_code"],
                               marker=dict(color=[BLEU if c == geo else CLAIR for c in s["geo_code"]], **coins(3)),
                               text=[pc(v) for v in x] if len(s) <= 30 else None, textposition="outside", cliponaxis=False,
                               textfont=dict(size=11, color=DOUX),
                               hovertemplate="<b>%{y}</b> : %{x:.1f} %<br><i>Cliquez pour afficher cette région</i><extra></extra>"))
        fig.add_vline(x=canada.loc[code_c, "pct"], line=dict(color=TEXTE, width=2))
        fig.add_annotation(x=canada.loc[code_c, "pct"], y=1, yref="paper", yanchor="bottom", showarrow=False,
                           text=f"<b>Canada {pc(canada.loc[code_c, 'pct'])}</b>", font=dict(color=TEXTE, size=12))
        fig.update_xaxes(title="% des adultes", range=[0, max(x.max(), canada.loc[code_c, "pct"]) * 1.15])
        fig.update_layout(margin=dict(t=40), clickmode="event+select")
        ev = graphique(fig, max(400, 18 * len(s) + 110), cle=f"barres_{geo}_{code_c}_{portee[:6]}_{periode}_{sexe}", cliquable=True)
        aller_vers(ev)
        aide_b = (f"Bleu = {nom} · " if geo in set(s["geo_code"]) else "")
        aide_b += "trait noir = Canada."
        if CLIC:
            aide_b += " Cliquez sur une barre pour afficher la région."
        st.markdown(f"<span class='aide'>{aide_b}</span>", unsafe_allow_html=True)
    with g2:
        st.markdown("**Les mesures**")
        mesures = [
            ("Moyenne", pc(moy), f"{nb(moy, 0)} adultes sur 100"),
            ("Médiane", pc(med), "moitié des régions en dessous"),
            ("Écart-type", nb(et) + " pts", "écart habituel à la moyenne"),
            ("Écart interquartile", nb(iqr) + " pts", "largeur de la moitié centrale"),
            ("Coefficient de variation", pc(cv, 0), "très variable" if cv > 30 else "assez variable" if cv > 15 else "peu variable"),
            ("Asymétrie", nb(asy, 2), "équilibrée" if abs(asy) < 0.5 else
             "quelques régions très hautes" if asy > 0 else "quelques régions très basses"),
            ("Plus bas", pc(x.min()), s.iloc[0]["region"]),
            ("Plus haut", pc(x.max()), s.iloc[-1]["region"]),
        ]
        for i in range(0, len(mesures), 2):
            a1, a2 = st.columns(2)
            a1.markdown(carte(*mesures[i], petite=True), unsafe_allow_html=True)
            a2.markdown(carte(*mesures[i + 1], petite=True), unsafe_allow_html=True)

    h1, h2 = st.columns(2)
    with h1:
        fig = go.Figure(go.Histogram(x=x, nbinsx=15, marker=dict(color=BLEU, line=dict(color="white", width=1)),
                                     hovertemplate="%{x} % : %{y} régions<extra></extra>"))
        fig.add_vline(x=moy, line=dict(color=ORANGE, width=3))
        fig.add_vline(x=med, line=dict(color=TEXTE, width=2, dash="dash"))
        if geo in set(s["geo_code"]):
            fig.add_vline(x=v_reg, line=dict(color=BLEU, width=3, dash="dot"))
        fig.update_xaxes(title="% des adultes")
        fig.update_yaxes(title="nombre de régions", dtick=1 if len(s) < 40 else None)
        fig.update_layout(title=dict(text="Histogramme des régions", font=dict(size=14)), margin=dict(t=50))
        graphique(fig, 320)
        st.markdown("<span class='aide'>Orange = moyenne · tirets noirs = médiane"
                    + (f" · pointillé bleu = {nom}" if geo in set(s["geo_code"]) else "") + ".</span>", unsafe_allow_html=True)
    with h2:
        dedans = x[(x >= bas_t) & (x <= haut_t)]
        hors = s[(x < bas_t) | (x > haut_t)]
        fig = go.Figure(go.Box(y=[""], q1=[q1], median=[med], q3=[q3], lowerfence=[dedans.min()], upperfence=[dedans.max()],
                               orientation="h", name="", fillcolor="rgba(42,120,214,.35)", line=dict(color=BLEU), hoverinfo="skip", showlegend=False))
        fig.add_scatter(x=hors["pct"], y=[""] * len(hors), mode="markers", marker=dict(color=ROUGE, size=9), text=hors["region"],
                        hovertemplate="%{text} : %{x:.1f} %<extra></extra>", showlegend=False)
        fig.update_layout(title=dict(text="Boîte à moustaches", font=dict(size=14)), margin=dict(t=50))
        fig.update_xaxes(title="% des adultes")
        graphique(fig, 200)
        txt = ", ".join(f"{r.region} ({pc(r.pct)})" for r in hors.itertuples()) if len(hors) else "aucune"
        st.markdown(f"<span class='aide'>Hors norme (hors de {nb(bas_t)} – {nb(haut_t)} %) : <b>{txt}</b>.</span>", unsafe_allow_html=True)

    reg = dp[dp["niveau"] == "Région"].pivot_table(index=["geo_code", "region"], columns="code", values="pct").reset_index()
    st.divider()
    st.markdown("<div class='question'>Quels indicateurs vont ensemble ? (matrice de corrélation)</div>", unsafe_allow_html=True)
    dispo_m = [c for c in ORDRE if c in reg.columns and reg[c].notna().sum() >= 20]
    if ss.get("mat_ind") is None or not set(ss["mat_ind"]) <= set(dispo_m):
        ss["mat_ind"] = [c for c in ["SANTE", "SANTE_MENTALE", "STRESS", "HYPERTENSION", "DIABETE", "OBESITE", "TABAC", "ALCOOL",
                                     "APPARTENANCE"] if c in dispo_m]
    cle = st.multiselect("Indicateurs", dispo_m, format_func=NOM.get, key="mat_ind")
    if len(cle) < 2:
        st.markdown("<div class='resume'>Choisissez au moins deux indicateurs.</div>", unsafe_allow_html=True)
    else:
        C = reg[cle].corr()                       # r de Pearson entre chaque paire, sur les régions qui ont les deux chiffres
        nbr = reg[cle].notna().astype(int).T @ reg[cle].notna().astype(int)
        fig = go.Figure(go.Heatmap(z=C.values, x=[NOM[c] for c in cle], y=[NOM[c] for c in cle], zmin=-1, zmax=1,
                                   colorscale="RdBu", text=C.map(lambda v: "" if pd.isna(v) else nb(v, 2)).values, texttemplate="%{text}", customdata=nbr.values,
                                   hovertemplate="%{y} / %{x} : r = %{z:.2f} (%{customdata} régions)<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        graphique(fig, max(380, 48 * len(cle) + 140))
        paires = C.where(np.triu(np.ones(C.shape, dtype=bool), 1)).stack().dropna()
        if len(paires):
            fortes = paires[paires.abs() >= 0.5].sort_values(key=abs, ascending=False)
            (i1, i2), rmax = paires.abs().idxmax(), paires.loc[paires.abs().idxmax()]
            txt_m = (f"<b>{len(fortes)} liens forts</b> (|r| ≥ 0,5) sur {len(paires)} paires. "
                     f"Le plus fort : <b>{NOM[i1].lower()} / {NOM[i2].lower()}</b> (r = {nb(rmax, 2)}) : là où l'un est élevé, "
                     f"l'autre est en général {'élevé aussi' if rmax > 0 else 'bas'}.")
            st.markdown(f"<div class='resume'>{txt_m}<br><span class='aide'>Bleu = même sens · rouge = sens opposés · "
                        "plus c'est foncé, plus le lien est fort · lien entre régions, pas une preuve de cause · "
                        + (f"{int(nbr.values.min())} à {int(nbr.values.max())}" if nbr.values.min() != nbr.values.max() else f"{int(nbr.values.min())}")
                        + " régions par case.</span></div>", unsafe_allow_html=True)
            if len(fortes):
                pistes([f"<b>Action coordonnée</b> sur « {NOM[i1].lower()} » et « {NOM[i2].lower()} » plutôt que deux programmes séparés."])


executer(onglets[1], onglet_1, "Explorer les données")


# ---------------------------------------------------------------------------
# 3. Comparer : la région, sa province et le Canada, avec la marge d'erreur
# ---------------------------------------------------------------------------
def onglet_2():
    entete(f"Où se situe {nom} par rapport " + (f"à {prov} et " if avec_prov else "") + "au Canada ?",
           f"{len(t)} indicateurs · {periode} · {sexe.lower()} · intervalle de confiance à 95 %")
    n_net = int((t["classe"] != "pareil").sum())
    marges = (t["pct_max"] - t["pct_min"]) / 2
    large, etroit = marges.idxmax(), marges.idxmin()
    st.markdown(f"<div class='resume'><b>{n_net} indicateurs sur {len(t)}</b> s'écartent nettement du Canada "
                f"({n_m} mieux, {n_b} moins bien). Plus précis : {NOM[etroit].lower()} (± {nb(marges[etroit])}) · "
                f"moins précis : {NOM[large].lower()} (± {nb(marges[large])}).</div>", unsafe_allow_html=True)
    g = t[::-1]
    lab = [NOM[k] for k in g.index]
    fig = go.Figure()
    fig.add_scatter(y=lab, x=g["pct_ca"], mode="markers", name="Canada", marker=dict(color=TEXTE, size=10, symbol="diamond"),
                    error_x=dict(type="data", symmetric=False, array=g["pct_max_ca"] - g["pct_ca"], arrayminus=g["pct_ca"] - g["pct_min_ca"],
                                 color=TEXTE, thickness=1.5), hovertemplate="Canada : %{x:.1f} %<extra></extra>")
    if avec_prov:
        pv = province.reindex(g.index)
        fig.add_scatter(y=lab, x=pv["pct"], mode="markers", name=prov, marker=dict(color=ORANGE, size=9, symbol="square"),
                        hovertemplate=prov + " : %{x:.1f} %<extra></extra>")
    fig.add_scatter(y=lab, x=g["pct"], mode="markers", name=nom,
                    marker=dict(color=[BLEU if k == "mieux" else ROUGE if k == "moins" else GRIS for k in g["classe"]], size=13),
                    error_x=dict(type="data", symmetric=False, array=g["pct_max"] - g["pct"], arrayminus=g["pct"] - g["pct_min"],
                                 color="#7c8792", thickness=2.5),
                    customdata=np.c_[g["pct_min"], g["pct_max"]],
                    hovertemplate="<b>%{y}</b><br>" + nom + " : %{x:.1f} % (IC 95 % : %{customdata[0]:.1f} à %{customdata[1]:.1f})<extra></extra>")
    fig.update_xaxes(title="% des adultes (trait = IC 95 %)")
    graphique(fig, 40 * len(g) + 90)
    st.markdown(f"<span class='aide'>Rond = {nom}" + (f" · carré = {prov}" if avec_prov else "") + " · losange = Canada. "
                "Traits séparés = écart net.</span>", unsafe_allow_html=True)
    t["marge"] = (t["pct_max"] - t["pct_min"]) / 2
    lp = []
    nets = t[t["classe"] == "moins"].sort_values("ecart", key=abs, ascending=False)
    if len(nets):
        lp.append("<b>Agir</b> (écart net) : " + " ; ".join(
            f"{NOM[c].lower()} ({'+' if r.ecart > 0 else '−'}{nb(abs(r.ecart))} {pts(r.ecart)})" for c, r in nets.head(4).iterrows()) + ".")
    flous = t[(t["classe"] == "pareil") & (t["ecart"] * t["sens"] < 0) & (t["ecart"].abs() >= t["marge"] / 2)]
    if len(flous):
        lp.append("<b>Surveiller</b> (écart dans la marge) : " + ", ".join(NOM[c].lower() for c in flous.index[:4]) + ".")
    larges = t[t["marge"] > 6]
    if len(larges):
        lp.append(f"<b>Compléter avec des données locales</b> (marge > ± 6 pts) : {', '.join(NOM[c].lower() for c in larges.index[:4])}.")
    pistes(lp)
    tab = pd.DataFrame({"Indicateur": [NOM[k] for k in t.index],
                        nom: [pc(v) for v in t["pct"]],
                        "Marge d'erreur (IC 95 %)": [f"{nb(b)} à {nb(e)}" for b, e in zip(t["pct_min"], t["pct_max"])],
                        "Canada": [pc(v) for v in t["pct_ca"]],
                        "Écart (points)": [("+" if v > 0 else "") + nb(v) for v in t["ecart"]],
                        "Verdict (Statistique Canada)": t["lecture"].tolist()})
    if avec_prov:
        tab.insert(3, f"Province ({prov})", [pc(v) for v in province.reindex(t.index)["pct"]])
    tableau(tab, hide_index=True, height=35 * (len(tab) + 1) + 3)
    ex_c = "SANTE" if "SANTE" in t.index else t.index[0]
    ex = t.loc[ex_c]
    with st.expander(f"Intervalle de confiance : exemple ({NOM[ex_c].lower()})"):
        st.markdown(
            f"- Estimation : **{pc(ex.pct)}** ; IC 95 % : **{nb(ex.pct_min)} à {nb(ex.pct_max)}**.\n"
            f"- Erreur standard = ({nb(ex.pct_max)} − {nb(ex.pct_min)}) / 3,92 = **{nb((ex.pct_max - ex.pct_min) / 3.92, 2)}**.\n"
            f"- Canada : {pc(ex.pct_ca)} → **{ex.lecture}**.")


executer(onglets[2], onglet_2, "Comparer")

# ---------------------------------------------------------------------------
# 4. Évolution
# ---------------------------------------------------------------------------
def onglet_3():
    st.markdown(f"<div class='question'>{nom} : amélioration ou dégradation ?</div>", unsafe_allow_html=True)
    dt = ds[(ds["age"] == TOUS)]
    dispo = [c for c in ORDRE if dt[(dt["geo_code"] == geo) & (dt["code"] == c)]["periode"].nunique() >= 2]
    if not dispo:
        pers_n = sorted(dt.loc[dt["geo_code"] == geo, "periode"].unique())
        st.markdown(f"<div class='resume'>{nom} : chiffres pour {', '.join(pers_n) or 'aucune période'} seulement, pas d'évolution. "
                    f"Choisissez {prov if est_region else 'une autre province'}.</div>", unsafe_allow_html=True)
    else:
        c1, c2 = st.columns([2, 1])
        if ss.get("evo_ind") not in dispo:
            ss["evo_ind"] = "SANTE" if "SANTE" in dispo else dispo[0]
        code_e = c1.selectbox("Indicateur", dispo, format_func=NOM.get, key="evo_ind")
        serie = dt[(dt["geo_code"] == geo) & (dt["code"] == code_e)].set_index("periode").sort_index()
        p1 = serie.index[-1]
        departs = list(serie.index[:-1])
        if ss.get("evo_dep") not in departs:
            ss["evo_dep"] = "2019/2020" if "2019/2020" in departs else departs[0]
        p0 = c2.selectbox("Période de départ", departs, key="evo_dep")
        st.markdown(f"<div class='methode'>{p0} comparé à {p1}, avec IC 95 %.</div>", unsafe_allow_html=True)
        diff = serie.loc[p1, "pct"] - serie.loc[p0, "pct"]
        bon = diff * SENS[code_e] > 0
        phrase = (f"{pc(serie.loc[p0, 'pct'])} → <b>{pc(serie.loc[p1, 'pct'])}</b> : "
                  f"<b>{'+' if diff > 0 else '−'}{nb(abs(diff))} {pts(diff)}</b> ({'amélioration' if bon else 'détérioration'}). ")
        separes = serie.loc[p1, "pct_min"] > serie.loc[p0, "pct_max"] or serie.loc[p1, "pct_max"] < serie.loc[p0, "pct_min"]
        if separes:
            phrase += SOLIDE + " Marges séparées : changement net."
        else:
            phrase += ACONF + " Marges qui se chevauchent : changement incertain."
        st.markdown(f"<div class='resume'>{phrase}</div>", unsafe_allow_html=True)
        if separes and not bon:
            lp = [f"<b>Alerte</b> : {action(code_e)}."]
        elif separes and bon:
            lp = ["<b>Poursuivre</b> les actions en place."]
        else:
            lp = ["<b>Pas d'urgence</b> : continuer la surveillance."]
        if p0 < "2021" < p1:
            lp.append("Méthode changée en 2022 : préférer 2021/2022 → 2023/2024.")
        pistes(lp)
        fig = go.Figure()
        for code_g, nom_g, coul in [(geo, nom, BLEU), (code_prov, prov, ORANGE), ("CA", "Canada", VERT)]:
            if code_g == code_prov and not avec_prov:
                continue
            sg = dt[(dt["geo_code"] == code_g) & (dt["code"] == code_e)].set_index("periode").reindex(PERIODES)
            err = dict(type="data", symmetric=False, array=sg["pct_max"] - sg["pct"], arrayminus=sg["pct"] - sg["pct_min"],
                       color=coul, thickness=1.5, width=4) if code_g == geo else None
            fig.add_scatter(x=PERIODES, y=sg["pct"], name=nom_g, mode="lines+markers", line=dict(color=coul, width=3),
                            marker=dict(size=9), error_y=err, hovertemplate=nom_g + " %{x} : %{y:.1f} %<extra></extra>")
        k22 = next((i_ for i_, p_ in enumerate(PERIODES) if p_ >= "2021"), None)
        if k22:
            fig.add_vrect(x0=k22 - 0.55, x1=k22 - 0.45, fillcolor="#d9dde2", line_width=0)
            fig.add_annotation(x=k22 - 0.5, y=1.0, yref="paper", yanchor="bottom", text="Nouvelle méthode d'enquête (2022)",
                               showarrow=False, font=dict(color=DOUX, size=11))
        fig.update_yaxes(title="% des adultes")
        fig.update_layout(title=dict(text=f"{NOM[code_e]} : {nom}" + (f", {prov}" if avec_prov else "") + " et Canada",
                                     font=dict(size=15), x=0, xanchor="left", y=0.985, yanchor="top", yref="container"),
                          margin=dict(t=95), legend=dict(y=1.07, yanchor="bottom"))
        graphique(fig, 470)
        aide_e = f"Traits verticaux = IC 95 % {de_(nom)}."
        if serie.index.min() < "2021" < serie.index.max():
            aide_e += " Bande grise = changement de méthode (2022)."
        st.markdown(f"<span class='aide'>{aide_e}</span>", unsafe_allow_html=True)


executer(onglets[3], onglet_3, "Évolution")

# ---------------------------------------------------------------------------
# 5. Facteurs de risque : combien de personnes de plus qu'au taux canadien, et quel lien avec la santé
# ---------------------------------------------------------------------------
RISQUES = ["TABAC", "TABAC_QUOTIDIEN", "VAPOTAGE", "VAPOTAGE_DEJA", "ALCOOL", "CANNABIS", "CANNABIS_QUOTIDIEN",
           "OBESITE", "EMBONPOINT", "HYPERTENSION", "STRESS"]


@st.cache_data
def lien_sante(periode, sexe):
    """Pour chaque facteur : r de Pearson, entre les régions du Canada, avec la part d'adultes en très bonne santé."""
    r = d[(d["niveau"] == "Région") & (d["age"] == TOUS) & (d["periode"] == periode) & (d["sexe"] == sexe)]
    X = r.pivot_table(index="geo_code", columns="code", values="pct")
    lien, n = {}, {}
    if CIBLE in X.columns:
        for f in RISQUES:
            if f in X.columns:
                q = X[[f, CIBLE]].dropna()
                if len(q) >= 20:
                    lien[f], n[f] = q[f].corr(q[CIBLE]), len(q)
    return pd.Series(lien, dtype=float), pd.Series(n, dtype=float)


def force_lien(r_):
    """Lien entre un facteur et la très bonne santé : négatif = plus de facteur, moins de très bonne santé."""
    if pd.isna(r_):
        return "non calculé"
    if r_ >= 0:
        return "aucun"
    return "fort" if r_ <= -0.5 else "moyen" if r_ <= -0.3 else "faible"


def onglet_facteurs():
    f_dispo = [f for f in RISQUES if f in t.index]
    if not f_dispo:
        st.markdown(f"<div class='resume'>Aucun facteur de risque comparable au Canada pour {nom} ({periode}, {sexe.lower()}).</div>",
                    unsafe_allow_html=True)
        return
    entete(f"Quels facteurs de risque pèsent le plus sur {nom} ?",
           f"{len(f_dispo)} facteurs · {periode} · {sexe.lower()} · comparés au taux canadien")
    g = t.loc[f_dispo].copy()
    pop = g["nombre"] / (g["pct"] / 100)                        # adultes de la région (nombre ÷ taux)
    g["en_plus"] = g["nombre"] - pop * g["pct_ca"] / 100        # personnes de plus (ou de moins) qu'avec le taux canadien
    r_s, n_s = lien_sante(periode, sexe)
    g["r"] = r_s.reindex(g.index)
    g["lien"] = [force_lien(v) for v in g["r"]]
    pires = g[g["classe"] == "moins"].sort_values("en_plus", ascending=False)
    mieux_f = g[g["classe"] == "mieux"]

    # ---- résumé
    phrase = (f"<b>{len(pires)} facteur{'s' if len(pires) > 1 else ''} sur {len(g)}</b> "
              f"{'sont' if len(pires) > 1 else 'est'} nettement plus fréquent{'s' if len(pires) > 1 else ''} qu'au Canada"
              + (f", {len(mieux_f)} moins fréquent{'s' if len(mieux_f) > 1 else ''}" if len(mieux_f) else "") + ".")
    if len(pires) and pd.notna(pires.iloc[0]["en_plus"]):
        p0 = pires.iloc[0]
        phrase += (f"<br>Le plus lourd : <b>{NOM[pires.index[0]].lower()}</b> ({pc(p0.pct)} contre {pc(p0.pct_ca)}) : environ "
                   f"<b>{nb(round(p0.en_plus, -2), 0)} personnes de plus</b> que si {nom} avait le taux canadien.")
    st.markdown(f"<div class='resume'>{phrase}</div>", unsafe_allow_html=True)

    # ---- pistes : d'abord les facteurs plus fréquents qu'au Canada ET liés à une moins bonne santé
    lp = []
    ordre_lien = {"fort": 0, "moyen": 1, "faible": 2, "aucun": 3, "non calculé": 4}
    for f, r_ in pires.assign(o=pires["lien"].map(ordre_lien)).sort_values(["o", "en_plus"], ascending=[True, False]).head(4).iterrows():
        combien = f"{nb(round(r_.en_plus, -2), 0)} personnes de plus" if pd.notna(r_.en_plus) else "écart net"
        lien_txt = {"fort": "lien fort avec une moins bonne santé", "moyen": "lien moyen avec une moins bonne santé",
                    "faible": "lien faible avec la santé", "aucun": "pas de lien avec une moins bonne santé"}.get(r_.lien, "lien non calculé")
        if r_.lien in ("fort", "moyen"):
            lp.append(f"<b>Priorité — {NOM[f].lower()}</b> ({combien}, {lien_txt}) : {action(f)}.")
        else:
            lp.append(f"<b>{NOM[f]}</b> ({combien}, {lien_txt}) : {action(f)}, priorité moindre.")
    if not len(pires):
        lp.append("Aucun facteur nettement plus fréquent qu'au Canada : <b>maintenir la prévention</b> en place.")
    if len(mieux_f):
        lp.append("<b>À préserver</b> : " + ", ".join(NOM[f].lower() for f in mieux_f.index[:3]) + ".")
    pistes(lp)

    # ---- graphique : personnes de plus ou de moins qu'avec le taux canadien
    gg = g.dropna(subset=["en_plus"]).sort_values("en_plus")
    if len(gg):
        coul = [ROUGE if c == "moins" else BLEU if c == "mieux" else GRIS for c in gg["classe"]]
        fig = go.Figure(go.Bar(y=[NOM[f] for f in gg.index], x=gg["en_plus"], orientation="h", marker=dict(color=coul, **coins(3)),
                               text=[("+" if v > 0 else "−") + nb(abs(round(v, -2)), 0) for v in gg["en_plus"]],
                               textposition="outside", cliponaxis=False,
                               customdata=np.c_[gg["pct"], gg["pct_ca"], gg["lien"]],
                               hovertemplate="<b>%{y}</b><br>" + nom + " : %{customdata[0]:.1f} % · Canada : %{customdata[1]:.1f} %"
                                             "<br>Lien avec la santé : %{customdata[2]}<extra></extra>"))
        fig.add_vline(x=0, line=dict(color=TEXTE, width=1.5))
        m_ = gg["en_plus"].abs().max() * 1.25
        fig.update_xaxes(title="Personnes de plus (à droite) ou de moins (à gauche) qu'avec le taux canadien", range=[-m_, m_])
        fig.update_layout(title=dict(text=f"{nom} : écart avec le Canada, en nombre de personnes", font=dict(size=14)),
                          margin=dict(t=50, l=10))
        graphique(fig, 38 * len(gg) + 130)
        st.markdown("<span class='aide'>Rouge = nettement plus fréquent qu'au Canada · bleu = nettement moins · "
                    "gris = écart dans la marge d'erreur.</span>", unsafe_allow_html=True)

    # ---- tableau : le lien de chaque facteur avec la santé
    n_txt = f"{int(n_s.min())}" if len(n_s) and n_s.min() == n_s.max() else (f"{int(n_s.min())} à {int(n_s.max())}" if len(n_s) else "—")
    st.markdown(f"**Le facteur va-t-il avec une moins bonne santé ?** (comparaison de {n_txt} régions du Canada)")
    tableau(pd.DataFrame({"Facteur": [NOM[f] for f in g.index], nom: [pc(v) for v in g["pct"]], "Canada": [pc(v) for v in g["pct_ca"]],
                          "Personnes de plus": [("—" if pd.isna(v) else ("+" if v > 0 else "−") + nb(abs(round(v, -2)), 0)) for v in g["en_plus"]],
                          "Verdict": g["lecture"].tolist(),
                          "Lien avec une moins bonne santé": [f"{l_} (r = {nb(v, 2)})" if pd.notna(v) else l_ for l_, v in zip(g["lien"], g["r"])]}),
            hide_index=True, height=35 * (len(g) + 1) + 3)
    st.markdown("<span class='aide'>Personnes de plus = nombre de personnes touchées − nombre attendu avec le taux canadien. "
                "Lien = r entre régions avec « se dit en très bonne santé » (fort ≤ −0,5 ; moyen ≤ −0,3) ; ce n'est pas une preuve de cause.</span>",
                unsafe_allow_html=True)


executer(onglets[4], onglet_facteurs, "Facteurs de risque")

# ---------------------------------------------------------------------------
# 6. Priorités d'intervention : combiner plusieurs indicateurs pour décider où agir
# ---------------------------------------------------------------------------
TYPES_DECISION = {
    "soins": ("Où renforcer l'offre de soins (cliniques)",
              ["DIABETE", "HYPERTENSION", "ARTHRITE", "HUMEUR", "ANXIETE", "ASTHME", "MPOC", "SANTE_MAUVAISE", "SANTE_MENTALE_MAUVAISE"]),
    "prevention": ("Où mener des campagnes de sensibilisation",
                   ["TABAC", "TABAC_QUOTIDIEN", "VAPOTAGE", "VAPOTAGE_DEJA", "ALCOOL", "CANNABIS_QUOTIDIEN", "OBESITE"]),
    "urgence": ("Où intervenir en urgence", None),
    "libre": ("Combiner librement des indicateurs", ["TABAC", "ALCOOL", "OBESITE", "STRESS"]),
}


@st.cache_data
def base_regions(periode, sexe):
    """Une ligne par région et par indicateur : pourcentage, nombre de personnes, verdicts de Statistique Canada, qualité."""
    r = d[(d["niveau"] == "Région") & (d["age"] == TOUS) & (d["periode"] == periode) & (d["sexe"] == sexe)]
    return r[["geo_code", "region", "province", "code", "pct", "nombre", "diff_canada", "diff_periode", "qualite"]].copy()


def indice_besoin(b, codes):
    """Indice combiné : pour chaque indicateur, cote z = (valeur − moyenne des régions) / écart-type, orientée pour que
    + = plus de besoin ; l'indice est la moyenne des cotes z disponibles de la région."""
    P = b.pivot_table(index="geo_code", columns="code", values="pct").reindex(columns=codes)
    Z = (P - P.mean()) / P.std(ddof=1)
    Z = Z * pd.Series({c: -SENS[c] for c in codes})            # sens = +1 : une valeur haute est bonne → besoin = −z
    n_min = int(np.ceil(2 * len(codes) / 3))                       # au moins 2/3 des indicateurs choisis pour être classée
    ok = Z.notna().sum(axis=1) >= n_min
    return Z[ok], Z[ok].mean(axis=1), P[ok]


def onglet_prio():
    b_all = base_regions(periode, sexe)
    n_prov_reg = b_all.loc[b_all["province"] == prov, "geo_code"].nunique()
    c1, c2 = st.columns([1.3, 1])
    cle_t = c1.radio("Quelle décision préparer ?", list(TYPES_DECISION), format_func=lambda k: TYPES_DECISION[k][0], key="prio_type")
    if n_prov_reg >= 4:
        portee = c2.radio("Territoire de comparaison", [f"Régions de {prov}", "Toutes les régions du Canada"], key="prio_portee")
    else:
        portee = "Toutes les régions du Canada"
        c2.markdown(f"<div class='aide'>{prov} : {n_prov_reg} région{'s' if n_prov_reg > 1 else ''}, comparaison avec tout le Canada.</div>",
                    unsafe_allow_html=True)
    b = b_all if portee.startswith("Toutes") else b_all[b_all["province"] == prov]
    portee_txt = "du Canada" if portee.startswith("Toutes") else f"de {prov}"
    publies = b.groupby("code")["pct"].count()
    dispo = [c for c in ORDRE if publies.get(c, 0) >= max(4, 0.6 * b["geo_code"].nunique())]
    titre_t, defaut = TYPES_DECISION[cle_t]
    if defaut is None:
        defaut = dispo
    cle_ms = f"prio_ind_{cle_t}"
    if ss.get(cle_ms) is None or not set(ss[cle_ms]) <= set(dispo):
        ss[cle_ms] = [c for c in defaut if c in dispo]
    codes = st.multiselect("Indicateurs combinés", dispo, format_func=NOM.get, key=cle_ms)
    if len(codes) < 1:
        st.markdown("<div class='resume'>Choisissez au moins un indicateur.</div>", unsafe_allow_html=True)
        return
    Z, indice, P = indice_besoin(b, codes)
    if len(indice) < 4:
        st.markdown(f"<div class='resume'>{len(indice)} régions seulement : choisissez « Toutes les régions du Canada » "
                    "ou d'autres indicateurs.</div>", unsafe_allow_html=True)
        return
    bb = b[b["code"].isin(codes) & b["geo_code"].isin(indice.index)].copy()
    bb["pire_ca"] = (bb["diff_canada"] * bb["code"].map(SENS)) < 0          # nettement moins bien que le Canada (verdict StatCan)
    bb["degrade"] = (bb["diff_periode"] * bb["code"].map(SENS)) < 0         # nettement dégradé depuis la période précédente
    bb["les_deux"] = bb["pire_ca"] & bb["degrade"]
    g = bb.groupby("geo_code")
    tab = pd.DataFrame({"region": b.drop_duplicates("geo_code").set_index("geo_code")["region"].reindex(indice.index),
                        "indice": indice, "cas": g["nombre"].sum(min_count=1).reindex(indice.index),
                        "n_pire": g["pire_ca"].sum().reindex(indice.index).fillna(0).astype(int),
                        "n_degrade": g["degrade"].sum().reindex(indice.index).fillna(0).astype(int),
                        "n_deux": g["les_deux"].sum().reindex(indice.index).fillna(0).astype(int),
                        "n_e": g["qualite"].apply(lambda q_: int((q_ == "E").sum())).reindex(indice.index).fillna(0).astype(int),
                        "pire_ind": Z.idxmax(axis=1), "pire_z": Z.max(axis=1)})
    med_i, q75_i, med_c = tab["indice"].median(), tab["indice"].quantile(0.75), tab["cas"].median()
    i_prec = PERIODES.index(periode) - 1
    p_prec = PERIODES[i_prec] if i_prec >= 0 else None

    # ---- règles de décision (seuils calculés sur les régions comparées)
    if cle_t == "soins":
        def classe(r_):
            if r_.indice >= med_i and r_.cas >= med_c:
                return "Implanter ou agrandir une clinique"
            if r_.indice >= med_i:
                return "Clinique mobile ou télésanté"
            if r_.cas >= med_c:
                return "Vérifier la capacité actuelle"
            return "Pas de besoin prioritaire"
        regle = (f"<b>Règle</b> : indice ≥ {nb(med_i, 2)} et cas ≥ {nb(med_c, 0)} (médianes) → clinique ; "
                 "indice seul → clinique mobile ; cas seuls → vérifier la capacité.")
        ordre_cl = ["Implanter ou agrandir une clinique", "Clinique mobile ou télésanté", "Vérifier la capacité actuelle", "Pas de besoin prioritaire"]
    elif cle_t == "prevention":
        def classe(r_):
            if r_.indice >= q75_i or r_.n_pire >= 2:
                return "Campagne prioritaire"
            if r_.indice >= med_i:
                return "Campagne ciblée"
            return "Prévention habituelle"
        regle = (f"<b>Règle</b> : prioritaire si indice ≥ {nb(q75_i, 2)} (quart supérieur) ou 2 habitudes pires qu'au Canada ; "
                 f"ciblée si indice ≥ {nb(med_i, 2)} (médiane).")
        ordre_cl = ["Campagne prioritaire", "Campagne ciblée", "Prévention habituelle"]
    elif cle_t == "urgence":
        def classe(r_):
            if r_.n_deux >= 2:
                return "Intervention urgente"
            if r_.n_deux == 1 or r_.n_pire >= 3:
                return "Surveillance renforcée"
            return "Situation stable"
        regle = (f"<b>Règle</b> : urgent si 2 indicateurs sont pires qu'au Canada <b>et</b> dégradés depuis {p_prec or 'la période précédente'} ; "
                 "surveillance si 1 seul, ou 3 pires qu'au Canada.")
        ordre_cl = ["Intervention urgente", "Surveillance renforcée", "Situation stable"]
    else:
        def classe(r_):
            if r_.indice >= q75_i:
                return "Besoin élevé"
            if r_.indice >= med_i:
                return "Besoin au-dessus de la médiane"
            return "Besoin plus faible"
        regle = f"<b>Règle</b> : élevé si indice ≥ {nb(q75_i, 2)} (quart supérieur), au-dessus de la médiane si ≥ {nb(med_i, 2)}."
        ordre_cl = ["Besoin élevé", "Besoin au-dessus de la médiane", "Besoin plus faible"]
    tab["classe"] = [classe(r_) for r_ in tab.itertuples()]
    tri = ["n_deux", "n_pire", "indice"] if cle_t == "urgence" else ["indice"]
    tab = tab.sort_values(["classe"] + tri, key=lambda c_: c_.map(ordre_cl.index) if c_.name == "classe" else -c_)

    # ---- résumé
    comptes = tab["classe"].value_counts()
    tete = tab[tab["classe"] == ordre_cl[0]].head(3)
    phrase = f"{len(tab)} régions {portee_txt} : " + " · ".join(f"{cl} : <b>{comptes.get(cl, 0)}</b>" for cl in ordre_cl) + "."
    if len(tete):
        phrase += "<br>En tête : " + ", ".join(f"<b>{r_.region}</b>" for r_ in tete.itertuples()) + "."
    if geo in tab.index:
        rg = tab.loc[geo]
        rang = list(tab.index).index(geo) + 1            # place dans le tableau, trié selon la règle de décision
        phrase += f"<br><b>{nom}</b> : {rg['classe'].lower()} ({rang}{'ᵉ' if rang > 1 else 'ʳᵉ'} place sur {len(tab)} au classement)."
    st.markdown(f"<div class='resume'>{phrase}</div><div class='methode'>{regle} Indice = moyenne des cotes z (0 = région moyenne).</div>",
                unsafe_allow_html=True)

    # ---- pistes
    lp = []
    for r_ in tab[tab["classe"] == ordre_cl[0]].head(4).itertuples():
        prec = " (chiffres « E », à confirmer)" if r_.n_e else ""
        if cle_t == "soins":
            lp.append(f"<b>{r_.region}</b> : clinique, surtout pour {NOM[r_.pire_ind].lower()}{prec}.")
        elif cle_t == "prevention":
            lp.append(f"<b>{r_.region}</b> : campagne sur {NOM[r_.pire_ind].lower()}{prec}.")
        elif cle_t == "urgence":
            urg = bb[(bb["geo_code"] == r_.Index) & bb["les_deux"]]["code"]
            lp.append(f"<b>{r_.region}</b> : agir sur {', '.join(NOM[c].lower() for c in urg)}{prec}.")
        else:
            lp.append(f"<b>{r_.region}</b> : d'abord {NOM[r_.pire_ind].lower()}{prec}.")
    if cle_t == "soins" and comptes.get("Clinique mobile ou télésanté", 0):
        mob = tab[tab["classe"] == "Clinique mobile ou télésanté"].head(3)["region"]
        lp.append(f"<b>Clinique mobile ou télésanté</b> : {', '.join(mob)}.")
    if cle_t == "soins":
        lp.append("Croiser avec l'offre existante (cliniques, médecins) avant de choisir un site.")
    if cle_t == "urgence" and not comptes.get("Intervention urgente", 0):
        lp.append("<b>Aucune urgence</b> justifiée par ces chiffres.")
    if cle_t == "urgence" and not p_prec:
        lp.append("Pas de période précédente : comparaison au Canada seulement.")
    if len(codes) > 1:
        Cz = Z[codes].corr().where(np.triu(np.ones((len(codes), len(codes)), dtype=bool), 1)).stack().dropna()
        if len(Cz):
            lp.append(f"Lien moyen entre les indicateurs : r = {nb(Cz.mean(), 2)} : "
                      + ("l'indice les résume bien." if Cz.mean() >= 0.3 else "lire aussi la carte de chaleur."))
    pistes(lp)

    # ---- carte de chaleur : quelles régions, sur quels indicateurs ?
    top = tab.sort_values("indice", ascending=False).head(15)
    Zt = Z.reindex(top.index)[codes]
    fig = go.Figure(go.Heatmap(z=Zt.values, x=[NOM[c] for c in codes], y=list(top["region"]), zmin=-2.5, zmax=2.5,
                               colorscale=[[0, "#2a78d6"], [0.5, "#f5f5f5"], [1, "#d64545"]],
                               text=P.reindex(top.index)[codes].map(lambda v: nb(v)).values, texttemplate="%{text}",
                               hovertemplate="%{y}<br>%{x} : %{text} %<br>cote z de besoin : %{z:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(title=dict(text=f"Les {len(top)} régions au plus fort besoin", font=dict(size=14)), margin=dict(t=50))
    graphique(fig, 34 * len(top) + 160)
    st.markdown("<span class='aide'>Rouge = besoin au-dessus de la moyenne · bleu = en dessous · chiffre = % publié.</span>",
                unsafe_allow_html=True)

    # ---- tableau de toutes les régions
    tableau(pd.DataFrame({"Région": tab["region"], "Décision suggérée": tab["classe"], "Problème principal": [NOM[c] for c in tab["pire_ind"]],
                          "Personnes concernées": [nb(v, 0) for v in tab["cas"]], "Pires qu'au Canada": tab["n_pire"],
                          "Dégradés": tab["n_degrade"] if p_prec else "—", "Indice de besoin": [nb(v, 2) for v in tab["indice"]]}),
            hide_index=True, height=min(38 * (len(tab) + 1), 420))


executer(onglets[5], onglet_prio, "Priorités d'intervention")


