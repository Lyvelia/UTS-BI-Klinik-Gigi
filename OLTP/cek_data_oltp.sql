SELECT 'cabang' AS tabel, COUNT(*) AS jumlah FROM cabang
UNION ALL
SELECT 'dokter', COUNT(*) FROM dokter
UNION ALL
SELECT 'pasien', COUNT(*) FROM pasien
UNION ALL
SELECT 'tindakan', COUNT(*) FROM tindakan
UNION ALL
SELECT 'kanal_booking', COUNT(*) FROM kanal_booking
UNION ALL
SELECT 'janji_temu', COUNT(*) FROM janji_temu
UNION ALL
SELECT 'pembayaran', COUNT(*) FROM pembayaran;

SELECT status, COUNT(*) AS jumlah
FROM janji_temu
GROUP BY status
ORDER BY jumlah DESC;