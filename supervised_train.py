# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.ensemble import RandomForestClassifier
import joblib

FILE_PATH = "Base_Donnees_MAE_Tunisie_stage.xlsx"
SHEET_NAME = "Sheet1"   # change si besoin
MODEL_PATH = "risk_model.pkl"

# Colonnes candidates (présentes dans ton projet)
num_cols = ["Âge", "Réclamations Antérieures", "Montant Cotisation (TND)"]
cat_cols = ["Sexe", "Gouvernorat", "Type de Contrat"]  # si absentes, le code s'adapte

# ---------- Chargement ----------
df = pd.read_excel(FILE_PATH, sheet_name=SHEET_NAME)

# Garde seulement colonnes existantes
num_cols = [c for c in num_cols if c in df.columns]
cat_cols = [c for c in cat_cols if c in df.columns]
use_cols = num_cols + cat_cols
df = df[use_cols].dropna().copy()

# ---------- Construction de la cible (binaire) ----------
# 1 si réclamations > 0, sinon 0
if "Réclamations Antérieures" in df.columns:
    df["A_Risque_Reclamation"] = (df["Réclamations Antérieures"] > 0).astype(int)
else:
    raise ValueError("La colonne 'Réclamations Antérieures' est requise pour définir la cible.")

y = df["A_Risque_Reclamation"]
X = df.drop(columns=["A_Risque_Reclamation"])

# ---------- Prétraitement ----------
preprocess = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols)
    ],
    remainder="drop"
)

# ---------- Modèle ----------
clf = RandomForestClassifier(
    n_estimators=300, random_state=42, class_weight="balanced", n_jobs=-1
)

pipe = Pipeline(steps=[("prep", preprocess), ("model", clf)])

# ---------- Train/Test ----------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

pipe.fit(X_train, y_train)
y_pred = pipe.predict(X_test)
y_proba = pipe.predict_proba(X_test)[:, 1]

print("=== Classification report ===")
print(classification_report(y_test, y_pred, digits=3))
print("Confusion matrix:\n", confusion_matrix(y_test, y_pred))
try:
    print("ROC-AUC:", roc_auc_score(y_test, y_proba))
except Exception:
    pass

# ---------- Sauvegarde du modèle ----------
joblib.dump({"pipeline": pipe, "features": use_cols, "num_cols": num_cols, "cat_cols": cat_cols}, MODEL_PATH)
print(f"[OK] Modèle sauvegardé dans {MODEL_PATH}")
