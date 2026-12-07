# Faisabilité (séance 3, partie 1)

Relevés du 7 décembre 2026. Sorties brutes : `releves/01_faisabilite.txt`.

## Décisions

| Décision | Valeur |
|---|---|
| Suffixe | `djabou` |
| Région | `francecentral` |
| Groupe de ressources | `rg-dermascan-s3-djabou` |
| Registre | `acrdermascandjabou` |
| Image | `dermascan-api:1.0.0` |
| Application web | `dermascan-djabou-s3` |
| Plan | `plan-dermascan-djabou` (B1 Linux) |

**Question 0.1.** Le nom devient une adresse publique `<nom>.azurewebsites.net`. Un attaquant peut deviner ou énumérer des noms parlants (`dermascan-api-...`) et sonder des services de santé mal protégés.

## Mesure 1 : sondes

| Sonde | Relevé |
|---|---|
| Régions autorisées | italynorth, norwayeast, germanywestcentral, swedencentral, francecentral |
| Microsoft.Web | Registered |
| Microsoft.ContainerInstance | NotRegistered (non nécessaire pour la cible A) |
| Microsoft.ContainerRegistry | Registered |
| Création du plan App Service Linux | Succès (plan créé lors d'une tentative antérieure, réutilisé) |
| Code d'erreur | Aucun relevé |
| Durée de la sonde | Non chronométrée : le plan existait déjà |

## Mesure 2 : cible retenue

| Élément | Réponse |
|---|---|
| Cible | A, App Service for Containers |
| Fait déclencheur | Le plan Linux B1 existe dans `francecentral` et accepte une application |
| Heure de la décision | 7 décembre 2026, 11 h 45 |
| Ce que la cible ne montre pas | La mise à l'échelle horizontale (une seule instance B1) |

**Question 1.1.**

| Cible | Modèle | Ce que je ne gère pas | Ce qui reste à ma charge |
|---|---|---|---|
| App Service for Containers | PaaS | Serveur, OS, TLS, routage, redémarrages | Image, configuration, droits, coût |
| Azure Container Instances | CaaS (entre IaaS et PaaS) | Serveur et OS | Image, redémarrage, TLS, mise à l'échelle |
| Docker sur mon poste | Aucun service cloud | Rien | Tout : machine, OS, réseau, disponibilité |

**Question 1.2.** Tarif public (API Azure Retail Prices, 7 décembre 2026) : B1 Linux en `francecentral` à 0,018 $ l'heure, soit environ **13,1 $ par mois** (0,43 $ par jour) et par plan, hors registre.

- Crédit restant (Cost Management) : **27 € sur 91 €**, relevé le 7 décembre 2026 après les séances 3 et 4 (11,52 € de coûts en décembre)
- Jours finançables : 27 / 0,43 = environ **62 jours** pour un seul plan (en négligeant l'écart entre euro et dollar)
