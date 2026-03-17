import pandas as pd
import os
import torch
from sklearn.model_selection import train_test_split
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments

# Désactiver les avertissements liés à la connexion internet d'HuggingFace
os.environ["WANDB_DISABLED"] = "true"

# --- 1. CLASSE DATASET POUR PYTORCH ---
class PhishingDataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

def train_transformer(model_name, df_subset, output_dir):
    print(f"\n{'='*50}")
    print(f"🚀 Démarrage du Fine-Tuning pour : {model_name}")
    print(f"Nombre de textes à analyser : {len(df_subset)}")
    print(f"{'='*50}")

    # 1. Séparation Train/Test
    # ATTENTION: Pour les Transformers, on utilise le TEXTE BRUT (avec majuscules et ponctuation)
    textes = df_subset['texte_brut'].tolist()
    labels = df_subset['label'].tolist()
    
    train_texts, test_texts, train_labels, test_labels = train_test_split(
        textes, labels, test_size=0.2, random_state=42, stratify=labels
    )

    # 2. Chargement du Tokenizer et du Modèle pré-entraîné
    print("Téléchargement/Chargement du Tokenizer et du Modèle depuis HuggingFace...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=2)

    # 3. Tokenisation Contextuelle
    print("Tokenisation contextuelle (préservation de la casse et ponctuation)...")
    train_encodings = tokenizer(train_texts, truncation=True, padding=True, max_length=128)
    test_encodings = tokenizer(test_texts, truncation=True, padding=True, max_length=128)

    # 4. Conversion au format PyTorch
    train_dataset = PhishingDataset(train_encodings, train_labels)
    test_dataset = PhishingDataset(test_encodings, test_labels)

    # 5. Configuration de l'entraînement (Optimisé pour ordinateurs standards)
    training_args = TrainingArguments(
        output_dir=f'./results_{output_dir}',
        num_train_epochs=1,              # 1 seule passe pour ne pas faire exploser votre PC
        per_device_train_batch_size=8,   # Petits lots pour économiser la RAM
        per_device_eval_batch_size=8,
        logging_dir=f'./logs_{output_dir}',
        logging_steps=10,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
    )

    # 6. Initialisation du Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=test_dataset,
    )

    # 7. Lancement de l'apprentissage
    print(f"🔥 Entraînement en cours (Cela peut prendre 1 à 5 minutes)...")
    trainer.train()

    # 8. Sauvegarde du modèle final
    chemin_sauvegarde = f"models/{output_dir}"
    os.makedirs(chemin_sauvegarde, exist_ok=True)
    model.save_pretrained(chemin_sauvegarde)
    tokenizer.save_pretrained(chemin_sauvegarde)
    print(f"✅ Modèle {model_name} sauvegardé avec succès dans : {chemin_sauvegarde}")

def main():
    fichier_brut = "dataset_phishing_cameroun_1000.csv"
    if not os.path.exists(fichier_brut):
        print("Fichier introuvable. Assurez-vous d'avoir le dataset brut.")
        return

    df = pd.read_csv(fichier_brut)

    # --- SOUS-ENSEMBLE FRANCOPHONE (CamemBERT) ---
    df_fr = df[df['langue'] == 'fr'].reset_index(drop=True)
    if not df_fr.empty:
        train_transformer("camembert-base", df_fr, "camembert_phishing")

    # --- SOUS-ENSEMBLE ANGLAIS & PIDGIN (DistilBERT) ---
    df_en_pidgin = df[df['langue'].isin(['en', 'pidgin'])].reset_index(drop=True)
    if not df_en_pidgin.empty:
        # On utilise distilbert-base-uncased comme demandé dans le doc
        train_transformer("distilbert-base-uncased", df_en_pidgin, "distilbert_phishing")

    print("\n🎉 PHASE 4 TERMINÉE : Tous les Transformers sont fine-tunés et sauvegardés !")

if __name__ == "__main__":
    main()