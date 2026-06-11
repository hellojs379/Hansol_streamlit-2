import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(
    page_title="한국 주식 대시보드",
    page_icon="📈",
    layout="wide",
)

STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "현대차": "005380.KS",
    "LG전자": "066570.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "셀트리온": "068270.KS",
    "POSCO홀딩스": "005490.KS",
    "KB금융": "105560.KS",
    "신한지주": "055550.KS",
}

PERIOD_OPTIONS = {
    "1개월": "1mo",
    "3개월": "3mo",
    "6개월": "6mo",
    "1년": "1y",
    "2년": "2y",
}


@st.cache_data(ttl=300)
def fetch_stock_data(ticker: str, period: str) -> pd.DataFrame:
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    return df


@st.cache_data(ttl=300)
def fetch_stock_info(ticker: str) -> dict:
    stock = yf.Ticker(ticker)
    return stock.info


def format_krw(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "N/A"
    return f"₩{value:,.0f}"


def format_pct(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "N/A"
    color = "green" if value >= 0 else "red"
    arrow = "▲" if value >= 0 else "▼"
    return f":{color}[{arrow} {abs(value):.2f}%]"


# ── Header ────────────────────────────────────────────────────────────────────
st.title("📈 한국 주식 대시보드")
st.caption(f"데이터 출처: Yahoo Finance  |  마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("설정")
    selected_period_label = st.selectbox("조회 기간", list(PERIOD_OPTIONS.keys()), index=2)
    selected_period = PERIOD_OPTIONS[selected_period_label]

    selected_stocks = st.multiselect(
        "종목 선택",
        list(STOCKS.keys()),
        default=list(STOCKS.keys()),
    )

    chart_type = st.radio("차트 유형", ["캔들스틱", "라인차트"], index=1)
    st.divider()
    st.info("새로고침하면 최신 데이터를 불러옵니다.")

if not selected_stocks:
    st.warning("종목을 하나 이상 선택해 주세요.")
    st.stop()

# ── Summary cards ─────────────────────────────────────────────────────────────
st.subheader("종목 현황")

with st.spinner("데이터 수집 중..."):
    summary_data = []
    for name in selected_stocks:
        ticker = STOCKS[name]
        df = fetch_stock_data(ticker, "5d")
        if df.empty:
            continue
        current = df["Close"].iloc[-1]
        prev = df["Close"].iloc[-2] if len(df) > 1 else current
        change_pct = (current - prev) / prev * 100
        volume = df["Volume"].iloc[-1]
        summary_data.append(
            {
                "종목": name,
                "현재가": current,
                "등락률(%)": change_pct,
                "거래량": volume,
                "ticker": ticker,
            }
        )

cols = st.columns(min(5, len(summary_data)))
for i, row in enumerate(summary_data):
    col = cols[i % 5]
    delta_color = "normal"
    with col:
        st.metric(
            label=row["종목"],
            value=format_krw(row["현재가"]),
            delta=f"{row['등락률(%)']:+.2f}%",
            delta_color="normal",
        )

# ── Summary table ─────────────────────────────────────────────────────────────
st.divider()
st.subheader("전체 종목 요약")

table_df = pd.DataFrame(summary_data).drop(columns=["ticker"])
table_df["현재가"] = table_df["현재가"].apply(lambda x: f"₩{x:,.0f}")
table_df["등락률(%)"] = table_df["등락률(%)"].apply(lambda x: f"{x:+.2f}%")
table_df["거래량"] = table_df["거래량"].apply(lambda x: f"{x:,.0f}")

st.dataframe(table_df, use_container_width=True, hide_index=True)

# ── Price trend comparison chart ──────────────────────────────────────────────
st.divider()
st.subheader(f"종목별 수익률 비교 ({selected_period_label})")

norm_fig = go.Figure()
with st.spinner("차트 생성 중..."):
    for name in selected_stocks:
        ticker = STOCKS[name]
        df = fetch_stock_data(ticker, selected_period)
        if df.empty:
            continue
        normalized = (df["Close"] / df["Close"].iloc[0] - 1) * 100
        norm_fig.add_trace(
            go.Scatter(
                x=df.index,
                y=normalized,
                mode="lines",
                name=name,
                hovertemplate="%{x}<br>수익률: %{y:.2f}%<extra></extra>",
            )
        )

norm_fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
norm_fig.update_layout(
    yaxis_title="수익률 (%)",
    xaxis_title="날짜",
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    height=450,
    margin=dict(l=40, r=40, t=40, b=40),
)
st.plotly_chart(norm_fig, use_container_width=True)

# ── Individual stock charts ───────────────────────────────────────────────────
st.divider()
st.subheader("종목별 상세 차트")

tab_names = selected_stocks[:10]
tabs = st.tabs(tab_names)

for tab, name in zip(tabs, tab_names):
    ticker = STOCKS[name]
    df = fetch_stock_data(ticker, selected_period)

    with tab:
        if df.empty:
            st.warning(f"{name} 데이터를 불러올 수 없습니다.")
            continue

        col1, col2 = st.columns([3, 1])

        with col1:
            if chart_type == "캔들스틱":
                fig = go.Figure(
                    data=[
                        go.Candlestick(
                            x=df.index,
                            open=df["Open"],
                            high=df["High"],
                            low=df["Low"],
                            close=df["Close"],
                            name=name,
                        )
                    ]
                )
            else:
                fig = go.Figure(
                    data=[
                        go.Scatter(
                            x=df.index,
                            y=df["Close"],
                            mode="lines",
                            name=name,
                            fill="tozeroy",
                            fillcolor="rgba(99,110,250,0.1)",
                            line=dict(color="rgb(99,110,250)", width=2),
                        )
                    ]
                )

            # Volume bar on secondary y-axis
            fig.add_trace(
                go.Bar(
                    x=df.index,
                    y=df["Volume"],
                    name="거래량",
                    yaxis="y2",
                    marker_color="rgba(180,180,180,0.4)",
                    showlegend=False,
                )
            )
            fig.update_layout(
                yaxis=dict(title="주가 (₩)", side="left"),
                yaxis2=dict(title="거래량", overlaying="y", side="right", showgrid=False),
                xaxis_title="날짜",
                height=400,
                margin=dict(l=40, r=60, t=20, b=40),
                hovermode="x unified",
                xaxis_rangeslider_visible=False,
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("**주요 지표**")
            latest = df.iloc[-1]
            period_high = df["High"].max()
            period_low = df["Low"].min()
            avg_volume = df["Volume"].mean()
            first_close = df["Close"].iloc[0]
            last_close = df["Close"].iloc[-1]
            period_return = (last_close / first_close - 1) * 100

            st.metric("현재가", format_krw(last_close))
            st.metric(f"{selected_period_label} 수익률", f"{period_return:+.2f}%")
            st.metric("기간 최고가", format_krw(period_high))
            st.metric("기간 최저가", format_krw(period_low))
            st.metric("평균 거래량", f"{avg_volume:,.0f}")

# ── Heatmap ───────────────────────────────────────────────────────────────────
st.divider()
st.subheader("등락률 히트맵")

heatmap_data = {"종목": [], "등락률(%)": [], "현재가": []}
for row in summary_data:
    heatmap_data["종목"].append(row["종목"])
    heatmap_data["등락률(%)"].append(row["등락률(%)"])
    heatmap_data["현재가"].append(row["현재가"])

heat_df = pd.DataFrame(heatmap_data)
heat_fig = px.treemap(
    heat_df,
    path=["종목"],
    values=[1] * len(heat_df),
    color="등락률(%)",
    color_continuous_scale=["#d62728", "#f5f5f5", "#2ca02c"],
    color_continuous_midpoint=0,
    custom_data=["현재가", "등락률(%)"],
)
heat_fig.update_traces(
    texttemplate="<b>%{label}</b><br>%{customdata[1]:+.2f}%",
    hovertemplate="<b>%{label}</b><br>현재가: ₩%{customdata[0]:,.0f}<br>등락률: %{customdata[1]:+.2f}%<extra></extra>",
)
heat_fig.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(heat_fig, use_container_width=True)

st.caption("데이터는 5분마다 자동 갱신됩니다. Yahoo Finance 기준 실시간 데이터가 아닐 수 있습니다.")
