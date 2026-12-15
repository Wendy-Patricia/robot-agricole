"""Contrôle : transforme l'erreur de la ligne en vitesses de moteurs (aucune caméra ici)."""

from robot.navigation import config
from robot.navigation.utils import clamp


def calculate_speeds(error, previous_error, dt):
    """
    Correcteur PD avec anticipation des virages
    et adaptation progressive de la vitesse.

    Retourne (vitesse_gauche, vitesse_droite, direction).
    """

    # Calcul de la dérivée
    derivative = (error - previous_error) / max(dt, 0.01)

    # Limitation du bruit sur la dérivée
    derivative = clamp(derivative, -3.0, 3.0)

    # Correction PD
    correction = config.STEERING_SIGN * (
        config.KP * error + config.KD * derivative
    )

    correction = clamp(correction, -config.MAX_CORRECTION, config.MAX_CORRECTION)

    # Ligne centrée
    if abs(error) <= config.TOLERANCE:
        return config.BASE_SPEED, config.BASE_SPEED, "AVANT"

    # Adaptation progressive de la vitesse
    curve_intensity = min(abs(error) / 0.6, 1.0)

    base = config.BASE_SPEED - (
        (config.BASE_SPEED - config.CURVE_SPEED) * curve_intensity
    )

    # Calcul des vitesses des moteurs
    left_speed = clamp(base + correction, config.MIN_SPEED, config.MAX_SPEED)
    right_speed = clamp(base - correction, config.MIN_SPEED, config.MAX_SPEED)

    # Direction de la correction
    if correction > 0:
        direction = "DROITE"
    elif correction < 0:
        direction = "GAUCHE"
    else:
        direction = "AVANT"

    return left_speed, right_speed, direction