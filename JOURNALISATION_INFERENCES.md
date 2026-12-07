# Journalisation des inférences (séance 3, partie 6)

## 6.1 Grille

| Donnée | Journaliser ? | Forme | Justification |
|---|---|---|---|
| Horodatage UTC | Toujours | Brut | Reconstituer un incident |
| Version du modèle et digest | Toujours | Brut | Savoir quel modèle a répondu |
| Identifiant de lésion (`isic_id`) | Toujours | Pseudonymisé | Relier une réclamation à une inférence sans exposer l'identifiant |
| Identifiant de corrélation | Toujours | Brut, généré si absent | Relier une ligne à une réclamation |
| `patient_id` | Toujours | Pseudonymisé (`patient_ref`) | Suivre les lésions d'un même patient |
| `age_approx`, `sex` | Toujours | Tranche de 5 ans, valeur brute | Détection de dérive (S5) |
| `anatom_site_general` | Toujours | Brut | Détection de dérive |
| `tbp_tile_type` | Toujours | Brut | Détection de dérive (type d'éclairage) |
| `tbp_lv_*` | Jamais | | Profil détaillé d'une lésion, non nécessaire : minimisation |
| Probabilité prédite | Toujours | 4 décimales | Audit et dérive de la sortie |
| Seuil appliqué et rappel visé | Toujours | Brut | La décision dépend du seuil |
| Décision | Toujours | `examen_recommande` / `pas_de_signalement` | Ce qui a été rendu au praticien |
| Latence | Toujours | Millisecondes | Suivi de service |
| Code HTTP et erreur | Toujours | Code et type d'erreur, sans la charge | Diagnostic |
| Identité du praticien | Toujours | Pseudonymisée | Responsabilité et audit |
| Adresse IP source | Jamais dans ce journal | | Le journal d'accès de la plateforme suffit |
| `INFERENCE_LOG_SALT` | Jamais | | Annulerait la pseudonymisation |
| Jeton ou clé d'API | Jamais | | Secret réutilisable |

**Question 6.1.**
1. `tbp_lv_*` seules : ni l'un ni l'autre tant qu'aucune personne n'est identifiable. Le risque de réidentification doit rester surveillé.
2. Avec `patient_id` : article 9. Elles sont rattachées à une personne et décrivent son état de santé, d'autant qu'un patient peut porter des milliers de lésions.
3. Avec âge, sexe et site : article 9 dès que la combinaison permet d'identifier quelqu'un dans un centre. Par prudence, je les traite ainsi.
4. Probabilité liée à un patient identifiable : article 9. Une donnée produite par nous reste une donnée personnelle de santé, même si ce n'est pas un diagnostic.

**Question 6.2.** Il n'y a pas de nombre universel : il dépend de la taille de la population du centre. La mesure à calculer est le **k-anonymat** (taille du plus petit groupe partageant les mêmes valeurs), complété par la l-diversité.

**Question 6.3.** En cas de fuite :

| Champ | Ce que l'attaquant obtient |
|---|---|
| Horodatage | rythme d'activité |
| Version, digest | cible technique précise |
| Lésion, patient pseudonymisés | regroupement des lignes |
| Corrélation | presque rien |
| Âge, sexe, site, éclairage | indices de réidentification |
| Probabilité, seuil, décision | état de santé présumé |
| Latence, code, erreur | santé du service |
| Praticien pseudonymisé | volume par praticien |

Le point sensible est la combinaison âge, sexe, site et probabilité : je la garde pour l'audit et la dérive, avec un accès restreint. Une fuite de prédiction n'est pas nettement moins grave qu'une fuite de diagnostic : un tiers (assureur, employeur) la lira comme un diagnostic, même fausse.

## 6.2 Format d'une ligne

```json
{"ts":"2026-12-07T10:49:29.123Z","request_id":"7f3c2a9e-1b4d-4c6a-9f10-2d5e8a1b3c77","model_version":"1.0.0","image_digest":"sha256:8279320bce2eb0feaf375b99658b1bf691ff5d6aaac347c2e36cd6fbe07155f6","patient_ref":"a1b2c3d4e5f60718","lesion_ref":"9e8d7c6b5a493827","practitioner_ref":"0f1e2d3c4b5a6978","probabilite_maligne":0.101,"seuil_applique":0.461857,"rappel_cible":0.8,"decision":"pas_de_signalement","inference_ms":42,"http_status":200,"input_schema_version":"1","covariables":{"age_approx":55,"sex":"male","anatom_site_general":"posterior torso","tbp_tile_type":"3D: XP"}}
```

(Valeurs d'exemple.)

| Champ | Décision |
|---|---|
| `request_id` | En-tête `X-Request-ID`, sinon UUID généré par l'API |
| `model_version` | Lu dans le paquet sérialisé, qui est le modèle réellement chargé |
| `image_digest` | Digest, car un tag peut être réécrit. Fourni par variable d'environnement |
| `patient_ref` | En-tête `X-Patient-Ref`, haché avant écriture |
| `probabilite_maligne` | 4 décimales : moins fausserait la comparaison de distributions près des faibles valeurs |
| `seuil_applique` | Valeur effective en mémoire (variable `SEUIL` ou paquet), et non celle du paquet seul |
| `inference_ms` | Durée de `predict_proba`, hors réseau |
| `input_schema_version` | Incrémentée si une colonne est ajoutée, retirée ou change d'unité |
| `covariables` | Quatre variables gardées pour la dérive en S5. Aucune `tbp_lv_*` |

Ce format est conçu ici ; l'API actuelle ne l'écrit pas encore.

## Pseudonymisation

SHA-256 de `sel:identifiant`, 16 premiers caractères hexadécimaux. Le sel est lu dans `INFERENCE_LOG_SALT`.

```python
import hashlib, os

def pseudonymiser(identifiant: str) -> str:
    sel = os.environ["INFERENCE_LOG_SALT"]
    return hashlib.sha256(f"{sel}:{identifiant}".encode("utf-8")).hexdigest()[:16]
```

**Question 6.4.**
1. Sans sel, oui, c'est réversible : avec 1 042 patients et un format régulier, il suffit de hacher tous les identifiants possibles.
2. La stabilité permet de relier les lésions d'un même patient. C'est aussi sa faiblesse : tout son historique se regroupe, donc la donnée reste personnelle.
3. Seulement une personne habilitée (DPO ou responsable médical), en recalculant le hachage depuis la liste des patients avec le sel, sur demande tracée.
4. Une rotation coupe le lien entre anciennes et nouvelles lignes. C'est un défaut pour le suivi, une propriété utile après une fuite ou pour rendre l'historique non reliable. Il faut dater les rotations.

## 6.3 Durées de conservation

| Trace | Durée | Besoin | À l'échéance |
|---|---|---|---|
| Journal d'inférence complet | 24 mois | Réclamations tardives (diagnostic des mois après) | Suppression automatique |
| Métriques agrégées sans identifiant | 5 ans | Suivi du modèle dans le temps | Suppression |
| Journal d'erreurs applicatives | 30 jours | Corriger les incidents | Suppression |
| Journal d'accès de la plateforme | 30 jours | Sécurité et diagnostic | Suppression |

Ces durées sont une proposition ; en production, le DPO doit les valider.

**Question 6.5.** Minimisation des données contre capacité d'audit a posteriori. La **pseudonymisation** de l'identifiant de lésion permet de garder de quoi auditer sans stocker l'identité en clair.

**Question 6.6.** La purge se configure là où les données sont stockées (rétention de l'espace Log Analytics ou du compte de stockage). Si elle n'existe que dans le code applicatif, les copies de la plateforme survivent et la durée annoncée est fausse.
