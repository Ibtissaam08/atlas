"""Niveau 3 : configurer un routeur IOS XE par RESTCONF et NETCONF."""
import sys
from xml.dom import minidom

import requests
from ncclient import manager

from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

ENTETES = {"Accept": "application/yang-data+json",
           "Content-Type": "application/yang-data+json"}
INTERFACES = "ietf-interfaces:interfaces"
SIMULATION = "[PLAN B - simulation, rien n'est envoyé au routeur]"


def nom_loopback():
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def description():
    return f"Projet Atlas - etudiant {ETUDIANT}"


def requete(methode, chemin, corps=None):
    """Envoie une requête RESTCONF au routeur."""
    url = (f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}"
           f"/restconf/data/{chemin}")
    return requests.request(methode, url, headers=ENTETES, json=corps,
                            auth=(param("XE_USER"), param("XE_PASSWORD")),
                            verify=VERIFIER_TLS, timeout=DELAI)


def adresses(interface):
    liste = interface.get("ietf-ip:ipv4", {}).get("address", [])
    return ", ".join(f"{a['ip']}/{a.get('netmask', '')}" for a in liste) or "-"


def lire():
    if PLAN_B:
        print("[PLAN B - réponses enregistrées]")
        nom = next(iter(planb("restconf_hostname.json").values()))
        donnees = planb("restconf_interfaces.json")
    else:
        r = requete("GET", "Cisco-IOS-XE-native:native/hostname")
        r.raise_for_status()
        nom = next(iter(r.json().values()))
        r = requete("GET", INTERFACES)
        r.raise_for_status()
        donnees = r.json()

    print(f"Routeur : {nom}")
    modele = "{:<22} {:<32} {:<7} {}"
    print(modele.format("Interface", "Adresse", "Active", "Description"))
    for i in donnees[INTERFACES]["interface"]:
        print(modele.format(i["name"], adresses(i), str(i.get("enabled")),
                            i.get("description", "-")))


def creer():
    nom = nom_loopback()
    corps = {"ietf-interfaces:interface": {
        "name": nom,
        "description": description(),
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [
            {"ip": adresse_loopback(), "netmask": "255.255.255.255"}]}}}
    if PLAN_B:
        print(f"{SIMULATION}\nPUT {INTERFACES}/interface={nom}\n{corps}")
        return
    r = requete("PUT", f"{INTERFACES}/interface={nom}", corps)
    r.raise_for_status()
    etat = "créée" if r.status_code == 201 else "déjà là"
    print(f"{nom} : {etat} (HTTP {r.status_code})")


def verifier():
    nom = nom_loopback()
    if PLAN_B:
        print(f"{SIMULATION}\nGET {INTERFACES}/interface={nom}\n"
              f"Attendu : {adresse_loopback()}/255.255.255.255 « {description()} »")
        return
    r = requete("GET", f"{INTERFACES}/interface={nom}")
    if r.status_code == 404:
        print(f"Vérification : {nom} absente")
        return
    r.raise_for_status()
    i = r.json()["ietf-interfaces:interface"]
    correct = adresse_loopback() in adresses(i)
    print(f"Vérification : {nom} {adresses(i)} « {i.get('description', '')} » "
          f"{'conforme' if correct else 'adresse incorrecte'}")


def netconf():
    if PLAN_B:
        print("[PLAN B - réponse enregistrée fournie]")
        xml = planb("netconf_loopback.xml")
    else:
        filtre = ('<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
                  f'<interface><name>{nom_loopback()}</name></interface></interfaces>')
        try:
            with manager.connect(host=param("XE_HOST"),
                                 port=int(param("XE_NETCONF_PORT", "830")),
                                 username=param("XE_USER"),
                                 password=param("XE_PASSWORD"),
                                 hostkey_verify=False, look_for_keys=False,
                                 allow_agent=False, timeout=DELAI,
                                 device_params={"name": "iosxe"}) as m:
                xml = m.get_config(source="running",
                                   filter=("subtree", filtre)).xml
        except Exception as e:
            raise SystemExit(f"NETCONF impossible : {e}")
    joli = minidom.parseString(xml.encode()).toprettyxml(indent="  ")
    print("\n".join(l for l in joli.splitlines() if l.strip()))


def supprimer():
    nom = nom_loopback()
    if PLAN_B:
        print(f"{SIMULATION}\nDELETE {INTERFACES}/interface={nom}")
        return
    r = requete("DELETE", f"{INTERFACES}/interface={nom}")
    if r.status_code == 404:
        print(f"{nom} : déjà absente")
        return
    r.raise_for_status()
    print(f"{nom} : supprimée (HTTP {r.status_code})")


ACTIONS = {"lire": lire, "creer": creer, "verifier": verifier,
           "netconf": netconf, "supprimer": supprimer}


def main():
    choix = sys.argv[1:] or ["lire", "creer", "verifier", "netconf"]
    for action in choix:
        if action not in ACTIONS:
            raise SystemExit(f"Action inconnue : {action}. Choix : {', '.join(ACTIONS)}")
        ACTIONS[action]()


if __name__ == "__main__":
    executer(main)