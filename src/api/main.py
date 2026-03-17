from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from lime.lime_text import LimeTextExplainer
import re
import os
import warnings

warnings.filterwarnings("ignore")

# --- 1. SCHÉMAS DE DONNÉES (JSON IN / OUT) ---
class MessageRequest(BaseModel):
    texte: str
    canal: str # "sms" ou "email"

class PredictionResponse(BaseModel):
    decision: str
    score_risque_pourcentage: float
    etat_url: str
    mots_influents: list

# --- 2. INITIALISATION DE L'APPLICATION ET VARIABLES GLOBALES ---
app = FastAPI(
    title="API de Détection de Phishing (Cameroun)",
    description="API REST pour classifier les SMS/Emails (MoMo, Orange Money) avec explicabilité LIME.",
    version="1.0"
)

# Variables globales pour ne charger le modèle qu'une seule fois
TOKENIZER = None
MODEL = None
EXPLAINER = LimeTextExplainer(class_names=['Ham', 'Phishing'])

# --- 3. CHARGEMENT DU MODÈLE AU DÉMARRAGE DU SERVEUR ---
@app.on_event("startup")
def load_model():
    global TOKENIZER, MODEL
    chemin_modele = "models/distilbert_phishing"
    
    if not os.path.exists(chemin_modele):
        raise RuntimeError(f"Modèle introuvable dans {chemin_modele}. Entraînez-le d'abord.")
    
    print("⏳ Chargement du modèle DistilBERT en mémoire...")
    TOKENIZER = AutoTokenizer.from_pretrained(chemin_modele)
    MODEL = AutoModelForSequenceClassification.from_pretrained(chemin_modele)
    MODEL.eval()
    print("✅ Modèle chargé et prêt à recevoir des requêtes !")

# --- 4. FONCTIONS UTILITAIRES ---
def check_url(texte):
    urls = re.findall(r'(https?://[^\s]+)', texte)
    if not urls:
        return "Aucune URL détectée"
    
    mots_suspects = ['update', 'secure', 'xyz', 'bit.ly', 'info', 'promo']
    for url in urls:
        if any(mot in url.lower() for mot in mots_suspects):
            return "URL Suspecte (Simulée via PhishTank)"
    return "URL d'apparence normale"

def predict_proba_lime(textes):
    inputs = TOKENIZER(textes, return_tensors="pt", padding=True, truncation=True, max_length=128)
    with torch.no_grad():
        outputs = MODEL(**inputs)
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1).numpy()
    return probs

# --- 5. LA ROUTE PRINCIPALE ---
@app.post("/predict", response_model=PredictionResponse)
def predict_phishing(request: MessageRequest):
    texte = request.texte
    
    if not texte.strip():
        raise HTTPException(status_code=400, detail="Le texte du message est vide.")

    # A. Vérification de l'URL (Pipeline PhishTank)
    etat_url = check_url(texte)

    # B. Inférence (Prédiction)
    probs = predict_proba_lime([texte])[0]
    score_phishing = float(probs[1]) * 100
    decision = "Phishing (Arnaque)" if probs[1] > 0.5 else "Ham (Légitime)"

    # C. Explicabilité LIME (On limite à 100 samples pour la rapidité de l'API)
    exp = EXPLAINER.explain_instance(
        texte, 
        predict_proba_lime, 
        num_features=5, 
        num_samples=100
    )
    
    # On ne garde que les mots qui ont poussé l'IA à dire "Phishing" (poids > 0)
    mots_influents = [mot for mot, poids in exp.as_list() if poids > 0.01]

    # D. Formatage de la réponse JSON
    return PredictionResponse(
        decision=decision,
        score_risque_pourcentage=round(score_phishing, 2),
        etat_url=etat_url,
        mots_influents=mots_influents
    )