# manage_users.py
import os
import bcrypt
import mysql.connector
from dotenv import load_dotenv

load_dotenv()
DB_HOST=os.getenv("DB_HOST","localhost")
DB_USER=os.getenv("DB_USER","root")
DB_PASSWORD=os.getenv("DB_PASSWORD","")
DB_NAME=os.getenv("DB_NAME","mae_clustering")
DB_PORT=int(os.getenv("DB_PORT","3306"))

def add_user(login: str, plain_password: str, role: str="viewer"):
    pw_hash = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode()
    cnx = mysql.connector.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, port=DB_PORT
    )
    cur = cnx.cursor()
    cur.execute(
        "INSERT INTO utilisateurs (login, password_hash, role) VALUES (%s,%s,%s)",
        (login, pw_hash, role)
    )
    cnx.commit()
    cur.close(); cnx.close()
    print(f"[OK] Utilisateur créé: {login} ({role})")

if __name__ == "__main__":
    # ⚠️ adapte ces valeurs :
    add_user(login="admin", plain_password="admin123", role="admin")
