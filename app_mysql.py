# app_mysql.py
import streamlit as st
import pandas as pd
import plotly.express as px
import mysql.connector   
from db import read_sql_df

# ---------- CSS & helpers ----------
def inject_css():
    st.markdown("""
    <style>
      /* Font */
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
      html, body, [class*="css"]  { font-family: 'Inter', sans-serif !important; }

      /* Background global (dégradé + motif subtil) */
      [data-testid="stAppViewContainer"] {
        background: radial-gradient(1000px 600px at 0% 0%, #eef2ff 0%, #f7f8fb 40%, #ffffff 100%),
                    radial-gradient(1200px 700px at 100% 100%, #dbeafe 0%, #f7f8fb 40%, rgba(255,255,255,0) 100%);
        background-attachment: fixed;
      }

      /* Navbar sticky */
      .top-nav {
        position: sticky; top: 0; z-index: 999;
        backdrop-filter: blur(8px);
        background: rgba(255,255,255,.75);
        border-bottom: 1px solid rgba(2,6,23,.08);
        display: flex; align-items:center; gap:14px;
        padding: 10px 14px; border-radius: 0 0 12px 12px;
      }
      .nav-logo {
        width: 36px; height:36px; border-radius: 8px;
        box-shadow: 0 8px 20px rgba(2,6,23,.1);
      }
      .nav-title {
        font-weight: 800; letter-spacing:.2px; color:#0f172a; margin-right:auto;
      }
      .nav-link {
        padding: 8px 12px; border-radius:10px; font-weight:600; color:#0f172a; text-decoration:none;
      }
      .nav-link:hover { background:#eef2ff; }

      /* Container largeur */
      [data-testid="stAppViewContainer"] .main {
        max-width: 1200px;
        padding-top: .6rem;
        padding-bottom: 3rem;
        margin: 0 auto;
      }

      /* Sidebar style */
      [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid rgba(2,6,23,.08);
      }
      [data-testid="stSidebar"] .sidebar-title {
        font-weight:800; color:#0f172a; margin-bottom:.2rem;
      }

      /* Titre gradient */
      .app-title {
        background: linear-gradient(90deg,#1e3a8a 0%, #2563eb 50%, #60a5fa 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-weight: 800; letter-spacing: .3px; margin: 10px 0 0 0;
      }

      /* Cartes KPI */
      .kpi {
        border-radius: 18px; background: #ffffff;
        box-shadow: 8px 8px 24px rgba(2,6,23,.08), -6px -6px 16px rgba(255,255,255,.9);
        padding: 16px 18px; border: 1px solid rgba(2,6,23,.04);
      }
      .kpi h3 { margin:0; font-size:.9rem; color:#64748b; font-weight:600; }
      .kpi h2 { margin:4px 0 0 0; font-size:1.8rem; color:#0f172a; font-weight:800; }

      /* Dataframe head */
      .stDataFrame thead tr th {
        background-color:#f1f5f9 !important; color:#0f172a !important; font-weight:700 !important;
      }

      /* Plot cards */
      [data-testid="stPlotlyChart"] {
        border-radius: 16px; background:#fff; padding: 12px;
        box-shadow: 0 8px 24px rgba(2,6,23,.06); border:1px solid rgba(2,6,23,.04);
      }

      /* Masquer footer/menu */
      #MainMenu {visibility: hidden;}
      footer {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

def navbar():
    st.markdown("""
    <div class="top-nav">
      <img src="https://raw.githubusercontent.com/github/explore/main/topics/mysql/mysql.png" class="nav-logo"/>
      <div class="nav-title">MAE – Données Clients</div>
      <a class="nav-link" href="#vue-generale">Vue générale</a>
      <a class="nav-link" href="#graphiques">Graphiques</a>
      <a class="nav-link" href="#export">Export</a>
    </div>
    """, unsafe_allow_html=True)

def kpi_card(title: str, value: str):
    st.markdown(f"""
    <div class="kpi">
      <h3>{title}</h3>
      <h2>{value}</h2>
    </div>
    """, unsafe_allow_html=True)

# ---------- App ----------
st.set_page_config(layout="wide", page_title="MAE - Vue MySQL")
inject_css()
navbar()

st.markdown("<h1 class='app-title'>MAE – Données Clients (MySQL)</h1>", unsafe_allow_html=True)

@st.cache_data(ttl=600)
def load_clients():
    sql = """
    SELECT id,
           age AS `Âge`,
           sexe AS `Sexe`,
           gouvernorat AS `Gouvernorat`,
           type_contrat AS `Type de Contrat`,
           reclamations_anterieures AS `Réclamations Antérieures`,
           cotisation_tnd AS `Montant Cotisation (TND)`,
           date_inscription AS `Date`
    FROM clients
    """
    df = read_sql_df(sql)
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    return df

df = load_clients()
if df.empty:
    st.warning("Aucune donnée en base. Lance d'abord l'import :  python import_clients_mysql.py")
    st.stop()

# -------- SIDEBAR (filtres) --------
st.sidebar.markdown("### 🎛️ Filtres")
st.sidebar.markdown("<div class='sidebar-title'>Affiner la vue</div>", unsafe_allow_html=True)
sexe_sel = st.sidebar.multiselect("Sexe", sorted(df["Sexe"].dropna().unique()),
                                  default=list(sorted(df["Sexe"].dropna().unique())))
gouv_sel = st.sidebar.multiselect("Gouvernorat", sorted(df["Gouvernorat"].dropna().unique()),
                                  default=list(sorted(df["Gouvernorat"].dropna().unique()))[:8])
ctr_sel  = st.sidebar.multiselect("Type de Contrat", sorted(df["Type de Contrat"].dropna().unique()),
                                  default=list(sorted(df["Type de Contrat"].dropna().unique()))[:5])

mask = pd.Series(True, index=df.index)
if sexe_sel: mask &= df["Sexe"].isin(sexe_sel)
if gouv_sel: mask &= df["Gouvernorat"].isin(gouv_sel)
if ctr_sel:  mask &= df["Type de Contrat"].isin(ctr_sel)
view = df[mask].copy()

# -------- ONGLETs --------
tab1, tab2, tab3 = st.tabs(["📋 Vue générale", "📈 Graphiques", "📦 Export"])

with tab1:
    st.markdown('<a id="vue-generale"></a>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card("Nb clients", f"{len(view):,}".replace(",", " "))
    with c2: kpi_card("Âge moyen", f"{round(view['Âge'].mean(),1) if len(view) else 0}")
    with c3: kpi_card("Réclamations moy.", f"{round(view['Réclamations Antérieures'].mean(),2) if len(view) else 0}")
    with c4: kpi_card("Cotisation moy. (TND)", f"{round(view['Montant Cotisation (TND)'].mean(),1) if len(view) else 0}")

    st.subheader("Tableau (filtré)")
    st.dataframe(view, use_container_width=True, height=360)

with tab2:
    st.markdown('<a id="graphiques"></a>', unsafe_allow_html=True)
    PLOT_TEMPLATE = "plotly_white"

    left, right = st.columns(2)
    with left:
        fig_age = px.histogram(view, x="Âge", nbins=25, title="Répartition des âges", template=PLOT_TEMPLATE)
        fig_age.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_age, use_container_width=True)

    with right:
        fig_rec = px.histogram(view, x="Réclamations Antérieures", nbins=15,
                               title="Réclamations antérieures", template=PLOT_TEMPLATE)
        fig_rec.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_rec, use_container_width=True)

    fig_cotis = px.box(view, x="Gouvernorat", y="Montant Cotisation (TND)",
                       points="all", title="Cotisations par gouvernorat", template=PLOT_TEMPLATE)
    fig_cotis.update_layout(margin=dict(l=10, r=10, t=50, b=10), xaxis_tickangle=-30)
    st.plotly_chart(fig_cotis, use_container_width=True)

with tab3:
    st.markdown('<a id="export"></a>', unsafe_allow_html=True)
    st.write("Télécharge les données filtrées :")
    csv = view.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Export CSV", data=csv, file_name="clients_filtre.csv", mime="text/csv")
