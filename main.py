
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split

st.set_page_config(
    page_title="오존 농도 데이터 분석",
    page_icon="🌍",
    layout="wide"
)

# -------------------------
# 디자인
# -------------------------

st.title("🌍 기온과 일사량은 오존 농도를 높일까?")
st.markdown(
    """
    ### 2025년 여름철 대기오염 데이터 분석
    **필리핀 망고 소녀들 | 최라임 · 김찬휘**

    기온과 일사량이 지표면 오존 농도에 미치는 영향을
    공공데이터와 회귀분석을 통해 탐구합니다.
    """
)

st.divider()

# -------------------------
# 월별 최고 기록 데이터
# -------------------------

monthly_data = pd.DataFrame({
    "월": ["6월", "6월", "7월", "7월", "8월"],
    "구분": [
        "최고 기온일", "최고 오존일",
        "최고 기온일", "최고 오존일",
        "최고 기온·오존일"
    ],
    "날짜": [
        "6월 24일", "6월 9일",
        "7월 27일", "7월 25일",
        "8월 24일"
    ],
    "최고 기온(℃)": [
        34.2, 30.2, 38.0, 36.3, 34.7
    ],
    "오존 농도(ppm)": [
        0.0699, 0.1044, 0.0926, 0.1183, 0.0718
    ]
})

st.header("1. 월별 최고 기록 비교")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("6월 최고 오존 농도", "0.1044 ppm")

with col2:
    st.metric("7월 최고 오존 농도", "0.1183 ppm")

with col3:
    st.metric("8월 최고 오존 농도", "0.0718 ppm")

st.caption(
    "위 수치는 사용자가 제공한 월별 최고 기록이며, "
    "전체 시간별 자료를 이용한 회귀분석 결과와는 구분됩니다."
)

fig1 = px.bar(
    monthly_data,
    x="날짜",
    y="오존 농도(ppm)",
    color="구분",
    text="오존 농도(ppm)",
    title="월별 최고 기온일과 최고 오존 농도일의 오존 농도 비교",
    barmode="group"
)

fig1.update_layout(
    xaxis_title="측정 날짜",
    yaxis_title="오존 농도(ppm)",
    legend_title="구분"
)

st.plotly_chart(fig1, use_container_width=True)

fig2 = px.line(
    monthly_data,
    x="날짜",
    y="최고 기온(℃)",
    markers=True,
    color="월",
    title="월별 주요 날짜의 최고 기온 비교"
)

st.plotly_chart(fig2, use_container_width=True)

st.info(
    "6월과 7월에는 최고 기온일과 최고 오존 농도일이 달랐습니다. "
    "8월에는 두 기록이 같은 날 나타났습니다."
)

st.divider()

# -------------------------
# 데이터 업로드
# -------------------------

st.header("2. 시간별 공공데이터 분석")

st.markdown("""
에어코리아와 기상청 자료를 결합한 CSV 파일을 업로드하세요.

필수 열:
- 날짜 및 시간
- 기온(℃)
- 일사량
- 오존 농도(ppm)

선택 열:
- 풍속(m/s)
""")

uploaded_file = st.file_uploader(
    "분석할 CSV 파일 업로드",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        try:
            df = pd.read_csv(uploaded_file, encoding="utf-8-sig")
        except UnicodeDecodeError:
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, encoding="cp949")

        # 열 이름 표준화
        aliases = {
            "날짜 및 시간": "datetime",
            "날짜": "datetime",
            "측정시간": "datetime",
            "일시": "datetime",
            "기온(℃)": "temperature",
            "기온": "temperature",
            "평균기온": "temperature",
            "기온(°C)": "temperature",
            "일사량": "solar",
            "일사량(MJ/m2)": "solar",
            "일사량(MJ/m²)": "solar",
            "오존 농도(ppm)": "ozone",
            "오존농도": "ozone",
            "오존": "ozone",
            "풍속(m/s)": "wind",
            "풍속": "wind"
        }

        df = df.rename(columns=aliases)

        required = ["temperature", "solar", "ozone"]

        missing = [c for c in required if c not in df.columns]

        if missing:
            st.error(
                "필수 열이 없습니다: " + ", ".join(missing)
                + "\nCSV의 열 이름을 확인해주세요."
            )
            st.stop()

        if "datetime" in df.columns:
            df["datetime"] = pd.to_datetime(
                df["datetime"], errors="coerce"
            )

        for c in ["temperature", "solar", "ozone", "wind"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")

        df = df.replace([np.inf, -np.inf], np.nan)

        analysis_cols = required.copy()

        if "wind" in df.columns:
            analysis_cols.append("wind")

        df = df.dropna(subset=analysis_cols)

        if "datetime" in df.columns:
            df = df.dropna(subset=["datetime"])
            df = df.sort_values("datetime")

        if len(df) < 10:
            st.error("분석에 사용할 데이터가 부족합니다. 10개 이상의 관측값이 필요합니다.")
            st.stop()

        st.success(f"데이터 분석 준비 완료! 총 {len(df):,}개의 관측값")

        # -------------------------
        # 데이터 요약
        # -------------------------

        st.subheader("데이터 기본 통계")

        a, b, c = st.columns(3)

        a.metric("평균 기온", f"{df['temperature'].mean():.2f} ℃")
        b.metric("평균 일사량", f"{df['solar'].mean():.3f}")
        c.metric("평균 오존 농도", f"{df['ozone'].mean():.4f} ppm")

        st.dataframe(df.head(10), use_container_width=True)

        st.divider()

        # -------------------------
        # 그래프 1: 기온과 오존
        # -------------------------

        st.subheader("3. 기온과 오존 농도의 관계")

        fig3 = px.scatter(
            df,
            x="temperature",
            y="ozone",
            trendline="ols",
            title="기온에 따른 오존 농도 변화",
            labels={
                "temperature": "기온(℃)",
                "ozone": "오존 농도(ppm)"
            },
            opacity=0.6
        )

        st.plotly_chart(fig3, use_container_width=True)

        corr_temp = df["temperature"].corr(df["ozone"])

        st.write(f"**기온과 오존 농도의 상관계수: {corr_temp:.4f}**")

        # -------------------------
        # 그래프 2: 일사량과 오존
        # -------------------------

        st.subheader("4. 일사량과 오존 농도의 관계")

        fig4 = px.scatter(
            df,
            x="solar",
            y="ozone",
            trendline="ols",
            title="일사량에 따른 오존 농도 변화",
            labels={
                "solar": "일사량",
                "ozone": "오존 농도(ppm)"
            },
            opacity=0.6
        )

        st.plotly_chart(fig4, use_container_width=True)

        corr_solar = df["solar"].corr(df["ozone"])

        st.write(f"**일사량과 오존 농도의 상관계수: {corr_solar:.4f}**")

        # -------------------------
        # 그래프 3: 시간별 오존 변화
        # -------------------------

        if "datetime" in df.columns:

            st.subheader("5. 시간에 따른 오존 농도 변화")

            fig5 = px.line(
                df,
                x="datetime",
                y="ozone",
                title="시간별 오존 농도 추이",
                labels={
                    "datetime": "날짜 및 시간",
                    "ozone": "오존 농도(ppm)"
                }
            )

            st.plotly_chart(fig5, use_container_width=True)

        # -------------------------
        # 회귀분석
        # -------------------------

        st.divider()
        st.header("6. 회귀분석 모델 비교")

        features = ["temperature", "solar"]

        if "wind" in df.columns:
            features.append("wind")

        X = df[features]
        y = df["ozone"]

        # 시간 순서대로 학습·평가 데이터 분리
        split = int(len(df) * 0.8)

        X_train = X.iloc[:split]
        X_test = X.iloc[split:]

        y_train = y.iloc[:split]
        y_test = y.iloc[split:]

        # 단순선형회귀
        simple = LinearRegression()
        simple.fit(
            X_train[["temperature"]],
            y_train
        )

        simple_pred = simple.predict(
            X_test[["temperature"]]
        )

        # 다중선형회귀
        multiple = LinearRegression()
        multiple.fit(X_train, y_train)

        multi_pred = multiple.predict(X_test)

        # 평균 기준선
        baseline_pred = np.repeat(
            y_train.mean(), len(y_test)
        )

        simple_r2 = r2_score(y_test, simple_pred)
        multi_r2 = r2_score(y_test, multi_pred)

        simple_mae = mean_absolute_error(y_test, simple_pred)
        multi_mae = mean_absolute_error(y_test, multi_pred)

        baseline_mae = mean_absolute_error(
            y_test, baseline_pred
        )

        results = pd.DataFrame({
            "모델": ["평균 기준선", "단순선형회귀", "다중선형회귀"],
            "MAE": [
                baseline_mae,
                simple_mae,
                multi_mae
            ],
            "R²": [
                np.nan,
                simple_r2,
                multi_r2
            ]
        })

        st.dataframe(
            results.style.format({
                "MAE": "{:.5f}",
                "R²": "{:.4f}"
            }),
            use_container_width=True
        )

        st.caption(
            "MAE는 낮을수록, R²는 일반적으로 높을수록 "
            "평가 데이터에 대한 예측 성능이 좋습니다."
        )

        # -------------------------
        # 회귀계수
        # -------------------------

        st.subheader("7. 다중회귀분석 결과")

        coef_df = pd.DataFrame({
            "변수": features,
            "회귀계수": multiple.coef_
        })

        st.dataframe(coef_df, use_container_width=True)

        st.write(
            f"**절편: {multiple.intercept_:.6f}**"
        )

        st.write(
            "회귀식: "
            + " + ".join(
                [
                    f"({coef:.5f} × {name})"
                    for name, coef in zip(
                        features, multiple.coef_
                    )
                ]
            )
            + f" + {multiple.intercept_:.5f}"
        )

        # -------------------------
        # 예측 결과
        # -------------------------

        st.subheader("8. 실제값과 예측값 비교")

        prediction_df = pd.DataFrame({
            "실제 오존 농도": y_test.values,
            "예측 오존 농도": multi_pred
        })

        fig6 = go.Figure()

        fig6.add_trace(go.Scatter(
            y=y_test.values,
            mode="lines",
            name="실제값"
        ))

        fig6.add_trace(go.Scatter(
            y=multi_pred,
            mode="lines",
            name="예측값"
        ))

        fig6.update_layout(
            title="다중회귀모델의 실제값과 예측값 비교",
            xaxis_title="평가 데이터 순서",
            yaxis_title="오존 농도(ppm)"
        )

        st.plotly_chart(fig6, use_container_width=True)

        # -------------------------
        # 자동 해석
        # -------------------------

        st.divider()
        st.header("9. 분석 결과 해석")

        st.write(
            f"- 기온과 오존 농도의 상관계수는 {corr_temp:.4f}입니다."
        )

        st.write(
            f"- 일사량과 오존 농도의 상관계수는 {corr_solar:.4f}입니다."
        )

        if multi_mae < baseline_mae:
            st.success(
                "다중회귀모델의 MAE가 평균 기준선보다 낮습니다. "
                "기상 변수를 활용한 예측이 기준선보다 개선되었습니다."
            )
        else:
            st.warning(
                "다중회귀모델의 MAE가 평균 기준선보다 낮지 않습니다. "
                "현재 변수만으로는 예측 성능이 충분히 개선되지 않았습니다."
            )

        if multi_r2 < 0:
            st.warning(
                "평가 데이터에서 R²가 음수입니다. "
                "평균 기준선보다 예측력이 낮을 수 있습니다."
            )

        st.info(
            "주의: 상관관계가 확인되더라도 인과관계를 증명하는 것은 아닙니다. "
            "오존 농도에는 질소산화물(NOx), 휘발성유기화합물(VOCs), "
            "풍속, 대기 정체 등 여러 요인이 함께 작용합니다."
        )

        # -------------------------
        # CSV 다운로드
        # -------------------------

        st.download_button(
            "분석 데이터 다운로드",
            df.to_csv(index=False).encode("utf-8-sig"),
            file_name="ozone_analysis.csv",
            mime="text/csv"
        )

    except Exception as e:
        st.error(f"데이터 처리 중 오류가 발생했습니다: {e}")

else:
    st.info(
        "CSV 파일을 업로드하면 기온·일사량·오존 농도의 "
        "상관관계와 회귀분석 결과를 확인할 수 있습니다."
    )

# -------------------------
# 하단 정보
# -------------------------

st.divider()

st.caption("""
자료 출처:
- 공공데이터포털 · 한국환경공단 에어코리아
- 기상청 기상자료개방포털

탐구 주제: 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?
""")
