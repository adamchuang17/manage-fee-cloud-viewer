import streamlit as st
import pandas as pd
import requests
from io import BytesIO

st.set_page_config(page_title="Manage Fee Cloud Viewer", layout="wide")

st.title("管理費雲端查詢（簡版）")
st.caption("資料來源：OneDrive 公開唯讀 Excel；建議將連結設為任何人可檢視。")

DEFAULT_URL = "https://1drv.ms/x/c/2ACDE9965B6EC376/EaerhfEsHpRLmb8_mZXj224BiItYylsoHrmlA9v1H1ho0A?e=RhY1LY"

with st.sidebar:
    st.subheader("資料來源設定")
    url = st.text_input("OneDrive 公開唯讀連結", value=DEFAULT_URL, help="貼上 OneDrive 產生的『任何人可檢視』連結。若讀取失敗，請重新產生或改用 Google Drive。")
    force_download = st.checkbox("嘗試以下載模式讀取（在連結後加上 &download=1）", value=True)
    st.divider()
    st.subheader("操作")
    do_load = st.button("讀取資料", type="primary")
    st.caption("若讀取卡住，請檢查：1) 連結是否真的『任何人可檢視』；2) 檔案是否為 .xlsx；3) 嘗試勾選下載模式。")

@st.cache_data(show_spinner=True, ttl=120)
def load_excel_from_onedrive(shared_url: str, try_download: bool = True) -> pd.DataFrame:
    if try_download and "download=1" not in shared_url:
        sep = "&" if "?" in shared_url else "?"
        shared_url = f"{shared_url}{sep}download=1"
    headers = {"User-Agent": "Mozilla/5.0"}
    r = requests.get(shared_url, headers=headers, allow_redirects=True, timeout=30)
    r.raise_for_status()
    # 嘗試以 Excel 解析；失敗時丟出錯誤讓 UI 顯示訊息
    return pd.read_excel(BytesIO(r.content))

def try_guess_columns(df: pd.DataFrame):
    # 盡量猜測常見欄位名稱
    cols = df.columns.astype(str).tolist()
    guess = {
        "building": None,
        "address": None,
        "payer": None,
        "month": None,
        "amount": None,
        "date": None,
    }
    # 常見中文名
    for c in cols:
        if guess["building"] is None and any(k in c for k in ["棟", "大樓", "區別"]):
            guess["building"] = c
        if guess["address"] is None and any(k in c for k in ["地址", "門牌", "住址"]):
            guess["address"] = c
        if guess["payer"] is None and any(k in c for k in ["收費者", "住戶代號", "區權人", "戶名"]):
            guess["payer"] = c
        if guess["month"] is None and any(k in c for k in ["月份", "期間", "月"]):
            guess["month"] = c
        if guess["amount"] is None and any(k in c for k in ["金額", "應收", "實收"]):
            guess["amount"] = c
        if guess["date"] is None and any(k in c for k in ["日期", "時間", "入帳日"]):
            guess["date"] = c
    return guess

def df_filters_ui(df: pd.DataFrame):
    st.subheader("查詢條件")
    guess = try_guess_columns(df)
    cols = df.columns.astype(str).tolist()

    # 自由關鍵字
    kw = st.text_input("關鍵字（會在所有欄位中模糊比對）", value="")

    # 動態下拉（若有猜到）
    left, right, third = st.columns(3)
    building_val = address_val = month_val = None
    if guess["building"] and guess["building"] in df:
        with left:
            options = ["（全部）"] + sorted([str(x) for x in df[guess["building"]].dropna().unique()])
            sel = st.selectbox(f"{guess['building']} 選擇", options)
            if sel != "（全部）":
                building_val = sel
    if guess["address"] and guess["address"] in df:
        with right:
            options = ["（全部）"] + sorted([str(x) for x in df[guess["address"]].dropna().unique()])
            sel = st.selectbox(f"{guess['address']} 選擇", options)
            if sel != "（全部）":
                address_val = sel
    if guess["month"] and guess["month"] in df:
        with third:
            options = ["（全部）"] + sorted([str(x) for x in df[guess["month"]].dropna().unique()])
            sel = st.selectbox(f"{guess['month']} 選擇", options)
            if sel != "（全部）":
                month_val = sel

    # 依條件過濾
    mask = pd.Series([True] * len(df))
    if building_val and guess["building"] in df:
        mask &= df[guess["building"]].astype(str) == building_val
    if address_val and guess["address"] in df:
        mask &= df[guess["address"]].astype(str) == address_val
    if month_val and guess["month"] in df:
        mask &= df[guess["month"]].astype(str) == month_val
    if kw.strip():
        kw_lower = kw.strip().lower()
        mask &= df.astype(str).apply(lambda col: col.str.lower().str.contains(kw_lower, na=False)).any(axis=1)

    filtered = df[mask].copy()
    return filtered, guess

def render_table(df: pd.DataFrame):
    st.dataframe(df, use_container_width=True, hide_index=True)

def render_summary(df: pd.DataFrame, guess):
    if df.empty:
        st.info("沒有符合條件的資料。")
        return
    left, right, third = st.columns(3)
    with left:
        st.metric("筆數", f"{len(df):,}")
    if guess.get("amount") and guess["amount"] in df:
        try:
            total = pd.to_numeric(df[guess["amount"]], errors="coerce").fillna(0).sum()
            with right:
                st.metric("金額合計", f"{total:,.0f}")
        except Exception:
            pass
    if guess.get("month") and guess["month"] in df:
        by_m = df.groupby(df[guess["month"]].astype(str)).size().sort_index()
        with third:
            st.write("按月份筆數")
            st.bar_chart(by_m)

if do_load:
    try:
        df = load_excel_from_onedrive(url, try_download=force_download)
        st.success(f"讀取成功，共 {len(df):,} 筆。")
        filtered, guess = df_filters_ui(df)
        render_summary(filtered, guess)
        st.divider()
        render_table(filtered)

        # 匯出
        st.download_button(
            "下載目前篩選結果（CSV）",
            data=filtered.to_csv(index=False).encode("utf-8-sig"),
            file_name="manage_fee_filtered.csv",
            mime="text/csv",
        )
    except Exception as e:
        st.error("讀取失敗：可能是連結未設為『任何人可檢視』、網路限制、或非 .xlsx 格式。")
        with st.expander("錯誤細節"):
            st.exception(e)
        st.info("備案：可在下方直接上傳本機 Excel 測試 UI。")

uploaded = st.file_uploader("（備案）上傳本機 Excel 以測試查詢功能", type=["xlsx", "xlsm", "xls"])
if uploaded is not None:
    try:
        df2 = pd.read_excel(uploaded)
        st.success(f"本機檔案讀取成功，共 {len(df2):,} 筆。")
        filtered2, guess2 = df_filters_ui(df2)
        render_summary(filtered2, guess2)
        st.divider()
        render_table(filtered2)
    except Exception as e:
        st.error("本機檔案解析失敗，請確認為有效的 Excel。")
        with st.expander("錯誤細節"):
            st.exception(e)
