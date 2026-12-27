# Réponses aux questions - Projet Atlas
Ibtissam Ainzura - E52

Remarque : le 26/12/2026, Catalyst Center (connexion refusée sur sandboxdnac2) et le Catalyst 8000v (RESTCONF 404, NETCONF injoignable) étaient en panne. Le 27/12/2026, Catalyst Center a fonctionné à l'adresse sandboxdnac.cisco.com : les niveaux 0 à 2 ont été testés en réel. Le routeur reste en plan B. Voir README.md.

## Niveau 0 - Postman

**1. Quelle méthode obtient le jeton ? Pourquoi pas GET ?**
POST. On envoie des identifiants pour faire créer un nouveau jeton par le serveur. GET sert seulement à lire une ressource existante, sans rien créer, et sa réponse peut être mise en cache.

**2. Dans quel en-tête le jeton est-il envoyé ? Et quand il expire ?**
Dans l'en-tête `X-Auth-Token`. Après expiration (environ 1 heure sur Catalyst Center), la requête est refusée avec 401 : il faut redemander un jeton.

**3. Combien d'équipements ? Lesquels sont injoignables ?**
4 équipements sur la sandbox réelle (`sw1` à `sw4`), tous joignables (Reachable). Les données du plan B en contenaient 5, avec `atlas-acc-02` injoignable.

**4. Quel code sans jeton, et que signifie-t-il ?**
401 Unauthorized : le serveur ne sait pas qui fait la demande, l'authentification manque ou est invalide.

**5. Que signifient 200, 201, 204, 401 et 404 ?**
- 200 OK : requête réussie, avec une réponse.
- 201 Created : la ressource a été créée.
- 204 No Content : réussite, sans contenu à renvoyer.
- 401 Unauthorized : non authentifié.
- 404 Not Found : la ressource demandée n'existe pas.

**6. Quelle clé contient la liste ? Trois champs d'un équipement.**
La clé `response`. Champs : `hostname`, `managementIpAddress`, `softwareVersion`.

### Preuve : une requête réussie, partie par partie
Obtention du jeton Catalyst Center (capture `n0_jeton_reel`).
- Méthode : POST
- URL : `https://sandboxdnac.cisco.com/dna/system/api/v1/auth/token`
- En-tête : `Authorization: Basic ...` (généré à partir de l'identifiant et du mot de passe)
- Corps envoyé : aucun
- Code : 200 OK
- Corps reçu : `Token` (le jeton, ensuite envoyé dans `X-Auth-Token`)

## Niveau 1 - Inventaire

**1. À quoi sert `timeout` ?**
Il limite l'attente (15 s ici). Sans lui, le script peut rester bloqué indéfiniment si la sandbox ne répond plus.

**2. Que fait `raise_for_status()` ?**
Il déclenche une exception si le code est une erreur (4xx ou 5xx). Sinon il ne fait rien. `executer()` transforme cette exception en message clair.

**3. Pourquoi les mots de passe dans `.env` ?**
`.env` est exclu de Git : les secrets ne sont pas publiés avec le code, et on les change sans modifier le code.

**4. Quel risque avec `verify=False` en production ?**
Le certificat n'est pas contrôlé : un attaquant peut se faire passer pour le serveur (attaque de l'homme du milieu) et voler les identifiants et le jeton.

## Niveau 2 - Supervision

**1. Les trois ressources ont-elles la même structure JSON ?**
Non. Les trois rangent les données sous `response`, mais la santé des clients est la plus difficile : il faut aller dans `scoreDetail`, puis lire le type dans `scoreCategory.value`. Les incidents forment une liste simple.

**2. Combien de requêtes ? Comment accélérer ?**
5 requêtes sur la sandbox : 1 pour le jeton et 4 lectures (réseau, clients, incidents, équipements). Pour un lancement toutes les 5 minutes : réutiliser le jeton tant qu'il est valide et envoyer les 4 lectures en parallèle.

**3. Différence avec SNMP ?**
En SNMP, on interroge chaque équipement et on interprète soi-même des compteurs. Catalyst Center offre une seule API pour tout le campus, avec des scores de santé calculés et des incidents classés par priorité.

## Niveau 3 - Routeur
Le routeur était en panne : les réponses 1 et 4 décrivent le comportement attendu, non observé.

**1. `creer` deux fois : quels codes ?**
Attendu : 201 Created la première fois (la Loopback est créée), puis 204 No Content (elle existe déjà et PUT la remplace à l'identique).

**2. PUT, PATCH, POST ?**
- PUT crée ou remplace la ressource désignée par l'URL ; le relancer donne le même résultat.
- PATCH modifie seulement les champs envoyés.
- POST crée une ressource dans la collection parente ; si elle existe déjà, RESTCONF renvoie une erreur (409).

**3. RESTCONF et NETCONF : même modèle YANG ?**
Oui, `ietf-interfaces` (avec `ietf-ip` pour l'adresse). Seuls l'encodage (JSON ou XML) et le transport (HTTPS ou SSH) changent.

**4. `show running-config interface Loopback152` ?**
Attendu :
```
interface Loopback152
 description Projet Atlas - etudiant E52
 ip address 10.100.52.1 255.255.255.255
```

## Niveau 4 - ACI

**1. `deployer` deux fois ?**
L'APIC répond 200 les deux fois et ne crée pas de doublon : chaque objet est identifié par son nom. C'est une qualité (idempotence) : on peut relancer un déploiement sans risque.

**2. Qui fournit, qui consomme ? Et un flux HTTP de web vers db ?**
L'EPG `db` fournit le contrat (`fvRsProv`), l'EPG `web` le consomme (`fvRsCons`). Un flux HTTP est bloqué : le filtre n'autorise que TCP 5432 (PostgreSQL).

**3. Lien entre l'interface web et le JSON ?**
Chaque élément de l'interface correspond à une classe du JSON : Tenant = `fvTenant`, VRF = `fvCtx`, Bridge Domain = `fvBD`, Application Profile = `fvAp`, EPG = `fvAEPg`, Contract = `vzBrCP`, Filter = `vzFilter`.

**4. Intention ou configuration d'équipements ?**
Avec ACI, on décrit une intention (quels groupes peuvent communiquer) et l'APIC configure les équipements. Au niveau 3, on configurait nous-mêmes une interface sur un routeur précis.
