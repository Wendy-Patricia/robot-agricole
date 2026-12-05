
import cv2
import time
import numpy as np
import argparse

from robot.navigation.motors import open_motors


# ==========================================================
# CONFIGURATION
# ==========================================================

CAMERA_INDEX = 0

FRAME_WIDTH = 320
FRAME_HEIGHT = 240

# Zone d'intérêt : partie inférieure de l'image
ROI_START = 0.40

# Détection de la ligne noire
THRESHOLD = 90
MIN_AREA = 150

# Configuration des moteurs (entre 0 et 1)
BASE_SPEED = 0.14
CURVE_SPEED = 0.11
MIN_SPEED = 0.0
MAX_SPEED = 0.20

# Correcteur proportionnel
KP = 0.09
KD = 0.006

# Zone de tolérance autour du centre
TOLERANCE = 0.08

# Filtrage de l'erreur
ALPHA = 0.85

MAX_CORRECTION = 0.05

# Inverser si le robot tourne du mauvais côté
STEERING_SIGN = 1

# Temps entre deux corrections
LOOP_DELAY = 0.02


def clamp(value, minimum, maximum):
    """Limiter une valeur dans un intervalle."""
    return max(minimum, min(maximum, value))


def open_camera(index):
    """Initialiser la caméra USB."""

    camera = cv2.VideoCapture(index, cv2.CAP_V4L2)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    camera.set(cv2.CAP_PROP_FPS, 30)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not camera.isOpened():
        camera.release()
        raise RuntimeError("Impossible d'ouvrir la caméra.")

    return camera


def detect_line(frame):
    """
    Détecter une ligne noire sur un fond blanc.

    Retourne :
        error : erreur normalisée entre -1 et 1
        debug : image de visualisation
        mask  : image binaire
    """

    height, width = frame.shape[:2]

    # 1. Sélection de la zone d'intérêt
    y_start = int(height * ROI_START)

    roi = frame[y_start:height, 0:width]

    # 2. Conversion en niveaux de gris
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    # 3. Réduction du bruit
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # 4. Binarisation inversée
    _, mask = cv2.threshold(
        blurred,
        THRESHOLD,
        255,
        cv2.THRESH_BINARY_INV
    )

    # 5. Nettoyage de l'image
    kernel = np.ones((3, 3), np.uint8)

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_OPEN,
        kernel
    )

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_CLOSE,
        kernel
    )

    # 6. Recherche des contours
    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    debug = frame.copy()

    # Affichage de la zone d'intérêt
    cv2.rectangle(
        debug,
        (0, y_start),
        (width - 1, height - 1),
        (255, 0, 0),
        2
    )

    image_center = width // 2

    # Centre de référence
    cv2.line(
        debug,
        (image_center, y_start),
        (image_center, height - 1),
        (0, 0, 255),
        2
    )

    # 7. Filtrage des contours trop petits ou trop grands
    roi_area = roi.shape[0] * roi.shape[1]

    valid_contours = [
        contour
        for contour in contours
        if MIN_AREA <= cv2.contourArea(contour)
        <= roi_area * 0.65
    ]

    if not valid_contours:
        return None, debug, mask

    # Sélection du contour principal
    contour = max(
        valid_contours,
        key=cv2.contourArea
    )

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
    cv2.drawContours(
        debug[y_start:height, 0:width],
        [contour],
        -1,
        (0, 255, 0),
        2
    )

    # Affichage du centre de la ligne
    cv2.circle(
        debug,
        (cx, cy + y_start),
        5,
        (0, 255, 0),
        -1
    )

    return error, debug, mask

def calculate_speeds(error, previous_error, dt):
    """
    Correcteur PD avec anticipation des virages
    et adaptation progressive de la vitesse.
    """

    # Calcul de la dérivée
    derivative = (error - previous_error) / max(dt, 0.01)

    # Limitation du bruit sur la dérivée
    derivative = clamp(derivative, -3.0, 3.0)

    # Correction PD
    correction = STEERING_SIGN * (
        KP * error + KD * derivative
    )

    correction = clamp(
        correction,
        -MAX_CORRECTION,
        MAX_CORRECTION
    )

    # Ligne centrée
    if abs(error) <= TOLERANCE:
        return BASE_SPEED, BASE_SPEED, "AVANT"

    # Adaptation progressive de la vitesse
    curve_intensity = min(abs(error) / 0.6, 1.0)

    base = BASE_SPEED - (
        (BASE_SPEED - CURVE_SPEED) * curve_intensity
    )

    # Calcul des vitesses des moteurs
    left_speed = clamp(
        base + correction,
        MIN_SPEED,
        MAX_SPEED
    )

    right_speed = clamp(
        base - correction,
        MIN_SPEED,
        MAX_SPEED
    )

    # Direction de la correction
    if correction > 0:
        direction = "DROITE"
    elif correction < 0:
        direction = "GAUCHE"
    else:
        direction = "AVANT"

    return left_speed, right_speed, direction

def follow_line(camera, drive, show=False, stream=None):
    """Boucle principale de suivi de ligne."""

    filtered_error = None
    previous_error = None
    previous_time = time.monotonic()
    
    print("=" * 55)
    print("SUIVI AUTONOME DE LIGNE")
    print("Appuyer sur CTRL+C pour arrêter")
    print("=" * 55)

    drive(0, 0)

    try:
        while True:

            # Acquisition de l'image
            success, frame = camera.read()

            if not success:
                drive(0, 0)
                print("ERREUR : image non disponible.")
                break

            error, debug, mask = detect_line(frame)

            # Arrêt de sécurité si la ligne est perdue
            if error is None:
                drive(0, 0)

                filtered_error = None
                previous_error = None
                previous_time = time.monotonic()

                status = "LIGNE PERDUE - STOP"

            else:

                # Filtrage pour éviter les oscillations
                if filtered_error is None:
                    filtered_error = error
                else:
                    filtered_error = (
                        ALPHA * error
                        + (1 - ALPHA) * filtered_error
                    )

                current_time = time.monotonic()
                dt = current_time - previous_time

                if previous_error is None:
                    previous_error = filtered_error

                left_speed, right_speed, direction = calculate_speeds(
                    filtered_error,
                    previous_error,
                    dt
                )

                previous_error = filtered_error
                previous_time = current_time

                # Commande des moteurs
                drive(left_speed, right_speed)

                status = (
                    f"{direction} | "
                    f"E: {filtered_error:+.2f} | "
                    f"G: {left_speed:.2f} | "
                    f"D: {right_speed:.2f}"
                )

            print(status)
            
            # Streaming vidéo facultatif
            if stream is not None:

                stream_frame = debug.copy()

                cv2.putText(
                    stream_frame,
                    status,
                    (5, 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (0, 180, 0),
                    1
                )

                stream.update(stream_frame)

            # Affichage facultatif
            if show:

                cv2.putText(
                    debug,
                    status,
                    (5, 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.38,
                    (0, 180, 0),
                    1
                )

                cv2.imshow("Line follower", debug)
                cv2.imshow("Black line mask", mask)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            time.sleep(LOOP_DELAY)

    finally:
        drive(0, 0)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--show",
        action="store_true",
        help="Afficher les images de détection"
    )

    parser.add_argument(
        "--camera",
        type=int,
        default=CAMERA_INDEX,
        help="Indice de la caméra USB"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tester sans activer les moteurs"
    )

    parser.add_argument(
        "--stream",
        action="store_true",
        help="Activer le streaming vidéo"
    )

    args = parser.parse_args()

    # Streaming facultatif
    stream = None

    if args.stream:
        from robot.navigation.camera_stream import CameraStream

        stream = CameraStream(port=5000)
        stream.start()

    camera = open_camera(args.camera)

    try:

        if args.dry_run:

            def fake_drive(left, right):
                pass

            follow_line(
                camera,
                fake_drive,
                args.show,
                stream
            )

        else:

            with open_motors() as drive:

                follow_line(
                    camera,
                    drive,
                    args.show,
                    stream
                )

    except KeyboardInterrupt:
        print("\nArrêt demandé par l'utilisateur.")

    finally:
        camera.release()

        if args.show:
            cv2.destroyAllWindows()

        print("Programme terminé.")


if __name__ == "__main__":
    main()