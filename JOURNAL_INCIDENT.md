# Journal d'incident (séance 3, partie 4)

7 décembre 2026. Heures en UTC. Sorties brutes : `releves/06` à `releves/08`, archive `releves/logs_s3.zip`.

## Mesure 9 : ce que les logs laissent voir

| Observation | Relevé |
|---|---|
| Flux `log tail` | Resté vide pendant environ 2 min : relevés faits sur l'archive |
| Nom du conteneur en préfixe | Non dans les lignes Gunicorn (horodatage seul). Il figure dans les messages de la plateforme |
| Ligne d'accès Gunicorn par requête | Aucune (journal d'accès non activé) |
| Journalisation d'un `/predict` incomplet | Rien |
| Variables manquantes dans les logs | Non (elles sont seulement renvoyées au client, avec un 400) |
| Délai requête → ligne | Non mesurable, aucune ligne par requête |
| Charge utile du POST dans les logs | Non, d'après l'archive |

## Compte rendu d'incident : port erroné

**Symptôme.** `/health` ne répond plus : délais client dépassés à 60 s (code 000), puis un 503 après 21,6 s.

**Déclencheur.** 11:04:56, `WEBSITES_PORT=9999` puis redémarrage (panne provoquée).

**Ligne de log fautive.**

> Container did not respond to startup probe on port 9999 within the expected time limit of 230s. Port mismatch detected: the container is listening on port 8000 but the platform is probing port 9999. Set the WEBSITES_PORT app setting to match the port your application listens on.

**Cause.** La plateforme sondait le port 9999 alors que Gunicorn écoutait sur le 8000.

**Correction.** 11:15:37, `WEBSITES_PORT=8000`, sans redémarrage explicite.

**Retour au service.** 95 s (200 à 11:17:12).

## Mesure 10 : diagnostic

| Élément | Relevé |
|---|---|
| Code vu du client | 000 (délai de 60 s) puis 503 |
| Délai avant la réponse d'erreur | 21,6 s pour le 503 |
| Processus applicatif démarré | Oui, à l'écoute sur le port 8000 |
| Tentatives de la plateforme | Au moins 2 échecs de sonde observés dans les logs |
| Redémarrage → ligne fautive | 5 min 19 s |
| Reprise après correction | La plateforme a repris seule |

Le premier appel, 1 s après le redémarrage, a encore répondu 200 : l'ancienne instance servait toujours.

## Mesure 11

Correction → premier 200 : **95 s**.

## Question 4.1

1. Vu du client, presque rien ne les distingue : les deux donnent un 503. Ici j'ai aussi eu des délais dépassés, mais cela n'indique pas la cause.
2. Dans les logs : avant le rôle, `ImagePullUnauthorizedFailure` (« Image pull failed with forbidden or unauthorized ») et aucun démarrage du conteneur. Pour le port, `ContainerTimeout` et « Port mismatch detected », avec une application démarrée.
3. Un code HTTP signale une panne mais ne la diagnostique pas : il faut les logs.

## Mesure 12 : métriques sur une heure (relevé à 11:17)

| Métrique | Valeur |
|---|---|
| Requêtes | 57 |
| Réponses 5xx | 6 |
| Temps de réponse moyen | 26,0 s (tiré vers le haut par la panne) |

**Question 4.2.** Non : il faut des **percentiles**.
