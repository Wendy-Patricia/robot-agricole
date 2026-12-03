
import unittest
from unittest.mock import Mock

import numpy as np

from robot.detection.detection import DetecteurMenace


class TestDetecteurMenace(unittest.TestCase):
    """
    Tests unitaires du module de detection des menaces.

    Les resultats YOLO sont simules pour tester
    la logique sans utiliser de camera ni de GPU.
    """

    def setUp(self):
        self.image = np.zeros(
            (480, 640, 3),
            dtype=np.uint8
        )

        self.modele_simule = Mock()

        self.detecteur = DetecteurMenace(
            seuil_confiance=0.5,
            classes_cibles=("menace",),
            modele=self.modele_simule
        )

    def creer_boite(
        self,
        classe=0,
        confiance=0.9,
        coordonnees=(100, 100, 200, 200)
    ):
        """Cree une boite de detection simulee."""

        boite = Mock()

        boite.cls = np.array([classe])
        boite.conf = np.array([confiance])
        boite.xyxy = np.array(
            [coordonnees],
            dtype=float
        )

        return boite

    def simuler_resultats(self, boites):
        """Configure une prediction YOLO simulee."""

        resultat = Mock()
        resultat.names = {
            0: "menace",
            1: "person"
        }
        resultat.boxes = boites

        self.modele_simule.predict.return_value = [
            resultat
        ]

    def test_aucune_menace(self):
        self.simuler_resultats([])

        resultat = self.detecteur.detecter(self.image)

        self.assertFalse(resultat["detectee"])
        self.assertIsNone(resultat["position"])

    def test_menace_a_gauche(self):
        self.simuler_resultats([
            self.creer_boite(
                coordonnees=(20, 100, 120, 200)
            )
        ])

        resultat = self.detecteur.detecter(self.image)

        self.assertTrue(resultat["detectee"])
        self.assertEqual(resultat["position"], "gauche")
        self.assertEqual(resultat["x"], 70)
        self.assertEqual(resultat["y"], 150)

    def test_menace_au_centre(self):
        self.simuler_resultats([
            self.creer_boite(
                coordonnees=(270, 100, 370, 200)
            )
        ])

        resultat = self.detecteur.detecter(self.image)

        self.assertEqual(resultat["position"], "centre")
        self.assertEqual(resultat["x"], 320)

    def test_menace_a_droite(self):
        self.simuler_resultats([
            self.creer_boite(
                coordonnees=(500, 100, 600, 200)
            )
        ])

        resultat = self.detecteur.detecter(self.image)

        self.assertEqual(resultat["position"], "droite")
        self.assertEqual(resultat["x"], 550)

    def test_plusieurs_menaces(self):
        self.simuler_resultats([
            self.creer_boite(
                confiance=0.60,
                coordonnees=(20, 100, 120, 200)
            ),
            self.creer_boite(
                confiance=0.95,
                coordonnees=(270, 100, 370, 200)
            )
        ])

        detections = self.detecteur.detecter_toutes(
            self.image
        )

        self.assertEqual(len(detections), 2)
        self.assertAlmostEqual(
            detections[0]["confiance"],
            0.95
        )

        resultat = self.detecteur.detecter(self.image)
        self.assertEqual(resultat["position"], "centre")

    def test_ignorer_autres_classes(self):
        self.simuler_resultats([
            self.creer_boite(
                classe=1,
                confiance=0.99
            )
        ])

        resultat = self.detecteur.detecter(self.image)

        self.assertFalse(resultat["detectee"])

    def test_image_absente(self):
        resultat = self.detecteur.detecter(None)

        self.assertFalse(resultat["detectee"])
        self.modele_simule.predict.assert_not_called()

    def test_image_vide(self):
        image_vide = np.array([])

        with self.assertRaises(ValueError):
            self.detecteur.detecter(image_vide)

    def test_seuil_confiance_invalide(self):
        with self.assertRaises(ValueError):
            DetecteurMenace(
                seuil_confiance=1.5,
                modele=self.modele_simule
            )


if __name__ == "__main__":
    unittest.main()

