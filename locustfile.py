"""Scénario de charge DermaScan (séance 3).

Un utilisateur = un dermatologue à son poste de consultation : il soumet une
lésion, regarde le résultat, réfléchit, recommence. Locust en lance N exemplaires.

Lancement (voir RAPPORT_CHARGE.md) :
    locust -f locustfile.py --host "$APP_URL" --users 10 --spawn-rate 2 \
           --run-time 3m --headless --csv palier1 --html palier1.html
"""
import json
import random
from pathlib import Path

from locust import HttpUser, between, task

# La charge de référence est chargée UNE fois, au démarrage du module : on ne
# recopie pas quarante champs dans le code.
CHARGE = json.loads((Path(__file__).parent / "charge.json").read_text())

# Plages relevées sur train-metadata.csv (percentiles 1 % et 99 %, séance 2).
# Une perturbation reste dans ces bornes : un 400 causé par une valeur absurde
# fausserait le taux d'échec (le piège que signale l'énoncé).
PLAGES = {
    "age_approx": (25.0, 85.0),
    "clin_size_long_diam_mm": (2.4, 11.0),
    "tbp_lv_L": (18.8, 65.2),
    "tbp_lv_areaMM2": (2.2, 50.0),
}


def borne(valeur, bas, haut):
    return max(bas, min(haut, valeur))


def charge_utile_perturbee():
    """Copie de charge.json dont quatre variables numériques varient de ±20 %
    (âge : ±5 ans), de façon qu'aucun cache n'ait deux fois la même entrée."""
    c = dict(CHARGE)
    c["age_approx"] = round(borne(c["age_approx"] + random.uniform(-5, 5), *PLAGES["age_approx"]), 1)
    for nom in ("clin_size_long_diam_mm", "tbp_lv_L", "tbp_lv_areaMM2"):
        c[nom] = borne(c[nom] * random.uniform(0.8, 1.2), *PLAGES[nom])
    return c


class Dermatologue(HttpUser):
    # Décision : 2 à 6 s. Un praticien photographie, lit le résultat, note, passe
    # à la lésion suivante : un temps nul simulerait un robot.
    wait_time = between(2, 6)

    # Poids 10 / 2 / 1 : le geste dominant est la prédiction ; le poste vérifie
    # la santé du service de temps en temps ; la carte du modèle ne se consulte
    # presque jamais (à l'ouverture de session).
    @task(10)
    def predire(self):
        with self.client.post("/predict", json=charge_utile_perturbee(),
                              name="POST /predict", catch_response=True) as reponse:
            if reponse.status_code == 200:
                reponse.success()
            else:
                reponse.failure(f"statut {reponse.status_code}")

    @task(2)
    def sante(self):
        self.client.get("/health", name="GET /health")

    @task(1)
    def carte_modele(self):
        self.client.get("/model/info", name="GET /model/info")
