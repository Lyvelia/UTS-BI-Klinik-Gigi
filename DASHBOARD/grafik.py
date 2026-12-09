import altair as alt
import pandas as pd
import streamlit as st

WARNA_AMAN = "#2c7a7b"
WARNA_BAHAYA = "#c0392b"


def kartu(tempat, judul, nilai, keterangan="", tercapai=None):
    # Kotak berisi satu angka utama dan keterangan target di bawahnya
    with tempat.container(border=True):
        st.metric(judul, nilai)
        if tercapai is None:
            st.caption(keterangan)
        elif tercapai:
            st.markdown(f":green[{keterangan}]")
        else:
            st.markdown(f":red[{keterangan}]")


def warna_status(nilai):
    if nilai in ("Belum tercapai", "Tidak sesuai", "FAIL", "GAGAL"):
        return "color: #c0392b; font-weight: 600"
    if nilai in ("Tercapai", "Sesuai SKB", "PASS", "BERHASIL"):
        return "color: #1e7e34; font-weight: 600"
    return ""


def tabel(df, kolom_status=None):
    # Menampilkan tabel; kolom status diberi warna merah atau hijau
    if kolom_status:
        st.dataframe(df.style.map(warna_status, subset=[kolom_status]), hide_index=True)
    else:
        st.dataframe(df, hide_index=True)


def batang_dengan_target(df, kolom_label, kolom_nilai, target, judul_nilai, lebih_kecil_lebih_baik=True):
    # Batang merah jika belum memenuhi target, garis putus-putus menunjukkan target
    if lebih_kecil_lebih_baik:
        kondisi_buruk = alt.datum[kolom_nilai] > target
    else:
        kondisi_buruk = alt.datum[kolom_nilai] < target

    batang = alt.Chart(df).mark_bar().encode(
        x=alt.X(f"{kolom_nilai}:Q", title=judul_nilai),
        y=alt.Y(f"{kolom_label}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=250)),
        color=alt.condition(kondisi_buruk, alt.value(WARNA_BAHAYA), alt.value(WARNA_AMAN)),
        tooltip=[kolom_label, kolom_nilai]
    )
    garis_target = alt.Chart(pd.DataFrame({"target": [target]})).mark_rule(
        color="black", strokeDash=[6, 4]
    ).encode(x="target:Q")

    st.altair_chart(batang + garis_target)


def garis_dengan_target(df, kolom_x, kolom_nilai, target, judul_nilai):
    garis = alt.Chart(df).mark_line(point=True).encode(
        x=alt.X(f"{kolom_x}:N", title=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y(f"{kolom_nilai}:Q", title=judul_nilai, scale=alt.Scale(zero=False)),
        tooltip=[kolom_x, kolom_nilai]
    )
    garis_target = alt.Chart(pd.DataFrame({"target": [target]})).mark_rule(
        color=WARNA_BAHAYA, strokeDash=[6, 4]
    ).encode(y="target:Q")

    st.altair_chart(garis + garis_target)


def batang_biasa(df, kolom_label, kolom_nilai, judul_nilai):
    batang = alt.Chart(df).mark_bar(color=WARNA_AMAN).encode(
        x=alt.X(f"{kolom_label}:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{kolom_nilai}:Q", title=judul_nilai),
        tooltip=[kolom_label, kolom_nilai]
    )
    st.altair_chart(batang)


def batang_mendatar(df, kolom_label, kolom_nilai, judul_nilai):
    batang = alt.Chart(df).mark_bar(color=WARNA_AMAN).encode(
        x=alt.X(f"{kolom_nilai}:Q", title=judul_nilai),
        y=alt.Y(f"{kolom_label}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=250)),
        tooltip=[kolom_label, kolom_nilai]
    )
    st.altair_chart(batang)


def tampilkan_query(*daftar_sql):
    # Menampilkan query yang dipakai agar hasil bisa ditelusuri ke data warehouse
    with st.expander("Lihat query"):
        for sql in daftar_sql:
            st.code(sql.strip(), language="sql")