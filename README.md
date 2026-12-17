# KriyaTrack — Dasbor Pemantauan Bisnis & AI UMKM Chiessewby

**Tim Capstone:** A26-CS288 (Dicoding Asah 2026)

## 1. Cara Menjalankan di Lokal (Windows / VS Code)

1. Buka folder `kriyatack-dashboard` di Visual Studio Code.
2. Buat dan aktifkan virtual environment, lalu instal dependensi:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Jalankan aplikasi Streamlit:
   ```bash
   streamlit run app.py
   ```

## 2. Fitur Utama Dasbor

- **KPI Eksekutif:** Total Pendapatan Bersih (dengan perbandingan _Month-over-Month_), Total Pesanan Selesai, _Average Order Value_ (AOV), dan rata-rata _Lead Time_ pengerjaan Pre-Order.
- **Integrasi Forecasting 6 Bulan (AE):** Menampilkan grafik sambung dari data aktual 24 bulan (`2024-12` s.d. `2026-11`) ke proyeksi 6 bulan ke depan (`2026-12` s.d. `2027-05`) lengkap dengan pita estimasi ±8%.
- **Performa SKU & Efisiensi Diskon:** Analisis Pareto produk induk, variasi SKU terlaris, serta sebaran efektivitas diskon terhadap kuantitas penjualan.
- **Simulator Rekomendasi _Frequently Bought Together_:** Menampilkan performa 7 persona keranjang belanja dan simulasi langsung rekomendasi pasangan produk berbasis aturan asosiasi tervalidasi (`Lift > 1.2`).
- **Pembaruan Data Mandiri (`st.file_uploader`):** Mendukung unggah file ekspor pesanan baru (`.xlsx` / `.csv`) maupun pembaruan file hasil _forecasting_ tim AI Engineer.

## 3. Panduan Integrasi Web untuk Fullstack (Farrel Ardan Awaly)

Setelah dasbor di-_deploy_ ke **Streamlit Community Cloud**, gunakan parameter query `?embed=true` pada URL saat menyematkan dasbor ke dalam aplikasi web utama KriyaTrack menggunakan tag `<iframe>`:

```html
<iframe
  src="https://URL-DEPLOYMENT-STREAMLIT-KAMU.streamlit.app/?embed=true"
  width="100%"
  height="900"
  frameborder="0"
></iframe>
```
