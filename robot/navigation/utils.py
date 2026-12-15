"""Petites fonctions utilitaires partagées."""


def clamp(value, minimum, maximum):
    """Limiter une valeur dans un intervalle."""
    return max(minimum, min(maximum, value))