
from pathlib import Path

import cv2

from robot.detection.camera import CameraRobot


def capturer_dataset():
    """Capture des images destinées à l'entraînement YOLOv8."""

    dossier = Path("datasets/origamis/images_brutes")
    dossier.mkdir(parents=True, exist_ok=True)

    camera = CameraRobot()
    compteur = 1

    try:
        camera.ouvrir()

        print("Caméra ouverte.")
        print("Appuyez sur Entrée pour capturer une image.")
        print("Saisissez q pour quitter.")

        while True:
            commande = input("Commande : ").strip().lower()

            if commande == "q":
                break

            if commande != "":
                print("Commande inconnue.")
                continue

            image = camera.capturer_image()
            chemin = dossier / f"menace_{compteur:03d}.jpg"

            while chemin.exists():
                compteur += 1
                chemin = dossier / f"menace_{compteur:03d}.jpg"

            if not cv2.imwrite(str(chemin), image):
                raise RuntimeError("Impossible d'enregistrer l'image.")

            print(f"Image enregistrée : {chemin}")
            compteur += 1

    finally:
        camera.liberer()
        print("Caméra fermée.")


if __name__ == "__main__":
    capturer_dataset()
