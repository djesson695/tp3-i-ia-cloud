# Déploiement (séance 3, parties 2, 3 et 7)

Relevés du 7 décembre 2026. Sorties brutes : `releves/02` à `releves/05`.
URL : `https://dermascan-djabou-s3.azurewebsites.net`

## Mesure 3 : image déployée

| Relevé | Valeur |
|---|---|
| Nom complet | `acrdermascandjabou.azurecr.io/dermascan-api:1.0.0` |
| Digest | `sha256:8279320bce2eb0feaf375b99658b1bf691ff5d6aaac347c2e36cd6fbe07155f6` |
| Architecture | amd64 (linux) |
| Publication | 19 novembre 2026, 08:15 UTC |

**Question 2.1.** Au redémarrage, le service tirerait la nouvelle image portant le même tag, sans prévenir. Le digest permet de le détecter et de redéployer exactement l'image d'origine (`image@sha256:...`).

## Mesure 4 : avant l'octroi du rôle

| Relevé | Valeur |
|---|---|
| Code HTTP | 503 |
| Durée | 11,6 s |
| Page | Page HTML « 503 Service Unavailable » |

## Mesure 5 : identité managée

| Relevé | Valeur |
|---|---|
| principalId | `0a88304f-47d4-4be9-b484-275abcd2b2c4` |
| Rôle | `AcrPull` |
| Portée | `/subscriptions/cb51f5e1-d461-4358-a172-624b54094faf/resourceGroups/rg-dermascan-s1-djabou/providers/Microsoft.ContainerRegistry/registries/acrdermascandjabou` |
| Délai attribution → premier 200 | 2 min 22 s (pull et démarrage compris) |

**Question 2.2.** `AcrPush` marcherait aussi, mais permettrait à l'application de publier ou d'écraser des images. `Contributor` (ou `Owner`) permettrait de modifier ou supprimer le registre, et `Owner` d'attribuer des droits à d'autres.

**Question 2.3.** Premier 200 obtenu 132 s après le redémarrage, lui-même lancé 8 s après l'attribution. Aucun second redémarrage n'a été nécessaire. Un script de déploiement doit attendre en boucle au moins 3 minutes.

## Mesure 6 : premier démarrage

| Relevé | Valeur |
|---|---|
| Restart → premier 200 | 132 s |
| Codes pendant l'attente | 000, 503, 000, 000, 200 |
| `model_loaded` | true |
| Probabilité et décision | 0,101037, `pas_de_signalement` |
| Version du modèle | 1.0.0 |
| Seuil du paquet S2 appliqué | Oui (0,461857) |
| Première requête `/predict` | 0,428 s |
| Cinquième requête | 0,156 s |

**Question 2.4.** Écart important en proportion (2,7 fois), faible en absolu (0,27 s).
1. Initialisation paresseuse de pandas et scikit-learn au premier appel. Test : redémarrer, appeler dix fois et voir si seul le premier est lent.
2. Établissement de connexion ou mise en route côté plateforme. Test : comparer avec `curl -w '%{time_connect} %{time_starttransfer}'`, ou appeler `/health` avant le premier `/predict`.

## Configuration (partie 3)

Réglages : `PORT=8000`, `WEBSITES_PORT=8000`, `MODEL_VERSION=1.0.0`, `LOG_LEVEL=info`, `ENVIRONMENT=recette`, `SEUIL=0.461857` (seuil retenu en S2), `INFERENCE_LOG_SALT` (non recopié ici).

**Question 3.1.** `WEBSITES_PORT` est lu par la plateforme, `PORT` par le conteneur (le `CMD` lance Gunicorn sur `${PORT}`). Ils doivent être égaux, sinon la sonde de démarrage vise un port où personne n'écoute. Vérifié en partie 4.

## Mesure 7 : visibilité du secret

| Contrôle | Observation |
|---|---|
| Sortie de `appsettings list` | **En clair** (valeur identique au sel généré). La sortie de `appsettings set` est masquée. |
| Portail Azure, Configuration | Masquée par défaut, affichable avec le bouton « Afficher la valeur » (observé le 7 décembre sur le même réglage de l'application de S5) |
| Lisible par un processus du conteneur | Oui par conception (variable d'environnement). Non testé, faute de shell. |

**Question 3.2.** Azure Key Vault. Avec l'identité managée, le réglage ne contiendrait qu'une référence au secret du coffre : plus aucune valeur secrète dans la configuration.

## Mesure 8 : configuration complète

| Relevé | Valeur |
|---|---|
| Sonde enregistrée | `/health` |
| Restart → premier 200 | 200 dès 1 s : l'ancienne instance répondait encore, la durée réelle n'est pas mesurée |
| Seuil abaissé → visible dans la réponse | 66 s (retour à la valeur S2 : 68 s) |
| Nombre de réglages | 9 |
| `MODEL_VERSION` visible dans `/model/info` | La version affichée (1.0.0) vient du paquet : l'API ne lit pas ce réglage |
| Avec le seuil S2 (0,461857) | probabilité 0,101037, `pas_de_signalement` |
| Avec le seuil abaissé (0,0461857) | probabilité 0,101037, `examen_recommande` |

**Question 3.3.** Je déploie la version 2, au minimum la vérification « modèle chargé » : une instance qui répond sans modèle serait gardée en service par la version 1 alors qu'elle ne peut rien prédire. L'API renvoie déjà 503 dans ce cas. L'inférence de test détecte en plus un modèle corrompu, pour un coût faible ici. La version 1 est écartée car elle masque la panne.

**Question 3.4.**
1. Le service a changé, pas le modèle : la probabilité est identique, seule la règle de décision a bougé.
2. Non, les décisions diffèrent. « Le modèle a changé d'avis » est faux : c'est le seuil qui a été modifié.
3. Le champ `seuil_applique` de chaque ligne du journal d'inférence (partie 6), et le journal d'activité Azure pour l'auteur de la modification.
4. C'est un risque s'il n'est pas tracé. L'argument adverse : pouvoir corriger vite un seuil sans redéployer est utile en cas de rappel insuffisant.

## Mesures 16 et 17, question 7.1 (nettoyage)

7 décembre 2026, 17:27 UTC. Sortie brute : `releves/14_nettoyage.txt`.

**Mesure 16 : inventaire avant destruction.**

| Relevé | Valeur |
|---|---|
| Ressources du groupe | 3 |
| Types | 1 plan App Service (`plan-dermascan-djabou`), 2 applications web (`dermascan-djabou-s3` et l'ancienne `dermascan-api-djabou`) |
| Registre | dans le groupe du registre, `rg-dermascan-s1-djabou` |

**Mesure 17 : contrôles de destruction.**

| Contrôle | Observation |
|---|---|
| `rg-dermascan-s3-djabou` apparaît-il encore ? | Non, `az group exists` renvoie `false` |
| Attribution de rôle sur le registre | Les 2 `AcrPull` supprimées avant le groupe, aucune restante |
| Groupe du registre | Toujours là, tags `1.0.0`, `2.0.0`, `s3-backup` |
| Crédit restant | 27 € sur 91 € |
| Écart avec la séance précédente | Non calculable : pas de relevé en fin de S2 |

**Question 7.1.** Le registre est dans `rg-dermascan-s1-djabou` et l'application dans `rg-dermascan-s3-djabou` : `az group delete` sur le groupe S3 ne touche pas le registre. Avec un seul groupe, il aurait fallu supprimer les ressources une par une. L'attribution `AcrPull`, portée par le registre, doit être supprimée à part.
