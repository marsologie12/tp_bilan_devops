
#!/usr/bin/env python3
# Nom : backup.py
# Description : Sauvegarde compressée et horodatée
# avec gestion d'erreurs, logs et notification Microsoft 365

import logging
import os
import shutil
import sys
import smtplib
import ssl

from datetime import datetime
from email.message import EmailMessage

# --- Configuration globale ---

EMAIL_ADMIN = [
    "nikolacharvet95@gmail.com",
    "nikola-brian.charvet@epfedu.fr"
]

SMTP_SERVEUR = "smtp.office365.com"
SMTP_PORT = 587

EMAIL_EXPEDITEUR = "nikola-brian.charvet@epfedu.fr"
EMAIL_PASSWORD = os.getenv("SMTP_PASSWORD")

FICHIER_LOG = "backup.log"

# --- Configuration des logs ---

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(FICHIER_LOG, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)


# --- Envoi réel d'un e-mail ---

def envoyer_email(sujet: str, message: str) -> None:
    """Envoie une notification par e-mail via Microsoft 365."""

    try:
        if not EMAIL_PASSWORD:
            raise ValueError("Mot de passe SMTP manquant.")

        destinataires = ", ".join(EMAIL_ADMIN)

        logging.info(
            f"Envoi de la notification à {destinataires}..."
        )

        email = EmailMessage()
        email["From"] = EMAIL_EXPEDITEUR
        email["To"] = destinataires
        email["Subject"] = sujet
        email.set_content(message)

        with smtplib.SMTP(
            SMTP_SERVEUR, SMTP_PORT, timeout=30
        ) as serveur:

            serveur.ehlo()

            # Chiffrement de la connexion
            serveur.starttls(
                context=ssl.create_default_context()
            )

            serveur.ehlo()

            # Authentification Microsoft 365
            serveur.login(
                EMAIL_EXPEDITEUR,
                EMAIL_PASSWORD
            )

            # Envoi du message
            refuses = serveur.send_message(email)

            if refuses:
                logging.error(
                    f"Destinataires refusés : {refuses}"
                )
            else:
                logging.info(
                    f"E-mail envoyé avec succès à {destinataires}."
                )

    except Exception as erreur:
        logging.error(
            f"Échec de l'envoi de l'e-mail : {erreur}"
        )


# --- Fonction de sauvegarde ---

def sauvegarder(source: str, destination: str) -> bool:
    """Crée une archive compressée et notifie le résultat."""

    source_propre = os.path.abspath(source)
    destination = os.path.abspath(destination)

    nom_dossier = os.path.basename(source_propre)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    chemin_archive = os.path.join(
        destination,
        f"backup_{nom_dossier}_{timestamp}"
    )

    logging.info(
        f"Démarrage de la sauvegarde de "
        f"'{source_propre}' vers '{destination}'."
    )

    try:
        # Vérification du dossier source
        if not os.path.exists(source_propre):
            raise FileNotFoundError(
                f"Le chemin source '{source_propre}' "
                "n'existe pas."
            )

        if not os.path.isdir(source_propre):
            raise NotADirectoryError(
                f"Le chemin '{source_propre}' "
                "n'est pas un dossier."
            )

        # Éviter de sauvegarder un dossier dans lui-même
        if os.path.commonpath(
            [source_propre, destination]
        ) == source_propre:
            raise ValueError(
                "La destination ne doit pas être située "
                "dans le dossier source."
            )

        # Création du dossier de destination
        os.makedirs(destination, exist_ok=True)

        # Création de l'archive compressée
        fichier_cree = shutil.make_archive(
            chemin_archive,
            "gztar",
            source_propre
        )

        taille = os.path.getsize(fichier_cree) / 1024

        logging.info(
            f"Sauvegarde réussie. "
            f"Archive générée : {fichier_cree}"
        )

        logging.info(
            f"Taille de l'archive : {taille:.2f} Ko"
        )

        # Notification de réussite
        envoyer_email(
            sujet=f"[SUCCÈS] Sauvegarde de {nom_dossier}",
            message=(
                "Bonjour,\n\n"
                "La sauvegarde s'est terminée avec succès.\n\n"
                f"Dossier source : {source_propre}\n"
                f"Archive : {fichier_cree}\n"
                f"Taille : {taille:.2f} Ko\n"
                f"Date : {datetime.now():%d/%m/%Y %H:%M:%S}\n\n"
                "Statut : SUCCÈS\n\n"
                "Notification automatique - backup.py\n"
                "Projet Techniques de scripting système - EPF"
            ),
        )

        return True

    except (OSError, ValueError) as erreur:

        logging.error(
            f"Échec de la sauvegarde de "
            f"'{source_propre}' : {erreur}"
        )

        # Notification d'erreur
        envoyer_email(
            sujet=f"[ERREUR] Échec sauvegarde de {nom_dossier}",
            message=(
                "Bonjour,\n\n"
                "Une erreur est survenue pendant la sauvegarde.\n\n"
                f"Dossier source : {source_propre}\n"
                f"Destination : {destination}\n"
                f"Erreur : {erreur}\n"
                f"Date : {datetime.now():%d/%m/%Y %H:%M:%S}\n\n"
                "Statut : ÉCHEC\n\n"
                "Notification automatique - backup.py\n"
                "Projet Techniques de scripting système - EPF"
            ),
        )

        return False


# --- Programme principal ---

def main() -> None:

    if len(sys.argv) != 3:

        logging.warning("Nombre d'arguments invalide.")

        print(
            "Usage : python3 backup.py "
            "<dossier_source> <dossier_destination>"
        )

        sys.exit(1)

    succes = sauvegarder(sys.argv[1], sys.argv[2])

    sys.exit(0 if succes else 1)


if __name__ == "__main__":
    main()

