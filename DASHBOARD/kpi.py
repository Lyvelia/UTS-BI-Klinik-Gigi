from koneksi import query

# Target KPI. Dasar setiap angka dijelaskan di laporan (tabel keputusan dan KPI).
TARGET_NO_SHOW = 21.0
TARGET_NO_SHOW_CABANG = 22.0
TARGET_CAKUPAN_REMINDER = 90.0
TARGET_REMINDER_GAGAL = 2.5
TARGET_JANJI_LEBIH_14_HARI = 0
TARGET_LOST_REVENUE_12_BULAN = 24_350_000_000
TARGET_ACCEPTANCE_TEST = 14

# Jumlah libur nasional dan cuti bersama per tahun menurut SKB 3 Menteri
LIBUR_SKB = {2023: 27, 2024: 27, 2025: 28, 2026: 25}

TARIF_PESAN_WHATSAPP = 366.65


def format_persen(nilai):
    return f"{nilai:.2f}%".replace(".", ",")


def format_angka(nilai):
    return f"{nilai:,.0f}".replace(",", ".")


def format_rupiah(nilai):
    return "Rp" + format_angka(nilai)


def format_miliar(nilai):
    return f"Rp{nilai / 1_000_000_000:.2f} miliar".replace(".", ",")


def tabel_rapi(df, kolom_persen=(), kolom_rupiah=(), kolom_angka=()):
    # Salinan tabel dengan format angka Indonesia, hanya untuk ditampilkan
    hasil = df.copy()
    for kolom in kolom_persen:
        hasil[kolom] = hasil[kolom].apply(format_persen)
    for kolom in kolom_rupiah:
        hasil[kolom] = hasil[kolom].apply(format_rupiah)
    for kolom in kolom_angka:
        hasil[kolom] = hasil[kolom].apply(format_angka)
    return hasil


NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def format_tanggal(tanggal):
    return f"{tanggal.day} {NAMA_BULAN[tanggal.month - 1]} {tanggal.year}"


def jarak_ke_target(nilai, target, satuan, lebih_kecil_lebih_baik=True):
    # Teks seberapa jauh nilai sekarang dari target, misalnya "Perlu turun 2,21 poin"
    selisih = nilai - target if lebih_kecil_lebih_baik else target - nilai
    if selisih <= 0:
        return "Sudah sesuai target"
    arah = "turun" if lebih_kecil_lebih_baik else "naik"
    if satuan == "persen":
        teks = f"{selisih:.2f} poin".replace(".", ",")
    elif satuan == "rupiah":
        teks = format_rupiah(selisih)
    else:
        teks = f"{format_angka(selisih)} {satuan}"
    return f"Perlu {arah} {teks}"


def status_kpi(nilai, target, lebih_kecil_lebih_baik=True):
    if lebih_kecil_lebih_baik:
        tercapai = nilai <= target
    else:
        tercapai = nilai >= target
    return "Tercapai" if tercapai else "Belum tercapai"


SQL_RINGKASAN = """
SELECT
    COUNT(*) AS total_janji,
    SUM(is_no_show) AS total_no_show,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS total_lost_revenue
FROM dw.cube_janji_temu
"""

SQL_PER_TAHUN = """
SELECT
    tahun,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY tahun
ORDER BY tahun
"""

SQL_TREN_BULANAN = """
SELECT
    tahun,
    bulan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY tahun, bulan
ORDER BY tahun, bulan
"""

SQL_CABANG = """
SELECT
    nama_cabang,
    pakai_reminder_otomatis,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY nama_cabang, pakai_reminder_otomatis
ORDER BY persen_no_show DESC
"""

SQL_CABANG_BULANAN = """
SELECT
    tahun,
    bulan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE nama_cabang = %s
GROUP BY tahun, bulan
ORDER BY tahun, bulan
"""

SQL_CABANG_HARI_SESI = """
SELECT
    nama_hari,
    sesi,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE nama_cabang = %s
GROUP BY nama_hari, sesi
"""

SQL_CAKUPAN_REMINDER = """
SELECT
    COUNT(*) AS janji_bisa_diingatkan,
    SUM(CASE WHEN dapat_reminder THEN 1 ELSE 0 END) AS janji_dapat_reminder,
    ROUND(100.0 * AVG(CASE WHEN dapat_reminder THEN 1 ELSE 0 END), 2) AS persen_cakupan,
    ROUND(100.0 * SUM(CASE WHEN status_reminder = 'gagal' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN status_reminder <> 'tidak_dikirim' THEN 1 ELSE 0 END), 0), 2) AS persen_gagal
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
  AND punya_no_hp
"""

SQL_CAKUPAN_PER_CABANG = """
SELECT
    nama_cabang,
    pakai_reminder_otomatis,
    ROUND(100.0 * AVG(CASE WHEN dapat_reminder THEN 1 ELSE 0 END), 2) AS persen_cakupan
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
  AND punya_no_hp
GROUP BY nama_cabang, pakai_reminder_otomatis
ORDER BY persen_cakupan
"""

SQL_STATUS_REMINDER = """
SELECT
    status_reminder,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
GROUP BY status_reminder
ORDER BY persen_no_show DESC
"""

SQL_LEAD_TIME = """
SELECT
    kelompok_lead_time,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
GROUP BY kelompok_lead_time
ORDER BY MIN(lead_time_hari)
"""

SQL_JANJI_LEBIH_14_HARI = """
SELECT COUNT(*) AS janji_lebih_14_hari
FROM dw.cube_janji_temu
WHERE lead_time_hari > 14
  AND tgl_janji > (SELECT MAX(tgl_janji) FROM dw.cube_janji_temu) - INTERVAL '12 months'
"""

SQL_PASIEN_TANPA_HP = """
SELECT
    COUNT(*) AS total_pasien,
    SUM(CASE WHEN NOT punya_no_hp THEN 1 ELSE 0 END) AS pasien_tanpa_hp
FROM dw.dim_pasien
"""

SQL_LOST_REVENUE_12_BULAN = """
WITH batas AS (
    SELECT MAX(tgl_janji) AS tanggal_terakhir FROM dw.cube_janji_temu
)
SELECT
    SUM(CASE WHEN c.tgl_janji > b.tanggal_terakhir - INTERVAL '12 months'
        THEN c.lost_revenue_rp ELSE 0 END) AS lost_12_bulan,
    SUM(CASE WHEN c.tgl_janji <= b.tanggal_terakhir - INTERVAL '12 months'
              AND c.tgl_janji > b.tanggal_terakhir - INTERVAL '24 months'
        THEN c.lost_revenue_rp ELSE 0 END) AS lost_12_bulan_sebelumnya
FROM dw.cube_janji_temu c, batas b
"""

SQL_LOST_PER_TINDAKAN = """
SELECT
    nama_tindakan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY nama_tindakan
ORDER BY lost_revenue DESC
"""

SQL_SIMULASI_REMINDER = """
WITH peluang AS (
    SELECT
        AVG(CASE WHEN dapat_reminder THEN is_no_show END) AS p_dengan,
        AVG(CASE WHEN NOT dapat_reminder THEN is_no_show END) AS p_tanpa
    FROM dw.cube_janji_temu
    WHERE lead_time_hari >= 1 AND punya_no_hp
)
SELECT
    COUNT(*) AS janji_tanpa_reminder,
    MAX(p.p_tanpa) AS p_tanpa,
    MAX(p.p_dengan) AS p_dengan,
    SUM(c.tarif_rp) AS nilai_tarif
FROM dw.cube_janji_temu c, peluang p
WHERE c.lead_time_hari >= 1
  AND c.punya_no_hp
  AND NOT c.dapat_reminder
  AND c.tgl_janji > (SELECT MAX(tgl_janji) FROM dw.cube_janji_temu) - INTERVAL '12 months'
"""

SQL_SIMULASI_LEAD_TIME = """
WITH peluang AS (
    SELECT AVG(is_no_show) AS p_8_14
    FROM dw.cube_janji_temu
    WHERE lead_time_hari BETWEEN 8 AND 14
)
SELECT
    COUNT(*) AS janji_lebih_14_hari,
    AVG(c.is_no_show) AS p_lebih_14,
    MAX(p.p_8_14) AS p_8_14,
    SUM(c.tarif_rp) AS nilai_tarif
FROM dw.cube_janji_temu c, peluang p
WHERE c.lead_time_hari > 14
  AND c.tgl_janji > (SELECT MAX(tgl_janji) FROM dw.cube_janji_temu) - INTERVAL '12 months'
"""

SQL_HUJAN = """
SELECT
    kategori_hujan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE kategori_hujan <> 'Tidak Diketahui'
GROUP BY kategori_hujan
ORDER BY MIN(curah_hujan_mm)
"""

SQL_PASIEN_SERING_NO_SHOW = """
WITH per_pasien AS (
    SELECT id_pasien, SUM(is_no_show) AS jumlah_no_show
    FROM dw.cube_janji_temu
    GROUP BY id_pasien
)
SELECT
    SUM(CASE WHEN jumlah_no_show >= 5 THEN 1 ELSE 0 END) AS pasien_sering_no_show,
    ROUND(100.0 * SUM(CASE WHEN jumlah_no_show >= 5 THEN jumlah_no_show ELSE 0 END)
        / SUM(jumlah_no_show), 2) AS persen_dari_no_show
FROM per_pasien
"""

SQL_LIBUR_PER_TAHUN = """
SELECT
    tahun,
    SUM(CASE WHEN jenis_libur = 'Libur Nasional' THEN 1 ELSE 0 END) AS libur_nasional,
    SUM(CASE WHEN jenis_libur = 'Cuti Bersama' THEN 1 ELSE 0 END) AS cuti_bersama,
    COUNT(*) AS total_libur
FROM dw.dim_waktu
WHERE is_libur
GROUP BY tahun
ORDER BY tahun
"""

SQL_JENIS_HARI = """
SELECT
    CASE
        WHEN jenis_libur IS NOT NULL THEN jenis_libur
        WHEN is_sekitar_libur THEN 'Sekitar libur'
        ELSE 'Hari biasa'
    END AS jenis_hari,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY 1
ORDER BY persen_no_show
"""

SQL_ETL_LOG = """
SELECT
    id_log,
    waktu_mulai,
    waktu_selesai,
    jenis_load,
    baris_fact_baru,
    status,
    keterangan
FROM dw.etl_log
ORDER BY id_log DESC
LIMIT 10
"""

SQL_ISI_DW = """
SELECT
    (SELECT COUNT(*) FROM dw.fact_janji_temu) AS baris_fact,
    (SELECT MIN(tanggal) FROM dw.fact_janji_temu f
        JOIN dw.dim_waktu w ON f.tgl_janji_key = w.waktu_key) AS janji_pertama,
    (SELECT MAX(tanggal) FROM dw.fact_janji_temu f
        JOIN dw.dim_waktu w ON f.tgl_janji_key = w.waktu_key) AS janji_terakhir
"""


def ambil_ringkasan():
    return query(SQL_RINGKASAN).iloc[0]


def ambil_isi_dw():
    return query(SQL_ISI_DW).iloc[0]


def ambil_cakupan_reminder():
    return query(SQL_CAKUPAN_REMINDER).iloc[0]


def ambil_janji_lebih_14_hari():
    return int(query(SQL_JANJI_LEBIH_14_HARI).iloc[0]["janji_lebih_14_hari"])


def ambil_lost_revenue_12_bulan():
    return query(SQL_LOST_REVENUE_12_BULAN).iloc[0]


def ambil_libur_per_tahun():
    libur = query(SQL_LIBUR_PER_TAHUN)
    libur["sesuai_skb"] = libur["tahun"].map(LIBUR_SKB)
    return libur


def hitung_simulasi():
    r = query(SQL_SIMULASI_REMINDER).iloc[0]
    l = query(SQL_SIMULASI_LEAD_TIME).iloc[0]

    selisih_reminder = r["p_tanpa"] - r["p_dengan"]
    selisih_lead = l["p_lebih_14"] - l["p_8_14"]

    return {
        "janji_tanpa_reminder": int(r["janji_tanpa_reminder"]),
        "p_tanpa": r["p_tanpa"] * 100,
        "p_dengan": r["p_dengan"] * 100,
        "no_show_dicegah": r["janji_tanpa_reminder"] * selisih_reminder,
        "hemat_reminder": r["nilai_tarif"] * selisih_reminder,
        "janji_lebih_14_hari": int(l["janji_lebih_14_hari"]),
        "p_lebih_14": l["p_lebih_14"] * 100,
        "p_8_14": l["p_8_14"] * 100,
        "hemat_lead": l["nilai_tarif"] * selisih_lead,
        "biaya_reminder": r["janji_tanpa_reminder"] * TARIF_PESAN_WHATSAPP
    }