import pandas as pd
import random
import uuid

# --- 1. DICTIONNAIRES DE VOCABULAIRE LOCAL (CAMEROUN) ---
noms = ["Jean", "Paul", "Amadou", "Nkem", "Eto'o", "Manga", "Balla", "Ousmane", "Nathalie", "Chantal"]
montants = ["500", "2000", "5500", "10000", "25000", "50000", "150000"]
urls_malveillantes = [
    "http://mtn-momo-update.com", "http://orange-money-cm.info", 
    "http://bit.ly/momo-promo", "https://secure-mtn-cm.net", 
    "http://orange-validation.xyz", "http://momo-support-cm.com"
]

# --- 2. MATRICE DES SCÉNARIOS (HAMS ET PHISHINGS) ---
templates = {
    "ham": { # Messages légitimes (Label 0)
        "fr": [
            "Transfert recu de {nom}. Montant: {montant} FCFA. Solde actuel: {montant} FCFA. ID Trans: 12458.",
            "Paiement de votre facture ENEO de {montant} FCFA effectue avec succes.",
            "Retrait de {montant} FCFA au point Orange Money effectue. Frais: 150 FCFA.",
            "Cher client, votre forfait internet MTN Pulse est actif pour 24h.",
            "Vous avez envoye {montant} FCFA a {nom}. Nouveau solde MoMo: {montant} FCFA."
        ],
        "en": [
            "You have received {montant} FCFA from {nom}. Your new MoMo balance is {montant} FCFA.",
            "Cash out of {montant} FCFA successful at Agent 4521. Fee: 150 FCFA.",
            "Payment of {montant} FCFA for Canal+ subscription successful.",
            "Dear customer, your MTN data bundle is now active.",
            "Transfer of {montant} FCFA to {nom} was successful. Trans ID: 8547."
        ],
        "pidgin": [
            "You don receive {montant} FCFA from {nom}. Your MoMo balance na {montant} FCFA.",
            "You don send {montant} FCFA give {nom}. No balance remain.",
            "Your ENEO bill of {montant} FCFA don pay. Trans ID: 9652.",
            "Agent don cash out {montant} FCFA for your account. Make you check am.",
            "Your MTN Pulse bundle don enter. Enjoy your browsing."
        ]
    },
    "phishing": { # Arnaques (Label 1)
        "fr": [
            "URGENT: Votre compte MTN MoMo est bloque suite a une activite suspecte. Cliquez ici pour debloquer: {url}",
            "Felicitation ! Vous avez gagne {montant} FCFA au tirage Orange. Envoyez 2000 FCFA au 690000000 pour valider.",
            "Alerte Securite Orange Money: Mise a jour requise ou votre compte sera suspendu: {url}",
            "Erreur de transfert. J'ai envoye {montant} FCFA par erreur sur votre numero. S'il vous plait renvoyez ca, c'est pour l'hopital.",
            "Votre compte MoMo sera ferme dans 24h. Verifiez votre identite maintenant sur {url}"
        ],
        "en": [
            "WARNING: Your MTN MoMo account is restricted. Update your KYC immediately here: {url}",
            "Congrats! Your number won {montant} FCFA in the MTN Promo. Call 670000000 to claim.",
            "Orange Money Alert: Unusual login attempt detected. Secure your account now: {url}",
            "I mistakenly sent {montant} FCFA to your account. Please send it back, it is an emergency.",
            "Your MoMo account will be suspended today. Click here to verify: {url}"
        ],
        "pidgin": [
            "Wahala for your MoMo account! E don block. Click here make you update am fast fast: {url}",
            "You don win {montant} FCFA for MTN Promo! Send 2000 FCFA make we process your money.",
            "Orange Money Warning: Bad people want hack your account. Secure am here: {url}",
            "Abeg I send {montant} FCFA put for your number by mistake. I beg return am na for hospital bill.",
            "Your account go close today if you no update your info. Click here: {url}"
        ]
    }
}

# --- 3. MOTEUR DE GÉNÉRATION ---
def generer_donnees(nombre_lignes=1000):
    donnees = []
    
    for _ in range(nombre_lignes):
        # Répartition Label : 50% Ham (0), 50% Phishing (1)
        label_text = random.choice(["ham", "phishing"])
        label = 0 if label_text == "ham" else 1
        
        # Répartition Linguistique : 40% FR, 30% EN, 30% Pidgin
        rand_lang = random.random()
        if rand_lang < 0.4:
            langue = "fr"
        elif rand_lang < 0.7:
            langue = "en"
        else:
            langue = "pidgin"
            
        # Sélection du template et remplissage des variables
        template = random.choice(templates[label_text][langue])
        texte = template.format(
            nom=random.choice(noms),
            montant=random.choice(montants),
            url=random.choice(urls_malveillantes)
        )
        
        # Canal : Majoritairement SMS pour le Mobile Money, quelques emails
        canal = random.choices(["sms", "email"], weights=[0.85, 0.15])[0]
        
        # Contient URL : Booléen automatique
        contient_url = "http" in texte or "www" in texte
        
        donnees.append({
            "id": str(uuid.uuid4()),
            "texte_brut": texte,
            "canal": canal,
            "langue": langue,
            "contient_url": contient_url,
            "label": label
        })
        
    return pd.DataFrame(donnees)

# --- 4. EXÉCUTION ET SAUVEGARDE ---
print("Génération du dataset en cours...")
df_final = generer_donnees(1000) # Vous pouvez mettre 2000 ou 5000 si vous voulez !

# Sauvegarde en CSV
chemin_csv = "dataset_phishing_cameroun_1000.csv"
df_final.to_csv(chemin_csv, index=False, encoding='utf-8')

print(f"Succès ! Dataset de {len(df_final)} lignes généré avec succès.")
print(f"Répartition par Label :\n{df_final['label'].value_counts(normalize=True)*100}")
print(f"Répartition par Langue :\n{df_final['langue'].value_counts(normalize=True)*100}")
print(f"Fichier sauvegardé sous : {chemin_csv}")