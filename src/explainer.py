import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from lime.lime_text import LimeTextExplainer
import numpy as np
import os

def charger_modele_local(chemin_modele):
    """Charge le modèle Transformer que nous venons d'entraîner"""
    print(f"Chargement du modèle depuis {chemin_modele}...")
    tokenizer = AutoTokenizer.from_pretrained(chemin_modele)
    model = AutoModelForSequenceClassification.from_pretrained(chemin_modele)
    model.eval() # Mode évaluation (pas d'entraînement)
    return tokenizer, model

def predict_proba_lime(textes, tokenizer, model):
    """Fonction requise par LIME pour obtenir les probabilités"""
    # 1. Tokenisation
    inputs = tokenizer(textes, return_tensors="pt", padding=True, truncation=True, max_length=128)
    
    # 2. Prédiction sans calculer de gradients (plus rapide)
    with torch.no_grad():
        outputs = model(**inputs)
    
    # 3. Conversion en probabilités (Softmax)
    # LIME a besoin d'un tableau numpy 2D : [Proba_Ham, Proba_Phishing]
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1).numpy()
    return probs

def generer_explication(texte_test):
    # Chemin vers le DistilBERT (Anglais/Pidgin) que nous avons entraîné
    chemin_modele = "models/distilbert_phishing"
    
    if not os.path.exists(chemin_modele):
        print(f"Erreur: Le modèle n'existe pas dans {chemin_modele}")
        return

    tokenizer, model = charger_modele_local(chemin_modele)

    print("\n" + "="*50)
    print(f"MESSAGE ANALYSÉ : '{texte_test}'")
    print("="*50)

    # 1. La prédiction brute de l'IA
    probs = predict_proba_lime([texte_test], tokenizer, model)[0]
    score_phishing = probs[1] * 100
    prediction = "PHISHING (Arnaque)" if probs[1] > 0.5 else "HAM (Légitime)"
    
    print(f"🤖 Décision de l'IA : {prediction}")
    print(f"📊 Indice de confiance : {score_phishing:.2f}%\n")

    # 2. L'explication avec LIME
    print("🔍 Analyse de l'influence des mots par LIME en cours...")
    explainer = LimeTextExplainer(class_names=['Ham (Légitime)', 'Phishing (Arnaque)'])
    
    # On demande à LIME de perturber le texte 500 fois pour voir quels mots comptent vraiment
    exp = explainer.explain_instance(
        texte_test, 
        lambda x: predict_proba_lime(x, tokenizer, model), 
        num_features=6, # On veut voir les 6 mots les plus impactants
        num_samples=500 
    )

    # 3. Affichage des résultats mathématiques
    print("\n💡 EXPLICATION : Pourquoi l'IA a-t-elle pris cette décision ?")
    print("---------------------------------------------------------")
    mots_influents = exp.as_list()
    
    for mot, poids in mots_influents:
        impact = "🟢 Tire vers LÉGITIME" if poids < 0 else "🔴 Tire vers ARNAQUE"
        print(f"Mot : '{mot:15}' | Poids : {abs(poids):.4f} | {impact}")
    
    # 4. Génération d'un fichier visuel HTML
    fichier_html = "explication_lime_visualisation.html"
    exp.save_to_file(fichier_html)
    print(f"\n✅ Un rapport visuel complet a été généré : {fichier_html}")
    print("Vous pouvez l'ouvrir avec votre navigateur web (Chrome/Firefox) pour voir les mots surlignés en couleur !")

def main():
    # Vous pouvez tester avec un faux SMS en Pidgin/Anglais !
    texte_test = "Wahala! Your MTN MoMo account don block. Click http://bit.ly/momo to update now!"
    generer_explication(texte_test)

if __name__ == "__main__":
    main()