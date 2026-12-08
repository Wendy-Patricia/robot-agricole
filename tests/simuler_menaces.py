
from pathlib import Path

import cv2

from robot.detection.detection import DetecteurMenace
from robot.detection.decision import GestionnaireMenaces


RACINE_PROJET = Path(__file__).resolve().parents[1]
CHEMIN_IMAGE = RACINE_PROJET / "tests" / "images" / "bus.jpg"
CHEMIN_RESULTAT = (
    RACINE_PROJET / "tests" / "images" / "simulation_menaces.jpg"
)


def simuler():
    """
    Simule la detection et la prise de decision du robot.

    La classe 'person' sert uniquement au test technique.
    Aucune action physique n'est executee.
    """

    image = cv2.imread(str(CHEMIN_IMAGE))

    if image is None:
        raise FileNotFoundError(
            f"Image introuvable : {CHEMIN_IMAGE}"
        )

    detecteur = DetecteurMenace(
        chemin_modele="yolov8n.pt",
        seuil_confiance=0.4,
        classes_cibles=("person",)
    )

    gestionnaire = GestionnaireMenaces()
    detections = detecteur.detecter_toutes(image)

    print("\n=== SIMULATION DU ROBOT ===")
    print(f"Nombre de detections : {len(detections)}")

    if detections:
        # La detection la plus fiable est prioritaire.
        decision = gestionnaire.analyser(detections[0])
    else:
        decision = gestionnaire.analyser(
            detecteur._aucune_menace()
        )

    for numero, detection in enumerate(detections, start=1):
        x1, y1, x2, y2 = detection["bbox"]

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        texte = (
            f"Test {numero}: "
            f"{detection['confiance']:.2f} "
            f"{detection['position']}"
        )

        cv2.putText(
            image,
            texte,
            (x1, max(y1 - 10, 25)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.circle(
            image,
            (detection["x"], detection["y"]),
            5,
            (0, 0, 255),
            -1
        )

        print(
            f"Detection {numero} : "
            f"{detection['position']} | "
            f"confiance = {detection['confiance']:.2f}"
        )

    cv2.putText(
        image,
        f"SIMULATION : {decision['action']}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),
        2
    )

    CHEMIN_RESULTAT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not cv2.imwrite(str(CHEMIN_RESULTAT), image):
        raise RuntimeError("Impossible d'enregistrer l'image.")

    print(f"\nDecision simulee : {decision['action']}")
    print(decision["message"])
    print(f"Resultat enregistre : {CHEMIN_RESULTAT}")


if __name__ == "__main__":
    simuler()

