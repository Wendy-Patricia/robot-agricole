
class AnalyseurParcours:
    """
    Identifie les detections situees dans une zone
    horizontale configurable de l'image.

    Cette analyse est provisoire : elle ne remplace
    pas la localisation reelle de la ligne.
    """

    def __init__(self, limite_gauche=0.30, limite_droite=0.70):
        if not 0 <= limite_gauche < limite_droite <= 1:
            raise ValueError("Limites de la zone invalides.")

        self.limite_gauche = limite_gauche
        self.limite_droite = limite_droite

    def analyser(self, detections, largeur_image):
        """
        Retourne les detections dont le centre se
        situe dans la zone horizontale definie.
        """

        if largeur_image <= 0:
            raise ValueError("Largeur d'image invalide.")

        menaces_sur_parcours = []

        for detection in detections:
            centre_x = detection["x"]
            position_relative = centre_x / largeur_image

            if (
                self.limite_gauche
                <= position_relative
                <= self.limite_droite
            ):
                menaces_sur_parcours.append(detection)

        return {
            "menace_sur_parcours": len(menaces_sur_parcours) > 0,
            "nombre_menaces": len(menaces_sur_parcours),
            "detections": menaces_sur_parcours
        }

