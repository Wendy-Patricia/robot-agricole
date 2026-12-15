"""
Suivi autonome de ligne : boucle principale et ligne de commande.

Lancer depuis la racine du projet :
    python3 -m robot.navigation.line_follower            # avec moteurs
    python3 -m robot.navigation.line_follower --dry-run  # sans moteurs
    python3 -m robot.navigation.line_follower --stream   # vidéo dans le navigateur
    python3 -m robot.navigation.line_follower --show     # fenêtres OpenCV (écran requis)
"""

import argparse
import time

import cv2

from robot.navigation import config
from robot.navigation.control import calculate_speeds
from robot.navigation.motors import open_motors
from robot.navigation.usb_camera import open_camera
from robot.navigation.vision import detect_line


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
                        config.ALPHA * error
                        + (1 - config.ALPHA) * filtered_error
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
                cv2.putText(stream_frame, status, (5, 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 180, 0), 1)
                stream.update(stream_frame)

            # Affichage facultatif
            if show:
                cv2.putText(debug, status, (5, 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 180, 0), 1)

                cv2.imshow("Line follower", debug)
                cv2.imshow("Black line mask", mask)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            time.sleep(config.LOOP_DELAY)

    finally:
        drive(0, 0)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--show", action="store_true",
                        help="Afficher les images de détection")
    parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX,
                        help="Indice de la caméra USB")
    parser.add_argument("--dry-run", action="store_true",
                        help="Tester sans activer les moteurs")
    parser.add_argument("--stream", action="store_true",
                        help="Activer le streaming vidéo")

    args = parser.parse_args()

    # Streaming facultatif
    stream = None

    if args.stream:
        from robot.navigation.camera_stream import CameraStream

        stream = CameraStream(port=config.STREAM_PORT)
        stream.start()

    camera = open_camera(args.camera)

    try:

        if args.dry_run:

            def fake_drive(left, right):
                pass

            follow_line(camera, fake_drive, args.show, stream)

        else:

            with open_motors() as drive:
                follow_line(camera, drive, args.show, stream)

    except KeyboardInterrupt:
        print("\nArrêt demandé par l'utilisateur.")

    finally:
        camera.release()

        if args.show:
            cv2.destroyAllWindows()

        print("Programme terminé.")


if __name__ == "__main__":
    main()