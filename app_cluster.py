import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from io import BytesIO

st.set_page_config(layout="wide")
st.title("📊 Dashboard de Clustering - MAE")

# =========================
# 1) DATA LOADING + CLUSTER
# =========================
@st.cache_data
def load_data():
    df = pd.read_excel("Base_Donnees_MAE_Tunisie_stage.xlsx")

    # Keep extra columns for filters & map when present
    keep_cols = [
        "Âge", "Sexe", "Réclamations Antérieures", "Montant Cotisation (TND)",
        "Gouvernorat", "Type de Contrat", "Date"
    ]
    keep_cols = [c for c in keep_cols if c in df.columns]
    df = df[keep_cols].dropna(subset=["Âge", "Sexe", "Réclamations Antérieures", "Montant Cotisation (TND)"]).copy()

    # Clustering pipeline (same as before)
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA

    df["Sexe"] = LabelEncoder().fit_transform(df["Sexe"])
    X = StandardScaler().fit_transform(
        df[["Âge", "Sexe", "Réclamations Antérieures", "Montant Cotisation (TND)"]]
    )

    clusters = KMeans(n_clusters=4, random_state=42, n_init=10).fit_predict(X)
    pca = PCA(n_components=2).fit_transform(X)

    df["Cluster"] = clusters
    df["PCA1"] = pca[:, 0]
    df["PCA2"] = pca[:, 1]

    # Parse Date if available
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    return df

df = load_data()

# =========================
# 2) CLUSTER LABELS & DESC
# =========================
cluster_labels = {
    0: "🟢 Jeunes cotisants peu sinistrés",
    1: "🟠 Adultes avec fréquence de sinistres modérée",
    2: "🔵 Seniors à forte cotisation",
    3: "🟣 Profils à risque élevé (réclamations élevées)"
}
cluster_descriptions = {
    0: "Âge bas, cotisation faible, peu de réclamations. Jeunes clients récents à faible risque.",
    1: "Âge moyen, cotisation moyenne, réclamations modérées. Clients actifs et réguliers.",
    2: "Âge élevé, cotisation forte, peu de réclamations. Clients seniors rentables.",
    3: "Âge variable, cotisation élevée, réclamations fréquentes. Clients à surveiller (risque élevé)."
}

# =========================
# 3) FILTERS (SIDEBAR)
# =========================
st.sidebar.header("🔎 Filtres")

# Cluster by description
selected_label = st.sidebar.selectbox("Cluster :", list(cluster_labels.values()))
selected_cluster = next(k for k, v in cluster_labels.items() if v == selected_label)

# Region filter
regions = sorted(df["Gouvernorat"].dropna().unique()) if "Gouvernorat" in df.columns else []
selected_regions = st.sidebar.multiselect("Gouvernorat :", regions, default=regions[:5] if regions else [])

# Contract filter
contrats = sorted(df["Type de Contrat"].dropna().unique()) if "Type de Contrat" in df.columns else []
selected_contrats = st.sidebar.multiselect("Type de Contrat :", contrats, default=contrats[:5] if contrats else [])

# Date filter
date_range = None
if "Date" in df.columns and df["Date"].notna().any():
    min_d, max_d = df["Date"].min(), df["Date"].max()
    date_range = st.sidebar.date_input("Période :", (min_d.date(), max_d.date()))

# Apply filters
filtered = df[df["Cluster"] == selected_cluster].copy()
if selected_regions:
    filtered = filtered[filtered["Gouvernorat"].isin(selected_regions)]
if selected_contrats:
    filtered = filtered[filtered["Type de Contrat"].isin(selected_contrats)]
if date_range and isinstance(date_range, tuple) and len(date_range) == 2 and "Date" in filtered.columns:
    d1, d2 = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    filtered = filtered[(filtered["Date"] >= d1) & (filtered["Date"] <= d2)]

st.markdown(f"**📝 Description du cluster :** {cluster_descriptions[selected_cluster]}")

# =========================
# 4) KPIs + CHARTS
# =========================
col1, col2 = st.columns(2)
with col1:
    st.metric("Âge moyen", round(filtered["Âge"].mean(), 1) if len(filtered) else 0)
    st.metric("Réclamations moyennes", round(filtered["Réclamations Antérieures"].mean(), 2) if len(filtered) else 0)
with col2:
    st.metric("Cotisation moyenne (TND)", round(filtered["Montant Cotisation (TND)"].mean(), 1) if len(filtered) else 0)
    st.metric("Nb de clients", len(filtered))

st.subheader("📌 Répartition par âge")
st.plotly_chart(px.histogram(filtered, x="Âge", nbins=20), use_container_width=True)

st.subheader("📌 Répartition des cotisations")
st.plotly_chart(px.box(filtered, y="Montant Cotisation (TND)", points="all"), use_container_width=True)

st.subheader("📌 Répartition PCA (globale)")
st.plotly_chart(
    px.scatter(
        df, x="PCA1", y="PCA2",
        color=df["Cluster"].map(cluster_labels),
        title="Visualisation globale des clusters"
    ),
    use_container_width=True
)

# =========================
# 5) MAP (by Gouvernorat)
# =========================
st.subheader("🗺️ Carte des clients (par gouvernorat)")
if "Gouvernorat" in filtered.columns and not filtered.empty:
    gov_coords = {
        "Tunis": (36.8065, 10.1815), "Ariana": (36.8665, 10.1647), "Ben Arous": (36.7435, 10.2310),
        "Manouba": (36.8070, 10.0970), "Nabeul": (36.4510, 10.7350), "Bizerte": (37.2746, 9.8739),
        "Beja": (36.7333, 9.1833), "Jendouba": (36.5011, 8.7802), "Kef": (36.1820, 8.7140),
        "Siliana": (36.0833, 9.3667), "Zaghouan": (36.4000, 10.1500), "Sousse": (35.8256, 10.6360),
        "Monastir": (35.7770, 10.8262), "Mahdia": (35.5039, 11.0622), "Sfax": (34.7390, 10.7600),
        "Kairouan": (35.6781, 10.0963), "Kasserine": (35.1676, 8.8365), "Sidi Bouzid": (35.0382, 9.4849),
        "Gafsa": (34.4310, 8.7757), "Tozeur": (33.9197, 8.1335), "Kebili": (33.7053, 8.9653),
        "Gabes": (33.8815, 10.0982), "Medenine": (33.3399, 10.4940), "Tataouine": (32.9297, 10.4518)
    }
    tmp = filtered.copy()
    tmp["lat"] = tmp["Gouvernorat"].map(lambda g: gov_coords.get(g, (np.nan, np.nan))[0])
    tmp["lon"] = tmp["Gouvernorat"].map(lambda g: gov_coords.get(g, (np.nan, np.nan))[1])

    tmp = tmp.dropna(subset=["lat", "lon"])
    if not tmp.empty:
        st.plotly_chart(
            px.scatter_mapbox(
                tmp,
                lat="lat", lon="lon",
                color=tmp["Cluster"].map(cluster_labels),
                hover_name="Gouvernorat",
                hover_data={"lat": False, "lon": False, "Âge": True, "Réclamations Antérieures": True, "Montant Cotisation (TND)": True},
                zoom=5, height=450
            ).update_layout(mapbox_style="open-street-map", margin=dict(l=0, r=0, t=40, b=0)),
            use_container_width=True
        )
    else:
        st.info("Aucune coordonnée utilisable après filtrage.")
else:
    st.info("Pas de colonne 'Gouvernorat' disponible pour la carte.")

# =========================
# 6) EXPORTS (PDF & CSV)
# =========================
def make_pdf_summary(df_sub, title):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import cm
    except ImportError:
        st.info("Pour le PDF, installe d’abord reportlab :  pip install reportlab")
        return None

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2*cm, h-2*cm, title)

    c.setFont("Helvetica", 10)
    y = h-3*cm
    lines = [
        f"Nb de clients: {len(df_sub)}",
        f"Âge moyen: {df_sub['Âge'].mean():.1f}",
        f"Réclamations moyennes: {df_sub['Réclamations Antérieures'].mean():.2f}",
        f"Cotisation moyenne (TND): {df_sub['Montant Cotisation (TND)'].mean():.1f}"
    ]
    for line in lines:
        c.drawString(2*cm, y, line)
        y -= 0.7*cm

    c.showPage()
    c.save()
    buf.seek(0)
    return buf

colA, colB = st.columns(2)
with colA:
    pdf_buf = make_pdf_summary(filtered, f"Rapport Cluster - {cluster_labels[selected_cluster]}")
    if pdf_buf is not None:
        st.download_button(
            "📄 Exporter un rapport PDF (vue filtrée)",
            data=pdf_buf,
            file_name=f"rapport_cluster_{selected_cluster}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
with colB:
    st.download_button(
        "📥 Télécharger les données de ce cluster (CSV)",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name=f"cluster_{selected_cluster}_clients.csv",
        mime="text/csv",
        use_container_width=True
    )

# =========================
# 7) ALERTS (claims rising)
# =========================
st.subheader("🚨 Alerts")
alert_shown = False
if "Date" in filtered.columns and filtered["Date"].notna().any():
    temp = filtered.dropna(subset=["Date"]).copy()
    temp["month"] = temp["Date"].dt.to_period("M").dt.to_timestamp()
    monthly = temp.groupby("month")["Réclamations Antérieures"].mean().reset_index()
    if len(monthly) >= 4:
        last = monthly.iloc[-1]["Réclamations Antérieures"]
        prev3 = monthly.iloc[-4:-1]["Réclamations Antérieures"].mean()
        if pd.notna(last) and pd.notna(prev3) and prev3 > 0 and (last - prev3) / prev3 >= 0.25:
            st.error("📈 Hausse des réclamations ce mois-ci (+25% vs. moyenne des 3 mois précédents).")
            alert_shown = True

if not alert_shown:
    base_mean = df["Réclamations Antérieures"].mean()
    cl_mean = filtered["Réclamations Antérieures"].mean() if len(filtered) else 0
    if pd.notna(base_mean) and pd.notna(cl_mean) and cl_mean > base_mean * 1.25:
        st.warning("⚠️ Ce cluster a une sinistralité supérieure de +25% à la moyenne globale.")
    else:
        st.success("✅ Aucun signal de hausse anormale des réclamations sur cette vue.")

# =========================
# 8) PREDICTION (sidebar)
# =========================
from sklearn.ensemble import RandomForestClassifier

X = df[["Âge", "Sexe", "Réclamations Antérieures", "Montant Cotisation (TND)"]]
y = df["Cluster"]
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X, y)

st.sidebar.header("🧪 Tester un nouveau client")
age_input = st.sidebar.number_input("Âge", min_value=18, max_value=100, value=35)
sexe_input = st.sidebar.selectbox("Sexe", ["Homme", "Femme"])
reclamations_input = st.sidebar.number_input("Réclamations antérieures", min_value=0, max_value=20, value=1)
cotisation_input = st.sidebar.number_input("Montant de cotisation (TND)", min_value=0.0, max_value=50000.0, value=600.0)

sexe_encoded = 1 if sexe_input == "Homme" else 0
new_data = pd.DataFrame([[age_input, sexe_encoded, reclamations_input, cotisation_input]],
                        columns=X.columns)
predicted_cluster = model.predict(new_data)[0]
predicted_label = cluster_labels[predicted_cluster]
predicted_desc = cluster_descriptions[predicted_cluster]

st.sidebar.markdown("---")
st.sidebar.subheader("🧠 Prédiction du cluster")
st.sidebar.success(f"{predicted_label}")
st.sidebar.markdown(f"**Description :** {predicted_desc}")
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
