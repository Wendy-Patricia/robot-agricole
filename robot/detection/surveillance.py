
from robot.detection.analyse_parcours import AnalyseurParcours
from robot.detection.decision import GestionnaireMenaces


class SurveillanceMenaces:
    """
    Coordonne la detection, l'analyse du parcours
    et la preparation d'une decision.

    Ne capture pas d'image et ne commande aucun moteur.
    """

    def __init__(self, detecteur, analyseur=None):
        self.detecteur = detecteur
        self.analyseur = (
            analyseur if analyseur is not None
            else AnalyseurParcours()
        )
        self.gestionnaire = GestionnaireMenaces()

    def traiter_image(self, image):
        """
        Analyse une image deja capturee.

        Retourne les detections, les menaces potentielles
        sur le parcours et une decision de simulation.
        """

        if image is None:
            raise ValueError("Aucune image fournie.")

        hauteur, largeur = image.shape[:2]

        if hauteur <= 0 or largeur <= 0:
            raise ValueError("Dimensions d'image invalides.")

        detections = self.detecteur.detecter_toutes(image)

        resultat_parcours = self.analyseur.analyser(
            detections,
            largeur_image=largeur
        )

        menaces_parcours = resultat_parcours["detections"]

        if menaces_parcours:
            # La plus grande confiance sert uniquement
            # au diagnostic, pas a estimer la distance.
            menace_reference = max(
                menaces_parcours,
                key=lambda menace: menace["confiance"]
            )

            diagnostic = self.gestionnaire.analyser(
                menace_reference
            )

            decision = {
                "action": "demander_verification_arret",
                "message": (
                    "Menace potentielle sur le parcours : "
                    "verification avant intervention."
                ),
                "menace_presente": True,
                "diagnostic": diagnostic
            }

        else:
            decision = self.gestionnaire.analyser({
                "detectee": False,
                "position": None
            })

        return {
            "nombre_detections": len(detections),
            "detections": detections,
            "nombre_menaces_parcours": len(menaces_parcours),
            "menaces_parcours": menaces_parcours,
            "decision": decision
        }

