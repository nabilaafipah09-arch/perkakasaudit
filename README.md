# Perkakas Audit Mini

Situs sederhana untuk membantu pemula memahami beberapa pengujian dasar dalam audit berbasis teknologi. Dibuat untuk tugas mata kuliah Teknologi Audit.

> **Peringatan:** semua data di repositori ini adalah **data tiruan (fiktif)**. Nama vendor dan angka dibuat acak untuk keperluan demonstrasi. Kemiripan dengan perusahaan atau transaksi nyata hanya kebetulan. Jangan mengunggah data rahasia ke situs ini.

## Isi repositori

| File | Fungsi |
|---|---|
| `app.py` | Kode situs (Streamlit) |
| `requirements.txt` | Daftar library yang dibutuhkan |
| `contoh_faktur.csv` | Contoh daftar faktur untuk tab Cek Faktur Ganda dan Kalkulator Sampel |
| `contoh_transaksi_wajar.csv` | Contoh angka transaksi dengan pola digit yang wajar (Benford) |
| `contoh_transaksi_janggal.csv` | Contoh angka transaksi yang sebagian sudah dimanipulasi |

## Kolom data

**contoh_faktur.csv** (118 baris, Januari sampai Maret 2026)

| Kolom | Isi |
|---|---|
| `no_faktur` | Nomor faktur |
| `tanggal` | Tanggal faktur (format tahun-bulan-hari) |
| `vendor` | Nama vendor (fiktif) |
| `deskripsi` | Keterangan pembelian |
| `nominal` | Nilai faktur dalam rupiah |

**contoh_transaksi_wajar.csv** dan **contoh_transaksi_janggal.csv** (masing-masing 1.000 baris)

| Kolom | Isi |
|---|---|
| `id_transaksi` | Nomor transaksi |
| `tanggal` | Tanggal transaksi |
| `nominal` | Nilai transaksi dalam rupiah |

## Pola yang sengaja disisipkan di contoh_faktur.csv

Data ini sengaja memuat beberapa kejanggalan agar alat bisa diuji.

- **5 pasang** faktur dengan **nomor yang sama** (faktur dimasukkan dua kali dengan tanggal berbeda)
- **4 pasang** faktur dengan **vendor dan nominal yang sama** tetapi nomor faktur berbeda
- **5 faktur** dengan nominal **bulat** (kelipatan jutaan)
- **4 faktur** dengan nominal **tepat di bawah Rp50.000.000**, yang diasumsikan sebagai batas persetujuan

Catatan: lima pasang faktur bernomor sama juga memiliki vendor dan nominal yang sama, sehingga uji vendor dan nominal akan menandai 9 pasang (18 baris) secara total.

## Pola di data Benford

- `contoh_transaksi_wajar.csv` dibuat dengan sebaran angka yang mengikuti Hukum Benford.
- `contoh_transaksi_janggal.csv` adalah salinan data wajar yang 380 barisnya diganti dengan angka berdigit depan 5 sampai 9.

## Menjalankan secara lokal

```
pip install -r requirements.txt
streamlit run app.py
```
