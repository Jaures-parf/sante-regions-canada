"""Ouvre l'application comme un utilisateur et vérifie qu'aucun onglet ne plante.

Rapide : une région par province, chaque période et chaque population.
Complet (les 102 régions) : COMPLET=1 pytest
"""
import os
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
d = pd.read_csv(RACINE / "data" / "sante_regions.csv", dtype={"geo_code": str})


def ouvrir():
    at = AppTest.from_file(str(RACINE / "app.py"), default_timeout=180).run()
    assert not at.exception
    return at


def choisir(at, position, valeur):
    at.sidebar.selectbox[position].set_value(valeur).run()
    assert not at.exception, f"{valeur} : {at.exception}"


PROVINCES = ouvrir().sidebar.selectbox[0].options


def test_les_donnees_sont_coherentes():
    assert len(d) == 134_686
    assert d["pct"].between(0, 100).all()
    assert ((d["pct"] >= d["pct_min"]) & (d["pct"] <= d["pct_max"])).all()
    recent = d[(d["niveau"] == "Région") & (d["periode"] == "2023/2024")]
    assert recent["geo_code"].nunique() == 102


@pytest.mark.parametrize("province", PROVINCES)
def test_chaque_province(province):
    at = ouvrir()
    choisir(at, 0, province)
    regions = at.sidebar.selectbox[1].options
    for region in (regions if os.getenv("COMPLET") else regions[:1]):
        choisir(at, 1, region)


@pytest.mark.parametrize("position", [2, 3], ids=["periodes", "populations"])
def test_periodes_et_populations(position):
    at = ouvrir()
    for valeur in at.sidebar.selectbox[position].options:
        choisir(at, position, valeur)
