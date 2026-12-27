"""Tests automatiques en mode plan B : aucune requete envoyee."""
import os
import sys
from pathlib import Path

os.environ.update(PLAN_B="1", ETUDIANT="E52")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import datacenter
import inventaire
import routeur
import sante



def test_inventaire_cinq_equipements():
    assert len(inventaire.equipements(inventaire.jeton())) == 5


def test_un_equipement_injoignable():
    noms = [e["hostname"] for e in inventaire.equipements("")
            if e["reachabilityStatus"] != "Reachable"]
    assert noms == ["atlas-acc-02"]


def test_rapport_contient_les_trois_alertes():
    rapport = sante.construire_rapport()
    assert "sous le seuil de 80" in rapport
    assert "atlas-acc-02" in rapport
    assert "P1 ou P2" in rapport



def test_loopback_de_l_etudiant():
    assert routeur.nom_loopback() == "Loopback152"
    assert routeur.adresse_loopback() == "10.100.52.1"


def test_modele_du_tenant():
    tenant = datacenter.modele_tenant()["fvTenant"]
    assert tenant["attributes"]["name"] == "Atlas-E52"
    classes = [next(iter(enfant)) for enfant in tenant["children"]]
    assert classes == ["fvCtx", "fvBD", "vzFilter", "vzBrCP", "fvAp"]


def test_liste_des_tenants():
    assert "common" in datacenter.lister_tenants(datacenter.connexion())
