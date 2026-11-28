from math import comb
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

FOLDER = Path(__file__).parent

st.set_page_config(page_title="Perkakas Audit Mini", page_icon="🔍", layout="wide")


# ------------------------------------------------------------------
# Fungsi bantu umum
# ------------------------------------------------------------------
def rupiah(angka):
    return "Rp" + f"{angka:,.0f}".replace(",", ".")


def baca_file(file):
    if file.name.lower().endswith(".csv"):
        return pd.read_csv(file)
    return pd.read_excel(file)


def ambil_data(kunci, contoh):
    """Tampilkan pilihan sumber data lalu kembalikan DataFrame (atau None)."""
    sumber = st.radio(
        "Sumber data",
        ["Pakai data contoh", "Unggah file saya"],
        key=f"sumber_{kunci}",
        horizontal=True,
    )
    if sumber == "Pakai data contoh":
        nama = list(contoh)[0]
        if len(contoh) > 1:
            nama = st.selectbox("Pilih data contoh", list(contoh), key=f"contoh_{kunci}")
        return pd.read_csv(FOLDER / contoh[nama])
    file = st.file_uploader("Unggah file CSV atau Excel", type=["csv", "xlsx"], key=f"file_{kunci}")
    if file is None:
        st.info("Silakan unggah file terlebih dahulu.")
        return None
    return baca_file(file)


def tebak_kolom(kolom, kata_kunci):
    for i, k in enumerate(kolom):
        if any(w in str(k).lower() for w in kata_kunci):
            return i
    return 0


def unduh_csv(df, nama_file, label):
    st.download_button(
        label,
        df.to_csv(index=False).encode("utf-8"),
        file_name=nama_file,
        mime="text/csv",
    )


# ------------------------------------------------------------------
# Tab 1: Cek faktur ganda
# ------------------------------------------------------------------
def cek_faktur(df, kol_no, kol_vendor, kol_nominal, kelipatan, batas, persen):
    d = df.copy()
    d[kol_nominal] = pd.to_numeric(d[kol_nominal], errors="coerce")
    nom = d[kol_nominal]
    hasil = {
        "Nomor faktur sama": d[d.duplicated(subset=[kol_no], keep=False)].sort_values(kol_no),
        "Vendor dan nominal sama": d[d.duplicated(subset=[kol_vendor, kol_nominal], keep=False)].sort_values(
            [kol_vendor, kol_nominal]
        ),
        "Nominal bulat": d[(nom >= kelipatan) & (nom % kelipatan == 0)],
        "Nominal dekat batas persetujuan": d[(nom < batas) & (nom >= batas * persen / 100)],
    }
    return hasil, int(nom.isna().sum())


def tab_faktur():
    st.subheader("Cek Faktur Ganda dan Faktur Janggal")
    st.write(
        "Alat ini membantu menemukan faktur yang mungkin dibayar dua kali atau punya pola yang tidak biasa. "
        "Hasilnya hanya penanda awal untuk diperiksa lebih lanjut, bukan kesimpulan bahwa ada kecurangan."
    )
    df = ambil_data("faktur", {"Daftar faktur contoh": "contoh_faktur.csv"})
    if df is None:
        return

    st.write(f"Jumlah baris data: **{len(df)}**")
    with st.expander("Lihat cuplikan data"):
        st.dataframe(df.head(10), width="stretch")

    kolom = list(df.columns)
    c1, c2, c3 = st.columns(3)
    kol_no = c1.selectbox("Kolom nomor faktur", kolom, index=tebak_kolom(kolom, ["no_faktur", "faktur", "nomor"]))
    kol_vendor = c2.selectbox("Kolom nama vendor", kolom, index=tebak_kolom(kolom, ["vendor", "supplier", "pemasok"]))
    kol_nominal = c3.selectbox("Kolom nominal", kolom, index=tebak_kolom(kolom, ["nominal", "jumlah", "nilai", "amount"]))

    c4, c5, c6 = st.columns(3)
    kelipatan = c4.number_input("Anggap bulat jika kelipatan (Rp)", min_value=1000, value=1_000_000, step=100_000)
    batas = c5.number_input("Batas persetujuan (Rp)", min_value=1000, value=50_000_000, step=1_000_000)
    persen = c6.slider("Dianggap dekat batas jika di atas (% dari batas)", 80, 99, 98)

    hasil, tidak_valid = cek_faktur(df, kol_no, kol_vendor, kol_nominal, kelipatan, batas, persen)
    if tidak_valid:
        st.warning(f"{tidak_valid} baris memiliki nominal yang bukan angka dan tidak ikut diuji nominalnya.")

    st.markdown("### Ringkasan temuan")
    kolom_metrik = st.columns(len(hasil))
    for kolom_ui, (nama, tabel) in zip(kolom_metrik, hasil.items()):
        kolom_ui.metric(nama, f"{len(tabel)} baris")

    total = sum(len(t) for t in hasil.values())
    if total == 0:
        st.success("Tidak ditemukan faktur yang mencurigakan berdasarkan empat pengujian ini.")
    else:
        st.warning("Ada faktur yang sebaiknya diperiksa. Rincian tiap pengujian ada di bawah.")

    penjelasan = {
        "Nomor faktur sama": "Nomor faktur yang muncul lebih dari sekali. Bisa jadi faktur yang sama dimasukkan dua kali.",
        "Vendor dan nominal sama": "Vendor dan nilai yang identik. Bisa jadi tagihan ganda yang diberi nomor berbeda.",
        "Nominal bulat": "Nilai kelipatan bulat yang jarang muncul pada transaksi wajar. Perlu dicek bukti pendukungnya.",
        "Nominal dekat batas persetujuan": "Nilai yang sedikit di bawah batas persetujuan. Bisa jadi tagihan dipecah agar lolos otorisasi.",
    }
    for nama, tabel in hasil.items():
        with st.expander(f"{nama} ({len(tabel)} baris)"):
            st.caption(penjelasan[nama])
            if tabel.empty:
                st.write("Tidak ada temuan.")
            else:
                st.dataframe(tabel, width="stretch")

    bagian = []
    for nama, tabel in hasil.items():
        if not tabel.empty:
            t = tabel.copy()
            t["alasan"] = nama
            bagian.append(t)
    if bagian:
        unduh_csv(pd.concat(bagian), "temuan_faktur.csv", "Unduh semua temuan (CSV)")


# ------------------------------------------------------------------
# Tab 2: Kalkulator sampel audit
# ------------------------------------------------------------------
def ukuran_sampel(keyakinan, toleransi, diharapkan):
    """Cari sampel terkecil agar peluang lolos salah, jika tingkat penyimpangan sebenarnya
    sama dengan batas toleransi, tidak melebihi (1 - keyakinan)."""
    alpha = 1 - keyakinan
    for n in range(1, 5001):
        c = int(n * diharapkan + 0.5)
        peluang = sum(comb(n, k) * toleransi**k * (1 - toleransi) ** (n - k) for k in range(c + 1))
        if peluang <= alpha:
            return n, c
    return None, None


def tab_sampel():
    st.subheader("Kalkulator Sampel Audit")
    st.write(
        "Auditor tidak selalu memeriksa semua dokumen. Alat ini menghitung berapa dokumen yang perlu diperiksa "
        "agar kesimpulan cukup meyakinkan, lalu memilihkan sampel secara acak."
    )

    df = ambil_data("sampel", {"Daftar faktur contoh": "contoh_faktur.csv"})
    populasi_awal = len(df) if df is not None else 1000

    c1, c2, c3, c4 = st.columns(4)
    populasi = c1.number_input("Jumlah populasi (dokumen)", min_value=1, value=int(populasi_awal), step=1)
    keyakinan = c2.selectbox("Tingkat keyakinan", [90, 95, 99], index=1) / 100
    toleransi = c3.slider("Penyimpangan yang masih bisa diterima (%)", 1, 20, 5) / 100
    diharapkan = c4.slider("Penyimpangan yang diperkirakan (%)", 0.0, 10.0, 0.0, step=0.5) / 100

    if diharapkan >= toleransi:
        st.error("Penyimpangan yang diperkirakan harus lebih kecil dari batas yang bisa diterima.")
        return

    n, c = ukuran_sampel(keyakinan, toleransi, diharapkan)
    if n is None:
        st.error("Ukuran sampel tidak ditemukan untuk kombinasi ini. Coba ubah angkanya.")
        return

    n_sesuai = min(int(np.ceil(n / (1 + n / populasi))), int(populasi))
    m1, m2, m3 = st.columns(3)
    m1.metric("Sampel sebelum penyesuaian", n)
    m2.metric("Sampel setelah penyesuaian populasi", n_sesuai)
    m3.metric("Penyimpangan maksimal di sampel", c)
    st.caption(
        "Perhitungan memakai pendekatan binomial untuk pengujian atribut. "
        "Penyesuaian populasi memakai perkiraan sederhana dan hanya berarti saat populasinya kecil."
    )
    st.info(
        f"Jika dari {n_sesuai} dokumen yang diperiksa ditemukan lebih dari {c} penyimpangan, "
        "hasil sampel tidak mendukung batas toleransi yang ditetapkan dan perlu ditindaklanjuti."
    )

    if df is not None:
        benih = st.number_input("Angka acak (agar hasil bisa diulang)", min_value=0, value=42, step=1)
        jumlah = min(n_sesuai, len(df))
        sampel = df.sample(n=jumlah, random_state=int(benih)).sort_index()
        st.markdown(f"### Sampel terpilih ({jumlah} baris)")
        st.dataframe(sampel, width="stretch")
        unduh_csv(sampel, "sampel_audit.csv", "Unduh sampel (CSV)")


# ------------------------------------------------------------------
# Tab 3: Uji kewajaran angka (Benford)
# ------------------------------------------------------------------
def uji_benford(angka):
    a = pd.to_numeric(pd.Series(angka), errors="coerce").dropna()
    a = a[a > 0]
    digit = a.apply(lambda x: int(f"{x:.10e}"[0]))
    digits = np.arange(1, 10)
    aktual = np.array([(digit == d).mean() for d in digits])
    harapan = np.log10(1 + 1 / digits)
    mad = float(np.abs(aktual - harapan).mean())
    return len(a), digits, aktual, harapan, mad


def kategori_mad(mad):
    if mad < 0.006:
        return "Sangat sesuai dengan pola yang diharapkan.", st.success
    if mad < 0.012:
        return "Cukup sesuai dengan pola yang diharapkan.", st.success
    if mad < 0.015:
        return "Sedikit menyimpang dari pola yang diharapkan.", st.warning
    return "Tidak sesuai dengan pola yang diharapkan dan perlu diselidiki lebih lanjut.", st.error


def tab_benford():
    st.subheader("Uji Kewajaran Angka (Hukum Benford)")
    st.write(
        "Pada banyak data keuangan yang wajar, angka berawalan 1 jauh lebih sering muncul daripada angka berawalan 9. "
        "Jika polanya berbeda jauh, ada baiknya data itu diperiksa. Pola yang berbeda belum tentu kecurangan, "
        "hanya tanda untuk melihat lebih dekat."
    )
    df = ambil_data(
        "benford",
        {
            "Transaksi wajar (contoh)": "contoh_transaksi_wajar.csv",
            "Transaksi janggal (contoh)": "contoh_transaksi_janggal.csv",
        },
    )
    if df is None:
        return

    kolom = list(df.columns)
    kol = st.selectbox("Kolom nominal", kolom, index=tebak_kolom(kolom, ["nominal", "jumlah", "nilai", "amount"]), key="kol_benford")
    n, digits, aktual, harapan, mad = uji_benford(df[kol])

    if n == 0:
        st.error("Tidak ada angka positif yang bisa diuji pada kolom ini.")
        return
    if n < 100:
        st.warning("Data kurang dari 100 angka sehingga hasil uji kurang andal.")

    pesan, tampil = kategori_mad(mad)
    tampil(pesan)
    c1, c2 = st.columns(2)
    c1.metric("Jumlah angka yang diuji", n)
    c2.metric("Selisih rata-rata (MAD)", f"{mad:.4f}")
    st.caption(
        "Kategori memakai ambang MAD yang lazim dikaitkan dengan Nigrini (2012). "
        "Cek kembali ambangnya pada sumber aslinya sebelum dikutip di laporan."
    )

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(digits, aktual * 100, label="Data Anda")
    ax.plot(digits, harapan * 100, marker="o", color="red", label="Pola yang diharapkan")
    ax.set_xlabel("Angka pertama")
    ax.set_ylabel("Persentase (%)")
    ax.set_xticks(digits)
    ax.legend()
    st.pyplot(fig)

    tabel = pd.DataFrame(
        {
            "Angka pertama": digits,
            "Data Anda (%)": (aktual * 100).round(1),
            "Diharapkan (%)": (harapan * 100).round(1),
            "Selisih (poin)": ((aktual - harapan) * 100).round(1),
        }
    )
    st.dataframe(tabel, width="stretch", hide_index=True)


# ------------------------------------------------------------------
# Halaman utama
# ------------------------------------------------------------------
st.title("🔍 Perkakas Audit Mini")
st.write("Tiga alat sederhana untuk memahami cara teknologi membantu auditor. Tidak perlu keahlian teknis.")
st.warning("Semua data contoh di situs ini fiktif. Jangan mengunggah data yang bersifat rahasia.")

tab1, tab2, tab3 = st.tabs(["Cek Faktur Ganda", "Kalkulator Sampel", "Uji Kewajaran Angka"])
with tab1:
    tab_faktur()
with tab2:
    tab_sampel()
with tab3:
    tab_benford()
