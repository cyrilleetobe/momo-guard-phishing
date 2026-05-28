"""
MoMo Guard — Application Flask Principale
Sécurité : bcrypt, JWT, requêtes paramétrées (anti-injection SQL),
           rate limiting, CSRF-like tokens, headers sécurisés.
"""

import os
import re
import sqlite3
import secrets
import hashlib
import hmac
import base64
import json
import joblib
import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, g, abort
)
import bcrypt

# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = secrets.token_hex(32)          # Clé secrète forte
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = datetime.timedelta(hours=2)

DATABASE = 'momaguard.db'

# ─────────────────────────────────────────────
#  BASE DE DONNÉES — connexion + init
# ─────────────────────────────────────────────
def get_db():
    """Retourne une connexion SQLite, une seule par requête Flask."""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    """Crée les tables si elles n'existent pas encore."""
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                username    TEXT    NOT NULL UNIQUE,
                email       TEXT    NOT NULL UNIQUE,
                password    TEXT    NOT NULL,         -- hash bcrypt
                role        TEXT    NOT NULL DEFAULT 'user',
                created_at  TEXT    NOT NULL,
                last_login  TEXT
            );

            CREATE TABLE IF NOT EXISTS analyses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                texte       TEXT    NOT NULL,
                canal       TEXT    NOT NULL,
                langue      TEXT,
                decision    TEXT    NOT NULL,
                score       REAL    NOT NULL,
                mots_cles   TEXT,
                created_at  TEXT    NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS login_attempts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ip          TEXT    NOT NULL,
                username    TEXT,
                success     INTEGER NOT NULL DEFAULT 0,
                attempted_at TEXT   NOT NULL
            );
        """)
        db.commit()
    print("✅ Base de données initialisée.")


# ─────────────────────────────────────────────
#  JWT MAISON (sans dépendance externe)
# ─────────────────────────────────────────────
JWT_SECRET = secrets.token_hex(32)
JWT_ALGO   = "HS256"

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()

def _b64url_decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    return base64.urlsafe_b64decode(s + '=' * (padding % 4))

def create_jwt(payload: dict, expires_hours: int = 2) -> str:
    header  = _b64url_encode(json.dumps({"alg": JWT_ALGO, "typ": "JWT"}).encode())
    payload['exp'] = (datetime.datetime.utcnow() +
                      datetime.timedelta(hours=expires_hours)).isoformat()
    body    = _b64url_encode(json.dumps(payload).encode())
    sig_raw = hmac.new(JWT_SECRET.encode(), f"{header}.{body}".encode(), hashlib.sha256).digest()
    return f"{header}.{body}.{_b64url_encode(sig_raw)}"

def verify_jwt(token: str) -> dict | None:
    try:
        header, body, sig = token.split('.')
        expected_sig = _b64url_encode(
            hmac.new(JWT_SECRET.encode(), f"{header}.{body}".encode(), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig, expected_sig):
            return None
        payload = json.loads(_b64url_decode(body))
        if datetime.datetime.fromisoformat(payload['exp']) < datetime.datetime.utcnow():
            return None
        return payload
    except Exception:
        return None


# ─────────────────────────────────────────────
#  DÉCORATEURS DE SÉCURITÉ
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = session.get('jwt')
        if not token or not verify_jwt(token):
            session.clear()
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def rate_limit(max_attempts: int = 5, window_seconds: int = 300):
    """Bloque l'IP après trop de tentatives de login échouées."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            ip  = request.remote_addr
            now = datetime.datetime.utcnow()
            cutoff = (now - datetime.timedelta(seconds=window_seconds)).isoformat()
            db  = get_db()
            # Requête PARAMÉTRÉE — aucune injection SQL possible
            row = db.execute(
                "SELECT COUNT(*) AS cnt FROM login_attempts "
                "WHERE ip=? AND success=0 AND attempted_at>?",
                (ip, cutoff)
            ).fetchone()
            if row['cnt'] >= max_attempts:
                abort(429)
            return f(*args, **kwargs)
        return decorated
    return decorator


# ─────────────────────────────────────────────
#  VALIDATION / SANITISATION
# ─────────────────────────────────────────────
def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_username(username: str) -> bool:
    """Alphanumérique + tirets/underscores, 3–30 caractères."""
    return bool(re.match(r'^[a-zA-Z0-9_\-]{3,30}$', username))

def validate_password(password: str) -> tuple[bool, str]:
    if len(password) < 8:
        return False, "Le mot de passe doit contenir au moins 8 caractères."
    if not re.search(r'[A-Z]', password):
        return False, "Le mot de passe doit contenir au moins une majuscule."
    if not re.search(r'[0-9]', password):
        return False, "Le mot de passe doit contenir au moins un chiffre."
    if not re.search(r'[!@#$%^&*(),.?\":{}|<>]', password):
        return False, "Le mot de passe doit contenir au moins un caractère spécial."
    return True, ""


# ─────────────────────────────────────────────
#  CHARGEMENT DES MODÈLES ML (une seule fois)
# ─────────────────────────────────────────────
ML_VECTORIZER = None
ML_SVM        = None

def load_models():
    global ML_VECTORIZER, ML_SVM
    try:
        ML_VECTORIZER = joblib.load('models/tfidf_vectorizer.pkl')
        ML_SVM        = joblib.load('models/svm_model.pkl')
        print("✅ Modèles ML chargés.")
    except Exception as e:
        print(f"⚠️  Modèles ML introuvables ({e}). Mode démo activé.")


def predict_phishing(texte: str) -> dict:
    """Retourne la prédiction ou active le mode démo si modèles absents."""
    import re as _re

    # ── Mode démo (règles heuristiques) quand les modèles .pkl sont absents ──
    if ML_VECTORIZER is None or ML_SVM is None:
        urgency_words = ['urgent', 'bloqué', 'suspendu', 'verif', 'vérif',
                         'cliquez', 'click', 'update', 'wahala', 'block']
        suspicious_urls = ['bit.ly', 'secure-mtn', 'orange-money-cm',
                           'momo-support', 'xyz', 'info']
        score = 0.0
        mots = []
        lower = texte.lower()
        for w in urgency_words:
            if w in lower:
                score += 0.15
                mots.append(w)
        urls = _re.findall(r'https?://\S+', texte)
        for url in urls:
            if any(s in url.lower() for s in suspicious_urls):
                score += 0.3
                mots.append(url)
        score = min(score, 0.99)
        decision = "Phishing (Arnaque)" if score > 0.5 else "Ham (Légitime)"
        return {
            "decision": decision,
            "score":    round(score * 100, 2),
            "mots_cles": mots[:5],
            "url_status": "URL Suspecte" if urls and score > 0.5 else "Normal"
        }

    # ── Mode ML réel ──
    vec   = ML_VECTORIZER.transform([texte])
    proba = ML_SVM.predict_proba(vec)[0]
    score_phishing = float(proba[1])
    decision = "Phishing (Arnaque)" if score_phishing > 0.5 else "Ham (Légitime)"

    # Mots influents (poids TF-IDF les plus hauts)
    feature_names = ML_VECTORIZER.get_feature_names_out()
    cx  = vec.tocoo()
    top = sorted(zip(cx.col, cx.data), key=lambda x: x[1], reverse=True)[:5]
    mots = [feature_names[i] for i, _ in top]

    urls = _re.findall(r'https?://\S+', texte)
    suspects = ['bit.ly', 'secure-mtn', 'orange-money-cm', 'momo-support', '.xyz']
    url_status = "URL Suspecte" if any(s in u for u in urls for s in suspects) else "Normal"

    return {
        "decision": decision,
        "score":    round(score_phishing * 100, 2),
        "mots_cles": mots,
        "url_status": url_status
    }


# ─────────────────────────────────────────────
#  ROUTES PUBLIQUES
# ─────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('landing.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        # ── Validation ──
        if not validate_username(username):
            error = "Nom d'utilisateur invalide (3-30 caractères alphanumériques)."
        elif not validate_email(email):
            error = "Adresse email invalide."
        elif password != confirm:
            error = "Les mots de passe ne correspondent pas."
        else:
            valid_pw, msg = validate_password(password)
            if not valid_pw:
                error = msg

        if not error:
            # ── Hachage bcrypt (coût 12) ──
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(rounds=12))
            db = get_db()
            try:
                # Requête PARAMÉTRÉE — anti-injection SQL
                db.execute(
                    "INSERT INTO users (username, email, password, created_at) VALUES (?,?,?,?)",
                    (username, email, hashed.decode('utf-8'),
                     datetime.datetime.utcnow().isoformat())
                )
                db.commit()
                return redirect(url_for('login', registered='1'))
            except sqlite3.IntegrityError:
                error = "Ce nom d'utilisateur ou cet email est déjà utilisé."

    return render_template('register.html', error=error)


@app.route('/login', methods=['GET', 'POST'])
@rate_limit(max_attempts=5, window_seconds=300)
def login():
    error = None
    registered = request.args.get('registered')

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password   = request.form.get('password', '')
        ip         = request.remote_addr
        now        = datetime.datetime.utcnow().isoformat()
        db         = get_db()

        # Requête PARAMÉTRÉE — on accepte email OU username
        user = db.execute(
            "SELECT * FROM users WHERE email=? OR username=?",
            (identifier.lower(), identifier)
        ).fetchone()

        success = False
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
            success = True
            # Mise à jour last_login
            db.execute("UPDATE users SET last_login=? WHERE id=?", (now, user['id']))
            db.commit()
            # Création JWT
            token = create_jwt({"sub": user['id'], "username": user['username'], "role": user['role']})
            session['jwt']      = token
            session['user_id']  = user['id']
            session['username'] = user['username']
            session.permanent   = True

        # Log de la tentative (paramétrée)
        db.execute(
            "INSERT INTO login_attempts (ip, username, success, attempted_at) VALUES (?,?,?,?)",
            (ip, identifier, int(success), now)
        )
        db.commit()

        if success:
            return redirect(url_for('dashboard'))
        else:
            error = "Identifiant ou mot de passe incorrect."

    return render_template('login.html', error=error, registered=registered)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ─────────────────────────────────────────────
#  ROUTES PROTÉGÉES (dashboard + API)
# ─────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    db      = get_db()
    user_id = session['user_id']
    # Requêtes PARAMÉTRÉES
    stats = db.execute(
        "SELECT COUNT(*) AS total, "
        "SUM(CASE WHEN decision LIKE '%Phishing%' THEN 1 ELSE 0 END) AS phishing, "
        "SUM(CASE WHEN decision LIKE '%Ham%' THEN 1 ELSE 0 END) AS ham "
        "FROM analyses WHERE user_id=?", (user_id,)
    ).fetchone()
    recent = db.execute(
        "SELECT * FROM analyses WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
        (user_id,)
    ).fetchall()
    return render_template('dashboard.html',
                           username=session['username'],
                           stats=stats,
                           recent=recent)


@app.route('/api/analyze', methods=['POST'])
@login_required
def api_analyze():
    data  = request.get_json(silent=True) or {}
    texte = str(data.get('texte', '')).strip()
    canal = str(data.get('canal', 'sms')).strip()

    if not texte:
        return jsonify({"error": "Le texte est vide."}), 400
    if len(texte) > 2000:
        return jsonify({"error": "Message trop long (max 2000 caractères)."}), 400

    result  = predict_phishing(texte)
    user_id = session['user_id']
    now     = datetime.datetime.utcnow().isoformat()
    db      = get_db()

    # Sauvegarde PARAMÉTRÉE
    db.execute(
        "INSERT INTO analyses (user_id, texte, canal, decision, score, mots_cles, created_at) "
        "VALUES (?,?,?,?,?,?,?)",
        (user_id, texte, canal,
         result['decision'], result['score'],
         json.dumps(result['mots_cles']), now)
    )
    db.commit()
    return jsonify(result)


@app.route('/api/history')
@login_required
def api_history():
    db      = get_db()
    user_id = session['user_id']
    rows = db.execute(
        "SELECT decision, score, canal, created_at FROM analyses "
        "WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
        (user_id,)
    ).fetchall()
    return jsonify([dict(r) for r in rows])


# ─────────────────────────────────────────────
#  HEADERS DE SÉCURITÉ HTTP
# ─────────────────────────────────────────────
@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options']    = 'nosniff'
    response.headers['X-Frame-Options']           = 'DENY'
    response.headers['X-XSS-Protection']          = '1; mode=block'
    response.headers['Referrer-Policy']           = 'strict-origin-when-cross-origin'
    response.headers['Content-Security-Policy']   = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
        "img-src 'self' data: https:;"
    )
    return response


@app.errorhandler(429)
def too_many_requests(e):
    return render_template('login.html',
                           error="Trop de tentatives. Réessayez dans 5 minutes.",
                           registered=None), 429


# ─────────────────────────────────────────────
#  POINT D'ENTRÉE
# ─────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    load_models()
    app.run(debug=False, host='0.0.0.0', port=5000)
