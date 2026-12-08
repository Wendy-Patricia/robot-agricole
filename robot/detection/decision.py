
class GestionnaireMenaces:
    """
    Prepare les decisions du robot a partir des detections.

    Ce module ne commande aucun moteur.
    Les actions sont uniquement des intentions simulees.
    """

    def analyser(self, detection):
        """
        Analyse une detection et retourne une decision.
        """

        if not detection["detectee"]:
            return {
                "action": "continuer",
                "message": "Aucune menace detectee.",
                "menace_presente": False
            }

        position = detection["position"]

        if position == "gauche":
            return {
                "action": "localiser_gauche",
                "message": "Menace localisee a gauche.",
                "menace_presente": True
            }

        if position == "droite":
            return {
                "action": "localiser_droite",
                "message": "Menace localisee a droite.",
                "menace_presente": True
            }

        if position == "centre":
            return {
                "action": "arreter_et_verifier",
                "message": "Menace au centre : intervention a verifier.",
                "menace_presente": True
            }

        return {
            "action": "verification_necessaire",
            "message": "Position de menace inconnue.",
            "menace_presente": True
        }

