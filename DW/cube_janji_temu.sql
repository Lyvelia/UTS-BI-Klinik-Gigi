CREATE OR REPLACE VIEW dw.cube_janji_temu AS
SELECT
    f.no_janji,
    wb.tanggal AS tgl_booking,
    w.tanggal AS tgl_janji,
    w.nama_hari,
    w.bulan,
    w.nama_bulan,
    w.kuartal,
    w.tahun,
    w.musim,
    w.is_akhir_pekan,
    w.is_libur,
    w.jenis_libur,
    w.is_sekitar_libur,
    j.jam,
    j.sesi,
    c.id_cabang,
    c.nama_cabang,
    c.kota,
    c.pakai_reminder_otomatis,
    d.nama_dokter,
    d.spesialisasi,
    p.id_pasien,
    p.jenis_kelamin,
    p.kelompok_umur,
    p.punya_no_hp,
    t.nama_tindakan,
    t.kategori AS kategori_tindakan,
    k.nama_kanal,
    cu.curah_hujan_mm,
    cu.kategori_hujan,
    f.status,
    f.is_no_show,
    f.dapat_reminder,
    f.status_reminder,
    f.lead_time_hari,
    CASE
        WHEN f.lead_time_hari <= 3 THEN '0-3 hari'
        WHEN f.lead_time_hari <= 7 THEN '4-7 hari'
        WHEN f.lead_time_hari <= 14 THEN '8-14 hari'
        ELSE 'Lebih dari 14 hari'
    END AS kelompok_lead_time,
    f.tarif_rp,
    f.lost_revenue_rp
FROM dw.fact_janji_temu f
JOIN dw.dim_waktu w ON f.tgl_janji_key = w.waktu_key
JOIN dw.dim_waktu wb ON f.tgl_booking_key = wb.waktu_key
JOIN dw.dim_jam j ON f.jam_key = j.jam_key
JOIN dw.dim_cabang c ON f.cabang_key = c.cabang_key
JOIN dw.dim_dokter d ON f.dokter_key = d.dokter_key
JOIN dw.dim_pasien p ON f.pasien_key = p.pasien_key
JOIN dw.dim_tindakan t ON f.tindakan_key = t.tindakan_key
JOIN dw.dim_kanal k ON f.kanal_key = k.kanal_key
JOIN dw.dim_cuaca cu ON f.cuaca_key = cu.cuaca_key;