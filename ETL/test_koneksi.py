import os
import psycopg2
import requests


def connect_source():
    return psycopg2.connect(
        host=os.getenv("SOURCE_HOST"),
        port=os.getenv("SOURCE_PORT"),
        database=os.getenv("SOURCE_DB"),
        user=os.getenv("SOURCE_USER"),
        password=os.getenv("SOURCE_PASSWORD")
    )


def connect_target():
    return psycopg2.connect(
        host=os.getenv("TARGET_HOST"),
        port=os.getenv("TARGET_PORT"),
        database=os.getenv("TARGET_DB"),
        user=os.getenv("TARGET_USER"),
        password=os.getenv("TARGET_PASSWORD")
    )


def cek_database(nama, conn):
    cursor = conn.cursor()

    cursor.execute("SELECT current_database()")
    nama_db = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
    """)
    jumlah_tabel = cursor.fetchone()[0]

    print(nama)
    print("Database     :", nama_db)
    print("Jumlah tabel :", jumlah_tabel)
    print("Status       : BERHASIL")

    cursor.close()
    conn.close()


def cek_api_cuaca():
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": -3.31987,
        "longitude": 114.59075,
        "start_date": "2026-01-01",
        "end_date": "2026-01-07",
        "daily": "precipitation_sum",
        "timezone": "Asia/Makassar"
    }

    response = requests.get(url, params=params, timeout=30)
    data = response.json()

    print("API Cuaca Open-Meteo (Banjarmasin)")
    print("Status code  :", response.status_code)

    for tanggal, hujan in zip(data["daily"]["time"], data["daily"]["precipitation_sum"]):
        print(tanggal, ":", hujan, "mm")


print("=== TES KONEKSI ===\n")

cek_database("OLTP", connect_source())
print()
cek_database("DATA WAREHOUSE", connect_target())
print()
cek_api_cuaca()