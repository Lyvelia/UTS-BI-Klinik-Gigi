SELECT
    COUNT(*) AS total_janji,
    SUM(is_no_show) AS total_no_show,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS total_lost_revenue
FROM dw.cube_janji_temu;

SELECT
    tahun,
    bulan,
    nama_bulan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY tahun, bulan, nama_bulan
ORDER BY tahun, bulan;

SELECT
    nama_cabang,
    pakai_reminder_otomatis,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY nama_cabang, pakai_reminder_otomatis
ORDER BY persen_no_show DESC;

SELECT
    status_reminder,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
GROUP BY status_reminder
ORDER BY persen_no_show DESC;

SELECT
    kelompok_lead_time,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY kelompok_lead_time
ORDER BY MIN(lead_time_hari);

SELECT
    kategori_hujan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY kategori_hujan
ORDER BY persen_no_show DESC;

SELECT
    CASE
        WHEN jenis_libur IS NOT NULL THEN jenis_libur
        WHEN is_sekitar_libur THEN 'Sehari sebelum/sesudah libur'
        ELSE 'Hari biasa'
    END AS jenis_hari,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY 1
ORDER BY persen_no_show DESC;

SELECT
    nama_tindakan,
    kategori_tindakan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show,
    SUM(lost_revenue_rp) AS lost_revenue
FROM dw.cube_janji_temu
GROUP BY nama_tindakan, kategori_tindakan
ORDER BY persen_no_show DESC;

SELECT
    nama_hari,
    sesi,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY nama_hari, sesi
ORDER BY persen_no_show DESC
LIMIT 10;

SELECT
    nama_kanal,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY nama_kanal
ORDER BY persen_no_show DESC;

WITH peluang AS (
    SELECT
        AVG(CASE WHEN dapat_reminder THEN is_no_show END) AS no_show_dengan_reminder,
        AVG(CASE WHEN NOT dapat_reminder THEN is_no_show END) AS no_show_tanpa_reminder
    FROM dw.cube_janji_temu
    WHERE lead_time_hari >= 1 AND punya_no_hp
),
sasaran AS (
    SELECT
        COUNT(*) AS janji_tanpa_reminder,
        SUM(tarif_rp) AS nilai_tarif
    FROM dw.cube_janji_temu
    WHERE lead_time_hari >= 1
      AND punya_no_hp
      AND NOT dapat_reminder
      AND tgl_janji > (SELECT MAX(tgl_janji) FROM dw.cube_janji_temu) - INTERVAL '12 months'
)
SELECT
    s.janji_tanpa_reminder,
    ROUND(100.0 * p.no_show_tanpa_reminder, 2) AS persen_no_show_tanpa_reminder,
    ROUND(100.0 * p.no_show_dengan_reminder, 2) AS persen_no_show_dengan_reminder,
    ROUND(s.janji_tanpa_reminder * (p.no_show_tanpa_reminder - p.no_show_dengan_reminder)) AS no_show_bisa_dicegah,
    ROUND(s.nilai_tarif * (p.no_show_tanpa_reminder - p.no_show_dengan_reminder)) AS potensi_pendapatan_terselamatkan
FROM sasaran s, peluang p;