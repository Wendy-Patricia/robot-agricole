
import unittest
from unittest.mock import Mock

import numpy as np

from robot.detection.surveillance import SurveillanceMenaces


class TestSurveillanceMenaces(unittest.TestCase):

    def setUp(self):
        self.image = np.zeros(
            (480, 640, 3),
            dtype=np.uint8
        )

        self.detecteur = Mock()
        self.surveillance = SurveillanceMenaces(
            detecteur=self.detecteur
        )

    def creer_detection(self, x, confiance=0.9):
        return {
            "detectee": True,
            "type": "menace",
            "x": x,
            "y": 240,
            "position": "centre",
            "confiance": confiance,
            "bbox": (x - 20, 200, x + 20, 280)
        }

    def test_aucune_detection(self):
        self.detecteur.detecter_toutes.return_value = []

        resultat = self.surveillance.traiter_image(
            self.image
        )

        self.assertEqual(
            resultat["decision"]["action"],
            "continuer"
        )
        self.assertEqual(
            resultat["nombre_detections"],
            0
        )

    def test_menace_sur_parcours(self):
        self.detecteur.detecter_toutes.return_value = [
            self.creer_detection(320)
        ]

        resultat = self.surveillance.traiter_image(
            self.image
        )

        self.assertEqual(
            resultat["decision"]["action"],
            "demander_verification_arret"
        )
        self.assertEqual(
            resultat["nombre_menaces_parcours"],
            1
        )

    def test_menace_hors_parcours(self):
        self.detecteur.detecter_toutes.return_value = [
            self.creer_detection(50)
        ]

        resultat = self.surveillance.traiter_image(
            self.image
        )

        self.assertEqual(
            resultat["decision"]["action"],
            "continuer"
        )

    def test_plusieurs_menaces(self):
        self.detecteur.detecter_toutes.return_value = [
            self.creer_detection(50),
            self.creer_detection(300),
            self.creer_detection(350)
        ]

        resultat = self.surveillance.traiter_image(
            self.image
        )

        self.assertEqual(
            resultat["nombre_detections"],
            3
        )
        self.assertEqual(
            resultat["nombre_menaces_parcours"],
            2
        )

    def test_image_absente(self):
        with self.assertRaises(ValueError):
            self.surveillance.traiter_image(None)


if __name__ == "__main__":
    unittest.main()

