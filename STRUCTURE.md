# 🛡️ MoMo Guard Phishing Detector - Nouvelle Structure Flask

## Architecture du Projet

```
momo-guard-phishing/
├── app.py                         ← Application Flask principale
├── requirements.txt               ← Dépendances (mise à jour)
├── templates/                     ← Dossier des templates HTML
│   ├── landing.html              ← Page d'accueil publique
│   ├── login.html                ← Page de connexion
│   ├── register.html             ← Page d'inscription
│   └── dashboard.html            ← Dashboard d'analyse (protégé)
├── models/                        ← Modèles IA entraînés (existant)
└── src/                           ← Code source des modèles (existant)
    ├── api/
    │   └── main.py               ← API FastAPI (conservée)
    ├── train_classic.py
    ├── train_transfo.py
    ├── preprocessing.py
    └── ...
```

## 🚀 Démarrage Rapide

### 1. Installation des Dépendances

```bash
# Assurez-vous d'être dans votre environnement virtuel
source .venv/Scripts/activate  # Linux/Mac: source .venv/bin/activate

# Installer les dépendances mises à jour
pip install -r requirements.txt
```

### 2. Démarrer l'Application Flask

```bash
python app.py
```

L'application démarrera sur `http://localhost:5000`

## 📋 Fonctionnalités

### Pages Publiques
- **Landing Page** (`/`) - Page d'accueil avec présentation
- **Login** (`/login`) - Connexion utilisateur
- **Register** (`/register`) - Inscription utilisateur

### Pages Protégées (Authentifiées)
- **Dashboard** (`/dashboard`) - Interface d'analyse IA avec:
  - Saisie de messages (SMS/Email)
  - Analyse phishing en temps réel
  - Scores de confiance
  - Explicabilité LIME (mots influents)
  - Vérification d'URLs suspectes

## 🔐 Authentification

### Compte de Test
- **Email**: `user@example.com`
- **Mot de passe**: `password123`

### Compte Admin
- **Email**: `admin@phishing.cm`
- **Mot de passe**: `admin123`

> ⚠️ **Production**: Remplacez le système d'authentification simplifié par une vraie base de données (PostgreSQL, MongoDB, etc.)

## 📡 Endpoint API

### Analyse de Message
```
POST /api/analyze
Content-Type: application/json

{
  "texte": "Bonjour, mettez à jour votre compte MoMo...",
  "canal": "sms"  // ou "email"
}

Response:
{
  "decision": "🚨 Phishing Détecté",
  "score_risque_pourcentage": 87.5,
  "etat_url": "🚨 URL Suspecte",
  "mots_influents": ["update", "compte", "urgent"],
  "mode_demo": false
}
```

## 🎨 Technologie Utilisée

- **Backend**: Flask (Python)
- **Frontend**: Bootstrap 5 + JavaScript
- **ML**: DistilBERT + LIME Explicabilité
- **Modèles**: `models/distilbert_phishing/`

## ⚙️ Configuration

### Variable d'Environnement (à ajouter en production)
```bash
export FLASK_ENV=production
export SECRET_KEY=votre-clé-secrète-forte
```

### Sécurité
Dans `app.py`, changez la clé secrète:
```python
app.secret_key = 'your-secret-key-change-in-production'
```

## 🔧 Structure de Répertoires Conservée

- **`models/`** - Modèles IA entraînés (DistilBERT, etc.)
- **`src/`** - Code source des scripts d'entraînement
  - `train_classic.py` - Modèles classiques (SVM, XGBoost, etc.)
  - `train_transfo.py` - Modèles Transformers
  - `preprocessing.py` - Prétraitement des données
  - `api/main.py` - API FastAPI (conservée)

## 📊 Modèle IA

Le modèle `distilbert_phishing` doit être présent dans le dossier `models/`:
```
models/
└── distilbert_phishing/
    ├── config.json
    ├── pytorch_model.bin
    ├── tokenizer.json
    └── tokenizer_config.json
```

Si le modèle n'est pas trouvé, l'application fonctionne en mode démo.

## 🛡️ Sécurité

- Authentification par session
- CSRF protection (à ajouter en production)
- Validation d'entrée
- Messages d'erreur non exposés en production

## 📝 Logs

L'application affiche les logs:
- `⏳ Chargement du modèle DistilBERT...`
- `✅ Modèle chargé avec succès !`
- `🚀 Démarrage de MoMo Guard Phishing Detector...`

## 🐛 Dépannage

### Le modèle ne se charge pas
```
⚠️ Modèle introuvable dans models/distilbert_phishing. L'analyse IA sera limitée.
```
**Solution**: Entraîner le modèle avec `src/train_transfo.py`

### Erreur de port déjà utilisé
```bash
# Utiliser un port différent
python -c "from app import app; app.run(port=5001)"
```

## 🚀 Déploiement Production

### Avec Gunicorn
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Avec Docker (à créer)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

## 📧 Support

Pour toute question sur la détection de phishing Camerounais:
- Consultez `README.md`
- Explorez les notebooks d'analyse dans le projet

---

**Projet**: MoMo Guard Phishing Detector  
**Cible**: Protéger les utilisateurs MoMo et Orange Money au Cameroun  
**Version**: 2.0 - Flask Web App
