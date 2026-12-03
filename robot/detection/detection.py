
import numpy as np
from ultralytics import YOLO


class DetecteurMenace:
    """
    Détecte et localise les menaces avec YOLOv8.

    Le détecteur peut être testé avec un modèle pré-entraîné,
    puis utilisé avec un modèle personnalisé.
    """

    def __init__(
        self,
        chemin_modele="yolov8n.pt",
        seuil_confiance=0.5,
        classes_cibles=("menace",),
        modele=None
    ):
        if not 0 < seuil_confiance <= 1:
            raise ValueError(
                "Le seuil de confiance doit être compris entre 0 et 1."
            )

        self.modele = modele if modele is not None else YOLO(chemin_modele)
        self.seuil_confiance = seuil_confiance
        self.classes_cibles = set(classes_cibles)

    def detecter_toutes(self, image):
        """
        Retourne toutes les menaces détectées dans une image.

        Chaque résultat contient la classe, la confiance,
        la position du centre et la boîte englobante.
        """

        if image is None:
            return []

        if not isinstance(image, np.ndarray) or image.size == 0:
            raise ValueError("L'image fournie est invalide.")

        hauteur_image, largeur_image = image.shape[:2]

        resultats = self.modele.predict(
            source=image,
            conf=self.seuil_confiance,
            verbose=False
        )

        detections = []

        for resultat in resultats:
            for boite in resultat.boxes:
                indice_classe = int(boite.cls[0].item())
                nom_classe = resultat.names[indice_classe]

                if nom_classe not in self.classes_cibles:
                    continue

                confiance = float(boite.conf[0].item())

                x1, y1, x2, y2 = [
                    int(round(valeur))
                    for valeur in boite.xyxy[0].tolist()
                ]

                centre_x = (x1 + x2) // 2
                centre_y = (y1 + y2) // 2

                position = self.localiser(
                    centre_x,
                    largeur_image
                )

                detections.append({
                    "detectee": True,
                    "type": nom_classe,
                    "confiance": confiance,
                    "x": centre_x,
                    "y": centre_y,
                    "position": position,
                    "bbox": (x1, y1, x2, y2),
                    "largeur_image": largeur_image,
                    "hauteur_image": hauteur_image
                })

        detections.sort(
            key=lambda detection: detection["confiance"],
            reverse=True
        )

        return detections

    def detecter(self, image):
        """
        Retourne la menace la plus fiable.

        Cette méthode conserve une interface simple pour
        les autres modules du robot.
        """

        detections = self.detecter_toutes(image)

        if detections:
            return detections[0]

        return self._aucune_menace()

    @staticmethod
    def localiser(centre_x, largeur_image):
        """
        Détermine la position horizontale de la menace.
        """

        if largeur_image <= 0:
            raise ValueError("La largeur de l'image doit être positive.")

        if centre_x < largeur_image / 3:
            return "gauche"

        if centre_x < 2 * largeur_image / 3:
            return "centre"

        return "droite"

    @staticmethod
    def _aucune_menace():
        """
        Retourne un résultat lorsqu'aucune menace n'est trouvée.
        """

        return {
            "detectee": False,
            "type": None,
            "confiance": None,
            "x": None,
            "y": None,
            "position": None,
            "bbox": None,
            "largeur_image": None,
            "hauteur_image": None
        }
