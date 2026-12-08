
import threading
import time


class TraitementAsynchroneMenaces:
    """
    Execute la surveillance des menaces dans un thread.

    Une seule image est conservee en attente.
    Les images anciennes non traitees sont remplacees.

    Ce module ne capture aucune image et ne commande
    aucun moteur.
    """

    def __init__(self, surveillance, duree_validite=1.0):
        if duree_validite <= 0:
            raise ValueError(
                "La duree de validite doit etre positive."
            )

        self.surveillance = surveillance
        self.duree_validite = duree_validite

        self.verrou = threading.Lock()
        self.evenement = threading.Event()
        self.arret = threading.Event()

        self.image_attente = None
        self.identifiant_attente = 0

        self.dernier_resultat = None
        self.derniere_erreur = None
        self.nombre_images_recues = 0
        self.nombre_images_traitees = 0

        self.thread = None

    def demarrer(self):
        """Demarre le traitement en arriere-plan."""

        if self.thread is not None:
            raise RuntimeError(
                "Le traitement a deja ete demarre."
            )

        self.thread = threading.Thread(
            target=self._boucle_traitement,
            name="SurveillanceMenaces",
            daemon=True
        )
        self.thread.start()

    def soumettre_image(self, image):
        """
        Fournit une nouvelle image au traitement.

        Cette methode ne lance pas YOLO directement.
        """

        if self.thread is None or self.arret.is_set():
            raise RuntimeError(
                "Le traitement n'est pas actif."
            )

        if image is None or not hasattr(image, "shape"):
            raise ValueError("Image invalide.")

        if image.size == 0:
            raise ValueError("Image vide.")

        instant_capture = time.monotonic()
        copie = image.copy()

        with self.verrou:
            self.nombre_images_recues += 1
            identifiant = self.nombre_images_recues

            self.image_attente = (
                identifiant,
                instant_capture,
                copie
            )
            self.identifiant_attente = identifiant

        self.evenement.set()
        return identifiant

    def _boucle_traitement(self):
        """Execute YOLO sans bloquer directement l'appelant."""

        while not self.arret.is_set():
            self.evenement.wait(timeout=0.1)

            if self.arret.is_set():
                break

            with self.verrou:
                travail = self.image_attente
                self.image_attente = None
                self.evenement.clear()

            if travail is None:
                continue

            identifiant, instant_capture, image = travail

            try:
                resultat = self.surveillance.traiter_image(
                    image
                )
                erreur = None

            except Exception as exception:
                resultat = None
                erreur = str(exception)

            instant_fin = time.monotonic()

            with self.verrou:
                self.nombre_images_traitees += 1
                self.derniere_erreur = erreur

                # Un resultat plus ancien ne doit pas
                # remplacer un resultat plus recent.
                if (
                    self.dernier_resultat is None
                    or identifiant
                    > self.dernier_resultat["identifiant"]
                ):
                    self.dernier_resultat = {
                        "identifiant": identifiant,
                        "instant_capture": instant_capture,
                        "instant_fin": instant_fin,
                        "resultat": resultat,
                        "erreur": erreur
                    }

    def obtenir_resultat(self):
        """
        Retourne le dernier resultat et son age.

        Un resultat ancien ou en erreur n'est
        jamais considere comme exploitable.
        """

        with self.verrou:
            donnees = (
                dict(self.dernier_resultat)
                if self.dernier_resultat is not None
                else None
            )

        if donnees is None:
            return None

        age = time.monotonic() - donnees["instant_capture"]

        donnees["age_secondes"] = age
        donnees["valide"] = (
            age <= self.duree_validite
            and donnees["erreur"] is None
        )

        return donnees

    def obtenir_statistiques(self):
        """Retourne des compteurs de diagnostic."""

        with self.verrou:
            return {
                "images_recues": self.nombre_images_recues,
                "images_traitees": self.nombre_images_traitees
            }

    def terminer(self):
        """Demande l'arret du thread."""

        self.arret.set()
        self.evenement.set()

        if self.thread is not None:
            self.thread.join(timeout=5)

            if self.thread.is_alive():
                raise RuntimeError(
                    "Le traitement est encore en cours."
                )

