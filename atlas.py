"""Niveau 5 : un seul outil pour le réseau Atlas Distribution."""
import argparse
import contextlib
import io
import json
import os

import datacenter
import inventaire
import routeur
import sante
from commun import DELAI, DOSSIER, ETUDIANT, PLAN_B, executer

# Plan B par sandbox : une seule panne ne force pas les autres en simulation.
PLAN_B_DNAC = PLAN_B or os.getenv("PLAN_B_DNAC", "0") == "1"
PLAN_B_XE = PLAN_B or os.getenv("PLAN_B_XE", "0") == "1"
inventaire.PLAN_B = PLAN_B_DNAC
routeur.PLAN_B = PLAN_B_XE

# En simulation, ce fichier local retient ce qui a été "créé".
FICHIER_SIMULATION = DOSSIER / "etat_simulation.json"


def silencieux(fonction, *args):
    """Exécute une fonction d'un niveau précédent sans son affichage."""
    with contextlib.redirect_stdout(io.StringIO()):
        fonction(*args)


def lire_simulation():
    if FICHIER_SIMULATION.exists():
        return json.loads(FICHIER_SIMULATION.read_text(encoding="utf-8"))
    return {}


def noter_simulation(cle, present):
    etat = lire_simulation()
    etat[cle] = present
    FICHIER_SIMULATION.write_text(json.dumps(etat), encoding="utf-8")


def mention(simule):
    return " [simulation plan B]" if simule else ""


# ---------- Routeur ----------
def loopback_presente():
    if PLAN_B_XE:
        return lire_simulation().get("loopback", False)
    r = routeur.requete("GET", f"{routeur.INTERFACES}/interface={routeur.nom_loopback()}")
    if r.status_code == 404:
        # Vérifie que RESTCONF répond, pour ne pas confondre panne et absence.
        routeur.requete("GET", routeur.INTERFACES).raise_for_status()
        return False
    r.raise_for_status()
    return True


def loopback_conforme():
    if PLAN_B_XE:
        return loopback_presente()
    r = routeur.requete("GET", f"{routeur.INTERFACES}/interface={routeur.nom_loopback()}")
    r.raise_for_status()
    interface = r.json()["ietf-interfaces:interface"]
    return routeur.adresse_loopback() in routeur.adresses(interface)


# ---------- Datacenter ----------
def tenant_present(session):
    if datacenter.PLAN_B:
        return lire_simulation().get("tenant", False)
    return datacenter.nom_tenant() in datacenter.lister_tenants(session)


def objets_aci(session):
    """Relit le contenu du tenant et renvoie le nombre d'objets."""
    if datacenter.PLAN_B:
        return len(datacenter.planb("aci_tenant_contenu.json")["imdata"])
    r = session.get(datacenter.url(f"/api/mo/uni/tn-{datacenter.nom_tenant()}.json"),
                    params={"query-target": "subtree",
                            "target-subtree-class": "fvCtx,fvBD,fvAEPg,vzBrCP"},
                    timeout=DELAI)
    r.raise_for_status()
    return len(r.json()["imdata"])


# ---------- Commandes ----------
def cmd_inventaire():
    inventaire.main()


def cmd_sante():
    sante.main()


def cmd_deployer():
    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")

    nom = routeur.nom_loopback()
    if loopback_presente():
        resultat = "déjà là"
    else:
        if PLAN_B_XE:
            noter_simulation("loopback", True)
        else:
            silencieux(routeur.creer)
        resultat = "créée"
    print(f"1/3 Routeur      : {nom} {resultat}{mention(PLAN_B_XE)}")

    session = datacenter.connexion()
    if tenant_present(session):
        resultat = "déjà là"
    else:
        if datacenter.PLAN_B:
            noter_simulation("tenant", True)
        else:
            silencieux(datacenter.deployer, session)
        resultat = "créé"
    print(f"2/3 Datacenter   : {datacenter.nom_tenant()} {resultat}{mention(datacenter.PLAN_B)}")

    nombre = objets_aci(session)
    verdict = "conforme" if loopback_conforme() and nombre == 5 else "NON conforme"
    print(f"3/3 Vérification : {verdict} ({nombre} objets ACI relus)")


def cmd_etat():
    print(f"État des objets de l'étudiant {ETUDIANT}")
    presente = "présente" if loopback_presente() else "absente"
    print(f"Routeur    : {routeur.nom_loopback()} {presente}{mention(PLAN_B_XE)}")
    session = datacenter.connexion()
    present = "présent" if tenant_present(session) else "absent"
    print(f"Datacenter : {datacenter.nom_tenant()} {present}{mention(datacenter.PLAN_B)}")


def cmd_nettoyer():
    print(f"Nettoyage des objets de l'étudiant {ETUDIANT}")

    if loopback_presente():
        if PLAN_B_XE:
            noter_simulation("loopback", False)
        else:
            silencieux(routeur.supprimer)
        resultat = "supprimée"
    else:
        resultat = "déjà absente"
    print(f"Routeur    : {routeur.nom_loopback()} {resultat}{mention(PLAN_B_XE)}")

    session = datacenter.connexion()
    if tenant_present(session):
        if datacenter.PLAN_B:
            noter_simulation("tenant", False)
        else:
            silencieux(datacenter.supprimer, session)
        resultat = "supprimé"
    else:
        resultat = "déjà absent"
    print(f"Datacenter : {datacenter.nom_tenant()} {resultat}{mention(datacenter.PLAN_B)}")


COMMANDES = {
    "inventaire": (cmd_inventaire, "liste les équipements du campus (CSV)"),
    "sante": (cmd_sante, "produit le rapport de santé du campus"),
    "deployer": (cmd_deployer, "crée la Loopback et le tenant ACI, puis vérifie"),
    "etat": (cmd_etat, "indique si la Loopback et le tenant sont présents"),
    "nettoyer": (cmd_nettoyer, "supprime la Loopback et le tenant"),
}


def main():
    analyseur = argparse.ArgumentParser(description="Outil NetOps Atlas Distribution")
    sous = analyseur.add_subparsers(dest="commande", required=True, metavar="commande")
    for nom, (_, aide) in COMMANDES.items():
        sous.add_parser(nom, help=aide, description=aide)
    args = analyseur.parse_args()
    executer(COMMANDES[args.commande][0])


if __name__ == "__main__":
    main()