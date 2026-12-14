import streamlit as st

from halaman import (
    halaman_keuangan, halaman_manajemen, halaman_operasional, halaman_pelayanan,
    halaman_ringkasan, halaman_ti, halaman_umum_sdm
)
from kpi import ambil_isi_dw, format_tanggal
from olap import halaman_olap

st.set_page_config(page_title="Dashboard No-Show Senyum Banua", layout="wide")

DAFTAR_HALAMAN = {
    "Ringkasan KPI": halaman_ringkasan,
    "Manajemen": halaman_manajemen,
    "Operasional Cabang": halaman_operasional,
    "Pelayanan Pasien": halaman_pelayanan,
    "Keuangan": halaman_keuangan,
    "Umum dan SDM": halaman_umum_sdm,
    "Teknologi Informasi": halaman_ti,
    "Analisis OLAP": halaman_olap
}

st.sidebar.markdown("### Klinik Gigi Senyum Banua")
st.sidebar.caption("Dashboard pemantauan no-show")
pilihan = st.sidebar.radio("Menu", list(DAFTAR_HALAMAN.keys()))

isi = ambil_isi_dw()
st.sidebar.divider()
st.sidebar.caption(
    f"Data janji: {format_tanggal(isi['janji_pertama'])} sampai {format_tanggal(isi['janji_terakhir'])}  \n"
    "Sumber: cube dw.cube_janji_temu"
)

# Dipakai setelah ETL berjalan agar dashboard membaca data terbaru
if st.sidebar.button("Muat ulang data"):
    st.cache_data.clear()
    st.rerun()

DAFTAR_HALAMAN[pilihan]()