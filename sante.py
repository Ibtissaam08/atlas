"""Niveau 2 : supervision du campus (santé du réseau, clients, incidents)."""
from datetime import datetime

from commun import executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 80


def construire_rapport():
    """Interroge Catalyst Center et renvoie le rapport au format Markdown."""
    token = jeton()
    reseau = lire("/dna/intent/api/v1/network-health", token,
                  "dnac_network_health.json")[0]
    clients = lire("/dna/intent/api/v1/client-health", token,
                   "dnac_client_health.json")[0]["scoreDetail"]
    incidents = lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")
    appareils = equipements(token)

    score = reseau["healthScore"]
    injoignables = [e["hostname"] for e in appareils
                    if e.get("reachabilityStatus") != "Reachable"]
    ouverts = sorted((i for i in incidents if i.get("status", "active") == "active"),
                     key=lambda i: i["priority"])
    graves = [i for i in ouverts if i["priority"] in ("P1", "P2")]

    alertes = []
    if score < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score}, sous le seuil de {SEUIL_SANTE}")
    if injoignables:
        alertes.append(f"Équipements injoignables : {', '.join(injoignables)}")
    if graves:
        alertes.append(f"{len(graves)} incident(s) actif(s) de priorité P1 ou P2")

    date = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes = [f"# État du campus Atlas · {date}", "", "## Alertes", ""]
    lignes += [f"- {a}" for a in alertes] or ["- Aucune alerte"]

    lignes += ["", "## Équipements", "",
               f"- Score global : {score}",
               f"- En bonne santé : {reseau['goodCount']}",
               f"- En santé moyenne : {reseau['fairCount']}",
               f"- En mauvaise santé : {reseau['badCount']}"]

    noms = {"ALL": "Tous", "WIRED": "Filaires", "WIRELESS": "Sans fil"}
    lignes += ["", "## Clients", ""]
    for c in clients:
        type_client = c["scoreCategory"]["value"]
        note = "aucun client" if c["scoreValue"] == -1 else f"score {c['scoreValue']}"
        lignes.append(f"- {noms.get(type_client, type_client)} : "
                      f"{c['clientCount']} client(s), {note}")

    lignes += ["", "## Incidents ouverts", ""]
    lignes += [f"- {i['priority']} : {i['name']}" for i in ouverts] or ["- Aucun incident"]

    return "\n".join(lignes) + "\n"


def main():
    rapport = construire_rapport()
    with open("rapport_sante.md", "w", encoding="utf-8") as f:
        f.write(rapport)
    print(rapport)


if __name__ == "__main__":
    executer(main)