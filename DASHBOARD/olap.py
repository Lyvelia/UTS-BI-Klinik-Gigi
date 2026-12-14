import altair as alt
import pandas as pd
import streamlit as st

from grafik import WARNA_AMAN, WARNA_BAHAYA, batang_mendatar, garis_dengan_target, tabel, tampilkan_query
from koneksi import query
from kpi import TARGET_NO_SHOW, format_angka, format_persen

URUTAN_HUJAN = ["Tidak Hujan", "Ringan", "Sedang", "Lebat"]
URUTAN_LEAD_TIME = ["1-3 hari", "4-7 hari", "8-14 hari", "Lebih dari 14 hari"]

SQL_ROLL_UP = """
SELECT
    tahun,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
GROUP BY tahun
ORDER BY tahun
"""

SQL_DRILL_DOWN = """
SELECT
    kuartal,
    bulan,
    nama_bulan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE tahun = %s
GROUP BY kuartal, bulan, nama_bulan
ORDER BY bulan
"""

SQL_SLICE = """
SELECT
    nama_cabang,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE tahun = %s
GROUP BY nama_cabang
ORDER BY persen_no_show DESC
"""

SQL_DICE = """
SELECT
    nama_cabang,
    kategori_hujan,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE musim = ANY(%s)
  AND pakai_reminder_otomatis = ANY(%s)
  AND kategori_hujan = ANY(%s)
GROUP BY nama_cabang, kategori_hujan
ORDER BY persen_no_show DESC
"""

SQL_PIVOT = """
SELECT
    nama_cabang,
    kategori_hujan,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE kategori_hujan <> 'Tidak Diketahui'
GROUP BY nama_cabang, kategori_hujan
"""

SQL_LEAD_TIME_REMINDER = """
SELECT
    kelompok_lead_time,
    dapat_reminder,
    COUNT(*) AS total_janji,
    ROUND(100.0 * AVG(is_no_show), 2) AS persen_no_show
FROM dw.cube_janji_temu
WHERE lead_time_hari >= 1
GROUP BY kelompok_lead_time, dapat_reminder
"""

SQL_KONSENTRASI_PASIEN = """
WITH per_pasien AS (
    SELECT id_pasien, SUM(is_no_show) AS total_no_show
    FROM dw.cube_janji_temu
    GROUP BY id_pasien
),
urut AS (
    SELECT
        total_no_show,
        ROW_NUMBER() OVER (ORDER BY total_no_show DESC) AS urutan,
        COUNT(*) OVER () AS jumlah_pasien
    FROM per_pasien
)
SELECT
    MAX(jumlah_pasien) AS jumlah_pasien,
    ROUND(100.0 * SUM(CASE WHEN urutan <= 0.05 * jumlah_pasien THEN total_no_show ELSE 0 END)
          / SUM(total_no_show), 1) AS persen_dari_5_persen,
    ROUND(100.0 * SUM(CASE WHEN urutan <= 0.10 * jumlah_pasien THEN total_no_show ELSE 0 END)
          / SUM(total_no_show), 1) AS persen_dari_10_persen,
    SUM(CASE WHEN total_no_show = 0 THEN 1 ELSE 0 END) AS pasien_tanpa_no_show
FROM urut
"""


def nama_pendek(kolom):
    return kolom.str.replace("Senyum Banua ", "")


def halaman_olap():
    st.header("Analisis OLAP")
    st.caption(
        "Pengguna: manajemen dan analis data  \n"
        "Keputusan yang dibantu: mencari penyebab no-show dengan melihat cube dari berbagai sisi"
    )
    st.write(
        "Semua angka di halaman ini dihitung langsung dari cube dw.cube_janji_temu. "
        "Pilihan di setiap bagian bisa diubah, lalu hasilnya langsung dihitung ulang."
    )

    # 1. Roll-up dari bulan ke tahun, lalu drill-down satu tahun ke bulan
    st.subheader("1. Roll-up dan drill-down")
    roll_up = query(SQL_ROLL_UP)
    st.write("Roll-up: data per bulan diringkas menjadi per tahun.")
    tabel(pd.DataFrame({
        "Tahun": roll_up["tahun"].astype(str),
        "Jumlah janji": roll_up["total_janji"].apply(format_angka),
        "No-show": roll_up["persen_no_show"].apply(format_persen)
    }))
    st.caption("Tahun 2026 hanya sampai pertengahan Oktober.")

    daftar_tahun = roll_up["tahun"].tolist()
    tahun_dipilih = st.selectbox("Drill-down: pilih tahun yang ingin dirinci per bulan", daftar_tahun,
                                 index=daftar_tahun.index(2025) if 2025 in daftar_tahun else 0)
    drill = query(SQL_DRILL_DOWN, (int(tahun_dipilih),))
    drill["Bulan"] = drill["bulan"].astype(str).str.zfill(2) + " " + drill["nama_bulan"]
    drill = drill.rename(columns={"persen_no_show": "No-show"})
    garis_dengan_target(drill, "Bulan", "No-show", TARGET_NO_SHOW, "No-show (%)")
    tertinggi = drill.sort_values("No-show", ascending=False).iloc[0]
    st.caption(f"Bulan tertinggi tahun {tahun_dipilih}: {tertinggi['nama_bulan']} ({format_persen(tertinggi['No-show'])}). "
               "Garis merah putus-putus adalah target 21%.")

    # 2. Slice: satu tahun saja, dilihat per cabang
    st.subheader("2. Slice: satu tahun per cabang")
    tahun_slice = st.selectbox("Pilih tahun", daftar_tahun,
                               index=daftar_tahun.index(2025) if 2025 in daftar_tahun else 0, key="tahun_slice")
    potongan = query(SQL_SLICE, (int(tahun_slice),))
    potongan["Cabang"] = nama_pendek(potongan["nama_cabang"])
    potongan = potongan.rename(columns={"persen_no_show": "No-show"})
    batang_mendatar(potongan, "Cabang", "No-show", "No-show (%)")
    st.caption(f"Tertinggi {potongan.iloc[0]['Cabang']} ({format_persen(potongan.iloc[0]['No-show'])}), "
               f"terendah {potongan.iloc[-1]['Cabang']} ({format_persen(potongan.iloc[-1]['No-show'])}).")

    # 3. Dice: beberapa dimensi dipotong sekaligus
    st.subheader("3. Dice: beberapa syarat sekaligus")
    kolom = st.columns(3)
    musim = kolom[0].multiselect("Musim", ["Hujan", "Kemarau"], default=["Hujan"])
    jenis_cabang = kolom[1].multiselect("Jenis cabang", ["Reminder manual", "Reminder otomatis"],
                                        default=["Reminder manual"])
    hujan = kolom[2].multiselect("Kategori hujan", URUTAN_HUJAN, default=["Sedang", "Lebat"])

    if not musim or not jenis_cabang or not hujan:
        st.info("Pilih minimal satu isian di setiap syarat.")
    else:
        otomatis = [pilihan == "Reminder otomatis" for pilihan in jenis_cabang]
        dice = query(SQL_DICE, (musim, otomatis, hujan))
        if len(dice) == 0:
            st.info("Tidak ada janji yang memenuhi semua syarat ini.")
        else:
            tabel(pd.DataFrame({
                "Cabang": nama_pendek(dice["nama_cabang"]),
                "Kategori hujan": dice["kategori_hujan"],
                "Jumlah janji": dice["total_janji"].apply(format_angka),
                "No-show": dice["persen_no_show"].apply(format_persen)
            }))
            st.caption("Perhatikan jumlah janji. Persentase dari janji yang sedikit kurang bisa dijadikan pegangan.")

    # 4. Pivot: cabang sebagai baris, kategori hujan sebagai kolom
    st.subheader("4. Pivot: cabang terhadap kategori hujan")
    pivot = query(SQL_PIVOT)
    pivot["Cabang"] = nama_pendek(pivot["nama_cabang"])
    pivot = pivot.pivot(index="Cabang", columns="kategori_hujan", values="persen_no_show")
    pivot = pivot.reindex(columns=URUTAN_HUJAN)
    pivot.columns.name = "Kategori hujan"
    st.dataframe(pivot.style.format("{:.2f}", na_rep="-"))
    st.caption("Angka adalah no-show (%). Tanda - berarti tidak ada janji pada kategori itu.")

    # 5. Gabungan lead time dan reminder (grafik yang dipakai di laporan)
    st.subheader("5. Lead time dan reminder")
    lead = query(SQL_LEAD_TIME_REMINDER)
    lead["Lead time"] = lead["kelompok_lead_time"].replace({"0-3 hari": "1-3 hari"})
    lead["Reminder"] = lead["dapat_reminder"].map({True: "Dengan reminder", False: "Tanpa reminder"})
    lead = lead.rename(columns={"persen_no_show": "No-show"})
    grafik = alt.Chart(lead).mark_bar().encode(
        x=alt.X("Lead time:N", sort=URUTAN_LEAD_TIME, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Reminder:N", sort=["Tanpa reminder", "Dengan reminder"]),
        y=alt.Y("No-show:Q", title="No-show (%)"),
        color=alt.Color("Reminder:N", sort=["Tanpa reminder", "Dengan reminder"],
                        scale=alt.Scale(range=[WARNA_BAHAYA, WARNA_AMAN]), title=None),
        tooltip=["Lead time", "Reminder", "No-show"]
    )
    st.altair_chart(grafik)
    st.caption("Hanya janji yang dibuat minimal sehari sebelumnya. No-show naik seiring lead time, "
               "dan janji yang mendapat reminder selalu lebih rendah.")

    # 6. Apakah no-show terkumpul pada sebagian kecil pasien
    st.subheader("6. Konsentrasi no-show pada pasien")
    konsentrasi = query(SQL_KONSENTRASI_PASIEN).iloc[0]
    kolom = st.columns(3)
    with kolom[0].container(border=True):
        st.metric("5% pasien teratas", f"{konsentrasi['persen_dari_5_persen']:.1f}%".replace(".", ","))
        st.caption("Bagian dari seluruh no-show")
    with kolom[1].container(border=True):
        st.metric("10% pasien teratas", f"{konsentrasi['persen_dari_10_persen']:.1f}%".replace(".", ","))
        st.caption("Bagian dari seluruh no-show")
    with kolom[2].container(border=True):
        st.metric("Pasien tanpa no-show", format_angka(konsentrasi["pasien_tanpa_no_show"]))
        st.caption("Dari " + format_angka(konsentrasi["jumlah_pasien"]) + " pasien")
    st.caption("Pasien diurutkan dari jumlah no-show terbanyak. Jika sebagian kecil pasien menyumbang banyak no-show, "
               "konfirmasi telepon cukup difokuskan pada pasien tersebut.")

    tampilkan_query(SQL_ROLL_UP, SQL_DRILL_DOWN, SQL_SLICE, SQL_DICE, SQL_PIVOT,
                    SQL_LEAD_TIME_REMINDER, SQL_KONSENTRASI_PASIEN)