import io
import os
import time
import numpy as np
import pandas as pd
import psycopg2
import requests

SKALA_DATA = 1.0
TGL_AWAL = "2023-01-01"
TGL_AKHIR = "2026-10-15"
JUMLAH_PASIEN = 160000
SEED = 2026

FOLDER_DATA = "DATA"
FOLDER_LOG = os.path.join(FOLDER_DATA, "log_reminder")

rng = np.random.default_rng(SEED)

NAMA_DEPAN_L = [
    "Muhammad", "Ahmad", "Akhmad", "Rahmat", "Fajar", "Rizky", "Hendra", "Budi", "Agus", "Andi",
    "Arif", "Bayu", "Dimas", "Eko", "Fahmi", "Gusti", "Hafiz", "Ilham", "Irfan", "Joko",
    "Khairul", "Lutfi", "Mahdi", "Noor", "Rizal", "Syahril", "Taufik", "Wahyu", "Yusuf", "Zainal",
    "Abdul", "Fikri", "Hasan", "Ridho", "Faisal", "Rafi", "Aldi", "Galih", "Haris", "Imam"
]

NAMA_DEPAN_P = [
    "Siti", "Nur", "Rina", "Dewi", "Aulia", "Fitri", "Normila", "Raudah", "Annisa", "Dina",
    "Eka", "Fatimah", "Hasanah", "Indah", "Jamilah", "Kartika", "Lina", "Maya", "Nadia", "Putri",
    "Rahmah", "Salsabila", "Tiara", "Wulan", "Yulia", "Zahra", "Amelia", "Bunga", "Citra", "Diah",
    "Fauziah", "Halimah", "Intan", "Khadijah", "Lestari", "Mawar", "Nabila", "Rizka", "Sari", "Vina"
]

NAMA_BELAKANG = [
    "Rahman", "Hidayat", "Saputra", "Fauzi", "Ramadhan", "Pratama", "Lestari", "Wulandari", "Anwar", "Syahrani",
    "Maulana", "Hakim", "Nugroho", "Santoso", "Firdaus", "Kurniawan", "Setiawan", "Putra", "Utami", "Rahmawati",
    "Hamdani", "Mahmud", "Arsyad", "Effendi", "Noor", "Zakaria", "Halim", "Rasyid", "Safitri", "Amelia"
]

SPESIALISASI = ["Dokter Gigi Umum", "Dokter Gigi Umum", "Ortodonti", "Bedah Mulut", "Konservasi Gigi"]

BOBOT_TINDAKAN = {
    "Pemeriksaan dan Konsultasi": 0.22,
    "Scaling (Pembersihan Karang Gigi)": 0.18,
    "Tambal Gigi": 0.17,
    "Perawatan Saluran Akar": 0.07,
    "Cabut Gigi": 0.10,
    "Operasi Gigi Bungsu": 0.03,
    "Pasang Behel": 0.02,
    "Kontrol Behel": 0.12,
    "Bleaching (Pemutihan Gigi)": 0.03,
    "Gigi Tiruan Lepasan": 0.06
}

EFEK_TINDAKAN = {
    "Pemeriksaan dan Konsultasi": 0.02,
    "Scaling (Pembersihan Karang Gigi)": 0.00,
    "Tambal Gigi": 0.00,
    "Perawatan Saluran Akar": 0.03,
    "Cabut Gigi": 0.08,
    "Operasi Gigi Bungsu": 0.06,
    "Pasang Behel": -0.06,
    "Kontrol Behel": 0.02,
    "Bleaching (Pemutihan Gigi)": -0.02,
    "Gigi Tiruan Lepasan": 0.00
}

BOBOT_KANAL = {"WhatsApp": 0.45, "Aplikasi": 0.25, "Telepon": 0.15, "Datang Langsung": 0.15}


def connect_source():
    return psycopg2.connect(
        host=os.getenv("SOURCE_HOST"),
        port=os.getenv("SOURCE_PORT"),
        database=os.getenv("SOURCE_DB"),
        user=os.getenv("SOURCE_USER"),
        password=os.getenv("SOURCE_PASSWORD")
    )


def baca_tabel(conn, query):
    cursor = conn.cursor()
    cursor.execute(query)
    kolom = [k[0] for k in cursor.description]
    df = pd.DataFrame(cursor.fetchall(), columns=kolom)
    cursor.close()
    return df


def ambil_master(conn):
    cabang = baca_tabel(conn, "SELECT * FROM cabang ORDER BY id_cabang")
    tindakan = baca_tabel(conn, "SELECT * FROM tindakan ORDER BY id_tindakan")
    kanal = baca_tabel(conn, "SELECT * FROM kanal_booking ORDER BY id_kanal")
    return cabang, tindakan, kanal


def ambil_cuaca(cabang):
    hasil = []
    kota_unik = cabang.drop_duplicates("kota")

    for _, baris in kota_unik.iterrows():
        params = {
            "latitude": float(baris["latitude"]),
            "longitude": float(baris["longitude"]),
            "start_date": TGL_AWAL,
            "end_date": TGL_AKHIR,
            "daily": "precipitation_sum",
            "timezone": "Asia/Makassar"
        }
        response = requests.get("https://archive-api.open-meteo.com/v1/archive", params=params, timeout=60)
        data = response.json()

        if response.status_code != 200:
            raise Exception("Gagal mengambil cuaca " + baris["kota"] + ": " + str(data))

        df = pd.DataFrame({
            "tanggal": pd.to_datetime(data["daily"]["time"]),
            "curah_hujan": data["daily"]["precipitation_sum"]
        })
        df["kota"] = baris["kota"]
        hasil.append(df)
        print("Cuaca", baris["kota"], ":", len(df), "hari")
        time.sleep(1)

    cuaca = pd.concat(hasil, ignore_index=True)
    cuaca["curah_hujan"] = cuaca["curah_hujan"].fillna(0)
    return cuaca


def baca_libur():
    libur = pd.read_csv(os.path.join(FOLDER_DATA, "libur_nasional_2023_2026.csv"), parse_dates=["tanggal"])
    return libur


def buat_nama(jumlah, jenis_kelamin):
    depan = np.where(
        jenis_kelamin == "L",
        rng.choice(NAMA_DEPAN_L, jumlah),
        rng.choice(NAMA_DEPAN_P, jumlah)
    )
    belakang = rng.choice(NAMA_BELAKANG, jumlah)
    return pd.Series(depan).str.cat(pd.Series(belakang), sep=" ")


def buat_dokter(cabang):
    daftar = []
    id_dokter = 1

    for _, baris in cabang.iterrows():
        jumlah = 4 if baris["kota"] == "Banjarmasin" else 3
        for i in range(jumlah):
            jk = rng.choice(["L", "P"])
            nama = buat_nama(1, np.array([jk]))[0]
            daftar.append({
                "id_dokter": id_dokter,
                "id_cabang": baris["id_cabang"],
                "nama_dokter": "drg. " + nama,
                "jenis_kelamin": jk,
                "spesialisasi": SPESIALISASI[i] if i < len(SPESIALISASI) else "Dokter Gigi Umum"
            })
            id_dokter += 1

    return pd.DataFrame(daftar)


def buat_rata_harian(cabang):
    rata = {}
    for _, baris in cabang.iterrows():
        if baris["kota"] == "Banjarmasin":
            rata[baris["id_cabang"]] = 62
        elif baris["kota"] in ["Banjarbaru", "Martapura"]:
            rata[baris["id_cabang"]] = 56
        else:
            rata[baris["id_cabang"]] = 48
    return rata


def buat_jadwal_harian(cabang, libur):
    tanggal = pd.date_range(TGL_AWAL, TGL_AKHIR, freq="D")
    rata = buat_rata_harian(cabang)

    tgl_libur = set(libur.loc[libur["jenis"] == "libur_nasional", "tanggal"])
    tgl_cuti = set(libur.loc[libur["jenis"] == "cuti_bersama", "tanggal"])

    baris = []
    for id_cabang in cabang["id_cabang"]:
        faktor = np.ones(len(tanggal))
        faktor[tanggal.dayofweek == 6] = 0.6
        faktor[tanggal.dayofweek == 5] = 1.1
        faktor[tanggal.isin(list(tgl_libur))] = 0.5
        faktor[tanggal.isin(list(tgl_cuti))] = 0.7

        jumlah = rng.poisson(rata[id_cabang] * faktor * SKALA_DATA)
        baris.append(pd.DataFrame({"id_cabang": id_cabang, "tgl_janji": tanggal, "jumlah": jumlah}))

    jadwal = pd.concat(baris, ignore_index=True)
    jadwal = jadwal[jadwal["jumlah"] > 0]
    return jadwal


def buat_pasien(cabang):
    jumlah = int(JUMLAH_PASIEN * SKALA_DATA) if SKALA_DATA < 1 else JUMLAH_PASIEN
    jumlah = max(jumlah, 500)

    rata = buat_rata_harian(cabang)
    bobot = np.array([rata[c] for c in cabang["id_cabang"]], dtype=float)
    bobot = bobot / bobot.sum()

    jk = rng.choice(["L", "P"], jumlah, p=[0.45, 0.55])
    umur = rng.integers(5, 71, jumlah)
    tgl_lahir = pd.to_datetime("2026-01-01") - pd.to_timedelta(umur * 365 + rng.integers(0, 365, jumlah), unit="D")

    no_hp = pd.Series(["08" + str(x) for x in rng.integers(1100000000, 1399999999, jumlah)])
    no_hp[rng.random(jumlah) < 0.08] = None

    pasien = pd.DataFrame({
        "id_pasien": np.arange(1, jumlah + 1),
        "nama_pasien": buat_nama(jumlah, jk),
        "jenis_kelamin": jk,
        "tgl_lahir": tgl_lahir.date,
        "no_hp": no_hp,
        "cabang_asal": rng.choice(cabang["id_cabang"], jumlah, p=bobot),
        "sering_absen": rng.random(jumlah) < 0.06
    })
    return pasien


def pilih_acak_per_grup(nilai_grup, pilihan_per_grup):
    hasil = np.empty(len(nilai_grup), dtype=object)
    for grup, pilihan in pilihan_per_grup.items():
        posisi = np.where(nilai_grup == grup)[0]
        if len(posisi) > 0:
            hasil[posisi] = rng.choice(pilihan, len(posisi))
    return hasil


def buat_janji_temu(jadwal, cabang, dokter, pasien, tindakan, kanal, cuaca, libur):
    janji = jadwal.loc[jadwal.index.repeat(jadwal["jumlah"])].drop(columns="jumlah").reset_index(drop=True)
    n = len(janji)
    print("Membuat", n, "janji temu")

    dokter_per_cabang = dokter.groupby("id_cabang")["id_dokter"].apply(list).to_dict()
    janji["id_dokter"] = pilih_acak_per_grup(janji["id_cabang"].values, dokter_per_cabang).astype(int)

    pasien_per_cabang = pasien.groupby("cabang_asal")["id_pasien"].apply(list).to_dict()
    janji["id_pasien"] = pilih_acak_per_grup(janji["id_cabang"].values, pasien_per_cabang).astype(int)

    nama_tindakan = list(BOBOT_TINDAKAN.keys())
    janji["nama_tindakan"] = rng.choice(nama_tindakan, n, p=list(BOBOT_TINDAKAN.values()))
    janji = janji.merge(tindakan[["id_tindakan", "nama_tindakan", "tarif", "durasi_menit"]], on="nama_tindakan", how="left")

    nama_kanal = list(BOBOT_KANAL.keys())
    janji["nama_kanal"] = rng.choice(nama_kanal, n, p=list(BOBOT_KANAL.values()))
    janji = janji.merge(kanal, on="nama_kanal", how="left")

    jam = rng.integers(9, 21, n)
    janji["jam_janji"] = pd.to_timedelta(jam, unit="h")

    lead_time = np.minimum(rng.geometric(0.18, n) - 1, 45)
    datang_langsung = janji["nama_kanal"] == "Datang Langsung"
    lead_time[datang_langsung.values] = 0
    janji["lead_time"] = lead_time

    detik_sebelum = rng.integers(1800, 10800, n)
    waktu_jadwal = janji["tgl_janji"] + janji["jam_janji"]
    janji["waktu_booking"] = (
        waktu_jadwal
        - pd.to_timedelta(lead_time, unit="D")
        - pd.to_timedelta(detik_sebelum, unit="s")
    ).dt.floor("min")

    janji = janji.merge(cabang[["id_cabang", "kota", "pakai_reminder_otomatis"]], on="id_cabang", how="left")
    janji = janji.merge(pasien[["id_pasien", "no_hp", "sering_absen"]], on="id_pasien", how="left")
    janji = janji.merge(cuaca, left_on=["tgl_janji", "kota"], right_on=["tanggal", "kota"], how="left").drop(columns="tanggal")
    janji["curah_hujan"] = janji["curah_hujan"].fillna(0)

    tgl_libur = pd.to_datetime(libur["tanggal"])
    hari_libur = janji["tgl_janji"].isin(tgl_libur)
    sekitar_libur = (
        (janji["tgl_janji"] + pd.Timedelta(days=1)).isin(tgl_libur)
        | (janji["tgl_janji"] - pd.Timedelta(days=1)).isin(tgl_libur)
    ) & ~hari_libur

    bisa_reminder = (janji["lead_time"] >= 1) & janji["no_hp"].notna()
    peluang_kirim = np.where(janji["pakai_reminder_otomatis"], 0.97, 0.25)
    janji["dikirim_reminder"] = bisa_reminder & (rng.random(n) < peluang_kirim)
    janji["reminder_gagal"] = janji["dikirim_reminder"] & (rng.random(n) < 0.05)
    reminder_efektif = janji["dikirim_reminder"] & ~janji["reminder_gagal"]

    p_no_show = np.full(n, 0.09)
    p_no_show += np.where(reminder_efektif, 0.0, 0.14)
    p_no_show += np.select(
        [janji["lead_time"] <= 3, janji["lead_time"] <= 7, janji["lead_time"] <= 14],
        [0.0, 0.04, 0.09],
        default=0.15
    )
    p_no_show += np.select(
        [janji["curah_hujan"] >= 20, janji["curah_hujan"] >= 10],
        [0.09, 0.04],
        default=0.0
    )
    p_no_show += np.where(hari_libur, 0.06, 0.0)
    p_no_show += np.where(sekitar_libur, 0.05, 0.0)
    p_no_show += janji["nama_tindakan"].map(EFEK_TINDAKAN).values
    p_no_show += np.where(janji["sering_absen"], 0.22, 0.0)
    p_no_show += np.where((janji["tgl_janji"].dt.dayofweek == 0) & (jam < 12), 0.03, 0.0)
    p_no_show = np.clip(p_no_show, 0.02, 0.85)

    p_batal = np.where(janji["lead_time"] > 14, 0.08, 0.05)

    acak = rng.random(n)
    status = np.where(acak < p_batal, "Dibatalkan", np.where(acak < p_batal + p_no_show, "Tidak Datang", "Selesai"))

    variasi = rng.random(n)
    status = np.where((status == "Selesai") & (variasi < 0.004), "selesai", status)
    status = np.where((status == "Tidak Datang") & (variasi < 0.006), "TIDAK DATANG", status)
    status = np.where((status == "Tidak Datang") & (variasi > 0.995), "Tidak datang ", status)
    status = np.where((status == "Dibatalkan") & (variasi < 0.01), "Batal", status)
    janji["status"] = status

    janji = janji.sort_values(["waktu_booking", "id_cabang"]).reset_index(drop=True)
    janji["id_janji"] = np.arange(1, n + 1)
    janji["no_janji"] = "JT" + janji["waktu_booking"].dt.strftime("%y%m") + janji["id_janji"].astype(str).str.zfill(7)

    return janji


def lengkapi_pasien(pasien, janji):
    pertama = janji.groupby("id_pasien")["waktu_booking"].min().dt.date
    pasien["tgl_daftar"] = pasien["id_pasien"].map(pertama)

    tanpa_janji = pasien["tgl_daftar"].isna()
    acak_hari = rng.integers(0, 1300, tanpa_janji.sum())
    pasien.loc[tanpa_janji, "tgl_daftar"] = (pd.to_datetime(TGL_AWAL) + pd.to_timedelta(acak_hari, unit="D")).date
    return pasien


def buat_pembayaran(janji):
    selesai = janji[janji["status"].str.strip().str.lower() == "selesai"].copy()
    n = len(selesai)

    menit_tambahan = selesai["durasi_menit"].values + rng.integers(5, 30, n)
    waktu_bayar = selesai["tgl_janji"] + selesai["jam_janji"] + pd.to_timedelta(menit_tambahan, unit="m")

    pembayaran = pd.DataFrame({
        "id_pembayaran": np.arange(1, n + 1),
        "id_janji": selesai["id_janji"].values,
        "waktu_bayar": waktu_bayar.dt.floor("min").values,
        "metode_bayar": rng.choice(["Tunai", "QRIS", "Debit", "Transfer"], n, p=[0.35, 0.35, 0.2, 0.1]),
        "jumlah_bayar": selesai["tarif"].values
    })
    return pembayaran


def ubah_format_no_hp(no_hp):
    acak = rng.random(len(no_hp))
    hasil = no_hp.copy()
    format_62 = acak < 0.30
    format_plus62 = (acak >= 0.30) & (acak < 0.45)
    format_strip = (acak >= 0.45) & (acak < 0.55)
    hasil[format_62] = "62" + no_hp[format_62].str[1:]
    hasil[format_plus62] = "+62" + no_hp[format_plus62].str[1:]
    hasil[format_strip] = no_hp[format_strip].str[:4] + "-" + no_hp[format_strip].str[4:8] + "-" + no_hp[format_strip].str[8:]
    return hasil


def buat_log_reminder(janji):
    log = janji[janji["dikirim_reminder"]].copy()
    n = len(log)

    jam_kirim = rng.integers(17, 21, n)
    menit_kirim = rng.integers(0, 60, n)
    log["waktu_kirim"] = (
        log["tgl_janji"]
        - pd.Timedelta(days=1)
        + pd.to_timedelta(jam_kirim, unit="h")
        + pd.to_timedelta(menit_kirim, unit="m")
    )

    status_kirim = np.where(log["reminder_gagal"], "Gagal", np.where(rng.random(n) < 0.7, "Dibaca", "Terkirim"))
    variasi = rng.random(n)
    status_kirim = np.where(variasi < 0.03, np.char.upper(status_kirim.astype(str)), status_kirim)
    status_kirim = np.where((variasi >= 0.03) & (variasi < 0.05), np.char.lower(status_kirim.astype(str)), status_kirim)

    hasil = pd.DataFrame({
        "no_janji": log["no_janji"].values,
        "no_tujuan": ubah_format_no_hp(log["no_hp"].reset_index(drop=True)).values,
        "waktu_kirim": log["waktu_kirim"].dt.strftime("%Y-%m-%d %H:%M:%S").values,
        "status_kirim": status_kirim
    })

    duplikat = hasil.sample(frac=0.005, random_state=SEED)
    hasil = pd.concat([hasil, duplikat]).sort_values("waktu_kirim").reset_index(drop=True)
    hasil.insert(0, "id_pesan", ["WA" + str(i).zfill(8) for i in range(1, len(hasil) + 1)])
    return hasil


def simpan_log_per_bulan(log):
    os.makedirs(FOLDER_LOG, exist_ok=True)
    for nama_file in os.listdir(FOLDER_LOG):
        if nama_file.endswith(".csv"):
            os.remove(os.path.join(FOLDER_LOG, nama_file))

    bulan = log["waktu_kirim"].str[:7]
    for nilai_bulan, isi in log.groupby(bulan):
        isi.to_csv(os.path.join(FOLDER_LOG, "log_reminder_" + nilai_bulan + ".csv"), index=False)

    print("Log reminder :", len(log), "baris,", bulan.nunique(), "file")


def copy_ke_tabel(cursor, df, nama_tabel):
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    kolom = ", ".join(df.columns)
    cursor.copy_expert("COPY " + nama_tabel + " (" + kolom + ") FROM STDIN WITH CSV", buffer)
    print("Load", nama_tabel, ":", len(df), "baris")


def simpan_ke_oltp(conn, dokter, pasien, janji, pembayaran):
    cursor = conn.cursor()

    cursor.execute("TRUNCATE pembayaran, janji_temu, pasien, dokter RESTART IDENTITY")

    copy_ke_tabel(cursor, dokter, "dokter")
    copy_ke_tabel(cursor, pasien[["id_pasien", "nama_pasien", "jenis_kelamin", "tgl_lahir", "no_hp", "tgl_daftar"]], "pasien")

    kolom_janji = ["id_janji", "no_janji", "id_pasien", "id_dokter", "id_tindakan", "id_kanal", "waktu_booking", "tgl_janji", "jam_janji", "status"]
    data_janji = janji[kolom_janji].copy()
    data_janji["tgl_janji"] = data_janji["tgl_janji"].dt.date
    data_janji["jam_janji"] = (pd.Timestamp("2000-01-01") + data_janji["jam_janji"]).dt.strftime("%H:%M:%S")
    copy_ke_tabel(cursor, data_janji, "janji_temu")

    copy_ke_tabel(cursor, pembayaran, "pembayaran")

    cursor.execute("SELECT setval('dokter_id_dokter_seq', (SELECT MAX(id_dokter) FROM dokter))")
    cursor.execute("SELECT setval('pasien_id_pasien_seq', (SELECT MAX(id_pasien) FROM pasien))")
    cursor.execute("SELECT setval('janji_temu_id_janji_seq', (SELECT MAX(id_janji) FROM janji_temu))")
    cursor.execute("SELECT setval('pembayaran_id_pembayaran_seq', (SELECT MAX(id_pembayaran) FROM pembayaran))")

    conn.commit()
    cursor.close()


def tampilkan_ringkasan(janji):
    status = janji["status"].str.strip().str.lower()
    print("\n=== RINGKASAN DATA ===")
    print("Total janji temu :", len(janji))
    print("Rentang tanggal  :", janji["tgl_janji"].min().date(), "sampai", janji["tgl_janji"].max().date())
    print("Selesai          :", round((status == "selesai").mean() * 100, 1), "%")
    print("Tidak datang     :", round((status == "tidak datang").mean() * 100, 1), "%")
    print("Dibatalkan       :", round(status.isin(["dibatalkan", "batal"]).mean() * 100, 1), "%")


mulai = time.time()

conn = connect_source()
cabang, tindakan, kanal = ambil_master(conn)
cuaca = ambil_cuaca(cabang)
libur = baca_libur()

dokter = buat_dokter(cabang)
pasien = buat_pasien(cabang)
jadwal = buat_jadwal_harian(cabang, libur)
janji = buat_janji_temu(jadwal, cabang, dokter, pasien, tindakan, kanal, cuaca, libur)
pasien = lengkapi_pasien(pasien, janji)
pembayaran = buat_pembayaran(janji)
log_reminder = buat_log_reminder(janji)

simpan_log_per_bulan(log_reminder)
simpan_ke_oltp(conn, dokter, pasien, janji, pembayaran)
conn.close()

tampilkan_ringkasan(janji)
print("Durasi           :", round(time.time() - mulai, 1), "detik")