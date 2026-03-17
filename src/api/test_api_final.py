import requests

url = "http://127.0.0.1:8000/predict"

tests = [
    {"texte": "You have received 5000 FCFA from Jean. New balance: 12500 FCFA.", "canal": "sms"}, # Ham
    {"texte": "URGENT: Your MoMo account is blocked! Click http://bit.ly/momo-fix", "canal": "sms"}, # Phishing EN
    {"texte": "Wahala! Your account don spoil. Update am here: http://secure.com", "canal": "sms"}  # Phishing Pidgin
]

print("--- TEST AUTOMATIQUE DE L'API ---\n")
for t in tests:
    response = requests.post(url, json=t)
    result = response.json()
    print(f"MESSAGE : {t['texte']}")
    print(f"DÉCISION : {result['decision']}")
    print(f"RISQUE : {result['score_risque_pourcentage']}%")
    print(f"MOTS CLÉS : {result['mots_influents']}")
    print("-" * 30)