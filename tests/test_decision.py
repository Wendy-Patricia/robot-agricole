
import unittest

from robot.detection.decision import GestionnaireMenaces


class TestGestionnaireMenaces(unittest.TestCase):

    def setUp(self):
        self.gestionnaire = GestionnaireMenaces()

    def test_aucune_menace(self):
        resultat = self.gestionnaire.analyser({
            "detectee": False,
            "position": None
        })

        self.assertEqual(resultat["action"], "continuer")
        self.assertFalse(resultat["menace_presente"])

    def test_menace_gauche(self):
        resultat = self.gestionnaire.analyser({
            "detectee": True,
            "position": "gauche"
        })

        self.assertEqual(
            resultat["action"],
            "localiser_gauche"
        )

    def test_menace_droite(self):
        resultat = self.gestionnaire.analyser({
            "detectee": True,
            "position": "droite"
        })

        self.assertEqual(
            resultat["action"],
            "localiser_droite"
        )

    def test_menace_centre(self):
        resultat = self.gestionnaire.analyser({
            "detectee": True,
            "position": "centre"
        })

        self.assertEqual(
            resultat["action"],
            "arreter_et_verifier"
        )

    def test_position_inconnue(self):
        resultat = self.gestionnaire.analyser({
            "detectee": True,
            "position": None
        })

        self.assertEqual(
            resultat["action"],
            "verification_necessaire"
        )


if __name__ == "__main__":
    unittest.main()

