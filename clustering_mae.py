# -*- coding: utf-8 -*-
"""
Script de clustering MAE :
- Lecture des données
- Encodage variables catégorielles
- Standardisation
- KMeans (4 clusters)
- PCA (visualisation)
- Sauvegarde + affichage du graphe
"""

import pandas as pd
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path

# -----------------------
# PARAMÈTRES
# -----------------------
FILE_PATH = "Base_Donnees_MAE_Tunisie_stage.xlsx"
SHEET_NAME = "Sheet1"  # changer si besoin
OUT_XLSX = "cluster_assignments.xlsx"
OUT_PNG = "clusters_visualisation.png"

# Colonnes utilisées pour le clustering
REQUIRED_COLUMNS = [
    "Âge", "Sexe", "Revenu (TND)", "Profession", "Niveau d’Éducation", "Gouvernorat",
    "Type de Contrat", "Profil de Risque", "Réclamations Antérieures",
    "Score Crédit", "Type de Sinistre", "Durée Contrat (jours)"
]

# -----------------------
# LECTURE DES DONNÉES
# -----------------------
if not Path(FILE_PATH).exists():
    raise FileNotFoundError(f"Fichier introuvable : {FILE_PATH}")

df = pd.read_excel(FILE_PATH, sheet_name=SHEET_NAME)

use_cols = [c for c in REQUIRED_COLUMNS if c in df.columns]
df_cluster = df[use_cols].dropna().copy()

# Encodage des variables catégorielles
cat_cols = df_cluster.select_dtypes(include="object").columns.tolist()
for col in cat_cols:
    le = LabelEncoder()
    df_cluster[col] = le.fit_transform(df_cluster[col].astype(str))

# Standardisation
scaler = StandardScaler()
X_scaled = scaler.fit_transform(df_cluster)

# KMeans clustering
kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
df_cluster["Cluster"] = kmeans.fit_predict(X_scaled)

# PCA
pca = PCA(n_components=2, random_state=42)
pca_result = pca.fit_transform(X_scaled)
df_cluster["PCA1"] = pca_result[:, 0]
df_cluster["PCA2"] = pca_result[:, 1]

# Descriptions des clusters
cluster_labels = {
    0: "Jeunes cotisants peu sinistrés",
    1: "Adultes avec fréquence de sinistres modérée",
    2: "Seniors à forte cotisation",
    3: "Profils à risque élevé (réclamations élevées)"
}
df_cluster["Description_Cluster"] = df_cluster["Cluster"].map(cluster_labels)

# -----------------------
# VISUALISATION
# -----------------------
plt.figure(figsize=(10, 6))
sns.scatterplot(
    data=df_cluster, x="PCA1", y="PCA2", hue="Description_Cluster",
    palette="Set2", s=40
)
plt.title("Visualisation des clusters (PCA)")
plt.legend(title="Clusters")
plt.tight_layout()

# Sauvegarder le graphique
plt.savefig(OUT_PNG, dpi=150)

# Afficher le graphique à l'écran
plt.show()

# -----------------------
# SAUVEGARDE DES RÉSULTATS
# -----------------------
df_cluster.to_excel(OUT_XLSX, index=False)
print("[OK] Clustering terminé.")
print(f" - Résultats : {OUT_XLSX}")
print(f" - Graphique : {OUT_PNG}")
