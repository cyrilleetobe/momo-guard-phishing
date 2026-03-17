import pandas as pd
import re
import spacy
import os

# --- 1. CHARGEMENT DES MODÈLES NLP ---
print("Chargement des modèles linguistiques spaCy...")
try:
    nlp_fr = spacy.load("fr_core_news_sm")
    nlp_en = spacy.load("en_core_web_sm")
except OSError:
    print("ERREUR : Modèles spaCy introuvables. Exécutez : python -m spacy download fr_core_news_sm")
    exit()

# Liste personnalisée de stop-words pour le Pidgin Camerounais
stop_words_pidgin = {"na", "am", "make", "wey", "for", "the", "you", "i", "your", "to", "don", "go", "no"}

# --- 2. FONCTIONS D'INGÉNIERIE DES CARACTÉRISTIQUES (Avant nettoyage) ---
def count_uppercase_words(text):
    # Compte les mots entièrement en majuscules (ex: URGENT, WARNING)
    return sum(1 for word in str(text).split() if word.isupper() and len(word) > 1)

def count_urgency_chars(text):
    # Fréquence des points d'exclamation, symboles monétaires (FCFA, $)
    return len(re.findall(r'[!\$]|FCFA|fcfa', str(text)))

def check_phish_tank_simulation(text):
    # Extrait l'URL et simule une vérification PhishTank
    urls = re.findall(r'(https?://[^\s]+)', str(text))
    if not urls:
        return 0
    # On simule que certaines extensions ou mots-clés sont marqués malveillants par l'API
    mots_suspects = ['update', 'secure', 'xyz', 'bit.ly', 'info']
    for url in urls:
        if any(mot in url.lower() for mot in mots_suspects):
            return 1 # URL Suspecte trouvée
    return 0

# --- 3. PIPELINE DE NETTOYAGE NLP ---
def clean_text(row):
    text = str(row['texte_brut'])
    lang = row['langue']

    # a. Uniformisation (Minuscules)
    text = text.lower()
    
    # b. Nettoyage Regex (Suppression des URL pour le modèle classique, ponctuation)
    text = re.sub(r'http\S+', '', text) # Enlève les liens
    text = re.sub(r'[^\w\s]', ' ', text) # Garde que les lettres et chiffres
    text = re.sub(r'\s+', ' ', text).strip() # Enlève les espaces en trop

    # c. Tokenisation & Filtrage (Stop-words)
    if lang == 'fr':
        doc = nlp_fr(text)
        tokens = [token.text for token in doc if not token.is_stop]
    elif lang == 'en':
        doc = nlp_en(text)
        tokens = [token.text for token in doc if not token.is_stop]
    else: # pidgin
        tokens = text.split()
        tokens = [word for word in tokens if word not in stop_words_pidgin]

    return " ".join(tokens)

# --- 4. EXÉCUTION DU PIPELINE ---
def main():
    fichier_entree = "dataset_phishing_cameroun_1000.csv"
    
    if not os.path.exists(fichier_entree):
        print(f"Erreur : Le fichier {fichier_entree} est introuvable à la racine.")
        return

    print("Lecture du dataset brut...")
    df = pd.read_csv(fichier_entree)

    print("Extraction des variables expertes (Feature Engineering)...")
    df['longueur_msg'] = df['texte_brut'].apply(lambda x: len(str(x)))
    df['mots_maj'] = df['texte_brut'].apply(count_uppercase_words)
    df['caracteres_urgence'] = df['texte_brut'].apply(count_urgency_chars)
    df['url_suspecte'] = df['texte_brut'].apply(check_phish_tank_simulation)

    print("Nettoyage NLP en cours (cela peut prendre quelques secondes)...")
    df['texte_nettoye'] = df.apply(clean_text, axis=1)

    # Création du dossier data/processed s'il n'existe pas
    os.makedirs("data/processed", exist_ok=True)
    
    fichier_sortie = "data/processed/dataset_nettoye.csv"
    df.to_csv(fichier_sortie, index=False, encoding='utf-8')
    
    print(f"\n✅ Succès ! Le dataset prétraité a été sauvegardé sous : {fichier_sortie}")
    print("\nAperçu des nouvelles colonnes créées :")
    print(df[['texte_brut', 'longueur_msg', 'mots_maj', 'url_suspecte', 'texte_nettoye']].head())

if __name__ == "__main__":
    main()