# Système de Détection de Phishing Mobile Money (Cameroun)

Ce projet est une solution complète d'Intelligence Artificielle pour détecter les tentatives d'arnaque ciblant les utilisateurs de Mobile Money (MTN, Orange) au Cameroun.

## 🚀 Fonctionnalités
- **Support Multilingue :** Français, Anglais et Pidgin Camerounais.
- **Approche Hybride :** Machine Learning classique (SVM/TF-IDF) et Deep Learning (Transformers CamemBERT/DistilBERT).
- **Explicabilité (XAI) :** Intégration de LIME pour expliquer les décisions de l'IA mot par mot.
- **API REST :** Déploiement via FastAPI pour une intégration mobile/web immédiate.

## 🛠️ Installation
1. `pip install -r requirements.txt`
2. `python -m spacy download fr_core_news_sm`
3. `python -m spacy download en_core_web_sm`

## 📈 Utilisation
1. Générer les données : `python src/dataset_gen.py`
2. Entraîner les modèles : `python src/train_classic.py` et `python src/train_transfo.py`
3. Lancer l'API : `uvicorn src.api.main:app --reload`
4. Tester via Swagger : http://127.0.0.1:8000/docs# momo-guard-phishing
