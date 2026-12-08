
from pathlib import Path

import cv2

from robot.detection.detection import DetecteurMenace


RACINE = Path(__file__).resolve().parents[1]

CHEMIN_MODELE = RACINE / "modeles" / "best.pt"

CHEMIN_IMAGE = (
    RACINE
    / "datasets"
    / "menaces"
    / "images"
    / "val"
    / "bateau_02_019.jpg")

DOSSIER_RESULTATS = RACINE / "tests" / "images"
DOSSIER_RESULTATS.mkdir(parents=True, exist_ok=True)

CHEMIN_RESULTAT = (
    DOSSIER_RESULTATS / "resultat_menace.jpg"
)


def tester_modele():
    """
    Teste le modele personnalise YOLOv8n
    sur une photographie de bateau.
    """

    if not CHEMIN_MODELE.is_file():
        raise FileNotFoundError(
            f"Modele introuvable : {CHEMIN_MODELE}"
        )

    if not CHEMIN_IMAGE.is_file():
        raise FileNotFoundError(
            f"Image introuvable : {CHEMIN_IMAGE}"
        )

    image = cv2.imread(str(CHEMIN_IMAGE))

    if image is None:
        raise RuntimeError(
            "Impossible de charger l'image."
        )

    detecteur = DetecteurMenace(
        chemin_modele=str(CHEMIN_MODELE),
        seuil_confiance=0.25,
        classes_cibles=("menace",)
    )

    detections = detecteur.detecter_toutes(image)

    print("\n=== DETECTION DES MENACES ===")
    print(f"Nombre de menaces : {len(detections)}")

    for numero, detection in enumerate(detections, 1):
        x1, y1, x2, y2 = detection["bbox"]

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (0, 0, 255),
            2
        )

        cv2.circle(
            image,
            (detection["x"], detection["y"]),
            5,
            (0, 255, 0),
            -1
        )

        texte = (
            f"menace {detection['confiance']:.2f}"
        )

        cv2.putText(
            image,
            texte,
            (x1, max(y1 - 10, 25)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2
        )

        print(
            f"Menace {numero} : "
            f"confiance={detection['confiance']:.2f}, "
            f"position={detection['position']}, "
            f"centre=({detection['x']}, {detection['y']})"
        )

    if not cv2.imwrite(str(CHEMIN_RESULTAT), image):
        raise RuntimeError(
            "Impossible d'enregistrer le resultat."
        )

    print(f"\nResultat : {CHEMIN_RESULTAT}")


if __name__ == "__main__":
    tester_modele()

