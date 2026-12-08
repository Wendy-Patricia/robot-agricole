
from pathlib import Path

from ultralytics import YOLO


RACINE = Path(__file__).resolve().parents[1]

CHEMIN_MODELE = RACINE / "modeles" / "best.pt"
DOSSIER_IMAGES = (
    RACINE / "datasets" / "menaces" / "images" / "val"
)

DOSSIER_RESULTATS = RACINE / "resultats" / "predictions_menaces"


def evaluer_predictions():
    """
    Analyse toutes les images de validation et
    enregistre les detections du modele personnalise.
    """

    modele = YOLO(str(CHEMIN_MODELE))

    resultats = modele.predict(
        source=str(DOSSIER_IMAGES),
        conf=0.25,
        imgsz=416,
        device="cpu",
        save=True,
        project=str(DOSSIER_RESULTATS.parent),
        name=DOSSIER_RESULTATS.name,
        exist_ok=True,
        verbose=False
    )

    print("\n=== RESULTATS DES PREDICTIONS ===")

    for resultat in resultats:
        nom_image = Path(resultat.path).name
        nombre = len(resultat.boxes)

        print(
            f"{nom_image} : "
            f"{nombre} menace(s) detectee(s)"
        )

    print(
        "\nImages annotees disponibles dans :",
        DOSSIER_RESULTATS
    )


if __name__ == "__main__":
    evaluer_predictions()

