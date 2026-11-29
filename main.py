
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

# ==================================================
# 1. 페이지 설정
# ==================================================

st.set_page_config(
    page_title="여름철 오존 농도 데이터 탐구",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?")
st.markdown("""
**필리핀 망고 소녀들 | 20207 최라임 · 20714 김찬휘**

2025년 6~8월 서울 중구 덕수궁길 대기오염 및 기상 자료 분석
""")

st.divider()

st.header("🔎 탐구 질문")
st.markdown("""
기온과 일사량이 높아질수록 실제 대기 중 오존 농도도 증가할까?

기온과 일사량을 독립변수, 오존 농도를 종속변수로 설정하여
공공데이터와 회귀분석을 통해 변수 사이의 관계를 탐구한다.
""")

# ==================================================
# 2. 보고서에 제시한 실제 월별 기록
# ==================================================

# 사용자가 제공한 월별 최고 기록만 사용
# 전체 시간별 데이터가 아님

records = pd.DataFrame({
    "월": ["6월", "6월", "7월", "7월", "8월"],
    "구분": [
        "최고 기온일",
        "최고 오존일",
        "최고 기온일",
        "최고 오존일",
        "최고 기온·오존일"
    ],
    "날짜": [
        "6월 24일",
        "6월 9일",
        "7월 27일",
        "7월 25일",
        "8월 24일"
    ],
    "기온": [34.2, 30.2, 38.0, 36.3, 34.7],
    "오존": [0.0699, 0.1044, 0.0926, 0.1183, 0.0718]
})

st.info(
    "아래 기본 그래프는 보고서에 기재한 월별 최고 기록을 이용합니다. "
    "시간별 전체 데이터의 통계나 회귀분석 결과로 해석해서는 안 됩니다."
)

# ==================================================
# 3. 핵심 수치
# ==================================================

st.header("1. 탐구 결과 핵심 수치")

c1, c2, c3, c4 = st.columns(4)

c1.metric("6월 최고 오존", "0.1044 ppm")
c2.metric("7월 최고 오존", "0.1183 ppm")
c3.metric("8월 최고 오존", "0.0718 ppm")
c4.metric("최고 오존 기록", "7월 25일")

st.divider()

# ==================================================
# 4. 그래프 1: 월별 최고 기온
# ==================================================

st.header("2. 월별 최고 기온 비교")

temp_data = pd.DataFrame({
    "월": ["6월", "7월", "8월"],
    "최고 기온": [34.2, 38.0, 34.7],
    "날짜": ["6월 24일", "7월 27일", "8월 24일"]
})

fig1 = px.bar(
    temp_data,
    x="월",
    y="최고 기온",
    text="최고 기온",
    color="월",
    title="2025년 여름철 월별 최고 기온",
    hover_data=["날짜"],
    labels={
        "월": "측정 월",
        "최고 기온": "최고 기온(℃)"
    }
)

fig1.update_traces(texttemplate="%{text:.1f}℃")
fig1.update_layout(showlegend=False)

st.plotly_chart(fig1, use_container_width=True)

st.markdown("""
**그래프 해석**

- 6월 최고 기온: 34.2℃ (6월 24일)
- 7월 최고 기온: 38.0℃ (7월 27일)
- 8월 최고 기온: 34.7℃ (8월 24일)

7월의 최고 기온이 세 달 중 가장 높았다.
""")

# ==================================================
# 5. 그래프 2: 월별 최고 오존 농도
# ==================================================

st.header("3. 월별 최고 오존 농도 비교")

ozone_data = pd.DataFrame({
    "월": ["6월", "7월", "8월"],
    "최고 오존 농도": [0.1044, 0.1183, 0.0718],
    "날짜": ["6월 9일", "7월 25일", "8월 24일"]
})

fig2 = px.bar(
    ozone_data,
    x="월",
    y="최고 오존 농도",
    text="최고 오존 농도",
    color="월",
    title="2025년 여름철 월별 최고 오존 농도",
    hover_data=["날짜"],
    labels={
        "월": "측정 월",
        "최고 오존 농도": "오존 농도(ppm)"
    }
)

fig2.update_traces(texttemplate="%{text:.4f}")
fig2.update_layout(showlegend=False)

st.plotly_chart(fig2, use_container_width=True)

st.markdown("""
**그래프 해석**

7월 25일 오존 농도가 0.1183ppm으로 가장 높았다.
6월 최고값은 0.1044ppm, 8월 최고값은 0.0718ppm이었다.
""")

# ==================================================
# 6. 그래프 3: 기온과 오존 산점도
# ==================================================

st.header("4. 기온과 오존 농도의 관계")

st.markdown("""
**그래프 선택 이유:** 산점도는 두 연속형 변수의 분포와 관계를
확인하는 데 적합하다. 각 점에 해당 날짜를 표시하여
기온과 오존 농도의 최고 기록을 비교한다.
""")

fig3 = px.scatter(
    records,
    x="기온",
    y="오존",
    color="월",
    symbol="구분",
    text="날짜",
    title="월별 최고 기온일·최고 오존일의 기온과 오존 농도",
    labels={
        "기온": "기온(℃)",
        "오존": "오존 농도(ppm)",
        "월": "월",
        "구분": "기록 유형"
    }
)

fig3.update_traces(
    textposition="top center",
    marker={"size": 13}
)

st.plotly_chart(fig3, use_container_width=True)

st.warning(
    "이 산점도는 월별 극값 5건만 나타낸 것이므로 "
    "전체 시간별 데이터의 상관계수를 대신할 수 없다."
)

st.markdown("""
**그래프에서 발견한 점**

- 6월 최고 기온일: 34.2℃, 오존 0.0699ppm
- 6월 최고 오존일: 30.2℃, 오존 0.1044ppm
- 7월 최고 기온일: 38.0℃, 오존 0.0926ppm
- 7월 최고 오존일: 36.3℃, 오존 0.1183ppm
- 8월 최고 기온·오존일: 34.7℃, 오존 0.0718ppm

기온이 가장 높은 날과 오존 농도가 가장 높은 날은
항상 일치하지 않았다.
""")

# ==================================================
# 7. 그래프 4: 최고 기록 비교
# ==================================================

st.header("5. 최고 기온일과 최고 오존일 비교")

comparison = pd.DataFrame({
    "월": ["6월", "7월", "8월"],
    "최고 기온일": ["6월 24일", "7월 27일", "8월 24일"],
    "최고 오존일": ["6월 9일", "7월 25일", "8월 24일"],
    "최고 기온(℃)": [34.2, 38.0, 34.7],
    "최고 기온일 오존(ppm)": [0.0699, 0.0926, 0.0718],
    "최고 오존 농도(ppm)": [0.1044, 0.1183, 0.0718]
})

st.dataframe(
    comparison,
    use_container_width=True,
    hide_index=True
)

fig4 = go.Figure()

fig4.add_trace(go.Bar(
    x=comparison["월"],
    y=comparison["최고 기온일 오존(ppm)"],
    name="최고 기온일의 오존 농도"
))

fig4.add_trace(go.Bar(
    x=comparison["월"],
    y=comparison["최고 오존 농도(ppm)"],
    name="월별 최고 오존 농도"
))

fig4.update_layout(
    title="최고 기온일과 최고 오존일의 농도 비교",
    xaxis_title="월",
    yaxis_title="오존 농도(ppm)",
    barmode="group"
)

st.plotly_chart(fig4, use_container_width=True)

st.markdown("""
**핵심 발견**

6월과 7월에는 최고 기온일과 최고 오존일이 달랐다.
반면 8월에는 두 기록이 모두 24일에 나타났다.

따라서 기온이 높다는 사실만으로 오존 농도가 가장 높다고
판단하기는 어렵다.
""")

st.divider()

# ==================================================
# 8. 데이터 개요
# ==================================================

st.header("6. 데이터 개요 및 수집 현황")

st.markdown("""
기본 화면에서는 보고서에 제시된 월별 최고 기록을 확인할 수 있다.
전체 시간별 자료의 행 수와 결측값은 통합 CSV를 업로드하면
별도로 계산한다.
""")

summary_counts = pd.DataFrame({
    "월": ["6월", "7월", "8월"],
    "기본 기록 행 수": [2, 2, 1],
    "전체 시간별 행 수": ["CSV 업로드 후 계산"] * 3
})

st.dataframe(
    summary_counts,
    use_container_width=True,
    hide_index=True
)

st.caption(
    "기본 기록은 6월 2건, 7월 2건, 8월 1건으로 총 5건이다. "
    "이는 전체 시간별 관측 행 수가 아니다."
)

# ==================================================
# 9. 선택적 CSV 업로드
# ==================================================

st.divider()
st.header("7. 실제 시간별 데이터 추가 분석")

st.markdown("""
에어코리아와 기상청에서 수집한 자료를 결합한 CSV를 업로드하면
시간별 데이터 분석 그래프와 회귀분석이 추가로 표시된다.

필수 열:
- 날짜 또는 날짜 및 시간
- 기온(℃)
- 일사량
- 오존 농도(ppm)

선택 열:
- 풍속(m/s)
""")

uploaded = st.file_uploader(
    "시간별 통합 CSV 업로드 (선택)",
    type=["csv"]
)

# ==================================================
# 10. CSV가 업로드되었을 때
# ==================================================

if uploaded is not None:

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

        # 날짜와 시간 만들기
        if "datetime" not in df.columns:

            if "date" not in df.columns:
                st.error("날짜 열을 찾을 수 없습니다.")
                st.stop()

            if "time" in df.columns:
                df["datetime"] = pd.to_datetime(
                    df["date"].astype(str).str.strip()
                    + " "
                    + df["time"].astype(str).str.strip(),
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

        required = [
            "temperature",
            "solar",
            "ozone"
        ]

        missing_columns = [
            c for c in required if c not in df.columns
        ]

        if missing_columns:
            st.error(
                "필수 열이 없습니다: "
                + ", ".join(missing_columns)
            )
            st.stop()

        for c in required + ["wind"]:
            if c in df.columns:
                df[c] = pd.to_numeric(
                    df[c], errors="coerce"
                )

        df = df.replace([np.inf, -np.inf], np.nan)

        # ==========================================
        # 11. 결측치 확인
        # ==========================================

        st.subheader("① 결측치 분석")

        before_rows = len(df)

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

        clean = df.dropna(
            subset=["datetime"] + required
        ).copy()

        after_missing = len(clean)

        a, b, c = st.columns(3)

        a.metric("처리 전 행 수", f"{before_rows:,}")
        b.metric("처리 후 행 수", f"{after_missing:,}")
        c.metric(
            "제외된 행 수",
            f"{before_rows - after_missing:,}"
        )

        # ==========================================
        # 12. 월별 데이터 개수
        # ==========================================

        st.subheader("② 월별 실제 관측 행 수")

        monthly_count = (
            clean.assign(월=clean["datetime"].dt.month)
            .groupby("월")
            .size()
            .reindex([6, 7, 8], fill_value=0)
            .reset_index(name="관측 행 수")
        )

        monthly_count["월"] = (
            monthly_count["월"].astype(str) + "월"
        )

        fig5 = px.bar(
            monthly_count,
            x="월",
            y="관측 행 수",
            text="관측 행 수",
            title="실제 시간별 월별 관측 데이터 개수",
            labels={
                "월": "월",
                "관측 행 수": "관측 행 수(개)"
            }
        )

        st.plotly_chart(fig5, use_container_width=True)

        # ==========================================
        # 13. 이상치 탐색
        # ==========================================

        st.subheader("③ 이상치 탐색 및 처리")

        st.markdown("""
        사분위 범위(IQR)를 활용한다.

        하한 = Q1 - 1.5 × IQR
        상한 = Q3 + 1.5 × IQR

        이 범위를 벗어난 값은 이상치 후보로 분류한다.
        이상치 후보가 반드시 잘못된 측정값인 것은 아니므로
        기본적으로 보존한다.
        """)

        outlier_cols = ["temperature", "solar", "ozone"]

        outlier_mask = pd.Series(
            False, index=clean.index
        )

        for col in outlier_cols:

            q1 = clean[col].quantile(0.25)
            q3 = clean[col].quantile(0.75)
            iqr = q3 - q1

            if iqr > 0:
                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr

                outlier_mask |= (
                    (clean[col] < lower)
                    | (clean[col] > upper)
                )

        clean["이상치 후보"] = outlier_mask

        st.metric(
            "이상치 후보 개수",
            f"{int(outlier_mask.sum()):,}개"
        )

        st.dataframe(
            clean.loc[
                outlier_mask,
                ["datetime"] + outlier_cols
            ].head(30),
            use_container_width=True
        )

        exclude = st.checkbox(
            "이상치 후보를 제외하고 분석하기",
            value=False
        )

        if exclude:
            clean = clean.loc[~outlier_mask].copy()

        st.write(
            f"**이상치 처리 후 최종 행 수: {len(clean):,}개**"
        )

        # ==========================================
        # 14. 실제 기온과 오존
        # ==========================================

        st.subheader("④ 실제 시간별 기온과 오존 농도")

        if len(clean) < 3:
            st.warning("그래프 분석을 위한 데이터가 부족합니다.")
            st.stop()

        fig6 = px.scatter(
            clean,
            x="temperature",
            y="ozone",
            color=clean["datetime"].dt.month.astype(str),
            trendline="ols",
            title="실제 시간별 기온과 오존 농도의 관계",
            labels={
                "temperature": "기온(℃)",
                "ozone": "오존 농도(ppm)",
                "color": "월"
            },
            opacity=0.65
        )

        st.plotly_chart(fig6, use_container_width=True)

        corr_temp = clean["temperature"].corr(
            clean["ozone"]
        )

        st.metric(
            "실제 시간별 기온-오존 상관계수",
            f"{corr_temp:.4f}"
        )

        # ==========================================
        # 15. 실제 일사량과 오존
        # ==========================================

        st.subheader("⑤ 실제 시간별 일사량과 오존 농도")

        fig7 = px.scatter(
            clean,
            x="solar",
            y="ozone",
            color=clean["datetime"].dt.month.astype(str),
            trendline="ols",
            title="실제 시간별 일사량과 오존 농도의 관계",
            labels={
                "solar": "일사량",
                "ozone": "오존 농도(ppm)",
                "color": "월"
            },
            opacity=0.65
        )

        st.plotly_chart(fig7, use_container_width=True)

        corr_solar = clean["solar"].corr(
            clean["ozone"]
        )

        st.metric(
            "실제 시간별 일사량-오존 상관계수",
            f"{corr_solar:.4f}"
        )

        # ==========================================
        # 16. 시간별 오존 농도
        # ==========================================

        st.subheader("⑥ 시간에 따른 오존 농도 변화")

        fig8 = px.line(
            clean.sort_values("datetime"),
            x="datetime",
            y="ozone",
            title="실제 시간별 오존 농도 추이",
            labels={
                "datetime": "날짜 및 시간",
                "ozone": "오존 농도(ppm)"
            }
        )

        st.plotly_chart(fig8, use_container_width=True)

        # ==========================================
        # 17. 회귀분석
        # ==========================================

        st.divider()
        st.header("8. 실제 데이터 회귀분석")

        features = ["temperature", "solar"]

        # 풍속은 결측이 없을 때 추가
        if (
            "wind" in clean.columns
            and clean["wind"].notna().all()
        ):
            features.append("wind")

        model_data = (
            clean.sort_values("datetime")
            .dropna(subset=features + ["ozone"])
            .copy()
        )

        if len(model_data) < 10:
            st.warning(
                "회귀분석에는 최소 10개 이상의 유효 관측값이 필요합니다."
            )
            st.stop()

        X = model_data[features]
        y = model_data["ozone"]

        split = int(len(model_data) * 0.8)

        X_train = X.iloc[:split]
        X_test = X.iloc[split:]

        y_train = y.iloc[:split]
        y_test = y.iloc[split:]

        # 평균 기준선
        baseline_pred = np.repeat(
            y_train.mean(), len(y_test)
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
                mean_absolute_error(y_test, baseline_pred),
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

        best_model = results.loc[
            results["MAE"].idxmin(), "모델"
        ]

        st.write(
            f"평가 데이터에서 MAE가 가장 낮은 모델: **{best_model}**"
        )

        st.caption(
            "MAE가 낮을수록 예측 오차가 작다. "
            "R²는 평가 데이터에서 음수가 될 수도 있다."
        )

        # ==========================================
        # 18. 회귀계수
        # ==========================================

        st.subheader("다중회귀분석 회귀계수")

        coef = pd.DataFrame({
            "변수": features,
            "회귀계수": multiple.coef_
        })

        st.dataframe(
            coef.round(6),
            use_container_width=True,
            hide_index=True
        )

        st.write(
            f"절편: {multiple.intercept_:.6f}"
        )

        # ==========================================
        # 19. 실제값과 예측값 비교
        # ==========================================

        st.subheader("실제 오존 농도와 예측 오존 농도")

        fig9 = go.Figure()

        fig9.add_trace(go.Scatter(
            y=y_test.values,
            mode="lines",
            name="실제값"
        ))

        fig9.add_trace(go.Scatter(
            y=multi_pred,
            mode="lines",
            name="예측값"
        ))

        fig9.update_layout(
            title="다중회귀모델의 실제값과 예측값 비교",
            xaxis_title="평가 데이터 순서",
            yaxis_title="오존 농도(ppm)"
        )

        st.plotly_chart(fig9, use_container_width=True)

        # ==========================================
        # 20. 자동 해석
        # ==========================================

        st.divider()
        st.header("9. 실제 데이터 분석 결과 해석")

        if corr_temp > 0:
            st.write(
                f"기온과 오존 농도는 양의 상관관계를 보였다. "
                f"(상관계수: {corr_temp:.4f})"
            )
        elif corr_temp < 0:
            st.write(
                f"기온과 오존 농도는 음의 상관관계를 보였다. "
                f"(상관계수: {corr_temp:.4f})"
            )
        else:
            st.write("기온과 오존 농도 사이의 선형 상관관계가 거의 나타나지 않았다.")

        if corr_solar > 0:
            st.write(
                f"일사량과 오존 농도는 양의 상관관계를 보였다. "
                f"(상관계수: {corr_solar:.4f})"
            )
        elif corr_solar < 0:
            st.write(
                f"일사량과 오존 농도는 음의 상관관계를 보였다. "
                f"(상관계수: {corr_solar:.4f})"
            )
        else:
            st.write("일사량과 오존 농도 사이의 선형 상관관계가 거의 나타나지 않았다.")

        st.info("""
        **과학적 해석의 주의점**

        지표면 오존은 질소산화물(NOx)과 휘발성유기화합물(VOCs)이
        햇빛에 의해 반응하는 광화학 과정으로 생성된다.

        기온과 일사량 외에도 대기오염 물질의 농도, 풍속,
        대기 정체 등의 영향을 받으므로 상관관계를 인과관계로
        단정할 수 없다.
        """)

        # ==========================================
        # 21. 데이터 다운로드
        # ==========================================

        st.divider()
        st.header("10. 분석 데이터 다운로드")

        st.download_button(
            "전처리된 데이터 CSV 다운로드",
            clean.to_csv(index=False).encode("utf-8-sig"),
            file_name="ozone_cleaned_data.csv",
            mime="text/csv"
        )

        st.download_button(
            "회귀분석 결과 CSV 다운로드",
            results.to_csv(index=False).encode("utf-8-sig"),
            file_name="ozone_regression_results.csv",
            mime="text/csv"
        )

    except Exception as e:
        st.error(f"데이터 분석 중 오류가 발생했습니다: {e}")

# ==================================================
# 22. 체크리스트 답변 및 출처
# ==================================================

st.divider()
st.header("📋 4차시 체크리스트 및 탐구 정리")

st.subheader("① 가장 눈에 띄는 점과 근거 수치")

st.write("""
기온이 가장 높았던 날과 오존 농도가 가장 높았던 날이
항상 일치하지 않았다는 점이다.

6월에는 최고 기온일인 24일의 오존 농도가 0.0699ppm이었지만,
9일에는 기온이 30.2℃였음에도 0.1044ppm으로 더 높았다.

7월에도 최고 기온일인 27일보다 25일의 오존 농도가 더 높았다.
""")

st.subheader("② 처음 예상과 달랐던 점")

st.write("""
처음에는 기온이 높을수록 오존 농도도 높아질 것으로 예상했지만,
실제 월별 기록에서는 두 최고점이 항상 일치하지 않았다.
이를 통해 기온만으로 오존 농도를 설명하기 어렵다는 점을 확인했다.
""")

st.subheader("③ 그래프 종류를 선택한 이유")

st.write("""
- 막대그래프: 월별 최고 기온과 최고 오존 농도의 크기 비교
- 산점도: 기온과 오존 농도 사이의 관계 탐색
- 선그래프: 시간에 따른 오존 농도의 변화 확인
- 실제값·예측값 그래프: 회귀모델의 예측 성능 확인
""")

st.subheader("④ 결측치와 이상치 처리 기준")

st.write("""
- 결측치: 날짜, 기온, 일사량, 오존 농도 중 결측값이 있는 행 제외
- 이상치: IQR 기준으로 후보 탐색
- 처리 전후 행 수: CSV 업로드 시 앱에서 자동 계산
- 이상치: 실제 관측값일 수 있으므로 기본적으로 보존
""")

st.subheader("⑤ AI가 만든 코드에서 검토한 점")

st.write("""
- 실제 제공된 기록과 분석용 전체 데이터를 구분했다.
- 존재하지 않는 시간별 자료나 일사량 값을 임의로 생성하지 않았다.
- 결측값과 이상치 처리 기준을 코드에 명시했다.
- 시간 순서를 유지하여 학습용·평가용 데이터를 분리했다.
- 상관관계와 인과관계를 혼동하지 않도록 해석에 주의했다.
""")

st.subheader("⑥ 다음 분석에서 확인할 점")

st.write("""
- 일사량과 오존 농도의 실제 시간별 상관관계
- 풍속 및 다른 대기오염 물질의 영향
- 월별 데이터 분포와 관측 누락 여부
- 단순회귀와 다중회귀의 예측 성능 차이
""")

st.divider()

st.markdown("""
### 📚 데이터 출처

- 공공데이터포털 · 한국환경공단 에어코리아 대기오염정보
- 기상청 기상자료개방포털 · 지상(종관, ASOS) 관측 자료

**분석 방법:** 기초통계 · 시각화 · 상관관계 분석 · 단순선형회귀 · 다중선형회귀

**탐구 주제:** 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?
""")
