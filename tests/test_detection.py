
import cv2

from robot.detection.detection import DetecteurMenace


def tester_detection():
    """
    Vérifie le fonctionnement du détecteur avec YOLOv8n.

    La classe 'person' est utilisée uniquement pour ce test.
    """

    detecteur = DetecteurMenace(
        chemin_modele="yolov8n.pt",
        seuil_confiance=0.4,
        classes_cibles=("person",)
    )

    image = cv2.imread("tests/images/bus.jpg")

    if image is None:
        raise FileNotFoundError(
            "Image introuvable : tests/images/bus.jpg"
        )

    detections = detecteur.detecter_toutes(image)

    print(f"Nombre de détections : {len(detections)}")

    for detection in detections:
        print(
            f"Classe : {detection['type']} | "
            f"Confiance : {detection['confiance']:.2f} | "
            f"Position : {detection['position']} | "
            f"Centre : ({detection['x']}, {detection['y']})"
        )

        x1, y1, x2, y2 = detection["bbox"]

        cv2.rectangle(
            image,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

    cv2.imwrite(
        "tests/images/resultat_detection.jpg",
        image
    )

    print("Image enregistrée : tests/images/resultat_detection.jpg")


if __name__ == "__main__":
    tester_detection()

