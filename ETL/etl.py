import io
import os
import sys
import glob
import time
import numpy as np
import pandas as pd
import psycopg2
import requests
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from psycopg2.extras import execute_values

WITA = ZoneInfo("Asia/Makassar")
FOLDER_DATA = "DATA"
TGL_AWAL_DATA = date(2023, 1, 1)
TGL_AWAL_WAKTU = date(2022, 1, 1)
TGL_AKHIR_WAKTU = date(2026, 12, 31)

NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

PETA_STATUS = {
    "selesai": "hadir",
    "tidak datang": "no_show",
    "dibatalkan": "batal",
    "batal": "batal"
}


def waktu_sekarang():
    return datetime.now(WITA).replace(tzinfo=None)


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


def baca_tabel(conn, query, params=None):
    cursor = conn.cursor()
    cursor.execute(query, params)
    kolom = [k[0] for k in cursor.description]
    df = pd.DataFrame(cursor.fetchall(), columns=kolom)
    cursor.close()
    return df


def tampilkan_hasil_test(nomor, judul, before, expected, actual, lulus):
    print("\n" + str(nomor) + ". " + judul)
    print("Before   :", before)
    print("Expected :", expected)
    print("Actual   :", actual)
    print("Status   :", "PASS" if lulus else "FAIL")


def tentukan_rentang(target, argumen):
    if len(argumen) > 1:
        tgl_sampai = datetime.strptime(argumen[1], "%Y-%m-%d").date()
    else:
        tgl_sampai = waktu_sekarang().date() - timedelta(days=1)

    cursor = target.cursor()
    cursor.execute("""
        SELECT MAX(w.tanggal)
        FROM dw.fact_janji_temu f
        JOIN dw.dim_waktu w ON f.tgl_janji_key = w.waktu_key
    """)
    tgl_terakhir = cursor.fetchone()[0]
    cursor.close()

    if tgl_terakhir is None:
        return "full", TGL_AWAL_DATA, tgl_sampai

    return "incremental", tgl_terakhir + timedelta(days=1), tgl_sampai


def catat_log_mulai(target, jenis_load):
    cursor = target.cursor()
    cursor.execute("""
        INSERT INTO dw.etl_log (waktu_mulai, jenis_load, status)
        VALUES (%s, %s, 'BERJALAN')
        RETURNING id_log
    """, (waktu_sekarang(), jenis_load))
    id_log = cursor.fetchone()[0]
    target.commit()
    cursor.close()
    return id_log


def catat_log_selesai(target, id_log, status, baris_baru, keterangan):
    cursor = target.cursor()
    cursor.execute("""
        UPDATE dw.etl_log
        SET waktu_selesai = %s,
            status = %s,
            baris_fact_baru = %s,
            keterangan = %s
        WHERE id_log = %s
    """, (waktu_sekarang(), status, baris_baru, keterangan, id_log))
    target.commit()
    cursor.close()


def baca_libur():
    semua_sheet = pd.read_excel(os.path.join(FOLDER_DATA, "libur_nasional_2023_2026.xlsx"), sheet_name=None)
    libur = pd.concat(semua_sheet.values(), ignore_index=True)
    libur["tanggal"] = pd.to_datetime(libur["tanggal"])
    return libur, len(semua_sheet)


def baca_log_reminder(tgl_mulai, tgl_sampai):
    bulan_awal = (tgl_mulai - timedelta(days=1)).strftime("%Y-%m")
    bulan_akhir = tgl_sampai.strftime("%Y-%m")

    daftar = []
    for nama_file in sorted(glob.glob(os.path.join(FOLDER_DATA, "log_reminder", "log_reminder_*.csv"))):
        bulan = os.path.basename(nama_file)[13:20]
        if bulan_awal <= bulan <= bulan_akhir:
            daftar.append(pd.read_csv(nama_file, dtype=str))

    if len(daftar) == 0:
        return pd.DataFrame(columns=["id_pesan", "no_janji", "no_tujuan", "waktu_kirim", "status_kirim"]), 0

    return pd.concat(daftar, ignore_index=True), len(daftar)


def ambil_cuaca(cabang, tgl_mulai, tgl_sampai):
    hasil = []
    kota_unik = cabang.drop_duplicates("kota")

    for _, baris in kota_unik.iterrows():
        params = {
            "latitude": float(baris["latitude"]),
            "longitude": float(baris["longitude"]),
            "start_date": tgl_mulai.strftime("%Y-%m-%d"),
            "end_date": tgl_sampai.strftime("%Y-%m-%d"),
            "daily": "precipitation_sum",
            "timezone": "Asia/Makassar"
        }
        response = requests.get("https://archive-api.open-meteo.com/v1/archive", params=params, timeout=60)
        data = response.json()

        if response.status_code != 200:
            raise Exception("Gagal mengambil cuaca " + baris["kota"] + ": " + str(data))

        df = pd.DataFrame({
            "tanggal": pd.to_datetime(data["daily"]["time"]).date,
            "curah_hujan_mm": data["daily"]["precipitation_sum"]
        })
        df["kota"] = baris["kota"]
        hasil.append(df)
        time.sleep(1)

    return pd.concat(hasil, ignore_index=True)


def extract(source, tgl_mulai, tgl_sampai):
    print("\n=== EXTRACT ===")
    mulai = time.time()

    data = {}
    data["cabang"] = baca_tabel(source, "SELECT * FROM cabang")
    data["dokter"] = baca_tabel(source, "SELECT * FROM dokter")
    data["pasien"] = baca_tabel(source, "SELECT * FROM pasien")
    data["tindakan"] = baca_tabel(source, "SELECT * FROM tindakan")
    data["kanal"] = baca_tabel(source, "SELECT * FROM kanal_booking")

    data["janji_temu"] = baca_tabel(source, """
        SELECT j.*, d.id_cabang
        FROM janji_temu j
        JOIN dokter d ON j.id_dokter = d.id_dokter
        WHERE j.tgl_janji BETWEEN %s AND %s
    """, (tgl_mulai, tgl_sampai))

    data["pembayaran"] = baca_tabel(source, """
        SELECT p.id_janji, p.jumlah_bayar
        FROM pembayaran p
        JOIN janji_temu j ON p.id_janji = j.id_janji
        WHERE j.tgl_janji BETWEEN %s AND %s
    """, (tgl_mulai, tgl_sampai))

    data["libur"], jumlah_sheet_libur = baca_libur()
    data["log_reminder"], jumlah_file_log = baca_log_reminder(tgl_mulai, tgl_sampai)

    tgl_mulai_cuaca = max(TGL_AWAL_DATA, min(tgl_mulai, tgl_sampai) - timedelta(days=7))
    data["cuaca"] = ambil_cuaca(data["cabang"], tgl_mulai_cuaca, tgl_sampai)

    durasi = time.time() - mulai
    total = sum(len(df) for df in data.values())
    throughput = total / durasi if durasi > 0 else 0

    print("Sumber OLTP")
    print("  cabang        :", len(data["cabang"]))
    print("  dokter        :", len(data["dokter"]))
    print("  pasien        :", len(data["pasien"]))
    print("  tindakan      :", len(data["tindakan"]))
    print("  kanal_booking :", len(data["kanal"]))
    print("  janji_temu    :", len(data["janji_temu"]))
    print("  pembayaran    :", len(data["pembayaran"]))
    print("Sumber Excel")
    print("  hari libur    :", len(data["libur"]), "baris dari", jumlah_sheet_libur, "sheet")
    print("Sumber CSV")
    print("  log reminder  :", len(data["log_reminder"]), "baris dari", jumlah_file_log, "file")
    print("Sumber API")
    print("  cuaca harian  :", len(data["cuaca"]), "baris (", tgl_mulai_cuaca, "sampai", tgl_sampai, ")")
    print("Total rows      :", total)
    print("Duration        :", round(durasi, 2), "seconds")
    print("Throughput      :", round(throughput, 2), "rows/second")

    return data


def buat_dim_waktu(libur):
    tanggal = pd.date_range(TGL_AWAL_WAKTU, TGL_AKHIR_WAKTU, freq="D")
    libur = libur.copy()
    libur["tanggal"] = pd.to_datetime(libur["tanggal"])

    dim = pd.DataFrame({"tanggal": tanggal})
    dim["waktu_key"] = dim["tanggal"].dt.strftime("%Y%m%d").astype(int)
    dim["hari"] = dim["tanggal"].dt.day
    dim["nama_hari"] = dim["tanggal"].dt.dayofweek.map(lambda x: NAMA_HARI[x])
    dim["minggu_ke"] = dim["tanggal"].dt.isocalendar().week.astype(int)
    dim["bulan"] = dim["tanggal"].dt.month
    dim["nama_bulan"] = dim["bulan"].map(lambda x: NAMA_BULAN[x - 1])
    dim["kuartal"] = dim["tanggal"].dt.quarter
    dim["tahun"] = dim["tanggal"].dt.year
    dim["is_akhir_pekan"] = dim["tanggal"].dt.dayofweek >= 5
    dim["musim"] = np.where(dim["bulan"].isin([11, 12, 1, 2, 3, 4]), "Hujan", "Kemarau")

    libur = libur.rename(columns={"jenis": "jenis_libur", "keterangan": "nama_libur"})
    libur["jenis_libur"] = libur["jenis_libur"].map({"libur_nasional": "Libur Nasional", "cuti_bersama": "Cuti Bersama"})
    dim = dim.merge(libur[["tanggal", "jenis_libur", "nama_libur"]], on="tanggal", how="left")
    dim["is_libur"] = dim["jenis_libur"].notna()

    tgl_libur = set(libur["tanggal"])
    sebelum = (dim["tanggal"] + pd.Timedelta(days=1)).isin(tgl_libur)
    sesudah = (dim["tanggal"] - pd.Timedelta(days=1)).isin(tgl_libur)
    dim["is_sekitar_libur"] = (sebelum | sesudah) & ~dim["is_libur"]

    dim["tanggal"] = dim["tanggal"].dt.date
    return dim[["waktu_key", "tanggal", "hari", "nama_hari", "minggu_ke", "bulan", "nama_bulan", "kuartal",
                "tahun", "is_akhir_pekan", "musim", "is_libur", "jenis_libur", "nama_libur", "is_sekitar_libur"]]


def buat_dim_jam():
    jam = list(range(9, 21))
    sesi = []
    for j in jam:
        if j < 12:
            sesi.append("Pagi")
        elif j < 15:
            sesi.append("Siang")
        elif j < 18:
            sesi.append("Sore")
        else:
            sesi.append("Malam")

    return pd.DataFrame({
        "jam_key": jam,
        "jam": [str(j).zfill(2) + ":00:00" for j in jam],
        "sesi": sesi
    })


def kategori_hujan(curah_hujan):
    return np.select(
        [curah_hujan.isna(), curah_hujan < 5, curah_hujan < 20, curah_hujan < 50],
        ["Tidak Diketahui", "Tidak Hujan", "Ringan", "Sedang"],
        default="Lebat"
    )


def kelompok_umur(umur):
    return np.select(
        [umur <= 12, umur <= 17, umur <= 25, umur <= 45, umur <= 59],
        ["Anak (0-12)", "Remaja (13-17)", "Dewasa Muda (18-25)", "Dewasa (26-45)", "Paruh Baya (46-59)"],
        default="Lansia (60+)"
    )


def bersihkan_no_hp(no_hp):
    angka = no_hp.fillna("").str.replace(r"\D", "", regex=True)
    return np.where(angka.str.startswith("62"), "0" + angka.str[2:], angka)


def transform(data):
    print("\n=== TRANSFORM TEST ===")
    hasil = {}

    janji = data["janji_temu"].copy()
    log = data["log_reminder"].copy()
    pasien = data["pasien"].copy()

    status_awal = sorted(janji["status"].unique())
    janji["status_bersih"] = janji["status"].str.strip().str.lower().map(PETA_STATUS)
    status_akhir = sorted(janji["status_bersih"].dropna().unique())
    tidak_dikenal = janji["status_bersih"].isna().sum()
    tampilkan_hasil_test(
        1, "Normalisasi Status Janji Temu",
        str(len(status_awal)) + " variasi " + str(status_awal),
        "3 nilai ['batal', 'hadir', 'no_show']",
        str(len(status_akhir)) + " nilai " + str(status_akhir),
        tidak_dikenal == 0 and len(status_akhir) <= 3
    )

    format_salah_awal = (~log["no_tujuan"].fillna("").str.match(r"^08\d+$")).sum()
    log["no_tujuan"] = bersihkan_no_hp(log["no_tujuan"])
    format_salah_akhir = (~log["no_tujuan"].str.match(r"^08\d+$")).sum()
    tampilkan_hasil_test(
        2, "Standardisasi Nomor HP Log Reminder",
        str(format_salah_awal) + " nomor tidak berformat 08xxx",
        "0 nomor tidak berformat 08xxx",
        str(format_salah_akhir) + " nomor tidak berformat 08xxx",
        format_salah_akhir == 0
    )

    variasi_awal = sorted(log["status_kirim"].dropna().unique())
    log["status_kirim"] = log["status_kirim"].str.strip().str.lower()
    variasi_akhir = sorted(log["status_kirim"].dropna().unique())
    tampilkan_hasil_test(
        3, "Normalisasi Status Pengiriman Reminder",
        str(len(variasi_awal)) + " variasi " + str(variasi_awal),
        "3 nilai ['dibaca', 'gagal', 'terkirim']",
        str(len(variasi_akhir)) + " nilai " + str(variasi_akhir),
        set(variasi_akhir) <= {"dibaca", "gagal", "terkirim"}
    )

    duplikat_awal = log.duplicated(subset=["no_janji", "no_tujuan", "waktu_kirim"]).sum()
    log = log.drop_duplicates(subset=["no_janji", "no_tujuan", "waktu_kirim"]).drop_duplicates(subset=["no_janji"], keep="last")
    duplikat_akhir = log.duplicated(subset=["no_janji"]).sum()
    tampilkan_hasil_test(
        4, "Deduplikasi Log Reminder",
        str(duplikat_awal) + " baris duplikat",
        "0 baris duplikat",
        str(duplikat_akhir) + " baris duplikat",
        duplikat_akhir == 0
    )

    janji = janji.merge(log[["no_janji", "no_tujuan", "status_kirim"]], on="no_janji", how="left")
    janji = janji.merge(pasien[["id_pasien", "no_hp"]], on="id_pasien", how="left")
    ada_log = janji["status_kirim"].notna()
    nomor_tidak_cocok = (ada_log & (janji["no_tujuan"] != janji["no_hp"])).sum()
    tampilkan_hasil_test(
        5, "Pencocokan Log Reminder dengan Janji Temu",
        str(ada_log.sum()) + " janji temu memiliki log reminder",
        "0 nomor tujuan yang berbeda dengan nomor HP pasien",
        str(nomor_tidak_cocok) + " nomor tujuan berbeda",
        nomor_tidak_cocok == 0
    )
    janji["status_reminder"] = janji["status_kirim"].fillna("tidak_dikirim")
    janji["dapat_reminder"] = janji["status_reminder"].isin(["dibaca", "terkirim"])

    cuaca = data["cuaca"].copy()
    kosong_awal = cuaca["curah_hujan_mm"].isna().sum()
    cuaca["kategori_hujan"] = kategori_hujan(cuaca["curah_hujan_mm"])
    kosong_akhir = (cuaca["curah_hujan_mm"].isna() & (cuaca["kategori_hujan"] != "Tidak Diketahui")).sum()
    tampilkan_hasil_test(
        6, "Null Handling dan Kategori Curah Hujan",
        str(kosong_awal) + " baris curah hujan kosong dari API",
        "semua baris kosong berkategori 'Tidak Diketahui'",
        str(kosong_akhir) + " baris kosong tanpa kategori",
        kosong_akhir == 0
    )

    janji["waktu_booking"] = pd.to_datetime(janji["waktu_booking"])
    janji["tgl_janji"] = pd.to_datetime(janji["tgl_janji"])
    janji["lead_time_hari"] = (janji["tgl_janji"] - janji["waktu_booking"].dt.normalize()).dt.days
    lead_time_negatif = (janji["lead_time_hari"] < 0).sum()
    tampilkan_hasil_test(
        7, "Perhitungan Lead Time",
        str(len(janji)) + " janji temu",
        "0 lead time bernilai negatif",
        str(lead_time_negatif) + " lead time negatif",
        lead_time_negatif == 0
    )

    id_dibayar = set(data["pembayaran"]["id_janji"])
    hadir = janji["status_bersih"] == "hadir"
    hadir_tanpa_bayar = (hadir & ~janji["id_janji"].isin(id_dibayar)).sum()
    tampilkan_hasil_test(
        8, "Validasi Status Hadir dengan Pembayaran",
        str(hadir.sum()) + " janji berstatus hadir",
        "0 janji hadir tanpa pembayaran",
        str(hadir_tanpa_bayar) + " janji hadir tanpa pembayaran",
        hadir_tanpa_bayar == 0
    )

    tindakan = data["tindakan"]
    janji = janji.merge(tindakan[["id_tindakan", "tarif"]], on="id_tindakan", how="left")
    janji["is_no_show"] = (janji["status_bersih"] == "no_show").astype(int)
    janji["lost_revenue_rp"] = np.where(janji["is_no_show"] == 1, janji["tarif"].astype(float), 0.0)
    janji["jam_key"] = pd.to_datetime(janji["jam_janji"].astype(str), format="%H:%M:%S").dt.hour
    hasil["janji"] = janji

    hari_ini = pd.Timestamp(waktu_sekarang().date())
    pasien["umur"] = (hari_ini - pd.to_datetime(pasien["tgl_lahir"])).dt.days // 365
    hasil["dim_pasien"] = pd.DataFrame({
        "id_pasien": pasien["id_pasien"],
        "jenis_kelamin": pasien["jenis_kelamin"].map({"L": "Laki-laki", "P": "Perempuan"}),
        "kelompok_umur": kelompok_umur(pasien["umur"]),
        "tahun_daftar": pd.to_datetime(pasien["tgl_daftar"]).dt.year,
        "punya_no_hp": pasien["no_hp"].notna()
    })

    dokter = data["dokter"].copy()
    dokter["jenis_kelamin"] = dokter["jenis_kelamin"].map({"L": "Laki-laki", "P": "Perempuan"})
    hasil["dim_dokter"] = dokter[["id_dokter", "nama_dokter", "jenis_kelamin", "spesialisasi"]]

    hasil["dim_cabang"] = data["cabang"][["id_cabang", "nama_cabang", "kota", "kabupaten_kota", "pakai_reminder_otomatis"]]
    hasil["dim_tindakan"] = tindakan[["id_tindakan", "nama_tindakan", "kategori", "tarif", "durasi_menit"]]
    hasil["dim_kanal"] = data["kanal"][["id_kanal", "nama_kanal"]]
    hasil["dim_cuaca"] = cuaca[["tanggal", "kota", "curah_hujan_mm", "kategori_hujan"]]
    hasil["dim_waktu"] = buat_dim_waktu(data["libur"])
    hasil["dim_jam"] = buat_dim_jam()
    hasil["cabang_kota"] = data["cabang"][["id_cabang", "kota"]]

    return hasil


def upsert(cursor, tabel, df, kunci, kolom_update):
    kolom = list(df.columns)
    baris = list(df.astype(object).where(df.notna(), None).itertuples(index=False, name=None))
    set_update = ", ".join(k + " = EXCLUDED." + k for k in kolom_update)
    query = (
        "INSERT INTO " + tabel + " (" + ", ".join(kolom) + ") VALUES %s "
        + "ON CONFLICT (" + kunci + ") DO UPDATE SET " + set_update
    )
    execute_values(cursor, query, baris, page_size=5000)
    print(tabel.ljust(18), ":", len(df), "baris")


def load_dimensions(target, hasil):
    print("\n=== LOAD DIMENSION ===")
    cursor = target.cursor()

    upsert(cursor, "dw.dim_waktu", hasil["dim_waktu"], "waktu_key",
           ["tanggal", "hari", "nama_hari", "minggu_ke", "bulan", "nama_bulan", "kuartal", "tahun",
            "is_akhir_pekan", "musim", "is_libur", "jenis_libur", "nama_libur", "is_sekitar_libur"])
    upsert(cursor, "dw.dim_jam", hasil["dim_jam"], "jam_key", ["jam", "sesi"])
    upsert(cursor, "dw.dim_cabang", hasil["dim_cabang"], "id_cabang",
           ["nama_cabang", "kota", "kabupaten_kota", "pakai_reminder_otomatis"])
    upsert(cursor, "dw.dim_dokter", hasil["dim_dokter"], "id_dokter", ["nama_dokter", "jenis_kelamin", "spesialisasi"])
    upsert(cursor, "dw.dim_pasien", hasil["dim_pasien"], "id_pasien",
           ["jenis_kelamin", "kelompok_umur", "tahun_daftar", "punya_no_hp"])
    upsert(cursor, "dw.dim_tindakan", hasil["dim_tindakan"], "id_tindakan",
           ["nama_tindakan", "kategori", "tarif", "durasi_menit"])
    upsert(cursor, "dw.dim_kanal", hasil["dim_kanal"], "id_kanal", ["nama_kanal"])
    upsert(cursor, "dw.dim_cuaca", hasil["dim_cuaca"], "tanggal, kota", ["curah_hujan_mm", "kategori_hujan"])

    target.commit()
    cursor.close()


def ambil_key(target, query, kolom_id):
    df = baca_tabel(target, query)
    return dict(zip(df[kolom_id], df.iloc[:, -1]))


def load_fact(target, hasil):
    print("\n=== LOAD FACT ===")
    janji = hasil["janji"].copy()

    if len(janji) == 0:
        print("Tidak ada janji temu baru")
        return 0

    peta_cabang = ambil_key(target, "SELECT id_cabang, cabang_key FROM dw.dim_cabang", "id_cabang")
    peta_dokter = ambil_key(target, "SELECT id_dokter, dokter_key FROM dw.dim_dokter", "id_dokter")
    peta_pasien = ambil_key(target, "SELECT id_pasien, pasien_key FROM dw.dim_pasien", "id_pasien")
    peta_tindakan = ambil_key(target, "SELECT id_tindakan, tindakan_key FROM dw.dim_tindakan", "id_tindakan")
    peta_kanal = ambil_key(target, "SELECT id_kanal, kanal_key FROM dw.dim_kanal", "id_kanal")

    cuaca = baca_tabel(target, "SELECT tanggal, kota, cuaca_key FROM dw.dim_cuaca")
    cuaca["tanggal"] = pd.to_datetime(cuaca["tanggal"])

    janji = janji.merge(hasil["cabang_kota"], on="id_cabang", how="left")
    janji = janji.merge(cuaca, left_on=["tgl_janji", "kota"], right_on=["tanggal", "kota"], how="left")

    fact = pd.DataFrame({
        "no_janji": janji["no_janji"],
        "tgl_booking_key": janji["waktu_booking"].dt.strftime("%Y%m%d").astype(int),
        "tgl_janji_key": janji["tgl_janji"].dt.strftime("%Y%m%d").astype(int),
        "jam_key": janji["jam_key"],
        "cabang_key": janji["id_cabang"].map(peta_cabang),
        "dokter_key": janji["id_dokter"].map(peta_dokter),
        "pasien_key": janji["id_pasien"].map(peta_pasien),
        "tindakan_key": janji["id_tindakan"].map(peta_tindakan),
        "kanal_key": janji["id_kanal"].map(peta_kanal),
        "cuaca_key": janji["cuaca_key"],
        "status": janji["status_bersih"],
        "is_no_show": janji["is_no_show"],
        "dapat_reminder": janji["dapat_reminder"],
        "status_reminder": janji["status_reminder"],
        "lead_time_hari": janji["lead_time_hari"],
        "tarif_rp": janji["tarif"],
        "lost_revenue_rp": janji["lost_revenue_rp"]
    })

    key_kosong = fact.isna().sum().sum()
    if key_kosong > 0:
        raise Exception("Ada " + str(key_kosong) + " nilai kosong pada data fact, cek dimensi")

    kolom_key = ["cabang_key", "dokter_key", "pasien_key", "tindakan_key", "kanal_key", "cuaca_key"]
    fact[kolom_key] = fact[kolom_key].astype(int)

    cursor = target.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dw.staging_janji_temu (
            no_janji VARCHAR(20),
            tgl_booking_key INT,
            tgl_janji_key INT,
            jam_key INT,
            cabang_key INT,
            dokter_key INT,
            pasien_key INT,
            tindakan_key INT,
            kanal_key INT,
            cuaca_key INT,
            status VARCHAR(10),
            is_no_show SMALLINT,
            dapat_reminder BOOLEAN,
            status_reminder VARCHAR(20),
            lead_time_hari INT,
            tarif_rp NUMERIC(12, 2),
            lost_revenue_rp NUMERIC(12, 2)
        )
    """)
    cursor.execute("TRUNCATE dw.staging_janji_temu")

    buffer = io.StringIO()
    fact.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    cursor.copy_expert("COPY dw.staging_janji_temu FROM STDIN WITH CSV", buffer)

    cursor.execute("SELECT COUNT(*) FROM dw.fact_janji_temu")
    jumlah_sebelum = cursor.fetchone()[0]

    kolom = ", ".join(fact.columns)
    cursor.execute(
        "INSERT INTO dw.fact_janji_temu (" + kolom + ") "
        + "SELECT " + kolom + " FROM dw.staging_janji_temu "
        + "ON CONFLICT (no_janji) DO NOTHING"
    )

    cursor.execute("SELECT COUNT(*) FROM dw.fact_janji_temu")
    jumlah_sesudah = cursor.fetchone()[0]

    cursor.execute("TRUNCATE dw.staging_janji_temu")
    target.commit()
    cursor.close()

    baris_baru = jumlah_sesudah - jumlah_sebelum
    print("Baris diproses      :", len(fact))
    print("Baris baru di fact  :", baris_baru)
    print("Baris sudah ada     :", len(fact) - baris_baru)
    return baris_baru


def validate(source, target, tgl_sampai):
    print("\n=== VALIDASI DATA WAREHOUSE ===")

    jumlah_oltp = baca_tabel(source, "SELECT COUNT(*) AS jumlah FROM janji_temu WHERE tgl_janji <= %s", (tgl_sampai,))["jumlah"][0]
    ringkasan = baca_tabel(target, """
        SELECT
            COUNT(*) AS jumlah_fact,
            COUNT(*) - COUNT(DISTINCT no_janji) AS duplikat,
            SUM(is_no_show) AS jumlah_no_show,
            ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
        FROM dw.fact_janji_temu
    """)

    jumlah_fact = ringkasan["jumlah_fact"][0]
    duplikat = ringkasan["duplikat"][0]
    cocok = jumlah_oltp == jumlah_fact

    print("janji_temu OLTP s.d.", tgl_sampai, ":", jumlah_oltp)
    print("fact_janji_temu DW           :", jumlah_fact)
    print("duplicate no_janji           :", duplikat)
    print("persentase no-show           :", ringkasan["persen_no_show"][0], "%")
    print("Status                       :", "SUCCESS" if cocok and duplikat == 0 else "FAILED")

    if not cocok or duplikat != 0:
        raise Exception("Validasi gagal: jumlah OLTP dan DW tidak sama atau ada duplikat")


def main():
    print("ETL Klinik Gigi Senyum Banua")
    print("Waktu mulai :", waktu_sekarang().strftime("%Y-%m-%d %H:%M:%S"), "WITA")

    source = connect_source()
    target = connect_target()

    jenis_load, tgl_mulai, tgl_sampai = tentukan_rentang(target, sys.argv)
    print("Jenis load  :", jenis_load)
    print("Rentang     :", tgl_mulai, "sampai", tgl_sampai)

    if tgl_mulai > tgl_sampai:
        keterangan = "Data sudah terbaru, tidak ada tanggal baru untuk dimuat"
        print("Keterangan  :", keterangan)
    else:
        keterangan = "Rentang " + str(tgl_mulai) + " sampai " + str(tgl_sampai)

    id_log = catat_log_mulai(target, jenis_load)

    try:
        data = extract(source, tgl_mulai, tgl_sampai)
        hasil = transform(data)
        load_dimensions(target, hasil)
        baris_baru = load_fact(target, hasil)
        validate(source, target, tgl_sampai)
        catat_log_selesai(target, id_log, "BERHASIL", baris_baru, keterangan)
    except Exception as e:
        target.rollback()
        catat_log_selesai(target, id_log, "GAGAL", 0, str(e)[:500])
        raise

    source.close()
    target.close()
    print("\nWaktu selesai :", waktu_sekarang().strftime("%Y-%m-%d %H:%M:%S"), "WITA")


main()