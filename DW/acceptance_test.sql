WITH hasil AS (
    SELECT 1 AS no, 'Fact memiliki data' AS pengujian,
           COUNT(*) AS hasil, '> 0' AS harapan, COUNT(*) > 0 AS lulus
    FROM dw.fact_janji_temu

    UNION ALL

    SELECT 2, 'Duplikat no_janji di fact',
           COUNT(*) - COUNT(DISTINCT no_janji), '0', COUNT(*) = COUNT(DISTINCT no_janji)
    FROM dw.fact_janji_temu

    UNION ALL

    SELECT 3, 'Orphan cabang_key',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu f
    LEFT JOIN dw.dim_cabang d ON f.cabang_key = d.cabang_key
    WHERE d.cabang_key IS NULL

    UNION ALL

    SELECT 4, 'Orphan pasien_key',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu f
    LEFT JOIN dw.dim_pasien d ON f.pasien_key = d.pasien_key
    WHERE d.pasien_key IS NULL

    UNION ALL

    SELECT 5, 'Orphan cuaca_key',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu f
    LEFT JOIN dw.dim_cuaca d ON f.cuaca_key = d.cuaca_key
    WHERE d.cuaca_key IS NULL

    UNION ALL

    SELECT 6, 'Orphan tgl_janji_key',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu f
    LEFT JOIN dw.dim_waktu d ON f.tgl_janji_key = d.waktu_key
    WHERE d.waktu_key IS NULL

    UNION ALL

    SELECT 7, 'Status di luar hadir, no_show, batal',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu
    WHERE status NOT IN ('hadir', 'no_show', 'batal')

    UNION ALL

    SELECT 8, 'is_no_show tidak sesuai status',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu
    WHERE (status = 'no_show' AND is_no_show <> 1)
       OR (status <> 'no_show' AND is_no_show <> 0)

    UNION ALL

    SELECT 9, 'lost_revenue tidak sesuai status',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu
    WHERE (status = 'no_show' AND lost_revenue_rp <> tarif_rp)
       OR (status <> 'no_show' AND lost_revenue_rp <> 0)

    UNION ALL

    SELECT 10, 'Lead time negatif',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu
    WHERE lead_time_hari < 0

    UNION ALL

    SELECT 11, 'Tanggal janji sebelum 2023',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu f
    JOIN dw.dim_waktu w ON f.tgl_janji_key = w.waktu_key
    WHERE w.tanggal < DATE '2023-01-01'

    UNION ALL

    SELECT 12, 'Reminder dibaca/terkirim tapi dapat_reminder FALSE',
           COUNT(*), '0', COUNT(*) = 0
    FROM dw.fact_janji_temu
    WHERE status_reminder IN ('dibaca', 'terkirim') AND dapat_reminder = FALSE

    UNION ALL

    SELECT 13, 'Hari libur di dim_waktu',
           COUNT(*), '107', COUNT(*) = 107
    FROM dw.dim_waktu
    WHERE is_libur = TRUE

    UNION ALL

    SELECT 14, 'ETL terakhir berhasil',
           COUNT(*), '1', COUNT(*) = 1
    FROM (
        SELECT status
        FROM dw.etl_log
        ORDER BY id_log DESC
        LIMIT 1
    ) x
    WHERE status = 'BERHASIL'
)
SELECT
    no,
    pengujian,
    hasil,
    harapan,
    CASE WHEN lulus THEN 'PASS' ELSE 'FAIL' END AS status
FROM hasil
ORDER BY no;