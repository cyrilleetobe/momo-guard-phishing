import pandas as pd
import os
import joblib
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report

def evaluer_modele(nom_modele, y_true, y_pred):
    """Calcule et affiche les métriques de performance"""
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred)
    rec = recall_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)
    
    print(f"\n--- Résultats pour {nom_modele} ---")
    print(f"Accuracy  : {acc:.4f} (Précision globale)")
    print(f"Précision : {prec:.4f} (Spams détectés qui sont vraiment des spams)")
    print(f"Recall    : {rec:.4f} (Vrais spams que le modèle a réussi à attraper)")
    print(f"F1-Score  : {f1:.4f} (Moyenne harmonique)")
    return acc, prec, rec, f1

def main():
    fichier_entree = "data/processed/dataset_nettoye.csv"
    
    if not os.path.exists(fichier_entree):
        print("Erreur : Le fichier nettoyé est introuvable. Lancez d'abord preprocessing.py")
        return

    print("1. Chargement des données...")
    df = pd.read_csv(fichier_entree)
    
    # Sécurité : Remplacer les éventuelles valeurs nulles (si le nettoyage a tout effacé sur une ligne) par du texte vide
    df['texte_nettoye'] = df['texte_nettoye'].fillna('')

    # --- Étape 1 : Division des données (Train/Test) ---
    print("2. Division du dataset (80% Entraînement, 20% Test)...")
    X = df['texte_nettoye']
    y = df['label'] # 0 pour Ham, 1 pour Phishing
    
    # stratify=y garantit qu'on garde la même proportion de spams/hams dans les deux lots
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    # --- Étape 2 : Vectorisation TF-IDF ---
    print("3. Vectorisation TF-IDF (Transformation du texte en chiffres)...")
    vectorizer = TfidfVectorizer(max_features=3000) # On garde les 3000 mots les plus importants
    
    # On "apprend" le vocabulaire sur le Train et on transforme les deux
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)

    # --- Étape 3 : Entraînement des Modèles ---
    print("4. Entraînement des algorithmes...")
    
    # Modèle 1 : Naive Bayes
    nb_model = MultinomialNB()
    nb_model.fit(X_train_tfidf, y_train)
    y_pred_nb = nb_model.predict(X_test_tfidf)
    evaluer_modele("Naive Bayes", y_test, y_pred_nb)

    # Modèle 2 : SVM (Support Vector Machine)
    # kernel='linear' est particulièrement performant pour la classification de textes
    svm_model = SVC(kernel='linear', probability=True, random_state=42)
    svm_model.fit(X_train_tfidf, y_train)
    y_pred_svm = svm_model.predict(X_test_tfidf)
    evaluer_modele("SVM (Support Vector Machine)", y_test, y_pred_svm)

    # --- Étape 4 : Sauvegarde des modèles ---
    print("\n5. Sauvegarde des modèles dans le dossier 'models/'...")
    os.makedirs("models", exist_ok=True)
    
    joblib.dump(vectorizer, 'models/tfidf_vectorizer.pkl')
    joblib.dump(nb_model, 'models/naive_bayes_model.pkl')
    joblib.dump(svm_model, 'models/svm_model.pkl')
    
    print("✅ Succès ! L'entraînement classique est terminé et les fichiers .pkl sont sauvegardés.")

if __name__ == "__main__":
    main()