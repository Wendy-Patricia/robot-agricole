"""Diagnostics a executer sur le robot : moteurs et detection de ligne."""

import argparse
import math
from pathlib import Path
import time

from robot.navigation import config
from robot.navigation.motors import open_motors


def test_motors(speed, duration):
    """Actionner chaque cote puis les deux, avec un arret entre les essais."""
    with open_motors() as drive:
        try:
            drive(0, 0)
            for label, left, right in (
                ("GAUCHE", speed, 0),
                ("DROITE", 0, speed),
                ("LES DEUX", speed, speed),
            ):
                print(f"Moteurs : {label} | vitesse={speed:.0%}", flush=True)
                drive(left, right)
                time.sleep(duration)
                drive(0, 0)
                time.sleep(1)
        finally:
            drive(0, 0)
    print("Test moteurs termine. Verifier que chaque cote correspond au message.")


def test_line(camera_index, duration, show, output):
    """Observer la ligne sans activer les moteurs, et sauver la derniere image."""
    import cv2

    from robot.navigation.usb_camera import open_camera
    from robot.navigation.vision import detect_line

    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    camera = open_camera(camera_index)
    total = detected = 0
    next_log = next_save = 0.0
    try:
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            success, frame = camera.read()
            if not success:
                raise RuntimeError("Camera : image non disponible.")
            error, debug, mask = detect_line(frame)
            total += 1
            detected += error is not None
            now = time.monotonic()
            if now >= next_log:
                status = "LIGNE PERDUE" if error is None else f"LIGNE DETECTEE | erreur={error:+.3f}"
                print(status, flush=True)
                next_log = now + 0.5
            if now >= next_save:
                for name, image in (("camera.jpg", frame), ("detection.jpg", debug), ("mask.png", mask)):
                    path = output / name
                    if not cv2.imwrite(str(path), image):
                        raise RuntimeError(f"Impossible de sauvegarder {path}")
                next_save = now + 1
            if show:
                cv2.imshow("Detection de ligne", debug)
                cv2.imshow("Masque", mask)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            time.sleep(config.LOOP_DELAY)
    finally:
        camera.release()
        if show:
            cv2.destroyAllWindows()
    print(f"Detection : {detected}/{total} images avec ligne. Images : {output.resolve()}")


def positive_number(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Utiliser un nombre positif fini.")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("motors", "line", "all"))
    parser.add_argument("--speed", type=positive_number, default=config.BASE_SPEED)
    parser.add_argument("--motor-duration", type=positive_number, default=1.0,
                        help="Secondes par essai moteur (defaut : 1).")
    parser.add_argument("--line-duration", type=positive_number, default=15.0)
    parser.add_argument("--camera", type=int, default=config.CAMERA_INDEX)
    parser.add_argument("--show", action="store_true", help="Afficher les fenetres OpenCV.")
    parser.add_argument("--output", default="debug_hardware",
                        help="Dossier des images, remplacees chaque seconde.")
    args = parser.parse_args(argv)
    if args.speed > 1:
        parser.error("--speed doit etre inferieur ou egal a 1.")
    try:
        if args.mode in ("motors", "all"):
            test_motors(args.speed, args.motor_duration)
        if args.mode in ("line", "all"):
            test_line(args.camera, args.line_duration, args.show, args.output)
    except KeyboardInterrupt:
        print("\nTest interrompu.")
    except (RuntimeError, OSError) as exc:
        parser.exit(1, f"Erreur : {exc}\n")


if __name__ == "__main__":
    main()
