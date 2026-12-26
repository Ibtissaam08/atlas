# Projet Atlas - E52 (Ibtissam Ainzura)

## Pannes des sandboxes (26/12/2026)
- Catalyst Center : 401 : identifiants refuses, verifiez le fichier .env
- Catalyst 8000v, RESTCONF : Erreur HTTP 404 sur GET /restconf/data/Cisco-IOS-XE-native:native/hostname
- Catalyst 8000v, NETCONF : Could not open socket to devnetsandboxiosxec8k.cisco.com:830

Les niveaux concernes sont realises en mode plan B (PLAN_B=1).
- 26/12/2026 21:04 : Catalyst Center, connexion web et API refusee avec les identifiants affiches par la sandbox (Login Failed / 401 Unauthorized).
- 26/12/2026 22:21 : Catalyst 8000, RESTCONF en HTTP 404 et NETCONF impossible (Could not open socket, port 830). Plan B utilise.
