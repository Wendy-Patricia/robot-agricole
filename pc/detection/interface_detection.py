
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

from robot.detection.detection import DetecteurMenace
from robot.detection.decision import GestionnaireMenaces


RACINE = Path(__file__).resolve().parents[2]
MODELE_PERSONNALISE = RACINE / "modeles" / "best.pt"


class InterfaceDetection:
    """
    Interface de supervision des detections YOLOv8n.

    Cette version fonctionne avec des images locales.
    Aucune commande physique n'est envoyee au robot.
    """

    def __init__(self, fenetre):
        self.fenetre = fenetre
        self.fenetre.title("Robot agricole - Detection des menaces")
        self.fenetre.geometry("1000x760")
        self.fenetre.minsize(650, 540)

        self.image_originale = None
        self.image_affichee = None
        self.photo_tk = None

        self.detecteur = None
        self.mode_charge = None
        self.gestionnaire = GestionnaireMenaces()

        self.mode = tk.StringVar(value="simulation")
        self.etat = tk.StringVar(value="En attente d'une image")
        self.nombre = tk.StringVar(value="Detections : 0")
        self.decision = tk.StringVar(value="Decision : aucune")

        self.creer_interface()

    def creer_interface(self):
        barre = ttk.Frame(self.fenetre, padding=12)
        barre.pack(fill="x")

        titre = ttk.Label(
            barre,
            text="Supervision YOLOv8n",
            font=("Arial", 19, "bold")
        )
        titre.pack(anchor="w", pady=(0, 10))

        commandes = ttk.Frame(barre)
        commandes.pack(fill="x")

        ttk.Label(commandes, text="Mode :").pack(
            side="left", padx=(0, 6)
        )

        choix_mode = ttk.Combobox(
            commandes,
            textvariable=self.mode,
            values=("simulation", "menace"),
            state="readonly",
            width=14
        )
        choix_mode.pack(side="left", padx=(0, 12))
        choix_mode.bind(
            "<<ComboboxSelected>>",
            self.changer_mode
        )

        ttk.Button(
            commandes,
            text="Ouvrir une image",
            command=self.ouvrir_image
        ).pack(side="left", padx=4)

        ttk.Button(
            commandes,
            text="Detecter",
            command=self.lancer_detection
        ).pack(side="left", padx=4)

        zone_image = ttk.Frame(self.fenetre, padding=12)
        zone_image.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            zone_image,
            bg="#20252b",
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind(
            "<Configure>",
            lambda evenement: self.afficher_image()
        )

        informations = ttk.Frame(self.fenetre, padding=12)
        informations.pack(fill="x")

        ttk.Label(
            informations,
            textvariable=self.etat
        ).pack(anchor="w", pady=3)

        ttk.Label(
            informations,
            textvariable=self.nombre,
            font=("Arial", 12, "bold")
        ).pack(anchor="w", pady=3)

        ttk.Label(
            informations,
            textvariable=self.decision
        ).pack(anchor="w", pady=3)

        self.journal = tk.Text(
            informations,
            height=7,
            state="disabled",
            wrap="word"
        )
        self.journal.pack(fill="x", pady=(8, 0))

    def changer_mode(self, evenement=None):
        self.detecteur = None
        self.mode_charge = None
        self.etat.set(f"Mode selectionne : {self.mode.get()}")

    def ouvrir_image(self):
        chemin = filedialog.askopenfilename(
            title="Choisir une image",
            initialdir=str(RACINE),
            filetypes=[
                ("Images", "*.jpg *.jpeg *.png"),
                ("Tous les fichiers", "*.*")
            ]
        )

        if not chemin:
            return

        image = cv2.imread(chemin)

        if image is None:
            messagebox.showerror(
                "Erreur",
                "Impossible de lire cette image."
            )
            return

        self.image_originale = image
        self.image_affichee = image.copy()

        self.etat.set(f"Image : {Path(chemin).name}")
        self.nombre.set("Detections : 0")
        self.decision.set("Decision : en attente")
        self.ecrire_journal("Image chargee.")
        self.afficher_image()

    def afficher_image(self):
        if self.image_affichee is None:
            return

        largeur = self.canvas.winfo_width()
        hauteur = self.canvas.winfo_height()

        if largeur <= 1 or hauteur <= 1:
            return

        image_rgb = cv2.cvtColor(
            self.image_affichee,
            cv2.COLOR_BGR2RGB
        )

        image_pil = Image.fromarray(image_rgb)
        image_pil.thumbnail(
            (largeur - 12, hauteur - 12),
            Image.Resampling.LANCZOS
        )

        self.photo_tk = ImageTk.PhotoImage(image_pil)

        self.canvas.delete("all")
        self.canvas.create_image(
            largeur // 2,
            hauteur // 2,
            image=self.photo_tk,
            anchor="center"
        )

    def obtenir_detecteur(self):
        mode_actuel = self.mode.get()

        if (
            self.detecteur is not None
            and self.mode_charge == mode_actuel
        ):
            return self.detecteur

        if mode_actuel == "simulation":
            self.detecteur = DetecteurMenace(
                chemin_modele="yolov8n.pt",
                seuil_confiance=0.4,
                classes_cibles=("person",)
            )
        else:
            if not MODELE_PERSONNALISE.is_file():
                raise FileNotFoundError(
                    "Modele personnalise introuvable : "
                    f"{MODELE_PERSONNALISE}"
                )

            self.detecteur = DetecteurMenace(
                chemin_modele=str(MODELE_PERSONNALISE),
                seuil_confiance=0.5,
                classes_cibles=("menace",)
            )

        self.mode_charge = mode_actuel
        return self.detecteur

    def lancer_detection(self):
        if self.image_originale is None:
            messagebox.showwarning(
                "Image manquante",
                "Veuillez ouvrir une image."
            )
            return

        self.etat.set("Analyse en cours...")
        self.fenetre.update_idletasks()

        try:
            detecteur = self.obtenir_detecteur()

            detections = detecteur.detecter_toutes(
                self.image_originale
            )

        except Exception as erreur:
            self.etat.set("Erreur pendant l'analyse")
            messagebox.showerror("Erreur YOLO", str(erreur))
            return

        image = self.image_originale.copy()

        for detection in detections:
            x1, y1, x2, y2 = detection["bbox"]

            cv2.rectangle(
                image,
                (x1, y1),
                (x2, y2),
                (0, 200, 80),
                2
            )

            cv2.circle(
                image,
                (detection["x"], detection["y"]),
                4,
                (0, 0, 255),
                -1
            )

            texte = (
                f"{detection['type']} "
                f"{detection['confiance']:.2f} "
                f"{detection['position']}"
            )

            cv2.putText(
                image,
                texte,
                (x1, max(y1 - 8, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 200, 80),
                2
            )

        self.image_affichee = image
        self.afficher_image()

        if detections:
            # Decision indicative sur la detection
            # ayant la confiance la plus elevee.
            resultat = detections[0]
        else:
            resultat = detecteur._aucune_menace()

        decision = self.gestionnaire.analyser(resultat)

        self.nombre.set(
            f"Detections : {len(detections)}"
        )
        self.decision.set(
            f"Decision simulee : {decision['action']}"
        )
        self.etat.set("Analyse terminee")

        self.ecrire_journal(
            f"{len(detections)} detection(s) trouvee(s)"
        )

        for detection in detections:
            self.ecrire_journal(
                f"{detection['type']} | "
                f"{detection['confiance']:.2f} | "
                f"{detection['position']} | "
                f"centre=({detection['x']}, {detection['y']})"
            )

        self.ecrire_journal(
            f"Decision : {decision['message']}"
        )

    def ecrire_journal(self, message):
        self.journal.configure(state="normal")
        self.journal.insert("end", message + "\n")
        self.journal.see("end")
        self.journal.configure(state="disabled")


if __name__ == "__main__":
    fenetre = tk.Tk()
    application = InterfaceDetection(fenetre)
    fenetre.mainloop()

