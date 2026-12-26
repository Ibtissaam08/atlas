"""Niveau 4 : déployer un tenant ACI par l'API de l'APIC."""
import json
import sys

import requests

from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

SIMULATION = "[PLAN B - simulation, rien n'est envoyé à l'APIC]"
NOMS = {"fvCtx": "VRF", "fvBD": "Bridge domain", "fvAEPg": "EPG", "vzBrCP": "Contrat"}


def nom_tenant():
    return f"Atlas-{ETUDIANT}"


def url(chemin):
    return f"{param('APIC_URL')}{chemin}"


def connexion():
    """Ouvre une session ; le cookie APIC-cookie y est conservé."""
    s = requests.Session()
    s.verify = VERIFIER_TLS
    if PLAN_B:
        return s
    identifiants = {"aaaUser": {"attributes": {
        "name": param("APIC_USER"), "pwd": param("APIC_PASSWORD")}}}
    r = s.post(url("/api/aaaLogin.json"), json=identifiants, timeout=DELAI)
    r.raise_for_status()
    return s


def lister_tenants(s):
    """Renvoie la liste des noms des tenants."""
    if PLAN_B:
        donnees = planb("aci_tenants.json")
    else:
        r = s.get(url("/api/class/fvTenant.json"), timeout=DELAI)
        r.raise_for_status()
        donnees = r.json()
    return [o["fvTenant"]["attributes"]["name"] for o in donnees["imdata"]]


def objet(classe, enfants=None, **attributs):
    contenu = {"attributes": attributs}
    if enfants:
        contenu["children"] = enfants
    return {classe: contenu}


def epg(nom, classe_lien):
    return objet("fvAEPg", name=nom, enfants=[
        objet("fvRsBd", tnFvBDName="bd-boutique"),
        objet(classe_lien, tnVzBrCPName="web-vers-db")])


def modele_tenant():
    """Dictionnaire du tenant complet, objets enfants compris."""
    return objet(
        "fvTenant", name=nom_tenant(), descr=f"Projet NetOps, etudiant {ETUDIANT}",
        enfants=[
            objet("fvCtx", name="vrf-prod"),
            objet("fvBD", name="bd-boutique", enfants=[
                objet("fvRsCtx", tnFvCtxName="vrf-prod"),
                objet("fvSubnet", ip=f"10.{100 + numero_etudiant()}.1.1/24")]),
            objet("vzFilter", name="postgresql", enfants=[
                objet("vzEntry", name="tcp-5432", etherT="ip", prot="tcp",
                      dFromPort="5432", dToPort="5432")]),
            objet("vzBrCP", name="web-vers-db", enfants=[
                objet("vzSubj", name="sql", enfants=[
                    objet("vzRsSubjFiltAtt", tnVzFilterName="postgresql")])]),
            objet("fvAp", name="boutique", enfants=[
                epg("web", "fvRsCons"),
                epg("db", "fvRsProv")])])


def lister(s):
    noms = lister_tenants(s)
    print(f"{len(noms)} tenants sur l'APIC : {', '.join(noms)}")


def deployer(s):
    """Un seul POST pour tout le tenant."""
    if PLAN_B:
        print(f"{SIMULATION}\nPOST /api/mo/uni.json")
        print(json.dumps(modele_tenant(), indent=2))
        return
    r = s.post(url("/api/mo/uni.json"), json=modele_tenant(), timeout=DELAI)
    r.raise_for_status()
    print(f"{nom_tenant()} : déployé (HTTP {r.status_code})")


def verifier(s):
    if PLAN_B:
        print("[PLAN B - réponse enregistrée fournie]")
        donnees = planb("aci_tenant_contenu.json")
    else:
        r = s.get(url(f"/api/mo/uni/tn-{nom_tenant()}.json"),
                  params={"query-target": "subtree",
                          "target-subtree-class": "fvCtx,fvBD,fvAEPg,vzBrCP"},
                  timeout=DELAI)
        r.raise_for_status()
        donnees = r.json()
    if not donnees["imdata"]:
        print(f"{nom_tenant()} : absent ou vide")
    for element in donnees["imdata"]:
        for classe, contenu in element.items():
            print(f"  {NOMS.get(classe, classe):<14} {contenu['attributes']['name']}")


def supprimer(s):
    if PLAN_B:
        print(f"{SIMULATION}\nDELETE /api/mo/uni/tn-{nom_tenant()}.json")
        return
    r = s.delete(url(f"/api/mo/uni/tn-{nom_tenant()}.json"), timeout=DELAI)
    r.raise_for_status()
    print(f"{nom_tenant()} : supprimé (HTTP {r.status_code})")


ACTIONS = {"lister": lister, "deployer": deployer,
           "verifier": verifier, "supprimer": supprimer}


def main():
    choix = sys.argv[1:] or ["lister", "deployer", "verifier"]
    for action in choix:
        if action not in ACTIONS:
            raise SystemExit(f"Action inconnue : {action}. Choix : {', '.join(ACTIONS)}")
    s = connexion()
    for action in choix:
        ACTIONS[action](s)


if __name__ == "__main__":
    executer(main)