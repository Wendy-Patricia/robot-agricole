
import unittest

from robot.detection.analyse_parcours import AnalyseurParcours


class TestAnalyseurParcours(unittest.TestCase):

    def setUp(self):
        self.analyseur = AnalyseurParcours(
            limite_gauche=0.30,
            limite_droite=0.70
        )

    def test_menace_sur_parcours(self):
        detections = [{"x": 320, "type": "menace"}]

        resultat = self.analyseur.analyser(
            detections, largeur_image=640
        )

        self.assertTrue(resultat["menace_sur_parcours"])
        self.assertEqual(resultat["nombre_menaces"], 1)

    def test_menace_hors_parcours(self):
        detections = [{"x": 50, "type": "menace"}]

        resultat = self.analyseur.analyser(
            detections, largeur_image=640
        )

        self.assertFalse(resultat["menace_sur_parcours"])

    def test_plusieurs_detections(self):
        detections = [
            {"x": 100, "type": "menace"},
            {"x": 320, "type": "menace"},
            {"x": 550, "type": "menace"}
        ]

        resultat = self.analyseur.analyser(
            detections, largeur_image=640
        )

        self.assertEqual(resultat["nombre_menaces"], 1)

    def test_aucune_detection(self):
        resultat = self.analyseur.analyser(
            [], largeur_image=640
        )

        self.assertFalse(resultat["menace_sur_parcours"])

    def test_largeur_invalide(self):
        with self.assertRaises(ValueError):
            self.analyseur.analyser([], largeur_image=0)


if __name__ == "__main__":
    unittest.main()

