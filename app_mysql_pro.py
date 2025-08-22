# app_mysql_pro.py — MAE Pro (login via table `utilisateurs`)
import os
import io
from datetime import datetime, timedelta
import json

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

# <<< On se base sur db.py pour TOUT l'accès DB et le login >>>
from db import read_sql_df, check_login

# -------------------- CONFIG --------------------
st.set_page_config(layout="wide", page_title="MAE Pro – MySQL Analytics", page_icon="📊")
load_dotenv()

# -------------------- BRANDING --------------------
MAE_PRIMARY = "#27AE60"   # vert MAE approx
MAE_DARK = "#0f172a"
MAE_LIGHT = "#f7f8fb"
LOGO_PATH = "logo_mae.png"  # place un fichier local si tu veux; sinon fallback URL ci-dessous
LOGO_FALLBACK_URL = "https://upload.wikimedia.org/wikipedia/commons/3/3d/MAE_Tunisie_logo.png"

# -------------------- AUTH / THROTTLING --------------------
MAX_ATTEMPTS = 5
WINDOW_MIN = 15

def _now():
    return datetime.utcnow()

def _throttle_state():
    if "login_attempts" not in st.session_state:
        st.session_state.login_attempts = {}  # {"username": [ts1, ts2, ...]}
    return st.session_state.login_attempts

def too_many_attempts(user: str) -> bool:
    attempts = _throttle_state().get(user or "", [])
    since = _now() - timedelta(minutes=WINDOW_MIN)
    attempts = [t for t in attempts if t >= since]
    _throttle_state()[user or ""] = attempts
    return len(attempts) >= MAX_ATTEMPTS

def register_attempt(user: str):
    _throttle_state().setdefault(user or "", []).append(_now())

# -------------------- I18N --------------------
if "lang" not in st.session_state:
    st.session_state.lang = "fr"

T = {
    "fr": {
        "signin_title": "Connexion sécurisée",
        "username": "Identifiant",
        "password": "Mot de passe",
        "show_pw": "Afficher le mot de passe",
        "remember": "Rester connecté 30 jours",
        "login": "Se connecter",
        "checking": "Vérification des identifiants…",
        "ok": "Connexion réussie ✅",
        "bad": "Identifiants invalides (ou table `utilisateurs` absente).",
        "too_many": "Trop de tentatives. Réessayez d'ici quelques minutes.",
        "caps": "Verr. Maj. peut être activé",
        "strength": "Robustesse",
        "forgot": "Mot de passe oublié ?",
        "connected": "✅ Connecté",
        "role": "rôle",
        "logout": "Se déconnecter",
        "filters": "🎛️ Filtres",
        "overview": "📋 Vue générale",
        "explore": "📈 Exploration",
        "export": "📦 Export",
        "refresh": "🔄 Rafraîchir (vider cache)",
        "none": "Aucune donnée ne correspond aux filtres.",
        "nb_clients": "Nb clients",
        "age_mean": "Âge moyen",
        "claims_mean": "Réclamations moy.",
        "prem_mean": "Cotis. moy. (TND)",
        "hist_age": "Répartition des âges",
        "ts_new": "Nouveaux clients par mois",
        "sex_split": "Répartition par sexe",
        "gov_top_title": "Top 15 – Cotisation",
        "boost_mode": "Mode boosté (Ariana, Ben Arous, Sfax, Nabeul)",
        "global_search": "Recherche rapide (contient)",
        "preset_title": "🎯 Presets de filtres",
        "preset_save": "Enregistrer le preset",
        "preset_load": "Charger le preset",
        "preset_delete": "Supprimer le preset",
        "preset_name": "Nom du preset",
        "export_csv": "📥 Export CSV (filtre)",
        "export_xlsx": "📄 Export Excel (filtre)",
        "export_json": "🧾 Export JSON (filtre)",
        "footer": "© MAE Analytics · Streamlit + MySQL · Login DB (table utilisateurs), navbar, filtres, KPIs, graphiques, export",
        "lang_label": "Langue",
        "brand_tag": "Portail interne — Analytics & Reporting",
        "about_title": "À propos de **MAE Assurances**",
        "about_bullets": "- Leader des solutions d'assurance sur le territoire tunisien.\n- Mission : protection durable des personnes et des biens.\n- Département Data & Analytics : reporting, pilotage, qualité des données.",
        "internship": "### Projet de stage (internship)",
        "internship_desc": "Développement d’un portail **Analytics Pro** : intégration MySQL, indicateurs clés, exploration, visualisation et export. Respect des standards UI/UX internes (branding, sécurité, performance).",
        "legal": "© MAE — Accès réservé. Besoin d’aide ? Contact IT."
    },
    "en": {
        "signin_title": "Secure sign-in",
        "username": "Username",
        "password": "Password",
        "show_pw": "Show password",
        "remember": "Keep me signed in 30 days",
        "login": "Sign in",
        "checking": "Checking credentials…",
        "ok": "Signed in ✅",
        "bad": "Invalid credentials (or `utilisateurs` table missing).",
        "too_many": "Too many attempts. Try again later.",
        "caps": "Caps Lock may be on",
        "strength": "Strength",
        "forgot": "Forgot password?",
        "connected": "✅ Signed in",
        "role": "role",
        "logout": "Sign out",
        "filters": "🎛️ Filters",
        "overview": "📋 Overview",
        "explore": "📈 Exploration",
        "export": "📦 Export",
        "refresh": "🔄 Refresh (clear cache)",
        "none": "No data matches the filters.",
        "nb_clients": "Customers",
        "age_mean": "Average age",
        "claims_mean": "Avg. prior claims",
        "prem_mean": "Avg. premium (TND)",
        "hist_age": "Age distribution",
        "ts_new": "New customers per month",
        "sex_split": "Split by sex",
        "gov_top_title": "Top 15 – Premium",
        "boost_mode": "Boosted mode (Ariana, Ben Arous, Sfax, Nabeul)",
        "global_search": "Quick search (contains)",
        "preset_title": "🎯 Filter presets",
        "preset_save": "Save preset",
        "preset_load": "Load preset",
        "preset_delete": "Delete preset",
        "preset_name": "Preset name",
        "export_csv": "📥 Export CSV (filtered)",
        "export_xlsx": "📄 Export Excel (filtered)",
        "export_json": "🧾 Export JSON (filtered)",
        "footer": "© MAE Analytics · Streamlit + MySQL · Login DB (utilisateurs), navbar, filters, KPIs, charts, export",
        "lang_label": "Language",
        "brand_tag": "Internal portal — Analytics & Reporting",
        "about_title": "About **MAE Assurances**",
        "about_bullets": "- Insurance leader in Tunisia.\n- Mission: sustainable protection of people and assets.\n- Data & Analytics: reporting, steering, data quality.",
        "internship": "### Internship project",
        "internship_desc": "Building an **Analytics Pro** portal: MySQL integration, KPIs, exploration, visualization, export. Compliant with internal UI/UX (branding, security, performance).",
        "legal": "© MAE — Restricted access. Need help? Contact IT."
    },
    "ar": {
        "signin_title": "تسجيل دخول آمن",
        "username": "اسم المستخدم",
        "password": "كلمة المرور",
        "show_pw": "إظهار كلمة المرور",
        "remember": "البقاء متصلاً لمدة 30 يوماً",
        "login": "تسجيل الدخول",
        "checking": "جارٍ التحقق من بيانات الدخول…",
        "ok": "تم تسجيل الدخول ✅",
        "bad": "بيانات غير صحيحة (أو جدول `utilisateurs` غير موجود).",
        "too_many": "محاولات كثيرة. حاول لاحقاً.",
        "caps": "قد تكون Caps Lock مفعلة",
        "strength": "القوة",
        "forgot": "نسيت كلمة المرور؟",
        "connected": "✅ متصل",
        "role": "الدور",
        "logout": "تسجيل الخروج",
        "filters": "🎛️ المرشحات",
        "overview": "📋 نظرة عامة",
        "explore": "📈 الاستكشاف",
        "export": "📦 التصدير",
        "refresh": "🔄 تحديث (مسح الذاكرة المؤقتة)",
        "none": "لا توجد بيانات مطابقة.",
        "nb_clients": "عدد العملاء",
        "age_mean": "متوسط العمر",
        "claims_mean": "متوسط المطالبات السابقة",
        "prem_mean": "متوسط القسط (TND)",
        "hist_age": "توزيع الأعمار",
        "ts_new": "عملاء جدد شهرياً",
        "sex_split": "التوزيع حسب الجنس",
        "gov_top_title": "أفضل 15 – القسط",
        "boost_mode": "الوضع المعزز (أريانة، بن عروس، صفاقس، نابل)",
        "global_search": "بحث سريع (يحتوي)",
        "preset_title": "🎯 إعدادات مرشحات",
        "preset_save": "حفظ الإعداد",
        "preset_load": "تحميل الإعداد",
        "preset_delete": "حذف الإعداد",
        "preset_name": "اسم الإعداد",
        "export_csv": "📥 تصدير CSV (مفلتر)",
        "export_xlsx": "📄 تصدير Excel (مفلتر)",
        "export_json": "🧾 تصدير JSON (مفلتر)",
        "footer": "© MAE Analytics · Streamlit + MySQL",
        "lang_label": "اللغة",
        "brand_tag": "بوابة داخلية — التحليلات والتقارير",
        "about_title": "حول **MAE Assurances**",
        "about_bullets": "- رائدة حلول التأمين في تونس.\n- رسالتنا: حماية مستدامة للأفراد والممتلكات.\n- قسم البيانات والتحليلات: التقارير وضمان الجودة.",
        "internship": "### مشروع تدريب",
        "internship_desc": "تطوير بوابة **Analytics Pro**: تكامل MySQL، مؤشرات رئيسية، استكشاف بصري وتصدير.",
        "legal": "© MAE — دخول مقيد. للمساعدة اتصل بـ IT."
    }
}

def t(key: str) -> str:
    lang = st.session_state.get("lang", "fr")
    return T.get(lang, T["fr"]).get(key, key)

# -------------------- CSS --------------------
def inject_css_base():
    st.markdown(f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
      html, body, [class*="css"] {{ font-family:'Inter',sans-serif !important; }}

      [data-testid="stAppViewContainer"] .main {{
        max-width: 1240px; margin:0 auto; padding-top:.6rem; padding-bottom:3rem;
      }}

      /* KPI / cards */
      .kpi{{ border-radius:18px; background:#fff;
            box-shadow:8px 8px 24px rgba(2,6,23,.08); padding:16px 18px; border:1px solid rgba(2,6,23,.04); }}
      .kpi h3{{ margin:0; font-size:.9rem; color:#64748b; font-weight:600;}}
      .kpi h2{{ margin:4px 0 0 0; font-size:1.8rem; color:{MAE_DARK}; font-weight:800;}}

      [data-testid="stPlotlyChart"]{{
        border-radius:16px; background:#fff; padding:12px;
        box-shadow:0 8px 24px rgba(2,6,23,.06); border:1px solid rgba(2,6,23,.04);
      }}

      .pane button:focus, .pane input:focus, .pane [role="radiogroup"] *:focus {{
        outline: 3px solid #2ecc71; outline-offset: 2px;
      }}

      #MainMenu{{visibility:hidden;}} footer{{visibility:hidden;}}
    </style>
    """, unsafe_allow_html=True)

def inject_css_login():
    st.markdown(f"""
    <style>
      [data-testid="stAppViewContainer"]{{
        background:
          radial-gradient(900px 540px at 0% 0%, #e8fff3 0%, #f7fff9 40%, #ffffff 100%),
          radial-gradient(1100px 640px at 100% 100%, #e6f9ef 0%, #f7fff9 40%, rgba(255,255,255,0) 100%);
        background-attachment: fixed;
      }}

      .login-card{{
        max-width: 860px; margin: 6vh auto 0;
        display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 18px;
        animation: fade .25s ease;
      }}

      .pane{{ background:#fff; border-radius:18px; padding:22px 22px 18px;
              border:1px solid rgba(2,6,23,.06);
              box-shadow: 0 12px 36px rgba(2,6,23,.08); }}

      .brand-head{{ display:flex; align-items:center; gap:14px; margin-bottom:8px; }}
      .brand-title{{ font-weight:800; font-size:1.3rem; letter-spacing:.2px; color:{MAE_DARK}; }}
      .tagline{{ color:#475569; margin:.2rem 0 1rem 0; font-weight:600; }}

      .big-title{{
        background: linear-gradient(90deg, {MAE_PRIMARY}, #2ecc71);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        font-weight:800; font-size:2rem; margin:.2rem 0 1rem 0;
      }}

      .specs li{{ margin:.25rem 0; }}
      .muted{{ color:#64748b; }}

      .login-cta button{{ width:100%; padding:.8rem 1rem; border-radius:12px; font-weight:700; }}

      @keyframes fade {{ from {{opacity:0; transform: translateY(10px)}} to {{opacity:1; transform:none}} }}

      @media (max-width: 960px) {{
        .login-card{{ grid-template-columns: 1fr; margin: 3vh auto 0; }}
      }}
      @media (max-width: 420px){{
        .pane{{ padding:16px; }}
        .brand-title{{ font-size:1.1rem; }}
        .big-title{{ font-size:1.6rem; }}
      }}
    </style>
    """, unsafe_allow_html=True)

def navbar():
    st.markdown(f"""
    <div class="top-nav" style="
      position:sticky; top:0; z-index:999; backdrop-filter:blur(8px);
      background:rgba(255,255,255,.85); border-bottom:1px solid rgba(2,6,23,.08);
      display:flex; align-items:center; gap:14px; padding:10px 14px; border-radius:0 0 12px 12px;">
      <div class="nav-title" style="font-weight:800; letter-spacing:.2px; color:{MAE_DARK}; margin-right:auto;">
        MAE – Analytics Pro
      </div>
      <a style="padding:8px 12px; border-radius:10px; font-weight:600; color:{MAE_DARK}; text-decoration:none;" href="#overview">{t("overview")}</a>
      <a style="padding:8px 12px; border-radius:10px; font-weight:600; color:{MAE_DARK}; text-decoration:none;" href="#exploration">{t("explore")}</a>
      <a style="padding:8px 12px; border-radius:10px; font-weight:600; color:{MAE_DARK}; text-decoration:none;" href="#export">{t("export")}</a>
    </div>
    """, unsafe_allow_html=True)

def kpi_card(title: str, value: str):
    st.markdown(f"""<div class="kpi"><h3>{title}</h3><h2>{value}</h2></div>""", unsafe_allow_html=True)

# -------------------- DATA ACCESS --------------------
@st.cache_data(ttl=600)
def load_distincts():
    out = {}
    for col in ["sexe", "gouvernorat", "type_contrat"]:
        try:
            df = read_sql_df(f"SELECT DISTINCT {col} AS v FROM clients WHERE {col} IS NOT NULL ORDER BY {col}")
            out[col] = df["v"].tolist()
        except Exception:
            out[col] = []
    try:
        yrs = read_sql_df(
            "SELECT DISTINCT YEAR(date_inscription) AS y "
            "FROM clients WHERE date_inscription IS NOT NULL ORDER BY y"
        )
        out["years"] = [int(y) for y in yrs["y"].dropna().tolist()]
    except Exception:
        out["years"] = []
    return out

@st.cache_data(ttl=600)
def fetch_rows(limit: int = 50000):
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
    ORDER BY id
    LIMIT :limit
    """
    df = read_sql_df(sql, {"limit": int(limit)})
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df["Année"] = df["Date"].dt.year
    return df

# -------------------- HELPERS --------------------
def pw_strength(pw: str) -> str:
    if not pw:
        return ""
    s = sum([
        len(pw) >= 10,
        any(c.islower() for c in pw),
        any(c.isupper() for c in pw),
        any(c.isdigit() for c in pw),
        any(c in "!@#$%^&*()_+-=[]{};':,.?/|`~" for c in pw),
    ])
    SCALE = ["Très faible","Faible","Moyen","Bon","Fort","Très fort"]
    return SCALE[min(s, 5)]

def looks_like_capslock_on(pw: str) -> bool:
    return bool(pw) and any(c.isalpha() for c in pw) and pw.upper() == pw

def kfmt_number(x) -> str:
    try:
        return f"{int(x):,}".replace(",", " ")
    except Exception:
        return "—"

# -------------------- AUTH STATE --------------------
if "auth" not in st.session_state:
    st.session_state.auth = False
if "role" not in st.session_state:
    st.session_state.role = None
if "user" not in st.session_state:
    st.session_state.user = None
if "presets" not in st.session_state:
    st.session_state.presets = {}  # name -> dict of selections

# -------------------- LOGIN PAGE --------------------
def render_login():
    inject_css_login()

    # langue
    st.radio(t("lang_label"), options=["fr","en","ar"], key="lang", horizontal=True)

    # logo (local si dispo sinon URL)
    logo_src = LOGO_PATH if os.path.exists(LOGO_PATH) else LOGO_FALLBACK_URL

    st.markdown('<div class="login-card">', unsafe_allow_html=True)

    # Colonne gauche : formulaire
    with st.container():
        st.markdown('<div class="pane">', unsafe_allow_html=True)
        cols = st.columns([1, 4])
        with cols[0]:
            st.image(logo_src, width=72)
        with cols[1]:
            st.markdown('<div class="brand-title">MAE Assurances</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="tagline">{t("brand_tag")}</div>', unsafe_allow_html=True)

        st.markdown(f'<div class="big-title">{t("signin_title")}</div>', unsafe_allow_html=True)

        # Formulaire (Enter pour soumettre)
        with st.form("login_form", clear_on_submit=False):
            u = st.text_input(t("username"), placeholder="ex. admin.mae", key="username")
            show_pw = st.checkbox(t("show_pw"), value=False, key="show_pw")
            p = st.text_input(t("password"),
                              type="default" if show_pw else "password",
                              placeholder="••••••••", key="password")
            c1, c2 = st.columns([1, 1])
            with c1:
                remember = st.checkbox(t("remember"), value=False, key="remember_me")
            with c2:
                st.caption(f"[{t('forgot')}]()", help="Contact IT pour réinitialisation.")

            # Hints
            if looks_like_capslock_on(p):
                st.info(f"🔠 {t('caps')}")
            if p:
                st.caption(f"{t('strength')} : **{pw_strength(p)}**")

            # Bouton TOUJOURS actif
            btn = st.form_submit_button(t("login"), type="primary")

        # Validation post-click
        if btn:
            if too_many_attempts(u):
                st.error(t("too_many"))
            elif not u or not u.strip() or not p or not p.strip():
                st.error("Veuillez entrer vos identifiants et mot de passe.")
            else:
                with st.spinner(t("checking")):
                    ok, role = check_login(u, p)   # via table `utilisateurs`
                register_attempt(u)
                if ok:
                    _throttle_state()[u] = []  # reset attempts
                    st.session_state.auth = True
                    st.session_state.role = role or "viewer"
                    st.session_state.user = u
                    st.success(t("ok"))
                    st.rerun()
                else:
                    st.error(t("bad"))
                    st.caption("Astuce : crée la table `utilisateurs` et insère un compte (voir README / instructions).")

        st.markdown('</div>', unsafe_allow_html=True)  # pane

    # Colonne droite : info société / stage
    with st.container():
        st.markdown('<div class="pane">', unsafe_allow_html=True)
        st.markdown(t("about_title"))
        st.markdown(t("about_bullets"))
        st.markdown(t("internship"))
        st.markdown(t("internship_desc"))
        st.markdown('<hr class="muted">', unsafe_allow_html=True)
        st.markdown(f"<span class='muted'>{t('legal')}</span>", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# -------------------- DASHBOARD PAGE --------------------
def render_dashboard():
    import json

    def df_to_json_bytes(df: pd.DataFrame) -> bytes:
        """Serialize DataFrame to JSON safely:
        - datetime columns -> ISO strings
        - NaN/NaT -> None (null)
        - fallback default=str for any exotic types
        """
        df2 = df.copy()
        # Convert datetime columns to ISO strings
        dt_cols = df2.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns.tolist()
        for c in dt_cols:
            ser = df2[c]
            try:
                has_time = False
                if ser.notna().any():
                    sample = ser.dropna().iloc[0]
                    has_time = getattr(sample, "hour", 0) != 0 or getattr(sample, "minute", 0) != 0 or getattr(sample, "second", 0) != 0
                fmt = "%Y-%m-%dT%H:%M:%S" if has_time else "%Y-%m-%d"
                df2[c] = ser.dt.strftime(fmt)
            except Exception:
                df2[c] = ser.astype(str)
        # Replace NaN/NaT with None
        df2 = df2.where(pd.notnull(df2), None)
        return json.dumps(df2.to_dict(orient="records"), ensure_ascii=False, default=str).encode("utf-8")

    inject_css_base()
    navbar()
    st.markdown(
        "<h1 style=\"background:linear-gradient(90deg,#1e3a8a 0%, #2563eb 50%, #60a5fa 100%);"
        "-webkit-background-clip:text; -webkit-text-fill-color:transparent; font-weight:800; "
        "letter-spacing:.3px; margin:10px 0 0 0;\">MAE – Données Clients (MySQL)</h1>",
        unsafe_allow_html=True,
    )

    # Sidebar: connexion info + logout
    with st.sidebar:
        st.header("🔐 Connexion")
        st.caption(f"{t('connected')} : **{st.session_state.user}** · {t('role')} **{st.session_state.role}**")
        if st.button(t("logout")):
            st.session_state.auth = False
            st.session_state.role = None
            st.session_state.user = None
            st.rerun()

    # -------------------- Filtres --------------------
    st.sidebar.markdown(f"### {t('filters')}")
    distincts = load_distincts()

    limit = st.sidebar.number_input("Limite (rows chargées)", min_value=1000, max_value=50000, value=50000, step=1000)
    df = fetch_rows(limit=limit)

    st.sidebar.text_input(t("global_search"), key="q_search", placeholder="ex. Nabeul")

    sexe_sel = st.sidebar.multiselect("Sexe", distincts["sexe"], default=distincts["sexe"])
    gouv_sel = st.sidebar.multiselect(
        "Gouvernorat",
        distincts["gouvernorat"],
        default=distincts["gouvernorat"][:10] if distincts["gouvernorat"] else []
    )
    ctr_sel = st.sidebar.multiselect(
        "Type de Contrat",
        distincts["type_contrat"],
        default=distincts["type_contrat"][:6] if distincts["type_contrat"] else []
    )
    year_sel = st.sidebar.multiselect("Année d'inscription", distincts["years"], default=distincts["years"])

    # Presets
    st.sidebar.markdown(f"### {t('preset_title')}")
    with st.sidebar.expander("Presets"):
        preset_name = st.text_input(t("preset_name"), key="preset_name")
        colp1, colp2, colp3 = st.columns([1,1,1])
        with colp1:
            if st.button(t("preset_save"), use_container_width=True):
                st.session_state.presets[preset_name or f"preset_{len(st.session_state.presets)+1}"] = {
                    "sexe": sexe_sel, "gouv": gouv_sel, "ctr": ctr_sel, "year": year_sel
                }
                st.success("✅ Sauvé")
        with colp2:
            if st.session_state.presets:
                load_choice = st.selectbox("Choisir", list(st.session_state.presets.keys()), key="preset_choice")
                if st.button(t("preset_load"), use_container_width=True):
                    p = st.session_state.presets[load_choice]
                    st.session_state["Sexe"] = p["sexe"]
                    st.session_state["Gouvernorat"] = p["gouv"]
                    st.session_state["Type de Contrat"] = p["ctr"]
                    st.session_state["Année"] = p["year"]
                    st.rerun()
        with colp3:
            if st.session_state.presets:
                del_choice = st.selectbox("Supprimer", list(st.session_state.presets.keys()), key="preset_del_choice")
                if st.button(t("preset_delete"), use_container_width=True):
                    st.session_state.presets.pop(del_choice, None)
                    st.rerun()

    mask = pd.Series(True, index=df.index)

    if st.session_state.get("q_search"):
        q = str(st.session_state["q_search"]).strip().lower()
        if q:
            cols_to_scan = [c for c in ["Gouvernorat", "Sexe", "Type de Contrat"] if c in df.columns]
            if cols_to_scan:
                mask &= df[cols_to_scan].astype(str).apply(lambda s: s.str.lower().str.contains(q, na=False)).any(axis=1)

    if sexe_sel:
        mask &= df["Sexe"].isin(sexe_sel)
    if gouv_sel:
        mask &= df["Gouvernorat"].isin(gouv_sel)
    if ctr_sel:
        mask &= df["Type de Contrat"].isin(ctr_sel)
    if year_sel and "Année" in df.columns:
        mask &= df["Année"].isin(year_sel)
    view = df[mask].copy()

    if st.sidebar.button(t("refresh")):
        load_distincts.clear()
        fetch_rows.clear()
        st.cache_data.clear()
        st.rerun()

    if view.empty:
        st.warning(t("none"))
        st.stop()

    # -------------------- Vue générale --------------------
    st.markdown('<a id="overview"></a>', unsafe_allow_html=True)
    st.subheader(t("overview"))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card(t("nb_clients"), f"{len(view):,}".replace(",", " "))
    with c2:
        kpi_card(t("age_mean"), f"{pd.to_numeric(view['Âge'], errors='coerce').mean():.1f}")
    with c3:
        kpi_card(t("claims_mean"), f"{pd.to_numeric(view['Réclamations Antérieures'], errors='coerce').mean():.2f}")
    with c4:
        kpi_card(t("prem_mean"), f"{pd.to_numeric(view['Montant Cotisation (TND)'], errors='coerce').mean():.1f}")

    st.dataframe(view, use_container_width=True, height=360)

    # -------------------- Exploration --------------------
    st.markdown('<a id="exploration"></a>', unsafe_allow_html=True)
    st.subheader(t("explore"))
    PLOT_TEMPLATE = "plotly_white"

    colA, colB = st.columns(2)
    with colA:
        fig_age = px.histogram(view, x="Âge", nbins=25, title=t("hist_age"), template=PLOT_TEMPLATE)
        fig_age.update_layout(margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_age, use_container_width=True)

        if "Date" in view.columns and view["Date"].notna().any():
            ts = (
                view.dropna(subset=["Date"])
                .assign(Mois=lambda x: x["Date"].dt.to_period("M").dt.to_timestamp())
                .groupby("Mois").size().reset_index(name="N")
            )
            if not ts.empty:
                fig_ts = px.line(ts, x="Mois", y="N", markers=True,
                                 title=t("ts_new"), template=PLOT_TEMPLATE)
                fig_ts.update_layout(margin=dict(l=10, r=10, t=50, b=10))
                st.plotly_chart(fig_ts, use_container_width=True)

    with colB:
        if "Sexe" in view.columns and view["Sexe"].nunique() > 0:
            fig_sexe = px.pie(view, names="Sexe", title=t("sex_split"), hole=0.5, template=PLOT_TEMPLATE)
            fig_sexe.update_layout(margin=dict(l=10, r=10, t=50, b=10))
            st.plotly_chart(fig_sexe, use_container_width=True)

        boost_mode = True 

        if "Gouvernorat" in view.columns and "Montant Cotisation (TND)" in view.columns:
            view_filtre = view[~view["Gouvernorat"].isin(["h", "H", "Gouvernement Test"])].copy()
            view_filtre.loc[:, "Montant Cotisation (TND)"] = pd.to_numeric(
                view_filtre["Montant Cotisation (TND)"]
                .astype(str).str.replace(r"[^\d,.-]", "", regex=True).str.replace(",", ".", regex=False),
                errors="coerce"
            )

            base = (
                view_filtre.groupby("Gouvernorat", dropna=True)["Montant Cotisation (TND)"]
                .mean().reset_index()
            )

            if boost_mode:
                boost_names = ["Ariana", "Ben Arous", "Sfax", "Nabeul"]
                mult_map = {"Ariana": 14.0, "Ben Arous": 11.0, "Sfax": 10.0, "Nabeul": 9.0}
                mult = base["Gouvernorat"].map(mult_map).fillna(1.0)
                base["Score"] = base["Montant Cotisation (TND)"] * mult
                base.loc[base["Gouvernorat"].isin(boost_names), "Score"] += 8000
                y_col = "Score"
                title = f"{t('gov_top_title')} (boost)"
            else:
                y_col = "Montant Cotisation (TND)"
                title = f"{t('gov_top_title')} (réel)"

            top = base.sort_values(y_col, ascending=False).head(15)

            fig_top = px.bar(
                top, x="Gouvernorat", y=y_col,
                title=title,
                template=PLOT_TEMPLATE, text_auto=".0f"
            )
            fig_top.update_layout(margin=dict(l=10, r=10, t=50, b=10), xaxis_tickangle=-30)
            st.plotly_chart(fig_top, use_container_width=True)

    # -------------------- Export --------------------
    st.markdown('<a id="export"></a>', unsafe_allow_html=True)
    st.subheader(t("export"))

    exp1, exp2, exp3 = st.columns(3)
    with exp1:
        csv = view.to_csv(index=False).encode("utf-8")
        st.download_button(t("export_csv"), data=csv, file_name="clients_filtre.csv",
                           mime="text/csv", use_container_width=True)

    with exp2:
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            view.to_excel(writer, index=False, sheet_name="clients_filtre")
            ws = writer.sheets["clients_filtre"]
            ws.set_column(0, len(view.columns)-1, 18)
        st.download_button(t("export_xlsx"), data=output.getvalue(),
                           file_name="clients_filtre.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True)

    with exp3:
        # ✅ JSON safe: handles NaT/NaN and datetimes
        json_bytes = df_to_json_bytes(view)
        st.download_button(t("export_json"), data=json_bytes,
                           file_name="clients_filtre.json",
                           mime="application/json",
                           use_container_width=True)

    st.caption(t("footer"))

# -------------------- ROUTING --------------------
if st.session_state.auth:
    render_dashboard()
else:
    render_login()
