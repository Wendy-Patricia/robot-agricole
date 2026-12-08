
from pathlib import Path
from collections import defaultdict
import random
import shutil


RACINE = Path(__file__).resolve().parents[1]
DATASET = RACINE / "datasets" / "menaces"

IMAGES_SOURCES = DATASET / "images_brutes"
EXPORT_CVAT = DATASET / "export_cvat"

FICHIER_LISTE = EXPORT_CVAT / "train.txt"
LABELS_SOURCES = EXPORT_CVAT / "labels" / "train"

GRAINE = 42
TAILLE_GROUPE = 5


def lire_liste_images():
    """
    Recupere uniquement les images exportees par CVAT.
    """

    if not FICHIER_LISTE.is_file():
        raise FileNotFoundError(
            f"Liste CVAT introuvable : {FICHIER_LISTE}"
        )

    noms = []

    for ligne in FICHIER_LISTE.read_text(
        encoding="utf-8"
    ).splitlines():
        ligne = ligne.strip()

        if not ligne:
            continue

        nom = Path(ligne.replace("\\", "/")).name

        if Path(nom).suffix.lower() not in (
            ".jpg", ".jpeg", ".png"
        ):
            raise ValueError(
                f"Nom d'image inattendu : {ligne}"
            )

        noms.append(nom)

    if len(noms) != len(set(noms)):
        raise ValueError(
            "Plusieurs images possedent le meme nom."
        )

    return noms


def identifier_groupe(nom_image):
    """
    Regroupe les photos consecutives d'un meme objet.

    Exemple :
    bateau_01_001 a bateau_01_005 -> meme groupe.
    """

    nom = Path(nom_image).stem
    prefixe, separateur, numero = nom.rpartition("_")

    if not separateur or not numero.isdigit():
        raise ValueError(
            f"Nom d'image non reconnu : {nom_image}"
        )

    indice_groupe = (int(numero) - 1) // TAILLE_GROUPE

    return prefixe, indice_groupe


def verifier_sources(noms_images):
    """
    Verifie les correspondances avant toute copie.
    """

    erreurs = []
    noms_presents = set(noms_images)

    for nom in noms_images:
        image = IMAGES_SOURCES / nom

        if not image.is_file():
            erreurs.append(f"Image manquante : {nom}")

        annotation = LABELS_SOURCES / (
            Path(nom).stem + ".txt"
        )

        if nom.startswith("bateau_") and not annotation.is_file():
            erreurs.append(
                f"Annotation manquante pour : {nom}"
            )

        if annotation.is_file():
            for numero, ligne in enumerate(
                annotation.read_text(
                    encoding="utf-8"
                ).splitlines(), start=1
            ):
                elements = ligne.split()

                if len(elements) != 5:
                    erreurs.append(
                        f"{annotation.name}, ligne {numero} : "
                        "format incorrect"
                    )
                    continue

                try:
                    classe = int(elements[0])
                    valeurs = list(map(float, elements[1:]))
                except ValueError:
                    erreurs.append(
                        f"{annotation.name}, ligne {numero} : "
                        "valeurs invalides"
                    )
                    continue

                if classe != 0:
                    erreurs.append(
                        f"{annotation.name} : classe {classe} "
                        "au lieu de 0"
                    )

    for annotation in LABELS_SOURCES.glob("*.txt"):
        nom_image = annotation.stem + ".jpg"

        if nom_image not in noms_presents:
            erreurs.append(
                f"Annotation hors de la liste CVAT : "
                f"{annotation.name}"
            )

    if erreurs:
        print("\nProblemes detectes :")

        for erreur in erros_limite(erreurs):
            print(" -", erreur)

        raise RuntimeError(
            f"{len(erreurs)} probleme(s) a corriger."
        )


def erros_limite(erreurs):
    """Limite la longueur des messages affiches."""
    return erreurs[:30]


def preparer_repartition(noms_images):
    """
    Separe train et val par groupes de photos.
    """

    groupes = defaultdict(list)

    for nom in noms_images:
        groupes[identifier_groupe(nom)].append(nom)

    par_objet = defaultdict(list)

    for cle in groupes:
        prefixe, _ = cle
        par_objet[prefixe].append(cle)

    generateur = random.Random(GRAINE)
    repartition = {}

    for prefixe, cles in sorted(par_objet.items()):
        cles = sorted(cles)
        generateur.shuffle(cles)

        nombre_val = max(1, round(len(cles) * 0.20))
        groupes_val = set(cles[:nombre_val])

        for cle in cles:
            partition = (
                "val" if cle in groupes_val else "train"
            )

            for nom in groupes[cle]:
                repartition[nom] = partition

    return repartition


def preparer_dataset():
    noms_images = lire_liste_images()

    print(f"Images presentes dans CVAT : {len(noms_images)}")

    if len(noms_images) != 143:
        raise RuntimeError(
            "Le nombre d'images est different de 143."
        )

    verifier_sources(noms_images)

    repartition = preparer_repartition(noms_images)

    # Ne pas melanger les anciennes donnees
    # avec celles de cette preparation.
    for type_dossier in ("images", "labels"):
        for partition in ("train", "val", "test"):
            dossier = DATASET / type_dossier / partition

            if dossier.exists() and any(dossier.iterdir()):
                raise RuntimeError(
                    f"Dossier non vide : {dossier}"
                )

    for partition in ("train", "val", "test"):
        (DATASET / "images" / partition).mkdir(
            parents=True, exist_ok=True
        )
        (DATASET / "labels" / partition).mkdir(
            parents=True, exist_ok=True
        )

    compteurs = {"train": 0, "val": 0}

    for nom in sorted(noms_images):
        partition = repartition[nom]

        source_image = IMAGES_SOURCES / nom
        destination_image = (
            DATASET / "images" / partition / nom
        )

        shutil.copy2(source_image, destination_image)

        nom_annotation = Path(nom).stem + ".txt"
        source_annotation = LABELS_SOURCES / nom_annotation

        if source_annotation.is_file():
            destination_annotation = (
                DATASET / "labels" / partition / nom_annotation
            )
            shutil.copy2(
                source_annotation,
                destination_annotation
            )

        compteurs[partition] += 1

    # Chemin absolu pour l'entrainement local.
    # Il sera adapte lors du passage dans Colab.
    contenu_yaml = (
        f"path: {DATASET.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: menace\n"
    )

    (DATASET / "data.yaml").write_text(
        contenu_yaml,
        encoding="utf-8"
    )

    print("\n=== DATASET PREPARE ===")
    print(f"Train : {compteurs['train']} images")
    print(f"Val   : {compteurs['val']} images")
    print("Test  : 0 image (reserve aux nouveaux bateaux)")
    print(f"Total : {sum(compteurs.values())} images")


if __name__ == "__main__":
    preparer_dataset()

