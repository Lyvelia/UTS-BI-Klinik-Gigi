import os
from decimal import Decimal

import pandas as pd
import psycopg2
import streamlit as st


def buat_koneksi():
    return psycopg2.connect(
        host=os.getenv("TARGET_HOST"),
        port=os.getenv("TARGET_PORT"),
        database=os.getenv("TARGET_DB"),
        user=os.getenv("TARGET_USER"),
        password=os.getenv("TARGET_PASSWORD")
    )


# Hasil query disimpan 1 jam agar dashboard tidak membaca ulang 1 juta baris setiap klik
@st.cache_data(ttl=3600, show_spinner="Mengambil data dari data warehouse...")
def query(sql, parameter=None):
    conn = buat_koneksi()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, parameter)
        kolom = [k[0] for k in cursor.description]
        df = pd.DataFrame(cursor.fetchall(), columns=kolom)
        cursor.close()
    finally:
        conn.close()

    for nama in df.columns:
        if df[nama].map(lambda v: isinstance(v, Decimal)).any():
            df[nama] = df[nama].astype(float)
    return df