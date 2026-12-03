
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(
    page_title="기온·일사량과 오존 농도 분석",
    layout="wide"
)

st.title("2025년 6~8월 기온·일사량과 오존 농도의 상관관계")

st.warning(
    "주의: 아래 자료는 일부 사용자 제공 수치를 제외하면 모의 데이터입니다. "
    "실제 관측값과 구분해야 하며, 모의 데이터의 상관계수는 "
    "실제 과학적 탐구 결과로 사용할 수 없습니다."
)

# ------------------------------------------------
# 1. 날짜별로 알려준 실제 수치
# ------------------------------------------------

known = {
    "2025-06-24": {"기온": 34.2, "오존": 0.0699},
    "2025-06-09": {"기온": 30.2, "오존": 0.1044},

    "2025-07-27": {"기온": 38.0, "오존": 0.0926},
    "2025-07-25": {"기온": 36.3, "오존": 0.1183},

    "2025-08-24": {"기온": 34.7, "오존": 0.0718},
}

# ------------------------------------------------
# 2. 모의 데이터 생성
# ------------------------------------------------

rng = np.random.default_rng(42)

records = []

for month in [6, 7, 8]:

    dates = pd.date_range(
        f"2025-{month:02d}-01",
        f"2025-{month:02d}-{pd.Period(f'2025-{month:02d}').days_in_month}"
    )

    for date in dates:

        key = date.strftime("%Y-%m-%d")

        # 모의 기온과 일사량
        seasonal_temp = {
            6: 28.5,
            7: 31.5,
            8: 30.5
        }[month]

        temp = seasonal_temp + rng.normal(0, 3.0)

        solar = max(
            5,
            18 + 0.7 * (temp - seasonal_temp)
            + rng.normal(0, 3)
        )

        # 모의 오존 농도
        ozone = (
            0.065
            + 0.0015 * (temp - 28)
            + 0.0007 * (solar - 18)
            + rng.normal(0, 0.012)
        )

        ozone = max(0.005, min(0.13, ozone))

        # 알려준 값은 그대로 사용
        if key in known:
            temp = known[key]["기온"]
            ozone = known[key]["오존"]

        records.append({
            "날짜": date,
            "월": month,
            "기온": round(temp, 2),
            "일사량": round(solar, 2),
            "오존 농도": round(ozone, 4),
            "자료 구분": (
                "사용자 제공 수치"
                if key in known
                else "모의 데이터"
            )
        })

data = pd.DataFrame(records)

# ------------------------------------------------
# 3. 데이터 확인
# ------------------------------------------------

st.header("1. 분석 자료")

st.write(f"전체 자료: **{len(data)}일**")

st.dataframe(data, use_container_width=True)

st.caption(
    "기온·오존 농도는 일부 사용자 제공 수치를 포함하며, "
    "나머지는 모의값입니다. 일사량은 전부 모의값입니다."
)

# ------------------------------------------------
# 4. 회귀분석 및 그래프
# ------------------------------------------------

def draw_graph(df, x_col, title, x_label):

    x = df[x_col].to_numpy()
    y = df["오존 농도"].to_numpy()

    r = np.corrcoef(x, y)[0, 1]

    slope, intercept = np.polyfit(x, y, 1)

    predicted = slope * x + intercept

    ss_res = np.sum((y - predicted) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    r2 = 1 - ss_res / ss_tot if ss_tot != 0 else np.nan

    line_x = np.linspace(x.min(), x.max(), 100)
    line_y = slope * line_x + intercept

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=x,
        y=y,
        mode="markers",
        name="일별 자료",
        marker=dict(size=8),
        text=df["날짜"].dt.strftime("%Y-%m-%d"),
        hovertemplate=(
            "날짜: %{text}<br>"
            + x_label + ": %{x}<br>"
            + "오존 농도: %{y}<extra></extra>"
        )
    ))

    fig.add_trace(go.Scatter(
        x=line_x,
        y=line_y,
        mode="lines",
        name="선형 회귀선"
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_label,
        yaxis_title="오존 농도 (ppm)",
        template="plotly_white",
        height=420
    )

    st.plotly_chart(fig, use_container_width=True)

    c1, c2, c3 = st.columns(3)

    c1.metric("상관계수 r", f"{r:.4f}")
    c2.metric("결정계수 R²", f"{r2:.4f}")
    c3.metric("자료 수", f"{len(df)}일")

    if r > 0:
        result = "양의 상관관계"
    elif r < 0:
        result = "음의 상관관계"
    else:
        result = "선형 상관관계가 거의 없음"

    st.write(f"**분석 결과: {result}**")

    st.caption(
        f"회귀식: y = {slope:.5f}x + {intercept:.5f}"
    )


# ------------------------------------------------
# 5. 월별 그래프 6개
# ------------------------------------------------

st.header("2. 월별 상관관계 분석")

for month in [6, 7, 8]:

    month_data = data[data["월"] == month]

    st.divider()
    st.subheader(f"2025년 {month}월")

    left, right = st.columns(2)

    with left:
        draw_graph(
            month_data,
            "기온",
            f"{month}월 기온과 오존 농도의 관계",
            "기온 (℃)"
        )

    with right:
        draw_graph(
            month_data,
            "일사량",
            f"{month}월 일사량과 오존 농도의 관계",
            "일사량 (모의값)"
        )

# ------------------------------------------------
# 6. 전체 데이터 분석
# ------------------------------------------------

st.divider()
st.header("3. 6~8월 전체 상관관계")

left, right = st.columns(2)

with left:
    draw_graph(
        data,
        "기온",
        "6~8월 전체 기온과 오존 농도의 관계",
        "기온 (℃)"
    )

with right:
    draw_graph(
        data,
        "일사량",
        "6~8월 전체 일사량과 오존 농도의 관계",
        "일사량 (모의값)"
    )

# ------------------------------------------------
# 7. 자료 다운로드
# ------------------------------------------------

st.divider()

csv = data.to_csv(
    index=False,
    encoding="utf-8-sig"
)

st.download_button(
    "분석 자료 CSV 다운로드",
    data=csv,
    file_name="2025_오존_기온_일사량_모의자료.csv",
    mime="text/csv"
)

st.info(
    "상관계수는 두 변수의 선형적 관계를 나타냅니다. "
    "R²는 단순 선형회귀모형의 설명력을 나타내며, "
    "인과관계를 증명하는 값은 아닙니다."
)
