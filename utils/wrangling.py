import os
import io
import pandas as pd
import numpy as np

SKU_CATEGORY_MAP = {
    "CSW-TB01": "Tas & Dompet",
    "CSW-MW07": "Tas & Dompet",
    "CSW-PC02": "Pouch & Organizer",
    "CSW-KC03": "Aksesori Gantungan",
    "CSW-PS04": "Aksesori Gantungan",
    "CSW-SC05": "Aksesori Rambut",
    "CSW-CF06": "Rajutan & Dekorasi",
    "CSW-GS08": "Paket Hadiah (Gift Set)",
}


def clean_currency(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").fillna(0)
    cleaned = (
        series.astype(str)
        .str.replace("Rp", "", regex=False)
        .str.replace(".", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0)


def wrangle_transactions(df_raw: pd.DataFrame) -> pd.DataFrame:
    """
    Membersihkan dan menstandarkan dataset transaksi baik dari file model-ready (65 kolom)
    maupun file ekspor mentah Shopee (49 kolom) yang diunggah UMKM melalui dasbor.
    """
    df = df_raw.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # Filter pesanan selesai jika kolom Status Pesanan tersedia
    if "Status Pesanan" in df.columns:
        valid_status = df["Status Pesanan"].astype(str).str.lower().isin(["selesai", "completed", "dikirim"])
        if valid_status.any():
            df = df[valid_status].copy()

    # Konversi kolom numerik utama
    num_cols = [
        "Harga Awal", "Harga Setelah Diskon", "Jumlah", "Subtotal Pesanan",
        "Total Diskon", "Diskon Dari Penjual", "Diskon Dari Shopee",
        "Ongkos Kirim Dibayar oleh Pembeli", "Total Pembayaran", "net_product_revenue"
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = clean_currency(df[col])

    # Konversi tanggal pesanan
    if "order_date" in df.columns:
        df["order_date_dt"] = pd.to_datetime(df["order_date"], errors="coerce")
    elif "Waktu Pesanan Dibuat" in df.columns:
        df["order_date_dt"] = pd.to_datetime(df["Waktu Pesanan Dibuat"], errors="coerce")
    else:
        df["order_date_dt"] = pd.Timestamp("2025-01-01")

    df["order_date"] = df["order_date_dt"].dt.strftime("%Y-%m-%d")
    if "month_period" not in df.columns or df["month_period"].isna().any():
        df["month_period"] = df["order_date_dt"].dt.strftime("%Y-%m")

    # Ekstraksi kategori produk
    if "product_category" not in df.columns or df["product_category"].isna().any():
        if "SKU Induk" in df.columns:
            df["product_category"] = df["SKU Induk"].map(SKU_CATEGORY_MAP).fillna("Produk Handmade Lainnya")
        else:
            df["product_category"] = "Produk Handmade Lainnya"

    # Ekstraksi sesi Pre-Order (PO-1: tgl 1-15, PO-2: tgl 16-31)
    if "open_po_session" not in df.columns or df["open_po_session"].isna().any():
        df["open_po_session"] = np.where(df["order_date_dt"].dt.day <= 15, "PO-1", "PO-2")

    # Perhitungan net_product_revenue jika belum tersedia
    if "net_product_revenue" not in df.columns:
        if "Harga Setelah Diskon" in df.columns and "Jumlah" in df.columns:
            df["net_product_revenue"] = df["Harga Setelah Diskon"] * df["Jumlah"]
        elif "Subtotal Pesanan" in df.columns:
            diskon = df["Total Diskon"] if "Total Diskon" in df.columns else 0
            df["net_product_revenue"] = (df["Subtotal Pesanan"] - diskon).clip(lower=0)
        else:
            df["net_product_revenue"] = 0

    # Perhitungan discount_rate jika belum tersedia
    if "discount_rate" not in df.columns:
        if "Harga Awal" in df.columns and "Harga Setelah Diskon" in df.columns:
            harga_awal = df["Harga Awal"].replace(0, np.nan)
            df["discount_rate"] = ((df["Harga Awal"] - df["Harga Setelah Diskon"]) / harga_awal).fillna(0).clip(0, 1)
        else:
            df["discount_rate"] = 0.0

    # Perhitungan order_lead_time_days jika belum tersedia
    if "order_lead_time_days" not in df.columns:
        if "Waktu Pesanan Selesai" in df.columns and "Waktu Pesanan Dibuat" in df.columns:
            selesai_dt = pd.to_datetime(df["Waktu Pesanan Selesai"], errors="coerce")
            dibuat_dt = pd.to_datetime(df["Waktu Pesanan Dibuat"], errors="coerce")
            df["order_lead_time_days"] = ((selesai_dt - dibuat_dt).dt.total_seconds() / 86400.0).round().fillna(5).clip(lower=1)
        else:
            df["order_lead_time_days"] = 5

    # Pastikan kolom identitas tersedia
    fallback_defaults = {
        "No. Pesanan": [f"ORD-{i+1:04d}" for i in range(len(df))],
        "SKU Induk": "CSW-GEN",
        "Nomor Referensi SKU": "CSW-GEN-01",
        "Nama Produk": "Produk Handmade Chiessewby",
        "Nama Variasi": "Standar",
        "Jumlah": 1,
        "Username (Pembeli)": "buyer_umkm",
        "Kota/Kabupaten": "Kota Samarinda",
        "Opsi Pengiriman": "Reguler",
    }
    for col, default_val in fallback_defaults.items():
        if col not in df.columns:
            df[col] = default_val

    return df


def read_uploaded_table(uploaded_file, preferred_sheet: str = None) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    raw_bytes = uploaded_file.read()
    buffer = io.BytesIO(raw_bytes)
    if name.endswith(".csv"):
        return pd.read_csv(buffer)
    xls = pd.ExcelFile(buffer)
    sheet_to_use = preferred_sheet if (preferred_sheet and preferred_sheet in xls.sheet_names) else xls.sheet_names[0]
    return pd.read_excel(xls, sheet_name=sheet_to_use)


def load_default_datasets(data_dir: str = "data"):
    tx_path = os.path.join(data_dir, "Model_Ready_Dataset_Chiessewby.xlsx")
    fc_path = os.path.join(data_dir, "monthly_revenue_actual_and_forecast_6m.xlsx")
    rec_path = os.path.join(data_dir, "Data Recomendation stage 2 cik.xlsx")

    df_tx = pd.read_excel(tx_path, sheet_name="Transaction_Model_Ready")
    df_tx = wrangle_transactions(df_tx)

    df_fc = pd.read_excel(fc_path, sheet_name=0)
    df_fc["month_period"] = df_fc["month_period"].astype(str)

    df_rec_items = pd.read_excel(rec_path, sheet_name="Order_Items_Stage1")
    df_rec_rules = pd.read_excel(rec_path, sheet_name="Association_Rules_Benchmark")
    df_rec_matrix = pd.read_excel(rec_path, sheet_name="User_Item_Matrix_Stub")

    return df_tx, df_fc, df_rec_items, df_rec_rules, df_rec_matrix
