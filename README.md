# Projet NetOps Atlas Distribution - E52 (Ibtissam Ainzura)

GSR2, Virtualisation des réseaux, ENSA de Tanger.

Outil Python qui inventorie, supervise et configure le réseau d'Atlas Distribution à travers les API de Catalyst Center, d'un routeur IOS XE et de l'APIC (Cisco ACI).

## Installation

Prérequis : Python 3.10 ou plus, Git.

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration (.env)

```powershell
Copy-Item .env.exemple .env
```

Remplir ensuite `.env`. Ce fichier contient les mots de passe et n'est jamais versionné.

| Variable | Rôle |
|---|---|
| `ETUDIANT` | code étudiant (`E52`) |
| `DNAC_URL`, `DNAC_USER`, `DNAC_PASSWORD` | Catalyst Center |
| `XE_HOST`, `XE_USER`, `XE_PASSWORD` | routeur IOS XE (identifiants générés à chaque lancement) |
| `XE_RESTCONF_PORT`, `XE_NETCONF_PORT` | 443 et 830 |
| `APIC_URL`, `APIC_USER`, `APIC_PASSWORD` | APIC (ACI) |
| `VERIFIER_TLS` | `0` pour les certificats des sandboxes |
| `PLAN_B` | `1` : réponses enregistrées pour les scripts |
| `PLAN_B_XE`, `PLAN_B_DNAC` | `1` : dans `atlas.py`, simulation du routeur ou de Catalyst Center seulement |

## Commandes

Outil unique :

```powershell
python atlas.py -h
python atlas.py inventaire
python atlas.py sante
python atlas.py etat
python atlas.py deployer
python atlas.py nettoyer
```

`deployer` et `nettoyer` sont idempotents : on peut les relancer sans erreur ni doublon.

Scripts de chaque niveau :

```powershell
python inventaire.py
python sante.py
python routeur.py [lire | creer | verifier | netconf | supprimer]
python datacenter.py [lister | deployer | verifier | supprimer]
```

## Mode plan B

Quand une sandbox ne répond plus, mettre `PLAN_B=1` dans `.env` : les scripts lisent les réponses du dossier `planb/` au lieu d'envoyer des requêtes.

Pour garder ACI en réel avec `atlas.py`, laisser `PLAN_B=0` et mettre `PLAN_B_XE=1` et `PLAN_B_DNAC=1`.

## Objets créés

| Équipement | Objet |
|---|---|
| Routeur | `Loopback152`, 10.100.52.1/32 |
| ACI | tenant `Atlas-E52` (VRF, bridge domain, EPG `web` et `db`, contrat `web-vers-db`) |

Les objets sont supprimés à la fin de chaque séance.

## Pannes des sandboxes (26/12/2026)

## Catalyst Center : utilisé en réel (27/12/2026)

La sandbox a fonctionné à l'adresse `https://sandboxdnac.cisco.com` (indiquée dans les Instructions). Les niveaux 0 à 2 ont été testés en réel : jeton obtenu (200 OK), 4 équipements (`sw1` à `sw4`), rapport de santé (score 100).

## Pannes des sandboxes

- 26/12/2026, 21:04, Catalyst Center : connexion refusée à l'adresse `sandboxdnac2.cisco.com` (Login Failed / 401). Résolu le lendemain avec la bonne adresse.
- 26/12/2026, 22:21, Catalyst 8000, RESTCONF : `HTTP 404` sur `GET /restconf/data/Cisco-IOS-XE-native:native/hostname`.
- 26/12/2026, 22:21, Catalyst 8000, NETCONF : `Could not open socket to devnetsandboxiosxec8k.cisco.com:830`.

Seul le routeur reste réalisé en plan B. Catalyst Center et ACI ont été utilisés en réel.

## Preuves

Les captures de chaque niveau sont dans `captures/`, les réponses aux questions dans `REPONSES.md`.

## Tests (bonus)
python -m pytest -v (mode plan B, sans reseau)

## Bonus Webex
python atlas.py sante puis python webex.py (variable WEBEX_TOKEN dans .env)

 
## Livrables en ligne
- [Video de demonstration](https://drive.google.com/file/d/1T3N5JV4QQ41jyaZAJ4ZeCGcjapid0u6m/view?usp=sharing)
- [Rapport du projet](https://drive.google.com/file/d/1Aq5IG0jjhNQpIoAhwWrSc7u0oXU7TFxq/view?usp=sharing)
