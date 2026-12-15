"""Vision : détection de la ligne noire dans une image (aucun moteur ici)."""

import cv2
import numpy as np

from robot.navigation import config
from robot.navigation.utils import clamp


def detect_line(frame):
    """
    Détecter une ligne noire sur un fond blanc.

    Retourne :
        error : erreur normalisée entre -1 et 1 (None si aucune ligne)
        debug : image de visualisation
        mask  : image binaire
    """

    height, width = frame.shape[:2]

    # 1. Sélection de la zone d'intérêt
    y_start = int(height * config.ROI_START)

    roi = frame[y_start:height, 0:width]

    # 2. Conversion en niveaux de gris
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    # 3. Réduction du bruit
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # 4. Binarisation inversée
    _, mask = cv2.threshold(
        blurred,
        config.THRESHOLD,
        255,
        cv2.THRESH_BINARY_INV
    )

    # 5. Nettoyage de l'image
    kernel = np.ones((3, 3), np.uint8)

    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    # 6. Recherche des contours
    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    debug = frame.copy()

    # Affichage de la zone d'intérêt
    cv2.rectangle(debug, (0, y_start), (width - 1, height - 1), (255, 0, 0), 2)

    image_center = width // 2

    # Centre de référence
    cv2.line(debug, (image_center, y_start), (image_center, height - 1),
             (0, 0, 255), 2)

    # 7. Filtrage des contours trop petits ou trop grands
    roi_area = roi.shape[0] * roi.shape[1]

    valid_contours = [
        contour
        for contour in contours
        if config.MIN_AREA <= cv2.contourArea(contour) <= roi_area * 0.65
    ]

    if not valid_contours:
        return None, debug, mask

    # Sélection du contour principal
    contour = max(valid_contours, key=cv2.contourArea)

    # 8. Calcul du centre de la ligne
    moments = cv2.moments(contour)

    if moments["m00"] == 0:
        return None, debug, mask

    cx = int(moments["m10"] / moments["m00"])
    cy = int(moments["m01"] / moments["m00"])

    # 9. Calcul de l'erreur normalisée
    error = (cx - image_center) / (width / 2)
    error = clamp(error, -1.0, 1.0)

    # Affichage du contour détecté
    cv2.drawContours(debug[y_start:height, 0:width], [contour], -1, (0, 255, 0), 2)

    # Affichage du centre de la ligne
    cv2.circle(debug, (cx, cy + y_start), 5, (0, 255, 0), -1)

    return error, debug, mask