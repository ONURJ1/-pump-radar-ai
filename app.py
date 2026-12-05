import time
import requests
import pandas as pd
import streamlit as st
from datetime import datetime, timezone

BASE = "https://fapi.binance.com"
TIMEOUT = 12

st.set_page_config(page_title="PUMP RADAR AI", page_icon="📡", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px;}
[data-testid="stMetricValue"] {font-size: clamp(1.25rem, 4vw, 2rem);}
[data-testid="stDataFrame"] {width: 100%;}
@media (max-width: 640px) {
  .block-container {padding-left: 0.8rem; padding-right: 0.8rem;}
  h1 {font-size: 1.65rem !important;}
  h2 {font-size: 1.25rem !important;}
  [data-testid="stHorizontalBlock"] {gap: 0.5rem;}
  [data-testid="stMetric"] {padding: 0.55rem 0.25rem;}
  [data-testid="stSidebar"] {min-width: 75vw;}
}
</style>
""", unsafe_allow_html=True)

st.title("📡 PUMP RADAR AI")
st.caption("Binance USDⓈ-M Futures • USDT perpetual pairs • İlk sürüm: canlı tarama + erken uyarı puanı")
st.info("Bu sürüm yalnızca herkese açık piyasa verilerini okur. Emir göndermez, API anahtarı istemez ve yatırım tavsiyesi üretmez.")

@st.cache_data(ttl=20, show_spinner=False)
def get_json(path, params=None):
    r = requests.get(BASE + path, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

@st.cache_data(ttl=45, show_spinner=False)
def load_universe():
    info = get_json("/fapi/v1/exchangeInfo")
    return {
        s["symbol"] for s in info["symbols"]
        if s.get("quoteAsset") == "USDT"
        and s.get("contractType") == "PERPETUAL"
        and s.get("status") == "TRADING"
    }

def score_symbol(symbol):
    # 24h ticker and recent 5m candles; score is a heuristic, not a probability.
    ticker = get_json("/fapi/v1/ticker/24hr", {"symbol": symbol})
    klines = get_json("/fapi/v1/klines", {"symbol": symbol, "interval": "5m", "limit": 30})
    df = pd.DataFrame(klines, columns=[
        "open_time","open","high","low","close","volume","close_time",
        "quote_volume","trades","taker_buy_base","taker_buy_quote","ignore"
    ])
    for c in ["open","high","low","close","volume","quote_volume","taker_buy_base","taker_buy_quote"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if len(df) < 25:
        return None

    last = df.iloc[-1]
    prior = df.iloc[-25:-1]
    recent_vol = df["quote_volume"].iloc[-3:].mean()
    baseline_vol = df["quote_volume"].iloc[-24:-3].mean()
    vol_ratio = float(recent_vol / baseline_vol) if baseline_vol and baseline_vol > 0 else 0
    change_15m = float((last["close"] / df.iloc[-4]["close"] - 1) * 100)
    change_2h = float((last["close"] / df.iloc[-25]["close"] - 1) * 100)
    range_pct = float((prior["high"].max() / prior["low"].min() - 1) * 100) if prior["low"].min() else 0
    taker_ratio = float(last["taker_buy_quote"] / last["quote_volume"]) if last["quote_volume"] else 0.5
    price_24h = float(ticker.get("priceChangePercent", 0))
    quote_vol_24h = float(ticker.get("quoteVolume", 0))

    # Heuristic scoring: volume expansion, taker-buy imbalance, consolidation,
    # early momentum and avoidance of already-extended 24h moves.
    vol_pts = min(max((vol_ratio - 1) / 2.5, 0), 1) * 30
    buy_pts = min(max((taker_ratio - 0.48) / 0.22, 0), 1) * 20
    consolidation_pts = max(0, 15 - range_pct * 1.5)
    momentum_pts = min(max((change_15m + 0.3) / 1.8, 0), 1) * 15
    extension_penalty = min(max((price_24h - 5) * 1.5, 0), 25)
    negative_penalty = min(max((-change_15m) * 5, 0), 15)
    score = round(max(0, min(100, vol_pts + buy_pts + consolidation_pts + momentum_pts + 20 - extension_penalty - negative_penalty)))

    return {
        "Coin": symbol, "Puan": score, "24s %": price_24h,
        "15dk %": change_15m, "2s %": change_2h,
        "Hacim çarpanı": round(vol_ratio, 2),
        "Taker alış oranı": round(taker_ratio * 100, 1),
        "24s hacim (USDT)": quote_vol_24h,
        "5dk bant %": round(range_pct, 2),
    }

with st.sidebar:
    st.header("Tarama ayarları")
    max_symbols = st.selectbox("Her taramada incelenecek parite", [50, 100, 200, 350, 500, 0], index=5,
                               format_func=lambda x: "Tüm pariteler" if x == 0 else str(x))
    min_volume = st.number_input("Minimum 24s hacim (USDT)", min_value=0, value=0, step=500_000)
    refresh = st.selectbox("Yenileme aralığı", [30, 60, 120, 300], index=1)
    auto = st.checkbox("Otomatik yenileme", value=False)
    st.caption("İlk tarama süresi parite sayısına ve Binance API limitlerine bağlıdır.")

try:
    universe = sorted(load_universe())
    tickers = get_json("/fapi/v1/ticker/24hr")
    ticker_map = {x["symbol"]: x for x in tickers}
    symbols = [s for s in universe if s in ticker_map and float(ticker_map[s].get("quoteVolume", 0)) >= min_volume]
    symbols.sort(key=lambda s: float(ticker_map[s].get("quoteVolume", 0)), reverse=True)
    if max_symbols:
        symbols = symbols[:max_symbols]

    c1, c2, c3 = st.columns(3)
    c1.metric("Aktif USDT perpetual", f"{len(universe)}")
    c2.metric("Hacim filtresinden geçen", f"{len([s for s in universe if s in ticker_map and float(ticker_map[s].get('quoteVolume',0)) >= min_volume])}")
    c3.metric("Son tarama", datetime.now().strftime("%H:%M:%S"))

    if st.button("🔎 Şimdi tara", type="primary"):
        st.session_state["run_scan"] = True
    if "run_scan" not in st.session_state:
        st.session_state["run_scan"] = True

    if st.session_state["run_scan"]:
        rows, errors = [], 0
        progress = st.progress(0, text="Pariteler taranıyor…")
        for i, sym in enumerate(symbols):
            try:
                item = score_symbol(sym)
                if item:
                    rows.append(item)
            except Exception:
                errors += 1
            progress.progress((i + 1) / max(len(symbols), 1), text=f"{i+1}/{len(symbols)} • {sym}")
            time.sleep(0.12)
        progress.empty()
        st.session_state["results"] = rows
        st.session_state["errors"] = errors
        st.session_state["scan_time"] = datetime.now().strftime("%H:%M:%S")

    rows = st.session_state.get("results", [])
    if rows:
        df = pd.DataFrame(rows).sort_values(["Puan", "Hacim çarpanı"], ascending=False)
        st.subheader("Erken hareket adayları")
        st.caption("Puan, geçmişte doğrulanmış başarı olasılığı değildir; ilk sürümün test edilmesi gereken sezgisel skorudur.")
        top = df[df["Puan"] >= 70]
        a, b, c = st.columns(3)
        a.metric("70+ puanlı aday", len(top))
        b.metric("En yüksek puan", int(df["Puan"].max()))
        c.metric("Veri hatası", st.session_state.get("errors", 0))
        st.dataframe(df, use_container_width=True, hide_index=True,
                     column_config={"24s hacim (USDT)": st.column_config.NumberColumn(format="%,.0f")})
        st.download_button("CSV indir", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="pump_radar_scan.csv", mime="text/csv")
        st.subheader("Sinyal açıklaması")
        st.write("70+ puan: incelemeye değer aday. 85+ puan: öncelikli inceleme. Tek başına işlem sinyali değildir.")
    else:
        st.warning("Henüz sonuç yok. 'Şimdi tara' düğmesine basın.")
except Exception as e:
    st.error(f"Binance verisine erişilemedi: {e}")
    st.write("Bağlantıyı kontrol edin; bazı ağlarda Binance API erişimi kısıtlı olabilir.")

if auto:
    st.caption(f"Otomatik yenileme açık. Sayfayı {refresh} saniyede bir yenileyin veya taramayı yeniden başlatın.")
    st.markdown(f'<meta http-equiv="refresh" content="{refresh}">', unsafe_allow_html=True)

st.divider()
st.caption("Güvenlik: Bu prototip emir vermez. Gelecek sürümde önce backtest ve paper trading; gerçek işlem ancak açık onay, risk limitleri ve ayrı API izinleriyle.")
