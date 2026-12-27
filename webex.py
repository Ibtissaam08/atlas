"""Bonus : envoyer le rapport de santé dans un espace Webex."""
import os

import requests

from commun import DELAI, DOSSIER, executer

API = "https://webexapis.com/v1"
ESPACE = "Atlas NetOps E52"


def main():
    jeton = os.getenv("WEBEX_TOKEN")
    if not jeton:
        raise SystemExit("Variable WEBEX_TOKEN absente du fichier .env")
    fichier = DOSSIER / "rapport_sante.md"

    if not fichier.exists():
        raise SystemExit("Lancez d'abord : python atlas.py sante")
    entetes = {"Authorization": f"Bearer {jeton}"}

    r = requests.get(f"{API}/rooms", headers=entetes,
                     params={"max": 100}, timeout=DELAI)
    r.raise_for_status()
    espace = next((e for e in r.json()["items"] if e["title"] == ESPACE), None)
    if espace is None:
        r = requests.post(f"{API}/rooms", headers=entetes,
                          json={"title": ESPACE}, timeout=DELAI)
        r.raise_for_status()
        espace = r.json()

    message = {"roomId": espace["id"],
               "markdown": fichier.read_text(encoding="utf-8")}

    r = requests.post(f"{API}/messages", headers=entetes,
                      json=message, timeout=DELAI)
    r.raise_for_status()
    print(f"Rapport envoyé dans « {ESPACE} » (HTTP {r.status_code})")


if __name__ == "__main__":
    executer(main)