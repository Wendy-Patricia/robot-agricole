
from pathlib import Path
import time

import cv2

from robot.detection.detection import DetecteurMenace
from robot.detection.surveillance import SurveillanceMenaces
from robot.detection.analyse_parcours import AnalyseurParcours
from robot.detection.traitement_asynchrone import (
    TraitementAsynchroneMenaces
)


RACINE = Path(__file__).resolve().parents[1]
DOSSIER_IMAGES = RACINE / "datasets" / "menaces" / "images" / "val"
CHEMIN_MODELE = RACINE / "modeles" / "best.pt"


def tester_traitement():
    """
    Teste le traitement asynchrone avec le vrai modele YOLOv8n.

    Les images proviennent du dataset de validation.
    Aucun moteur et aucune camera ne sont utilises.
    """

    chemins = sorted(DOSSIER_IMAGES.glob("*.jpg"))[:10]

    if not chemins:
        raise RuntimeError("Aucune image de validation disponible.")

    detecteur = DetecteurMenace(
        chemin_modele=str(CHEMIN_MODELE),
        seuil_confiance=0.25,
        classes_cibles=("menace",)
    )

    analyseur = AnalyseurParcours()

    surveillance = SurveillanceMenaces(
        detecteur=detecteur,
        analyseur=analyseur
    )

    traitement = TraitementAsynchroneMenaces(
        surveillance=surveillance,
        duree_validite=3.0
    )

    traitement.demarrer()

    print("\n=== TEST ASYNCHRONE YOLOV8N ===")

    durees_soumission = []
    identifiant_final = None

    try:
        # Simulation de l'arrivee de plusieurs images
        for chemin in chemins:
            image = cv2.imread(str(chemin))

            if image is None:
                print(f"Image illisible : {chemin.name}")
                continue

            debut = time.perf_counter()

            identifiant = traitement.soumettre_image(image)

            duree = (
                time.perf_counter() - debut
            ) * 1000

            durees_soumission.append(duree)
            identifiant_final = identifiant

            print(
                f"Image {identifiant} : {chemin.name} | "
                f"Soumission : {duree:.2f} ms"
            )

            # Simulation d'une capture a environ 10 FPS
            time.sleep(0.1)

        if identifiant_final is None:
            raise RuntimeError("Aucune image soumise.")

        # Attente bornee pour le dernier resultat
        limite = time.monotonic() + 15.0

        while time.monotonic() < limite:
            donnees = traitement.obtenir_resultat()

            if (
                donnees is not None
                and donnees["identifiant"] == identifiant_final
            ):
                break

            time.sleep(0.05)
        else:
            raise RuntimeError(
                "Le dernier resultat n'est pas arrive."
            )

        if donnees["erreur"] is not None:
            raise RuntimeError(donnees["erreur"])

        resultat = donnees["resultat"]

        duree_traitement = (
            donnees["instant_fin"]
            - donnees["instant_capture"]
        ) * 1000

        print("\n=== RESULTAT FINAL ===")
        print("Image traitee :", donnees["identifiant"])
        print("Detections :", resultat["nombre_detections"])
        print(
            "Menaces dans la zone :",
            resultat["nombre_menaces_parcours"]
        )
        print("Decision :", resultat["decision"]["action"])
        print(
            f"Delai capture-resultat : "
            f"{duree_traitement:.2f} ms"
        )
        print(
            f"Age actuel : "
            f"{donnees['age_secondes']:.2f} s"
        )
        print("Resultat valide :", donnees["valide"])

        if durees_soumission:
            moyenne = (
                sum(durees_soumission)
                / len(durees_soumission)
            )

            print(
                f"Soumission moyenne : "
                f"{moyenne:.2f} ms"
            )

        statistiques = traitement.obtenir_statistiques()

        print("\n=== STATISTIQUES ===")
        print(
            "Images recues :",
            statistiques["images_recues"]
        )
        print(
            "Images traitees :",
            statistiques["images_traitees"]
        )

    finally:
        traitement.terminer()


if __name__ == "__main__":
    tester_traitement()

