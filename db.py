import os
import mysql.connector

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "Isha2007"),
    "database": os.getenv("DB_NAME", "idea_forge"),
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)
