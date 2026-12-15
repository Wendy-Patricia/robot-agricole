"""Récupération de la ligne perdue (aucune caméra ni moteur ici)."""

from robot.navigation import config


class LineRecovery:
    """
    Quand la ligne disparaît :
      1. MAINTIEN  : on continue la dernière commande un court instant.
      2. RECHERCHE : on pivote du côté où la ligne a été vue en dernier,
                     puis de l'autre côté.
      3. STOP      : si la ligne n'est pas retrouvée à temps.

    Dès que la ligne revient, line_seen() est appelée et le suivi normal reprend.
    """

    def __init__(self):
        self.seen_once = False
        self.last_speeds = (0.0, 0.0)
        self.last_side = 1       # +1 : ligne vue à droite, -1 : à gauche
        self.lost_since = None

    def line_seen(self, error, left_speed, right_speed):
        """À appeler à chaque image où la ligne est détectée."""
        self.seen_once = True
        self.lost_since = None
        self.last_speeds = (left_speed, right_speed)

        if abs(error) >= config.SIDE_MIN_ERROR:
            self.last_side = 1 if error > 0 else -1

    def step(self, now):
        """À appeler quand la ligne est perdue. Retourne (gauche, droite, statut)."""

        # Jamais vu la ligne : on ne bouge pas
        if not self.seen_once:
            return 0.0, 0.0, "ATTENTE DE LA LIGNE"

        if self.lost_since is None:
            self.lost_since = now

        lost_for = now - self.lost_since

        # 1. Maintien de la dernière commande
        if lost_for < config.HOLD_TIME:
            left, right = self.last_speeds
            return left, right, "MAINTIEN"

        # 2. Recherche : d'abord du côté de la dernière position, puis de l'autre
        elapsed = lost_for - config.HOLD_TIME

        if elapsed < config.SEARCH_FIRST_TIME:
            side = self.last_side
        elif elapsed < config.SEARCH_FIRST_TIME + config.SEARCH_SECOND_TIME:
            side = -self.last_side
        else:
            # 3. Abandon
            return 0.0, 0.0, "LIGNE PERDUE - STOP"

        # Le drive() n'accepte que des vitesses positives : on pivote avec une seule roue
        turn_right = (side * config.STEERING_SIGN) > 0

        if turn_right:
            return config.SEARCH_SPEED, 0.0, "RECHERCHE DROITE"
        return 0.0, config.SEARCH_SPEED, "RECHERCHE GAUCHE"