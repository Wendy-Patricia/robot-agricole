
from pathlib import Path
import math
import sys


RACINE_PROJET = Path(__file__).resolve().parents[1]
DOSSIER_DATASET = RACINE_PROJET / "datasets" / "menaces"

EXTENSIONS_IMAGES = {".jpg", ".jpeg", ".png"}


def verifier_annotation(chemin_annotation):
    """
    Verifie les annotations YOLO d'une image.

    Format :
    classe centre_x centre_y largeur hauteur
    """

    erreurs = []

    for numero, ligne in enumerate(
        chemin_annotation.read_text(encoding="utf-8").splitlines(),
        start=1
    ):
        elements = ligne.split()

        if len(elements) != 5:
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "5 valeurs attendues"
            )
            continue

        try:
            classe = int(elements[0])
            x, y, largeur, hauteur = map(float, elements[1:])
        except ValueError:
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "valeurs invalides"
            )
            continue

        if classe != 0:
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "classe inconnue (seule la classe 0 est autorisee)"
            )

        valeurs = (x, y, largeur, hauteur)

        if not all(math.isfinite(v) for v in valeurs):
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "valeur non finie"
            )
            continue

        if not (0 <= x <= 1 and 0 <= y <= 1):
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "centre hors de l'image"
            )

        if not (0 < largeur <= 1 and 0 < hauteur <= 1):
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "dimensions invalides"
            )
            continue

        if (
            x - largeur / 2 < -1e-6
            or x + largeur / 2 > 1 + 1e-6
            or y - hauteur / 2 < -1e-6
            or y + hauteur / 2 > 1 + 1e-6
        ):
            erreurs.append(
                f"{chemin_annotation.name}, ligne {numero} : "
                "boite en dehors de l'image"
            )

    return erreurs


def verifier_dataset():
    """
    Verifie la structure et les annotations du dataset.
    """

    nombre_total = 0
    erreurs = []

    for partition in ("train", "val", "test"):
        dossier_images = DOSSIER_DATASET / "images" / partition
        dossier_labels = DOSSIER_DATASET / "labels" / partition

        if not dossier_images.is_dir() or not dossier_labels.is_dir():
            erreurs.append(f"{partition} : dossier manquant")
            continue

        images = sorted(
            chemin for chemin in dossier_images.iterdir()
            if chemin.suffix.lower() in EXTENSIONS_IMAGES
        )

        noms_images = {image.stem for image in images}
        noms_labels = {
            chemin.stem for chemin in dossier_labels.glob("*.txt")
        }

        nombre_total += len(images)

        print(f"{partition} : {len(images)} image(s)")

        for image in images:
            annotation = dossier_labels / f"{image.stem}.txt"

            # Une image sans menace peut ne pas avoir d'annotation.
            if annotation.exists():
                erreurs.extend(verifier_annotation(annotation))

        for nom in sorted(noms_labels - noms_images):
            erreurs.append(
                f"{partition} : annotation sans image : {nom}.txt"
            )

    if erreurs:
        print("\nErreurs detectees :")
        for erreur in erreurs:
            print(f" - {erreur}")

        return False

    if nombre_total == 0:
        print("\nDataset vide : aucune image a verifier pour le moment.")
        return True

    print("\nVerification terminee : aucune erreur detectee.")
    return True


if __name__ == "__main__":
    succes = verifier_dataset()
    sys.exit(0 if succes else 1)

