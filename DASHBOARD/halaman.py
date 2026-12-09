import os

import pandas as pd
import streamlit as st

from grafik import (
    batang_biasa, batang_dengan_target, batang_mendatar, garis_dengan_target,
    kartu, tabel, tampilkan_query
)
from koneksi import query
from kpi import (
    SQL_CABANG, SQL_CABANG_BULANAN, SQL_CABANG_HARI_SESI, SQL_CAKUPAN_PER_CABANG,
    SQL_CAKUPAN_REMINDER, SQL_ETL_LOG, SQL_ISI_DW, SQL_JANJI_LEBIH_14_HARI,
    SQL_JENIS_HARI, SQL_LEAD_TIME, SQL_LIBUR_PER_TAHUN, SQL_LOST_PER_TINDAKAN,
    SQL_LOST_REVENUE_12_BULAN, SQL_PASIEN_TANPA_HP, SQL_PER_TAHUN, SQL_RINGKASAN,
    SQL_SIMULASI_LEAD_TIME, SQL_SIMULASI_REMINDER, SQL_STATUS_REMINDER, SQL_TREN_BULANAN,
    SQL_HUJAN, SQL_PASIEN_SERING_NO_SHOW,
    TARGET_ACCEPTANCE_TEST, TARGET_CAKUPAN_REMINDER, TARGET_JANJI_LEBIH_14_HARI,
    TARGET_LOST_REVENUE_12_BULAN, TARGET_NO_SHOW, TARGET_NO_SHOW_CABANG,
    TARGET_REMINDER_GAGAL, TARIF_PESAN_WHATSAPP,
    ambil_cakupan_reminder, ambil_isi_dw, ambil_janji_lebih_14_hari, ambil_libur_per_tahun,
    ambil_lost_revenue_12_bulan, ambil_ringkasan, format_angka, format_miliar,
    format_persen, format_rupiah, format_tanggal, hitung_simulasi, jarak_ke_target,
    status_kpi, tabel_rapi
)

LOKASI_ACCEPTANCE_TEST = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "DW", "acceptance_test.sql"
)

URUTAN_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
URUTAN_SESI = ["Pagi", "Siang", "Sore", "Malam"]

NAMA_STATUS_REMINDER = {
    "dibaca": "Dibaca",
    "terkirim": "Terkirim",
    "tidak_dikirim": "Tidak dikirim",
    "gagal": "Gagal"
}


def judul_halaman(judul, pengguna, keputusan):
    st.header(judul)
    st.caption(f"Pengguna: {pengguna}  \nKeputusan yang dibantu: {keputusan}")


def jalankan_acceptance_test():
    with open(LOKASI_ACCEPTANCE_TEST, encoding="utf-8") as file:
        sql = file.read()
    return query(sql), sql


def tambah_periode(df):
    df["Bulan"] = df["tahun"].astype(str) + "-" + df["bulan"].astype(str).str.zfill(2)
    return df


def keterangan_target(teks_target, tercapai):
    return f"Target {teks_target}. " + ("Tercapai." if tercapai else "Belum tercapai.")


def halaman_ringkasan():
    isi = ambil_isi_dw()
    st.header("Ringkasan KPI")
    st.caption(
        f"Data janji temu {format_tanggal(isi['janji_pertama'])} sampai {format_tanggal(isi['janji_terakhir'])}. "
        "Angka di bawah adalah kondisi saat ini, sebelum rekomendasi dijalankan."
    )

    ringkasan = ambil_ringkasan()
    cakupan = ambil_cakupan_reminder()
    lebih_14 = ambil_janji_lebih_14_hari()
    lost = ambil_lost_revenue_12_bulan()
    cabang = query(SQL_CABANG)
    libur = ambil_libur_per_tahun()
    acceptance, _ = jalankan_acceptance_test()
    log = query(SQL_ETL_LOG)

    cabang_di_atas = int((cabang["persen_no_show"] > TARGET_NO_SHOW_CABANG).sum())
    total_libur = int(libur["total_libur"].sum())
    total_skb = int(libur["sesuai_skb"].sum())
    test_lulus = int((acceptance["status"] == "PASS").sum())
    status_etl = log.iloc[0]["status"] if len(log) > 0 else "Belum ada"

    kpi_bisnis = [
        ["Manajemen", "Tingkat no-show", format_persen(ringkasan["persen_no_show"]), "Maks. 21%",
         jarak_ke_target(ringkasan["persen_no_show"], TARGET_NO_SHOW, "persen"),
         status_kpi(ringkasan["persen_no_show"], TARGET_NO_SHOW)],
        ["Operasional Cabang", "Cabang dengan no-show di atas 22%", f"{cabang_di_atas} cabang", "0 cabang",
         jarak_ke_target(cabang_di_atas, 0, "cabang"),
         status_kpi(cabang_di_atas, 0)],
        ["Pelayanan Pasien", "Janji yang dapat reminder", format_persen(cakupan["persen_cakupan"]), "Min. 90%",
         jarak_ke_target(cakupan["persen_cakupan"], TARGET_CAKUPAN_REMINDER, "persen", False),
         status_kpi(cakupan["persen_cakupan"], TARGET_CAKUPAN_REMINDER, False)],
        ["Pelayanan Pasien", "Reminder gagal terkirim", format_persen(cakupan["persen_gagal"]), "Maks. 2,5%",
         jarak_ke_target(cakupan["persen_gagal"], TARGET_REMINDER_GAGAL, "persen"),
         status_kpi(cakupan["persen_gagal"], TARGET_REMINDER_GAGAL)],
        ["Pelayanan Pasien", "Booking lebih dari 14 hari", f"{format_angka(lebih_14)} janji", "0 janji",
         jarak_ke_target(lebih_14, TARGET_JANJI_LEBIH_14_HARI, "janji"),
         status_kpi(lebih_14, TARGET_JANJI_LEBIH_14_HARI)],
        ["Keuangan", "Lost revenue 12 bulan terakhir", format_rupiah(lost["lost_12_bulan"]), "Maks. " + format_rupiah(TARGET_LOST_REVENUE_12_BULAN),
         jarak_ke_target(lost["lost_12_bulan"], TARGET_LOST_REVENUE_12_BULAN, "rupiah"),
         status_kpi(lost["lost_12_bulan"], TARGET_LOST_REVENUE_12_BULAN)]
    ]
    kpi_sistem = [
        ["Umum dan SDM", "Tanggal libur yang sesuai SKB", f"{total_libur} dari {total_skb}", f"{total_skb} tanggal",
         jarak_ke_target(total_libur, total_skb, "tanggal", False),
         status_kpi(total_libur, total_skb, False)],
        ["Teknologi Informasi", "Acceptance test yang lulus", f"{test_lulus} dari {len(acceptance)}", f"{TARGET_ACCEPTANCE_TEST} test",
         jarak_ke_target(test_lulus, TARGET_ACCEPTANCE_TEST, "test", False),
         status_kpi(test_lulus, TARGET_ACCEPTANCE_TEST, False)],
        ["Teknologi Informasi", "Status ETL terakhir", status_etl, "BERHASIL",
         "Sudah sesuai target" if status_etl == "BERHASIL" else "Periksa etl_log",
         "Tercapai" if status_etl == "BERHASIL" else "Belum tercapai"]
    ]
    kolom = ["Divisi", "KPI", "Sekarang", "Target", "Jarak ke target", "Status"]

    st.subheader("KPI bisnis")
    st.write(
        "Enam KPI ini mengukur masalah no-show yang ingin diperbaiki. "
        "Statusnya belum tercapai karena rekomendasinya belum dijalankan, yaitu reminder otomatis di semua cabang, "
        "batas booking 14 hari, dan perbaikan nomor HP pasien. Setelah itu berjalan, perubahannya dipantau di sini."
    )
    tabel(pd.DataFrame(kpi_bisnis, columns=kolom), "Status")

    st.subheader("KPI data dan sistem")
    st.write("Tiga KPI ini memastikan data di data warehouse lengkap dan ETL berjalan normal.")
    tabel(pd.DataFrame(kpi_sistem, columns=kolom), "Status")

    st.caption(
        "No-show, cabang, dan reminder dihitung dari seluruh data. Reminder hanya untuk pasien yang punya nomor HP. "
        "Booking lebih dari 14 hari dan lost revenue dihitung dari 12 bulan terakhir."
    )

    tampilkan_query(SQL_RINGKASAN, SQL_CABANG, SQL_CAKUPAN_REMINDER, SQL_JANJI_LEBIH_14_HARI,
                    SQL_LOST_REVENUE_12_BULAN, SQL_LIBUR_PER_TAHUN, SQL_ETL_LOG)


def halaman_manajemen():
    judul_halaman("Manajemen", "direktur dan manajer operasional", "kebijakan reminder dan batas booking")

    ringkasan = ambil_ringkasan()
    simulasi = hitung_simulasi()
    total_hemat = simulasi["hemat_reminder"] + simulasi["hemat_lead"]
    no_show_tercapai = ringkasan["persen_no_show"] <= TARGET_NO_SHOW

    kolom = st.columns(4)
    kartu(kolom[0], "Total janji temu", format_angka(ringkasan["total_janji"]), "Seluruh periode data")
    kartu(kolom[1], "Tingkat no-show", format_persen(ringkasan["persen_no_show"]),
          keterangan_target("maks. 21%", no_show_tercapai), no_show_tercapai)
    kartu(kolom[2], "Lost revenue", format_miliar(ringkasan["total_lost_revenue"]), "Tarif janji yang tidak dihadiri, seluruh periode")
    kartu(kolom[3], "Potensi hemat per tahun", format_miliar(total_hemat), "Jika dua rekomendasi utama dijalankan")

    st.subheader("No-show per bulan")
    tren = tambah_periode(query(SQL_TREN_BULANAN)).rename(columns={"persen_no_show": "No-show"})
    garis_dengan_target(tren, "Bulan", "No-show", TARGET_NO_SHOW, "No-show (%)")
    st.caption("Garis merah putus-putus adalah target 21%.")

    st.subheader("Per tahun (roll-up)")
    per_tahun = query(SQL_PER_TAHUN)
    per_tahun = tabel_rapi(per_tahun, ["persen_no_show"], ["lost_revenue"], ["total_janji"])
    per_tahun.columns = ["Tahun", "Jumlah janji", "No-show", "Lost revenue"]
    tabel(per_tahun)
    st.caption("Tahun 2026 hanya sampai pertengahan Oktober.")

    tampilkan_query(SQL_RINGKASAN, SQL_TREN_BULANAN, SQL_PER_TAHUN)


def halaman_operasional():
    judul_halaman("Operasional Cabang", "15 kepala cabang", "pengaturan jadwal dokter dan daftar tunggu")

    cabang = query(SQL_CABANG)
    cabang["Cabang"] = cabang["nama_cabang"].str.replace("Senyum Banua ", "")
    cabang = cabang.rename(columns={"persen_no_show": "No-show"})
    di_atas = cabang[cabang["No-show"] > TARGET_NO_SHOW_CABANG]
    semua_tercapai = len(di_atas) == 0

    kolom = st.columns(3)
    kartu(kolom[0], "Cabang di atas 22%", f"{len(di_atas)} dari {len(cabang)}",
          keterangan_target("0 cabang", semua_tercapai), semua_tercapai)
    kartu(kolom[1], "No-show tertinggi", format_persen(cabang.iloc[0]["No-show"]), cabang.iloc[0]["Cabang"])
    kartu(kolom[2], "No-show terendah", format_persen(cabang.iloc[-1]["No-show"]), cabang.iloc[-1]["Cabang"])

    st.subheader("No-show per cabang")
    batang_dengan_target(cabang, "Cabang", "No-show", TARGET_NO_SHOW_CABANG, "No-show (%)")
    st.caption("Batang merah berada di atas target 22%. Garis putus-putus adalah target.")

    tampil = pd.DataFrame({
        "Cabang": cabang["Cabang"],
        "Reminder otomatis": cabang["pakai_reminder_otomatis"].map({True: "Ya", False: "Tidak"}),
        "Jumlah janji": cabang["total_janji"].apply(format_angka),
        "No-show": cabang["No-show"].apply(format_persen),
        "Lost revenue": cabang["lost_revenue"].apply(format_rupiah),
        "Status": cabang["No-show"].apply(lambda x: status_kpi(x, TARGET_NO_SHOW_CABANG))
    })
    tabel(tampil, "Status")

    st.subheader("No-show menurut kategori hujan")
    hujan = query(SQL_HUJAN)
    hujan = hujan.rename(columns={"kategori_hujan": "Kategori hujan", "persen_no_show": "No-show"})
    batang_biasa(hujan, "Kategori hujan", "No-show", "No-show (%)")
    tabel(pd.DataFrame({
        "Kategori hujan": hujan["Kategori hujan"],
        "Jumlah janji": hujan["total_janji"].apply(format_angka),
        "No-show": hujan["No-show"].apply(format_persen)
    }))
    st.caption(
        "Kategori menurut BMKG dari curah hujan harian Open-Meteo. Hujan lebat jarang terjadi, tetapi no-show-nya paling tinggi, "
        "sehingga kepala cabang dapat menyiapkan daftar tunggu saat hujan lebat."
    )

    st.subheader("Lihat satu cabang (drill-down)")
    pilihan = st.selectbox("Pilih cabang", cabang["nama_cabang"].sort_values())
    per_bulan = tambah_periode(query(SQL_CABANG_BULANAN, (pilihan,))).rename(columns={"persen_no_show": "No-show"})
    garis_dengan_target(per_bulan, "Bulan", "No-show", TARGET_NO_SHOW_CABANG, "No-show (%)")

    hari_sesi = query(SQL_CABANG_HARI_SESI, (pilihan,))
    pivot = hari_sesi.pivot(index="nama_hari", columns="sesi", values="persen_no_show")
    pivot = pivot.reindex(index=URUTAN_HARI, columns=URUTAN_SESI)
    pivot.index.name = "Hari"
    st.write("No-show (%) per hari dan sesi (pivot). Angka tinggi berarti slot itu lebih sering kosong.")
    st.dataframe(pivot.style.format("{:.2f}", na_rep="-"))

    tampilkan_query(SQL_CABANG, SQL_HUJAN, SQL_CABANG_BULANAN, SQL_CABANG_HARI_SESI)


def halaman_pelayanan():
    judul_halaman("Pelayanan Pasien", "koordinator pelayanan pasien dan admin booking",
                  "perbaikan pengiriman reminder, data nomor HP, dan batas booking")

    cakupan = ambil_cakupan_reminder()
    lebih_14 = ambil_janji_lebih_14_hari()
    pasien = query(SQL_PASIEN_TANPA_HP).iloc[0]
    persen_tanpa_hp = 100.0 * pasien["pasien_tanpa_hp"] / pasien["total_pasien"]

    cakupan_ok = cakupan["persen_cakupan"] >= TARGET_CAKUPAN_REMINDER
    gagal_ok = cakupan["persen_gagal"] <= TARGET_REMINDER_GAGAL
    lebih_14_ok = lebih_14 <= TARGET_JANJI_LEBIH_14_HARI

    kolom = st.columns(4)
    kartu(kolom[0], "Janji yang dapat reminder", format_persen(cakupan["persen_cakupan"]),
          keterangan_target("min. 90%", cakupan_ok), cakupan_ok)
    kartu(kolom[1], "Reminder gagal terkirim", format_persen(cakupan["persen_gagal"]),
          keterangan_target("maks. 2,5%", gagal_ok), gagal_ok)
    kartu(kolom[2], "Booking lebih dari 14 hari", format_angka(lebih_14),
          keterangan_target("0 janji", lebih_14_ok), lebih_14_ok)
    kartu(kolom[3], "Pasien tanpa nomor HP", format_persen(persen_tanpa_hp), "Tidak bisa dikirimi reminder")
    st.caption(
        "Reminder dihitung untuk janji pasien yang punya nomor HP dan dibuat minimal sehari sebelumnya, karena reminder dikirim H-1. "
        "Booking lebih dari 14 hari dihitung dari 12 bulan terakhir."
    )

    st.subheader("Janji yang dapat reminder, per cabang")
    per_cabang = query(SQL_CAKUPAN_PER_CABANG)
    per_cabang["Cabang"] = per_cabang["nama_cabang"].str.replace("Senyum Banua ", "")
    per_cabang = per_cabang.rename(columns={"persen_cakupan": "Dapat reminder"})
    batang_dengan_target(per_cabang, "Cabang", "Dapat reminder", TARGET_CAKUPAN_REMINDER, "Dapat reminder (%)", False)
    st.caption("Batang merah berada di bawah target 90%. Lima cabang ini belum memakai reminder otomatis.")

    kolom_kiri, kolom_kanan = st.columns(2)
    with kolom_kiri:
        st.subheader("No-show menurut status reminder")
        status = query(SQL_STATUS_REMINDER)
        status["Status reminder"] = status["status_reminder"].map(NAMA_STATUS_REMINDER)
        status = status.rename(columns={"persen_no_show": "No-show"})
        batang_biasa(status, "Status reminder", "No-show", "No-show (%)")
    with kolom_kanan:
        st.subheader("No-show menurut jarak booking")
        lead = query(SQL_LEAD_TIME)
        lead["Jarak booking ke janji"] = lead["kelompok_lead_time"].replace({"0-3 hari": "1-3 hari"})
        lead = lead.rename(columns={"persen_no_show": "No-show"})
        batang_biasa(lead, "Jarak booking ke janji", "No-show", "No-show (%)")
    st.caption("Pesan yang sampai (dibaca atau terkirim) menurunkan no-show. Makin jauh jarak booking, makin tinggi no-show.")

    st.subheader("Pasien yang sering tidak datang")
    sering = query(SQL_PASIEN_SERING_NO_SHOW).iloc[0]
    kolom = st.columns(2)
    kartu(kolom[0], "Pasien dengan no-show 5 kali atau lebih", format_angka(sering["pasien_sering_no_show"]),
          "Perlu dikonfirmasi lewat telepon sehari sebelum janji")
    kartu(kolom[1], "Bagian dari seluruh no-show", format_persen(sering["persen_dari_no_show"]),
          "No-show yang berasal dari pasien tersebut")

    tampilkan_query(SQL_CAKUPAN_REMINDER, SQL_JANJI_LEBIH_14_HARI, SQL_PASIEN_TANPA_HP,
                    SQL_CAKUPAN_PER_CABANG, SQL_STATUS_REMINDER, SQL_LEAD_TIME, SQL_PASIEN_SERING_NO_SHOW)


def halaman_keuangan():
    judul_halaman("Keuangan", "manajer keuangan", "menghitung kerugian dan menilai biaya rekomendasi")

    lost = ambil_lost_revenue_12_bulan()
    simulasi = hitung_simulasi()
    total_hemat = simulasi["hemat_reminder"] + simulasi["hemat_lead"]
    lost_ok = lost["lost_12_bulan"] <= TARGET_LOST_REVENUE_12_BULAN

    kolom = st.columns(3)
    kartu(kolom[0], "Lost revenue 12 bulan terakhir", format_rupiah(lost["lost_12_bulan"]),
          keterangan_target("maks. " + format_rupiah(TARGET_LOST_REVENUE_12_BULAN), lost_ok), lost_ok)
    kartu(kolom[1], "12 bulan sebelumnya", format_rupiah(lost["lost_12_bulan_sebelumnya"]), "Sebagai pembanding")
    kartu(kolom[2], "Potensi hemat per tahun", format_rupiah(total_hemat),
          "Sekitar " + format_persen(100.0 * total_hemat / lost["lost_12_bulan"]) + " dari lost revenue 12 bulan")

    st.subheader("Lost revenue per tindakan (seluruh periode)")
    tindakan = query(SQL_LOST_PER_TINDAKAN)
    tindakan["Tindakan"] = tindakan["nama_tindakan"]
    tindakan["Lost revenue"] = (tindakan["lost_revenue"] / 1_000_000_000).round(2)
    batang_mendatar(tindakan, "Tindakan", "Lost revenue", "Lost revenue (miliar rupiah)")
    st.caption("Tindakan bertarif mahal seperti saluran akar dan pasang behel paling besar kerugiannya walaupun jumlah janjinya sedikit.")

    tampil = pd.DataFrame({
        "Tindakan": tindakan["nama_tindakan"],
        "Jumlah janji": tindakan["total_janji"].apply(format_angka),
        "No-show": tindakan["persen_no_show"].apply(format_persen),
        "Lost revenue": tindakan["lost_revenue"].apply(format_rupiah)
    })
    tabel(tampil)

    st.subheader("Simulasi dampak rekomendasi (12 bulan terakhir)")
    tabel(pd.DataFrame([
        ["Reminder otomatis untuk semua pasien yang punya nomor HP", format_angka(simulasi["janji_tanpa_reminder"]),
         format_persen(simulasi["p_tanpa"]), format_persen(simulasi["p_dengan"]), format_rupiah(simulasi["hemat_reminder"])],
        ["Booking paling lama 14 hari sebelumnya", format_angka(simulasi["janji_lebih_14_hari"]),
         format_persen(simulasi["p_lebih_14"]), format_persen(simulasi["p_8_14"]), format_rupiah(simulasi["hemat_lead"])]
    ], columns=["Rekomendasi", "Janji terdampak", "No-show sekarang", "No-show setelah perbaikan", "Pendapatan terselamatkan"]))
    tarif = f"{TARIF_PESAN_WHATSAPP:.2f}".replace(".", ",")
    st.write(
        f"Biaya pesan WhatsApp tambahan sekitar **{format_rupiah(simulasi['biaya_reminder'])} per tahun** "
        f"({format_angka(simulasi['janji_tanpa_reminder'])} pesan x Rp{tarif}), "
        f"jauh lebih kecil dari potensi hemat {format_rupiah(total_hemat)}."
    )

    tampilkan_query(SQL_LOST_REVENUE_12_BULAN, SQL_LOST_PER_TINDAKAN, SQL_SIMULASI_REMINDER, SQL_SIMULASI_LEAD_TIME)


def halaman_umum_sdm():
    judul_halaman("Umum dan SDM", "staf administrasi umum",
                  "memperbarui file libur saat SKB terbit dan menyiapkan jadwal di sekitar hari libur")

    libur = ambil_libur_per_tahun()
    total_libur = int(libur["total_libur"].sum())
    total_skb = int(libur["sesuai_skb"].sum())
    lengkap = total_libur == total_skb

    kolom = st.columns(2)
    kartu(kolom[0], "Tanggal libur di data warehouse", f"{total_libur} dari {total_skb}",
          keterangan_target(f"{total_skb} tanggal sesuai SKB", lengkap), lengkap)
    kartu(kolom[1], "Sumber data", "Excel SKB 3 Menteri", "File libur_nasional_2023_2026.xlsx, 4 sheet")

    st.subheader("Jumlah libur per tahun")
    tampil = pd.DataFrame({
        "Tahun": libur["tahun"],
        "Libur nasional": libur["libur_nasional"],
        "Cuti bersama": libur["cuti_bersama"],
        "Total di DW": libur["total_libur"],
        "Total menurut SKB": libur["sesuai_skb"],
        "Status": ["Sesuai SKB" if a == b else "Tidak sesuai" for a, b in zip(libur["total_libur"], libur["sesuai_skb"])]
    })
    tabel(tampil, "Status")

    st.subheader("No-show menurut jenis hari")
    jenis = query(SQL_JENIS_HARI)
    jenis["Jenis hari"] = jenis["jenis_hari"].replace({"Sekitar libur": "Sehari sebelum/sesudah libur"})
    jenis = jenis.rename(columns={"persen_no_show": "No-show"})
    batang_biasa(jenis, "Jenis hari", "No-show", "No-show (%)")
    st.caption("No-show lebih tinggi pada hari libur, cuti bersama, dan sehari sebelum atau sesudahnya.")

    tampilkan_query(SQL_LIBUR_PER_TAHUN, SQL_JENIS_HARI)


def halaman_ti():
    judul_halaman("Teknologi Informasi", "staf TI pusat", "memastikan ETL harian berjalan dan data warehouse valid")

    log = query(SQL_ETL_LOG)
    isi = query(SQL_ISI_DW).iloc[0]
    acceptance, sql_acceptance = jalankan_acceptance_test()
    test_lulus = int((acceptance["status"] == "PASS").sum())
    status_etl = log.iloc[0]["status"] if len(log) > 0 else "Belum ada"
    etl_ok = status_etl == "BERHASIL"
    test_ok = test_lulus == TARGET_ACCEPTANCE_TEST

    kolom = st.columns(4)
    kartu(kolom[0], "Status ETL terakhir", status_etl, keterangan_target("BERHASIL", etl_ok), etl_ok)
    kartu(kolom[1], "Acceptance test lulus", f"{test_lulus} dari {len(acceptance)}",
          keterangan_target(f"{TARGET_ACCEPTANCE_TEST} test", test_ok), test_ok)
    kartu(kolom[2], "Baris di tabel fakta", format_angka(isi["baris_fact"]), "Satu baris untuk satu janji temu")
    kartu(kolom[3], "Janji terakhir di DW", format_tanggal(isi["janji_terakhir"]), "ETL berjalan setiap hari pukul 01.00 WITA")

    st.subheader("Riwayat ETL (10 terakhir)")
    riwayat = pd.DataFrame({
        "No": log["id_log"],
        "Mulai": pd.to_datetime(log["waktu_mulai"]).dt.strftime("%d-%m-%Y %H:%M:%S"),
        "Selesai": pd.to_datetime(log["waktu_selesai"]).dt.strftime("%d-%m-%Y %H:%M:%S"),
        "Jenis load": log["jenis_load"],
        "Baris baru": log["baris_fact_baru"],
        "Status": log["status"],
        "Keterangan": log["keterangan"]
    })
    tabel(riwayat, "Status")

    st.subheader("Hasil acceptance test")
    hasil_test = acceptance.rename(columns={
        "no": "No", "pengujian": "Pengujian", "hasil": "Hasil", "harapan": "Harapan", "status": "Status"
    })
    tabel(hasil_test, "Status")

    tampilkan_query(SQL_ETL_LOG, SQL_ISI_DW, sql_acceptance)