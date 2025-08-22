# -*- coding: utf-8 -*-
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os

# ---- Connexion MySQL via .env ----
load_dotenv()
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "mae_clustering")
DB_PORT = os.getenv("DB_PORT", "3306")

engine = create_engine(f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
                       pool_pre_ping=True, future=True)

# ---- Fichier Excel source ----
EXCEL_PATH = "Base_Donnees_MAE_Tunisie_stage.xlsx"
SHEET_NAME = 0  # ou "Sheet1"

# ---- Lecture Excel ----
df = pd.read_excel(EXCEL_PATH, sheet_name=SHEET_NAME)

# ---- Mapping colonnes Excel -> MySQL (adapte si besoin)
rename_map = {
    "Âge": "age",
    "Sexe": "sexe",
    "Gouvernorat": "gouvernorat",
    "Type de Contrat": "type_contrat",
    "Réclamations Antérieures": "reclamations_anterieures",
    "Montant Cotisation (TND)": "cotisation_tnd",
    "Date": "date_inscription",
}
df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

# ---- Colonnes gardées
cols = ["age","sexe","gouvernorat","type_contrat","reclamations_anterieures","cotisation_tnd","date_inscription"]
df = df[[c for c in cols if c in df.columns]].copy()

# ---- Nettoyage léger
if "date_inscription" in df.columns:
    df["date_inscription"] = pd.to_datetime(df["date_inscription"], errors="coerce").dt.date
if "sexe" in df.columns:
    df["sexe"] = df["sexe"].astype(str).str.strip()

# ---- Crée la table 'clients' si besoin (schéma correct)
create_sql = """
CREATE TABLE IF NOT EXISTS clients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  age INT,
  sexe VARCHAR(10),
  gouvernorat VARCHAR(100),
  type_contrat VARCHAR(100),
  reclamations_anterieures INT,
  cotisation_tnd DECIMAL(12,2),
  date_inscription DATE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""
with engine.begin() as conn:
    conn.execute(text(create_sql))

# ---- Import (remplace ou ajoute)
df.to_sql("clients", engine, if_exists="replace", index=False)
print(f"[OK] Importé {len(df)} lignes dans la table 'clients'.")
