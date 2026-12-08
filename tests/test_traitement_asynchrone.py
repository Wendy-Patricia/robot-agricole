
import time
import unittest
from unittest.mock import Mock

import numpy as np

from robot.detection.traitement_asynchrone import (
    TraitementAsynchroneMenaces
)


class TestTraitementAsynchroneMenaces(unittest.TestCase):

    def setUp(self):
        self.surveillance = Mock()

        self.surveillance.traiter_image.return_value = {
            "nombre_detections": 1,
            "decision": {
                "action": "demander_verification_arret"
            }
        }

        self.traitement = TraitementAsynchroneMenaces(
            surveillance=self.surveillance,
            duree_validite=1.0
        )

        self.image = np.zeros(
            (480, 640, 3),
            dtype=np.uint8
        )

    def tearDown(self):
        self.traitement.terminer()

    def attendre_resultat(self, delai=2.0):
        """
        Attend au maximum le delai indique
        pour verifier le traitement.
        """

        limite = time.monotonic() + delai

        while time.monotonic() < limite:
            resultat = self.traitement.obtenir_resultat()

            if resultat is not None:
                return resultat

            time.sleep(0.01)

        self.fail("Aucun resultat recu.")

    def test_traitement_image(self):
        self.traitement.demarrer()
        self.traitement.soumettre_image(self.image)

        resultat = self.attendre_resultat()

        self.assertTrue(resultat["valide"])
        self.assertEqual(
            resultat["resultat"]["nombre_detections"],
            1
        )

    def test_soumission_sans_demarrage(self):
        with self.assertRaises(RuntimeError):
            self.traitement.soumettre_image(self.image)

    def test_image_invalide(self):
        self.traitement.demarrer()

        with self.assertRaises(ValueError):
            self.traitement.soumettre_image(None)

    def test_resultat_initial_absent(self):
        self.assertIsNone(
            self.traitement.obtenir_resultat()
        )

    def test_resultat_expire(self):
        self.traitement.duree_validite = 0.01
        self.traitement.demarrer()
        self.traitement.soumettre_image(self.image)

        self.attendre_resultat()
        time.sleep(0.03)

        resultat = self.traitement.obtenir_resultat()

        self.assertFalse(resultat["valide"])

    def test_statistiques(self):
        self.traitement.demarrer()
        self.traitement.soumettre_image(self.image)

        self.attendre_resultat()

        statistiques = (
            self.traitement.obtenir_statistiques()
        )

        self.assertEqual(
            statistiques["images_recues"], 1
        )
        self.assertEqual(
            statistiques["images_traitees"], 1
        )


if __name__ == "__main__":
    unittest.main()

