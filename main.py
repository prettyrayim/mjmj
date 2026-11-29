
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="여름철 오존 농도 탐구",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?")
st.markdown("""
**필리핀 망고 소녀들 | 20207 최라임 · 20714 김찬휘**

2025년 6~8월 서울 중구 덕수궁길 대기오염 및 기상 자료 분석
""")

st.divider()

st.markdown("""
### 🔎 탐구 질문
기온과 일사량이 높아질수록 실제 대기 중 오존 농도도 증가할까?

기온과 일사량을 독립변수, 오존 농도를 종속변수로 설정하여
공공데이터와 회귀분석을 통해 변수 사이의 관계를 탐구한다.
""")

# ==========================================
# 2. 데이터 업로드
# ==========================================

st.header("1. 데이터 불러오기")

st.markdown("""
에어코리아와 기상청에서 수집한 자료를 결합한 CSV 파일을 업로드하세요.

필수 변수:
- 날짜 또는 날짜 및 시간
- 기온(℃)
- 일사량
- 오존 농도(ppm)

선택 변수:
- 풍속(m/s)
""")

uploaded = st.file_uploader(
    "2025년 6~8월 통합 CSV 파일",
    type=["csv"]
)

if uploaded is None:
    st.info("CSV 파일을 업로드하면 실제 데이터 분석이 시작됩니다.")
    st.stop()

# ==========================================
# 3. 데이터 읽기 및 열 이름 통일
# ==========================================

try:
    try:
        raw = pd.read_csv(uploaded, encoding="utf-8-sig")
    except UnicodeDecodeError:
        uploaded.seek(0)
        raw = pd.read_csv(uploaded, encoding="cp949")

    raw.columns = raw.columns.astype(str).str.strip()

    aliases = {
        "날짜": "date",
        "일자": "date",
        "날짜 및 시간": "datetime",
        "측정일시": "datetime",
        "일시": "datetime",
        "측정시간": "time",
        "시간": "time",
        "기온": "temperature",
        "기온(℃)": "temperature",
        "기온(°C)": "temperature",
        "평균기온": "temperature",
        "기온(도)": "temperature",
        "일사량": "solar",
        "일사량(MJ/m2)": "solar",
        "일사량(MJ/m²)": "solar",
        "오존": "ozone",
        "오존농도": "ozone",
        "오존 농도(ppm)": "ozone",
        "풍속": "wind",
        "풍속(m/s)": "wind"
    }

    df = raw.rename(columns=aliases).copy()

    # 날짜와 시간 결합
    if "datetime" not in df.columns:

        if "date" not in df.columns:
            st.error("날짜 또는 날짜 및 시간 열이 필요합니다.")
            st.stop()

        if "time" in df.columns:
            time_values = df["time"].astype(str).str.strip()

            numeric_time = pd.to_numeric(
                df["time"], errors="coerce"
            )

            time_values = time_values.where(
                numeric_time.isna(),
                numeric_time.astype("Int64").astype(str).str.zfill(2) + ":00"
            )

            df["datetime"] = pd.to_datetime(
                df["date"].astype(str).str.strip()
                + " "
                + time_values,
                errors="coerce"
            )

        else:
            df["datetime"] = pd.to_datetime(
                df["date"], errors="coerce"
            )

    else:
        df["datetime"] = pd.to_datetime(
            df["datetime"], errors="coerce"
        )

    required = ["temperature", "solar", "ozone"]

    missing_columns = [
        c for c in required if c not in df.columns
    ]

    if missing_columns:
        st.error(
            "필수 열이 없습니다: "
            + ", ".join(missing_columns)
        )
        st.stop()

    # 숫자형 변환
    for c in required + ["wind"]:
        if c in df.columns:
            df[c] = pd.to_numeric(
                df[c], errors="coerce"
            )

    df = df.replace([np.inf, -np.inf], np.nan)

except Exception as e:
    st.error(f"데이터 읽기 오류: {e}")
    st.stop()

# ==========================================
# 4. 데이터 개요
# ==========================================

st.divider()
st.header("2. 데이터 개요")

st.markdown("""
데이터 분석에 앞서 전체 관측값의 규모와 변수별 결측값을 확인한다.
""")

total_rows = len(df)

col1, col2, col3 = st.columns(3)

col1.metric("전체 데이터 행 수", f"{total_rows:,}개")
col2.metric("전체 열 수", f"{len(df.columns)}개")
col3.metric(
    "결측값이 있는 행",
    f"{df.isna().any(axis=1).sum():,}개"
)

st.subheader("변수별 결측값 현황")

missing_table = pd.DataFrame({
    "변수": df.columns,
    "결측값 개수": df.isna().sum().values,
    "결측 비율(%)": (
        df.isna().mean().values * 100
    ).round(2)
})

st.dataframe(
    missing_table,
    use_container_width=True,
    hide_index=True
)

# 월별 자료 개수
df["월"] = df["datetime"].dt.month

month_counts = (
    df.dropna(subset=["datetime"])
    .groupby("월")
    .size()
    .reindex([6, 7, 8], fill_value=0)
    .reset_index(name="관측 행 수")
)

month_counts["월"] = month_counts["월"].astype(str) + "월"

fig_month_count = px.bar(
    month_counts,
    x="월",
    y="관측 행 수",
    text="관측 행 수",
    title="2025년 6~8월 월별 관측 데이터 개수",
    labels={
        "월": "관측 월",
        "관측 행 수": "데이터 개수(행)"
    }
)

st.plotly_chart(
    fig_month_count,
    use_container_width=True
)

st.caption(
    "월별 관측 행 수를 비교하여 자료가 특정 월에 편중되어 있는지 확인한다."
)

# ==========================================
# 5. 결측치 처리
# ==========================================

st.divider()
st.header("3. 데이터 전처리")

st.markdown("""
**결측치 처리 기준**

날짜, 기온, 일사량, 오존 농도 중 하나라도 결측된 행은
해당 관측값의 분석이 불가능하므로 제외한다.

풍속은 추가 분석 변수이므로 결측값이 있더라도
기온·일사량·오존 농도 분석에는 사용할 수 있다.
""")

clean = df.dropna(
    subset=["datetime"] + required
).copy()

after_missing = len(clean)

st.write(f"- 처리 전 행 수: **{total_rows:,}개**")
st.write(f"- 결측값 처리 후 행 수: **{after_missing:,}개**")
st.write(f"- 제외된 행 수: **{total_rows - after_missing:,}개**")

# ==========================================
# 6. 이상치 확인
# ==========================================

st.subheader("이상치 탐색")

st.markdown("""
이상치는 사분위 범위(IQR)를 활용하여 탐색한다.

Q1 - 1.5 × IQR보다 작거나
Q3 + 1.5 × IQR보다 큰 값을 이상치 후보로 분류한다.

단, 실제 대기 환경에서 발생한 극단적인 관측값일 가능성도
있으므로 자동으로 삭제하지 않고 별도로 표시한다.
""")

outlier_columns = ["temperature", "solar", "ozone"]

outlier_mask = pd.Series(
    False, index=clean.index
)

for c in outlier_columns:
    q1 = clean[c].quantile(0.25)
    q3 = clean[c].quantile(0.75)
    iqr = q3 - q1

    if iqr > 0:
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outlier_mask |= (
            (clean[c] < lower) |
            (clean[c] > upper)
        )

clean["이상치 후보"] = outlier_mask

outlier_count = int(outlier_mask.sum())

st.write(f"**이상치 후보: {outlier_count:,}개**")

st.dataframe(
    clean.loc[
        clean["이상치 후보"],
        ["datetime"] + outlier_columns
    ].head(20),
    use_container_width=True
)

exclude_outliers = st.checkbox(
    "이상치 후보를 제외하고 분석하기",
    value=False
)

if exclude_outliers:
    clean = clean.loc[
        ~clean["이상치 후보"]
    ].copy()

st.write(
    f"**최종 분석 데이터: {len(clean):,}개 행**"
)

st.success(
    f"전처리 완료: {total_rows:,}개 → {len(clean):,}개"
)

if len(clean) < 10:
    st.error("전처리 후 데이터가 10개 미만입니다.")
    st.stop()

# ==========================================
# 7. 기초 통계
# ==========================================

st.divider()
st.header("4. 기초 통계 분석")

summary = clean[
    ["temperature", "solar", "ozone"]
].describe().T

summary.index = [
    "기온(℃)",
    "일사량",
    "오존 농도(ppm)"
]

st.dataframe(
    summary.round(4),
    use_container_width=True
)

# ==========================================
# 8. 그래프 1: 기온과 오존
# ==========================================

st.divider()
st.header("5. 기온과 오존 농도의 관계")

st.markdown("""
**그래프 선택 이유:** 산점도는 두 연속형 변수 사이의 분포와
상관관계를 파악하기에 적합하다.
회귀선을 함께 표시하여 전체적인 변화 경향을 확인한다.
""")

fig1 = px.scatter(
    clean,
    x="temperature",
    y="ozone",
    trendline="ols",
    opacity=0.55,
    title="기온에 따른 대기 중 오존 농도 변화",
    labels={
        "temperature": "기온(℃)",
        "ozone": "오존 농도(ppm)"
    }
)

st.plotly_chart(fig1, use_container_width=True)

corr_temp = clean[
    "temperature"
].corr(clean["ozone"])

st.metric(
    "기온과 오존 농도의 상관계수",
    f"{corr_temp:.4f}"
)

# ==========================================
# 9. 그래프 2: 일사량과 오존
# ==========================================

st.header("6. 일사량과 오존 농도의 관계")

st.markdown("""
**그래프 선택 이유:** 일사량이 증가할 때 오존 농도가
어떤 방향으로 변화하는지 산점도와 회귀선으로 확인한다.
""")

fig2 = px.scatter(
    clean,
    x="solar",
    y="ozone",
    trendline="ols",
    opacity=0.55,
    title="일사량에 따른 대기 중 오존 농도 변화",
    labels={
        "solar": "일사량",
        "ozone": "오존 농도(ppm)"
    }
)

st.plotly_chart(fig2, use_container_width=True)

corr_solar = clean[
    "solar"
].corr(clean["ozone"])

st.metric(
    "일사량과 오존 농도의 상관계수",
    f"{corr_solar:.4f}"
)

# ==========================================
# 10. 그래프 3: 시간별 변화
# ==========================================

st.header("7. 시간에 따른 오존 농도 변화")

fig3 = px.line(
    clean.sort_values("datetime"),
    x="datetime",
    y="ozone",
    title="2025년 여름철 시간별 오존 농도 변화",
    labels={
        "datetime": "날짜 및 시간",
        "ozone": "오존 농도(ppm)"
    }
)

st.plotly_chart(fig3, use_container_width=True)

st.caption(
    "시간에 따른 농도 변화를 살펴보면 월별 평균이나 최고값만으로 "
    "확인하기 어려운 단기적인 변동을 파악할 수 있다."
)

# ==========================================
# 11. 월별 최고 기온일과 최고 오존일
# ==========================================

st.divider()
st.header("8. 최고 기온일과 최고 오존 농도일 비교")

daily = (
    clean.set_index("datetime")
    .resample("D")
    .agg({
        "temperature": "max",
        "ozone": "max"
    })
    .dropna()
)

daily["월"] = daily.index.month

monthly_max_temp = (
    daily.loc[daily.groupby("월")["temperature"].idxmax()]
)

monthly_max_ozone = (
    daily.loc[daily.groupby("월")["ozone"].idxmax()]
)

comparison = []

for month in [6, 7, 8]:

    t = monthly_max_temp[
        monthly_max_temp["월"] == month
    ]

    o = monthly_max_ozone[
        monthly_max_ozone["월"] == month
    ]

    if len(t) == 0 or len(o) == 0:
        continue

    comparison.append({
        "월": f"{month}월",
        "최고 기온 날짜": t.index[0].strftime("%m월 %d일"),
        "최고 기온(℃)": t["temperature"].iloc[0],
        "최고 오존 날짜": o.index[0].strftime("%m월 %d일"),
        "최고 오존 농도(ppm)": o["ozone"].iloc[0],
        "최고점 일치 여부":
            "일치" if t.index[0].date() == o.index[0].date()
            else "불일치"
    })

comparison_df = pd.DataFrame(comparison)

st.dataframe(
    comparison_df,
    use_container_width=True,
    hide_index=True
)

if len(comparison_df) > 0:

    match_count = (
        comparison_df["최고점 일치 여부"] == "일치"
    ).sum()

    st.metric(
        "최고 기온일과 최고 오존일이 일치한 달",
        f"{match_count} / {len(comparison_df)}개월"
    )

    st.markdown("""
    **해석:** 최고 기온일과 최고 오존 농도일이 항상 일치하지 않는다면,
    기온 외에도 일사량과 대기오염 물질 등 여러 변인이
    오존 농도에 영향을 미칠 가능성이 있다.
    """)

# ==========================================
# 12. 회귀분석
# ==========================================

st.divider()
st.header("9. 회귀분석 모델 비교")

st.markdown("""
기온만 고려한 단순선형회귀와 기온·일사량을 함께 고려한
다중선형회귀를 비교한다.

시간 순서를 유지하여 앞의 80%는 학습용,
뒤의 20%는 평가용 데이터로 사용한다.
""")

features = ["temperature", "solar"]

if "wind" in clean.columns and clean["wind"].notna().all():
    features.append("wind")

model_data = clean.sort_values("datetime").copy()

X = model_data[features]
y = model_data["ozone"]

split = int(len(model_data) * 0.8)

if split < 2 or len(model_data) - split < 2:
    st.error("회귀분석에 필요한 데이터가 부족합니다.")
    st.stop()

X_train = X.iloc[:split]
X_test = X.iloc[split:]

y_train = y.iloc[:split]
y_test = y.iloc[split:]

# 평균 기준선
baseline = np.full(
    len(y_test),
    y_train.mean()
)

# 단순회귀
simple = LinearRegression()

simple.fit(
    X_train[["temperature"]],
    y_train
)

simple_pred = simple.predict(
    X_test[["temperature"]]
)

# 다중회귀
multiple = LinearRegression()

multiple.fit(X_train, y_train)

multi_pred = multiple.predict(X_test)

results = pd.DataFrame({
    "모델": [
        "평균 기준선",
        "단순선형회귀",
        "다중선형회귀"
    ],
    "MAE": [
        mean_absolute_error(y_test, baseline),
        mean_absolute_error(y_test, simple_pred),
        mean_absolute_error(y_test, multi_pred)
    ],
    "R²": [
        np.nan,
        r2_score(y_test, simple_pred),
        r2_score(y_test, multi_pred)
    ]
})

st.subheader("모델 성능 비교")

st.dataframe(
    results.round(5),
    use_container_width=True,
    hide_index=True
)

st.caption("""
MAE는 실제값과 예측값의 평균적인 차이를 나타내며 낮을수록 좋다.
R²는 모델이 종속변수의 변동을 얼마나 설명하는지 나타낸다.
평가 데이터에서 R²가 음수일 수도 있다.
""")

# ==========================================
# 13. 회귀계수
# ==========================================

st.subheader("다중회귀분석 회귀계수")

coef_df = pd.DataFrame({
    "독립변수": features,
    "회귀계수": multiple.coef_
})

st.dataframe(
    coef_df.round(6),
    use_container_width=True,
    hide_index=True
)

st.write(
    f"절편: {multiple.intercept_:.6f}"
)

st.markdown("""
회귀계수의 부호는 다른 독립변수를 일정하게 유지했을 때
각 변수가 오존 농도와 갖는 선형적인 관계의 방향을 나타낸다.
회귀계수만으로 인과관계를 확정할 수는 없다.
""")

# ==========================================
# 14. 실제값과 예측값
# ==========================================

st.subheader("실제 오존 농도와 예측 오존 농도 비교")

fig4 = go.Figure()

fig4.add_trace(go.Scatter(
    y=y_test.values,
    mode="lines",
    name="실제 오존 농도"
))

fig4.add_trace(go.Scatter(
    y=multi_pred,
    mode="lines",
    name="예측 오존 농도"
))

fig4.update_layout(
    title="다중회귀모델의 실제값과 예측값",
    xaxis_title="평가 데이터 순서",
    yaxis_title="오존 농도(ppm)"
)

st.plotly_chart(fig4, use_container_width=True)

# ==========================================
# 15. 탐구 인사이트
# ==========================================

st.divider()
st.header("10. 데이터 분석을 통해 발견한 점")

st.markdown("### ① 기온과 오존 농도의 관계")

if corr_temp > 0:
    st.write(
        f"기온과 오존 농도의 상관계수는 {corr_temp:.4f}로 "
        "양의 상관관계가 관찰되었다."
    )
elif corr_temp < 0:
    st.write(
        f"기온과 오존 농도의 상관계수는 {corr_temp:.4f}로 "
        "음의 상관관계가 관찰되었다."
    )
else:
    st.write("기온과 오존 농도 사이의 선형 상관관계가 거의 나타나지 않았다.")

st.markdown("### ② 일사량과 오존 농도의 관계")

if corr_solar > 0:
    st.write(
        f"일사량과 오존 농도의 상관계수는 {corr_solar:.4f}로 "
        "양의 상관관계가 관찰되었다."
    )
elif corr_solar < 0:
    st.write(
        f"일사량과 오존 농도의 상관계수는 {corr_solar:.4f}로 "
        "음의 상관관계가 관찰되었다."
    )
else:
    st.write("일사량과 오존 농도 사이의 선형 상관관계가 거의 나타나지 않았다.")

st.markdown("### ③ 회귀모델 비교")

best_model = results.loc[
    results["MAE"].idxmin(), "모델"
]

st.write(
    f"평가 데이터에서 MAE가 가장 낮은 모델은 **{best_model}**이다."
)

if results.iloc[2]["MAE"] < results.iloc[0]["MAE"]:
    st.write(
        "기온과 일사량을 함께 고려한 모델이 평균 기준선보다 "
        "낮은 예측 오차를 보였다."
    )
else:
    st.write(
        "다중회귀모델이 평균 기준선보다 예측 오차를 줄이지 못했다. "
        "추가적인 변수와 분석 방법을 검토할 필요가 있다."
    )

st.info("""
과학적 주의사항

상관관계는 인과관계를 의미하지 않는다.
지표면 오존은 질소산화물(NOx)과 휘발성유기화합물(VOCs)이
햇빛에 의해 반응하는 광화학 과정으로 생성된다.
따라서 기온과 일사량 이외의 대기 환경 요인도 함께 고려해야 한다.
""")

# ==========================================
# 16. 데이터 다운로드
# ==========================================

st.divider()
st.header("11. 전처리 결과 다운로드")

st.download_button(
    "전처리된 데이터 CSV 다운로드",
    clean.to_csv(index=False).encode("utf-8-sig"),
    file_name="ozone_cleaned_data.csv",
    mime="text/csv"
)

st.download_button(
    "월별 최고 기록 비교 CSV 다운로드",
    comparison_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="monthly_comparison.csv",
    mime="text/csv"
)

# ==========================================
# 17. 출처
# ==========================================

st.divider()

st.markdown("""
### 📚 데이터 출처

- 공공데이터포털 · 한국환경공단 에어코리아 대기오염정보
- 기상청 기상자료개방포털 · 지상(종관, ASOS) 관측 자료

**탐구 주제:** 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?

**분석 방법:** 단순선형회귀 · 다중선형회귀 · 상관관계 분석
""")
