# db.py
import os
from typing import Optional, Tuple, Dict, Any, Iterable, List

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Facultatif mais recommandé pour le login sécurisé
try:
    import bcrypt  # pip install bcrypt
except Exception:  # bcrypt non installé -> on gérera plus bas
    bcrypt = None

# -------------------------------------------------------------------
# Chargement config (.env)
# -------------------------------------------------------------------
load_dotenv()

DB_URL = os.getenv("DB_URL")  # ex: mysql+pymysql://user:pass@host:3306/dbname

if not DB_URL:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "mae_clustering")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# -------------------------------------------------------------------
# Moteur SQLAlchemy
# -------------------------------------------------------------------
engine = create_engine(
    DB_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    future=True,
)

# Déduire le nom du schéma (base) pour les requêtes sur information_schema
DEFAULT_SCHEMA = os.getenv("DB_NAME", None)
if not DEFAULT_SCHEMA:
    # essaie de récupérer depuis l'URL si DB_NAME n'est pas dans .env
    try:
        DEFAULT_SCHEMA = DB_URL.rsplit("/", 1)[1].split("?")[0]
    except Exception:
        DEFAULT_SCHEMA = None


# -------------------------------------------------------------------
# Helpers SQL
# -------------------------------------------------------------------
def read_sql_df(sql: str, params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """Retourne un DataFrame pour une requête SQL."""
    with engine.begin() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def execute_sql(sql: str, params: Optional[Dict[str, Any]] = None) -> None:
    """Exécute une requête SQL (INSERT/UPDATE/DELETE...)."""
    with engine.begin() as conn:
        conn.execute(text(sql), params or {})


def fetch_one(sql: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Retourne un seul enregistrement (dict) ou None."""
    with engine.begin() as conn:
        row = conn.execute(text(sql), params or {}).mappings().first()
        return dict(row) if row else None


def fetch_all(sql: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Retourne une liste de dicts."""
    with engine.begin() as conn:
        rows = conn.execute(text(sql), params or {}).mappings().all()
        return [dict(r) for r in rows]


# -------------------------------------------------------------------
# Authentification basée sur la table `utilisateurs`
#   - schéma attendu : id, login (UNIQUE), password_hash (VARCHAR), role
#   - si `password` (clair) existe aussi, on l’accepte en fallback
# -------------------------------------------------------------------
def _table_columns(schema: Optional[str], table: str) -> Iterable[str]:
    """Retourne la liste des colonnes d'une table en interrogeant information_schema."""
    sch = schema or DEFAULT_SCHEMA
    if not sch:
        return []
    rows = fetch_all(
        """
        SELECT COLUMN_NAME
        FROM information_schema.columns
        WHERE table_schema = :sch AND table_name = :tbl
        """,
        {"sch": sch, "tbl": table},
    )
    return [r["COLUMN_NAME"] for r in rows]


def check_login(username: str, password: str) -> Tuple[bool, Optional[str]]:
    """
    Vérifie le couple (login, password) contre la table `utilisateurs`.
    - Privilégie la colonne `password_hash` (bcrypt).
    - Si elle n'existe pas, essaye `password` (mot de passe en clair).
    Retourne (ok, role) où role est par ex. 'admin'/'analyste'/'viewer'.
    """
    cols = set(_table_columns(DEFAULT_SCHEMA, "utilisateurs"))
    if not cols:
        # table manquante
        return False, None

    # Préparer une requête robuste selon les colonnes disponibles
    select_cols = ["id", "login", "role"]
    if "password_hash" in cols:
        select_cols.append("password_hash")
    if "password" in cols:
        select_cols.append("password")

    sql = f"""
        SELECT {", ".join(select_cols)}
        FROM utilisateurs
        WHERE login = :login
        LIMIT 1
    """
    user = fetch_one(sql, {"login": username})
    if not user:
        return False, None

    # 1) bcrypt si possible
    if "password_hash" in user and user["password_hash"]:
        if bcrypt is None:
            # bcrypt non installé : on refuse par sécurité
            return False, None
        try:
            ok = bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8"))
            return (ok, user.get("role") if ok else None)
        except Exception:
            return False, None

    # 2) fallback sur mot de passe en clair (si la colonne existe)
    if "password" in user and user["password"] is not None:
        ok = (password == user["password"])
        return (ok, user.get("role") if ok else None)

    # Rien de valide à comparer
    return False, None


def create_user(login: str, password: str, role: str = "viewer") -> None:
    """
    Crée un utilisateur avec hash bcrypt dans `utilisateurs`.
    Utilise `password_hash`. Nécessite le module `bcrypt`.
    """
    if bcrypt is None:
        raise RuntimeError("Le module 'bcrypt' n'est pas installé. Installe-le pour créer des utilisateurs hachés.")
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()
    execute_sql(
        """
        INSERT INTO utilisateurs (login, password_hash, role)
        VALUES (:login, :ph, :role)
        """,
        {"login": login, "ph": hashed, "role": role},
    )
