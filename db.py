import mysql.connector
from config import Config

def get_db():
    return mysql.connector.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASS,
        database=Config.DB_NAME
    )

def query_db(query, params=None, fetchone=False):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(query, params or ())
    
    result = cursor.fetchone() if fetchone else cursor.fetchall()
    
    db.commit()
    cursor.close()
    db.close()
    
    return result