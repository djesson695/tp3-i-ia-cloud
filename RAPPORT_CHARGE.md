# Rapport de charge (séance 3, partie 5)

Test du 7 décembre 2026, de 11:18 à 11:30 UTC, sur `https://dermascan-djabou-s3.azurewebsites.net` (plan B1, une instance, Gunicorn avec un seul worker synchrone par défaut). Locust 2.48.0 lancé depuis mon poste. Sorties brutes : `charge/csv/palier[1-4]_*.csv` et `charge/rapports/palier[1-4].html`.

## Scénario (question 5.1)

Temps de réflexion de 2 à 6 s. Variables perturbées : `age_approx` (±5 ans), `clin_size_long_diam_mm`, `tbp_lv_L` et `tbp_lv_areaMM2` (±20 %, bornées aux percentiles de S2).

| Tâche | Poids | Justification |
|---|---|---|
| `POST /predict` | 10 | Le geste principal du dermatologue : soumettre une lésion |
| `GET /health` | 2 | Le poste vérifie de temps en temps que le service répond |
| `GET /model/info` | 1 | Consulté rarement, par exemple à l'ouverture de session |

## Critère de rupture, posé avant la mesure

Rupture si p95 > 3 × p95 du palier 1, **ou** taux d'échec > 1 %. Un seul des deux suffit (`releves/09_critere_rupture.txt`).

Avec un p95 de 220 ms au palier 1, le seuil est de **660 ms**.

## Mesure 13 : quatre paliers (ligne `Aggregated`)

| Palier | Utilisateurs | Débit (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Échecs (%) | Échecs les plus fréquents |
|---|---|---|---|---|---|---|---|
| 1 | 10 | 2,46 | 65 | 220 | 360 | 0 | aucun |
| 2 | 50 | 11,11 | 100 | 2 100 | 4 100 | 0 | aucun |
| 3 | 100 | 20,08 | 590 | 3 000 | 4 700 | 1,14 | `/predict` statut 0 (28) |
| 4 | 200 | 11,73 | 130 | 4 900 | 17 000 | 0,19 | `/predict` statut 0 (3) |

« Statut 0 » : connexion fermée sans réponse.

## Mesure 14 : ligne de base réseau

| Relevé | Valeur |
|---|---|
| Établissement de connexion, médiane sur 20 | 28,8 ms |
| Part du p50 du palier 1 | environ 44 % |

Cette part est indicative : Locust réutilise ses connexions, il ne paie pas ce coût à chaque requête.

## Mesure 15 : point de rupture

| Élément | Choix ou constat |
|---|---|
| Seuil de p95 | 3 × le p95 du palier 1, soit 660 ms |
| Seuil d'échec | 1 % |
| Logique | l'un des deux |
| Palier franchi en premier | Palier 2 (p95 = 2 100 ms) |
| Utilisateurs supportés | Entre 10 et 50 |
| Débit avant dégradation | 2,46 req/s (dernier palier conforme). Maximum observé : 20,08 req/s au palier 3 |
| Ressource saturée | Le processeur aux fortes charges (98 à 99 %). Mémoire stable (80 à 83 %) |
| `Http5xx` au palier le plus chargé | 0 |

**Nuance importante.** Au palier 2, le processeur restait entre 20 et 57 % alors que le p95 dépassait déjà 2 s. Mon hypothèse : les requêtes font la queue derrière l'unique worker Gunicorn. Je ne l'ai pas vérifiée (il faudrait relancer le palier avec plusieurs workers).

**Limites.** Le palier 4 a un débit plus faible que le palier 3 et un p50 plus bas : les requêtes très lentes immobilisent les utilisateurs simulés. Une part de cette latence peut venir du réseau ou de mon poste ; je ne l'ai pas isolée.

**Question 5.2.** Au palier 4, p50 = 130 ms et p99 = 17 000 ms : écart énorme, donc une file d'attente et non une lenteur uniforme. La plupart des réponses sont rapides, mais une requête sur cent prend 17 s ou plus. Un praticien qui soumet cent lésions subirait environ une fois cette attente, en pleine consultation.

**Question 5.3.** « Jusqu'à 10 utilisateurs simultanés, 95 % des prédictions sont rendues en moins de 230 ms, avec moins de 1 % d'échecs. » (palier 1, ligne `/predict`)

**Question 5.4.** Mise à l'échelle **horizontale** (scale out : plus d'instances) ou **verticale** (scale up : un SKU plus puissant). Je testerais d'abord le scale out, qui ajoute des workers en parallèle et de la redondance. Avant cela, augmenter le nombre de workers Gunicorn serait un essai sans coût supplémentaire.

**Question 5.5.** Chaque requête aurait payé le chargement du modèle : l'effet serait le plus visible sur le **p50**, car toutes les requêtes seraient ralenties. Aux paliers non saturés, le débit dépend surtout du nombre d'utilisateurs et de leur temps de réflexion, il bougerait donc peu.
