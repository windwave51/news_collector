
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
import requests
import time
import random
import numpy as np
from datetime import datetime, timedelta

# ════════════════════════════════════════════════════════════
# 페이지 설정
# ════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="국제정세 긴장 지수 대시보드",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS 스타일 ───────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: #1e2130;
        border-radius: 10px;
        padding: 16px 20px;
        border-left: 4px solid;
        margin-bottom: 8px;
    }
    .tension-high   { border-color: #e74c3c; }
    .tension-medium { border-color: #f39c12; }
    .tension-low    { border-color: #2ecc71; }
    .big-number { font-size: 2.2rem; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════
# 상수 & 키워드 설정
# ════════════════════════════════════════════════════════════
GDELT_DOC_URL = "https://api.gdeltproject.org/api/v2/doc/doc"

KEYWORDS = {
    "중동_긴장": ["Iran", "Hormuz", "Gaza", "Hamas", "Hezbollah"],
    "무역_관세": ["tariff", "trade war", "semiconductor", "chip ban"],
    "에너지":   ["oil price", "OPEC", "crude oil", "LNG"],
    "한반도":   ["North Korea", "DPRK", "Kim Jong Un", "South Korea"],
}

WEIGHTS = {
    "중동_긴장": 0.35,
    "에너지":    0.25,
    "무역_관세": 0.25,
    "한반도":    0.15,
}

TICKERS = {
    "유가(WTI)":     "CL=F",
    "환율(USD/KRW)": "KRW=X",
    "코스피":        "^KS11",
    "금(Gold)":      "GC=F",
    "S&P500":        "^GSPC",
}

CAT_COLORS = {
    "중동_긴장": "#e74c3c",
    "무역_관세": "#3498db",
    "에너지":   "#2ecc71",
    "한반도":   "#f39c12",
}

# ════════════════════════════════════════════════════════════
# 데이터 수집 함수 (캐시 10분)
# ════════════════════════════════════════════════════════════
def gdelt_request(params, max_retries=4):
    for attempt in range(max_retries):
        try:
            resp = requests.get(GDELT_DOC_URL, params=params, timeout=15)
            if resp.status_code == 429:
                time.sleep((2 ** attempt) + random.uniform(1, 3))
                continue
            resp.raise_for_status()
            return resp.json()
        except Exception:
            time.sleep((2 ** attempt) + random.uniform(1, 2))
    return None


@st.cache_data(ttl=600, show_spinner=False)
def fetch_articles(keyword, max_records=25, timespan="3d"):
    params = {
        "query": keyword, "mode": "ArtList",
        "maxrecords": max_records, "format": "json",
        "timespan": timespan, "sort": "DateDesc",
    }
    data = gdelt_request(params)
    if not data:
        return pd.DataFrame()
    articles = data.get("articles", [])
    if not articles:
        return pd.DataFrame()
    df = pd.DataFrame(articles)
    cols = ["title", "url", "seendate", "sourcecountry", "language"]
    df = df[[c for c in cols if c in df.columns]].copy()
    df["keyword"] = keyword
    df["seendate"] = pd.to_datetime(df["seendate"], format="%Y%m%dT%H%M%SZ", errors="coerce")
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_gdelt_all(timespan="3d"):
    all_dfs = []
    for category, keywords in KEYWORDS.items():
        for kw in keywords:
            df = fetch_articles(kw, timespan=timespan)
            if not df.empty:
                df["category"] = category
                all_dfs.append(df)
            time.sleep(random.uniform(3.5, 5.0))
    if not all_dfs:
        return pd.DataFrame()
    df_all = pd.concat(all_dfs, ignore_index=True)
    return df_all.drop_duplicates(subset="url").reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def load_market(days=30):
    end   = datetime.now()
    start = end - timedelta(days=days)
    result = {}
    for name, ticker in TICKERS.items():
        try:
            df = yf.download(ticker, start=start, end=end,
                             progress=False, auto_adjust=True)
            if df.empty:
                continue
            close = df["Close"]
            if isinstance(close, pd.DataFrame):
                close = close.iloc[:, 0]
            result[name] = close.rename(name)
        except Exception:
            pass
    if not result:
        return pd.DataFrame()
    return pd.concat(result.values(), axis=1)


def calc_tension(df_gdelt):
    if df_gdelt.empty:
        return {cat: 0.0 for cat in KEYWORDS}, 0.0
    cat_counts = df_gdelt.groupby("category").size()
    total = cat_counts.sum()
    pct = {cat: round(cat_counts.get(cat, 0) / total * 100, 1) for cat in KEYWORDS}
    score = sum(pct[cat] * WEIGHTS[cat] for cat in KEYWORDS)
    return pct, round(score, 1)


# ════════════════════════════════════════════════════════════
# 사이드바
# ════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("🌍 국제정세 대시보드")
    st.caption(f"업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    st.divider()

    timespan_map = {"최근 1일": "1d", "최근 3일": "3d", "최근 7일": "7d"}
    sel_timespan = st.selectbox("📅 뉴스 수집 기간", list(timespan_map.keys()), index=1)
    market_days  = st.slider("📈 시장 데이터 기간 (일)", 7, 90, 30)
    st.divider()

    if st.button("🔄 데이터 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.markdown("**데이터 소스**")
    st.markdown("- 📰 GDELT Project API")
    st.markdown("- 📈 Yahoo Finance")

# ════════════════════════════════════════════════════════════
# 데이터 로드
# ════════════════════════════════════════════════════════════
ts = timespan_map[sel_timespan]

with st.spinner("📡 GDELT 뉴스 수집 중... (약 1~2분)"):
    df_gdelt = load_gdelt_all(timespan=ts)

with st.spinner("📈 시장 데이터 수집 중..."):
    df_market = load_market(days=market_days)

cat_pct, tension_score = calc_tension(df_gdelt)

# ════════════════════════════════════════════════════════════
# 메인 레이아웃
# ════════════════════════════════════════════════════════════
st.title("🌍 국제정세 긴장 지수 대시보드")

# ── 상단 KPI 카드 ────────────────────────────────────────────
tension_level = "HIGH" if tension_score >= 40 else "MEDIUM" if tension_score >= 28 else "LOW"
level_emoji   = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}[tension_level]
level_css     = {"HIGH": "tension-high", "MEDIUM": "tension-medium", "LOW": "tension-low"}[tension_level]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card {level_css}">
        <div style="font-size:0.85rem; color:#aaa;">종합 긴장 지수</div>
        <div class="big-number">{tension_score:.1f}<span style="font-size:1rem;"> / 100</span></div>
        <div>{level_emoji} {tension_level}</div>
    </div>""", unsafe_allow_html=True)

with col2:
    total_articles = len(df_gdelt) if not df_gdelt.empty else 0
    st.markdown(f"""
    <div class="metric-card" style="border-color:#3498db;">
        <div style="font-size:0.85rem; color:#aaa;">수집 기사 수</div>
        <div class="big-number">{total_articles:,}</div>
        <div>📰 {sel_timespan}</div>
    </div>""", unsafe_allow_html=True)

with col3:
    top_cat = max(cat_pct, key=cat_pct.get) if cat_pct else "-"
    top_val = cat_pct.get(top_cat, 0)
    st.markdown(f"""
    <div class="metric-card" style="border-color:{CAT_COLORS.get(top_cat,'#aaa')};">
        <div style="font-size:0.85rem; color:#aaa;">최고 긴장 카테고리</div>
        <div class="big-number" style="font-size:1.6rem;">{top_cat}</div>
        <div>📊 {top_val:.1f}% 비중</div>
    </div>""", unsafe_allow_html=True)

with col4:
    wti_val = df_market["유가(WTI)"].dropna().iloc[-1] if "유가(WTI)" in df_market else 0
    wti_chg = (df_market["유가(WTI)"].dropna().iloc[-1] /
               df_market["유가(WTI)"].dropna().iloc[0] - 1) * 100 if "유가(WTI)" in df_market else 0
    chg_color = "#e74c3c" if wti_chg < 0 else "#2ecc71"
    st.markdown(f"""
    <div class="metric-card" style="border-color:#e74c3c;">
        <div style="font-size:0.85rem; color:#aaa;">WTI 유가</div>
        <div class="big-number">${wti_val:.1f}</div>
        <div style="color:{chg_color};">{wti_chg:+.1f}% ({market_days}일)</div>
    </div>""", unsafe_allow_html=True)

st.divider()

# ── 탭 레이아웃 ──────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📰 긴장 지수 분석", "📈 시장 현황", "🗞️ 최신 뉴스"])

# ════════ TAB 1: 긴장 지수 ════════════════════════════════════
with tab1:
    c1, c2 = st.columns(2)

    with c1:
        # 카테고리별 파이차트
        fig_pie = px.pie(
            names=list(cat_pct.keys()),
            values=list(cat_pct.values()),
            color=list(cat_pct.keys()),
            color_discrete_map=CAT_COLORS,
            title="카테고리별 긴장 지수 구성",
            hole=0.4,
        )
        fig_pie.update_traces(textposition="outside", textinfo="label+percent")
        fig_pie.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig_pie, use_container_width=True)

    with c2:
        # 키워드별 막대차트
        if not df_gdelt.empty:
            kw_counts = (df_gdelt.groupby(["keyword","category"])
                         .size().reset_index(name="count")
                         .sort_values("count", ascending=True))
            fig_bar = px.bar(
                kw_counts, x="count", y="keyword",
                color="category",
                color_discrete_map=CAT_COLORS,
                orientation="h",
                title="키워드별 기사 수",
            )
            fig_bar.update_layout(height=400, showlegend=True,
                                  legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig_bar, use_container_width=True)

    # 국가별 히트맵
    if not df_gdelt.empty:
        country_cat = (df_gdelt.groupby(["sourcecountry","category"])
                       .size().unstack(fill_value=0))
        top_countries = df_gdelt["sourcecountry"].value_counts().head(15).index
        country_cat   = country_cat.loc[country_cat.index.isin(top_countries)]

        fig_heat = px.imshow(
            country_cat.T,
            color_continuous_scale="Reds",
            title="국가 × 카테고리 뉴스 밀도 (Top 15국)",
            aspect="auto",
        )
        fig_heat.update_layout(height=300)
        st.plotly_chart(fig_heat, use_container_width=True)

# ════════ TAB 2: 시장 현황 ════════════════════════════════════
with tab2:
    if df_market.empty:
        st.warning("시장 데이터를 불러올 수 없습니다.")
    else:
        df_pct = (df_market / df_market.iloc[0] - 1) * 100  # 기준일 대비 %

        ticker_colors = {
            "유가(WTI)":     "#e74c3c",
            "환율(USD/KRW)": "#f39c12",
            "코스피":        "#3498db",
            "금(Gold)":      "#f1c40f",
            "S&P500":        "#2ecc71",
        }

        fig_mkt = go.Figure()
        for col in df_pct.columns:
            fig_mkt.add_trace(go.Scatter(
                x=df_pct.index, y=df_pct[col],
                name=col,
                line=dict(color=ticker_colors.get(col), width=2),
                mode="lines",
            ))
        fig_mkt.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        fig_mkt.update_layout(
            title=f"시장 지표 변화율 (기준일 대비 %, {market_days}일)",
            yaxis_title="변화율 (%)",
            height=400,
            hovermode="x unified",
            legend=dict(orientation="h", y=-0.2),
        )
        st.plotly_chart(fig_mkt, use_container_width=True)

        # 상관관계 히트맵
        corr = df_market.pct_change(fill_method=None).dropna().corr().round(2)
        fig_corr = px.imshow(
            corr,
            text_auto=True,
            color_continuous_scale="RdYlGn",
            zmin=-1, zmax=1,
            title="시장 지표 상관관계",
            aspect="auto",
        )
        fig_corr.update_layout(height=380)
        st.plotly_chart(fig_corr, use_container_width=True)

# ════════ TAB 3: 최신 뉴스 ════════════════════════════════════
with tab3:
    if df_gdelt.empty:
        st.warning("뉴스 데이터 없음")
    else:
        sel_cat = st.selectbox("카테고리 선택",
                               ["전체"] + list(KEYWORDS.keys()))
        df_show = df_gdelt if sel_cat == "전체" else df_gdelt[df_gdelt["category"] == sel_cat]
        df_show = df_show.sort_values("seendate", ascending=False).head(50)

        for _, row in df_show.iterrows():
            cat_color = CAT_COLORS.get(row.get("category",""), "#aaa")
            date_str  = row["seendate"].strftime("%m/%d %H:%M") if pd.notna(row["seendate"]) else ""
            st.markdown(
                f'<div style="border-left:3px solid {cat_color}; padding:6px 12px; margin:4px 0;">'
                f'<span style="font-size:0.75rem; color:#aaa;">{date_str} | {row.get("sourcecountry","")} | {row.get("category","")}</span><br>'
                f'<a href="{row["url"]}" target="_blank" style="color:#ddd; text-decoration:none;">{row["title"]}</a>'
                f'</div>',
                unsafe_allow_html=True,
            )

# ── 푸터 ─────────────────────────────────────────────────────
st.divider()
st.caption("© news_collector | GDELT Project + Yahoo Finance | 10분 캐시 자동 갱신")
