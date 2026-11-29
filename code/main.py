
import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.express as px
import plotly.graph_objects as go

from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score


# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="대기 오존 농도 탐구",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?")
st.markdown(
    "### 2025년 6월~8월 기상·대기오염 공공데이터 분석"
)

st.markdown("""
**연구 질문**

기온과 일사량이 높아질수록 실제 대기 중 오존 농도도 증가할까?

본 탐구에서는 에어코리아와 기상청의 공공데이터를 활용하여
기온과 일사량이 오존 농도에 미치는 영향을 회귀분석으로 알아본다.
""")

st.divider()


# ==========================================
# 2. 탐구 배경
# ==========================================

st.header("Ⅰ. 탐구 배경 및 목적")

st.write("""
평소 대기 오염 문제가 우리의 일상생활과 건강에 미치는 영향에
관심이 있었으며, 특히 여름철에 오존 주의보가 자주 발령되는
현상에 주목하였다.

오존은 햇빛에 의한 광화학 반응을 통해 생성되는 물질이라는
점에서 기온과 일사량이 오존 농도에 미치는 영향을 구체적으로
알아보고자 하였다.

이에 기온과 일사량이 높아질수록 실제 대기 중 오존 농도도
증가하는지 공공데이터를 활용해 분석하고,
화학적 반응 원리와 실제 환경 현상 사이의 관계를
데이터에 근거하여 탐구하고자 한다.
""")

st.info(
    "분석 기간: 2025년 6월 1일 ~ 8월 31일"
)

st.divider()


# ==========================================
# 3. 데이터 업로드
# ==========================================

st.header("Ⅱ. 데이터 수집 및 전처리")

st.write("""
에어코리아에서 내려받은 2025년 6월, 7월, 8월
대기오염 측정 자료를 업로드해 주세요.

기온과 일사량은 Open-Meteo의 과거 기상 관측 자료를
가져와 시간별로 결합합니다.
""")

uploaded_files = st.file_uploader(
    "대기오염 엑셀 파일 3개를 선택하세요.",
    type=["xlsx", "xls"],
    accept_multiple_files=True
)

# 분석 지역
location = st.text_input(
    "기상 자료를 가져올 지역",
    value="서울"
)


# ==========================================
# 4. 데이터 열 자동 탐색
# ==========================================

def find_column(df, candidates):
    for col in df.columns:
        name = str(col).strip().lower()
        if any(key.lower() in name for key in candidates):
            return col
    return None


def load_air_data(files):

    frames = []

    for file in files:
        temp = pd.read_excel(file)
        temp.columns = temp.columns.astype(str).str.strip()

        frames.append(temp)

    df = pd.concat(frames, ignore_index=True)

    # 날짜 및 시간
    date_col = find_column(
        df,
        ["측정일시", "날짜", "date"]
    )

    if date_col is None:
        raise ValueError("측정일시 열을 찾을 수 없습니다.")

    # 오존
    ozone_col = find_column(
        df,
        ["오존농도", "오존", "o3"]
    )

    if ozone_col is None:
        raise ValueError("오존 농도 열을 찾을 수 없습니다.")

    # 측정소
    station_col = find_column(
        df,
        ["측정소명", "측정소"]
    )

    # 이산화질소
    no2_col = find_column(
        df,
        ["이산화질소농도", "이산화질소", "no2"]
    )

    # 날짜 변환
    raw_date = df[date_col].astype(str).str.replace(
        r"\.0$", "", regex=True
    )

    parsed = pd.to_datetime(
        raw_date,
        format="%Y%m%d%H",
        errors="coerce"
    )

    if parsed.isna().all():
        parsed = pd.to_datetime(
            df[date_col],
            errors="coerce"
        )

    df["일시"] = parsed

    df["오존"] = pd.to_numeric(
        df[ozone_col], errors="coerce"
    )

    if no2_col is not None:
        df["이산화질소"] = pd.to_numeric(
            df[no2_col], errors="coerce"
        )

    if station_col is not None:
        df["측정소"] = df[station_col].astype(str)

    else:
        df["측정소"] = "전체 측정소 평균"

    df = df.dropna(subset=["일시", "오존"])

    # 분석 기간 제한
    df = df[
        (df["일시"] >= "2025-06-01") &
        (df["일시"] < "2025-09-01")
    ]

    return df


# ==========================================
# 5. 기상 자료 수집
# ==========================================

@st.cache_data(ttl=3600)
def get_weather(city):

    # 지역 좌표 검색
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"

    geo_response = requests.get(
        geo_url,
        params={
            "name": city,
            "count": 1,
            "language": "ko",
            "format": "json"
        },
        timeout=30
    )

    geo_response.raise_for_status()

    geo_data = geo_response.json()

    if not geo_data.get("results"):
        raise ValueError("해당 지역의 좌표를 찾지 못했습니다.")

    place = geo_data["results"][0]

    latitude = place["latitude"]
    longitude = place["longitude"]

    # 과거 기상 자료
    url = "https://archive-api.open-meteo.com/v1/archive"

    response = requests.get(
        url,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "start_date": "2025-06-01",
            "end_date": "2025-08-31",
            "hourly": (
                "temperature_2m,"
                "shortwave_radiation,"
                "wind_speed_10m"
            ),
            "timezone": "Asia/Seoul"
        },
        timeout=60
    )

    response.raise_for_status()

    data = response.json()["hourly"]

    weather = pd.DataFrame({
        "일시": pd.to_datetime(data["time"]),
        "기온": data["temperature_2m"],
        "일사량": data["shortwave_radiation"],
        "풍속": data["wind_speed_10m"]
    })

    return weather, place


# ==========================================
# 6. 분석 실행
# ==========================================

if uploaded_files:

    try:
        air = load_air_data(uploaded_files)

        st.subheader("데이터 확인")

        st.write(
            f"업로드된 자료: {len(uploaded_files)}개"
        )

        st.write(
            f"대기오염 원자료: {len(air):,}행"
        )

        # 측정소 선택
        stations = sorted(air["측정소"].dropna().unique())

        selected_station = st.selectbox(
            "분석할 측정소 선택",
            stations
        )

        selected_air = air[
            air["측정소"] == selected_station
        ].copy()

        # 기상 자료
        with st.spinner("과거 기상 자료를 수집하고 있습니다..."):

            weather, place = get_weather(location)

        st.success(
            f"{place['name']}의 기상 자료를 수집했습니다."
        )

        # 날짜와 시간을 기준으로 결합
        data = pd.merge(
            selected_air,
            weather,
            on="일시",
            how="inner"
        )

        data = data.replace(
            [np.inf, -np.inf],
            np.nan
        )

        data = data.dropna(
            subset=["오존", "기온", "일사량", "풍속"]
        )

        # 이상 범위 및 결측 확인
        data = data[
            (data["오존"] >= 0) &
            (data["오존"] <= 0.5)
        ]

        if len(data) < 10:
            st.error(
                "결합된 데이터가 부족합니다. "
                "측정소와 기상 지역이 일치하는지 확인해 주세요."
            )
            st.stop()

        data["월"] = data["일시"].dt.month
        data["날짜"] = data["일시"].dt.date

        st.success(
            f"최종 결합 데이터: {len(data):,}행"
        )

        st.caption(
            "기온·일사량은 입력한 지역의 기상 자료입니다. "
            "선택한 대기 측정소와 같은 위치가 아닐 경우 "
            "공간적 차이가 분석 결과에 영향을 줄 수 있습니다."
        )

        st.divider()


        # ==================================
        # 7. 데이터 개요
        # ==================================

        st.header("Ⅲ. 데이터 분석 결과")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "분석 데이터",
            f"{len(data):,}개"
        )

        c2.metric(
            "평균 기온",
            f"{data['기온'].mean():.2f} ℃"
        )

        c3.metric(
            "평균 일사량",
            f"{data['일사량'].mean():.2f} W/m²"
        )

        c4.metric(
            "평균 오존 농도",
            f"{data['오존'].mean():.4f} ppm"
        )

        st.subheader("1. 시간별 데이터")

        st.dataframe(
            data[
                ["일시", "기온", "일사량",
                 "풍속", "오존"]
            ].head(20),
            use_container_width=True
        )


        # ==================================
        # 8. 그래프 1: 기온과 오존
        # ==================================

        st.divider()

        st.subheader(
            "2. 기온과 오존 농도의 관계"
        )

        fig1 = px.scatter(
            data,
            x="기온",
            y="오존",
            trendline="ols",
            color="월",
            title="기온에 따른 오존 농도 변화",
            labels={
                "기온": "기온 (℃)",
                "오존": "오존 농도 (ppm)",
                "월": "월"
            }
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        corr_temp = data["기온"].corr(data["오존"])

        st.write(
            f"기온과 오존 농도의 상관계수: "
            f"**{corr_temp:.3f}**"
        )

        if corr_temp > 0:
            st.write(
                "분석 자료에서는 기온과 오존 농도 사이에 "
                "양의 상관관계가 나타났습니다."
            )
        elif corr_temp < 0:
            st.write(
                "분석 자료에서는 기온과 오존 농도 사이에 "
                "음의 상관관계가 나타났습니다."
            )
        else:
            st.write(
                "분석 자료에서는 뚜렷한 선형 상관관계가 "
                "나타나지 않았습니다."
            )


        # ==================================
        # 9. 그래프 2: 일사량과 오존
        # ==================================

        st.divider()

        st.subheader(
            "3. 일사량과 오존 농도의 관계"
        )

        fig2 = px.scatter(
            data,
            x="일사량",
            y="오존",
            trendline="ols",
            color="월",
            title="일사량에 따른 오존 농도 변화",
            labels={
                "일사량": "일사량 (W/m²)",
                "오존": "오존 농도 (ppm)",
                "월": "월"
            }
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        corr_solar = data["일사량"].corr(
            data["오존"]
        )

        st.write(
            f"일사량과 오존 농도의 상관계수: "
            f"**{corr_solar:.3f}**"
        )


        # ==================================
        # 10. 그래프 3: 월별 오존 농도
        # ==================================

        st.divider()

        st.subheader(
            "4. 월별 평균 오존 농도 변화"
        )

        monthly = (
            data.groupby("월")["오존"]
            .mean()
            .reset_index()
        )

        fig3 = px.line(
            monthly,
            x="월",
            y="오존",
            markers=True,
            title="2025년 6~8월 월별 평균 오존 농도",
            labels={
                "월": "월",
                "오존": "평균 오존 농도 (ppm)"
            }
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )


        # ==================================
        # 11. 그래프 4: 월별 기온과 일사량
        # ==================================

        st.subheader(
            "5. 월별 기온과 일사량 변화"
        )

        monthly_weather = (
            data.groupby("월")[
                ["기온", "일사량"]
            ].mean().reset_index()
        )

        fig4 = go.Figure()

        fig4.add_trace(
            go.Bar(
                x=monthly_weather["월"],
                y=monthly_weather["기온"],
                name="평균 기온 (℃)"
            )
        )

        fig4.add_trace(
            go.Scatter(
                x=monthly_weather["월"],
                y=monthly_weather["일사량"],
                name="평균 일사량 (W/m²)",
                yaxis="y2",
                mode="lines+markers"
            )
        )

        fig4.update_layout(
            title="월별 기온 및 일사량 변화",
            xaxis_title="월",
            yaxis=dict(
                title="기온 (℃)"
            ),
            yaxis2=dict(
                title="일사량 (W/m²)",
                overlaying="y",
                side="right"
            ),
            legend=dict(
                orientation="h",
                y=1.12
            )
        )

        st.plotly_chart(
            fig4,
            use_container_width=True
        )


        # ==================================
        # 12. 회귀분석
        # ==================================

        st.divider()

        st.header("Ⅳ. 회귀분석 및 모델 평가")

        st.write("""
        기온과 일사량이 오존 농도에 미치는 영향을
        정량적으로 알아보기 위해 회귀분석을 실시한다.
        
        - 독립변수: 기온, 일사량
        - 종속변수: 오존 농도
        - 학습 데이터: 80%
        - 평가 데이터: 20%
        """)

        # 시간 순서대로 분할
        data = data.sort_values("일시").reset_index(
            drop=True
        )

        split = int(len(data) * 0.8)

        train = data.iloc[:split]
        test = data.iloc[split:]

        y_train = train["오존"]
        y_test = test["오존"]

        # 기준선 모델
        baseline_pred = np.full(
            len(test),
            y_train.mean()
        )

        # 단순선형회귀
        X_simple_train = train[["기온"]]
        X_simple_test = test[["기온"]]

        simple_model = LinearRegression()

        simple_model.fit(
            X_simple_train,
            y_train
        )

        simple_pred = simple_model.predict(
            X_simple_test
        )

        # 다중선형회귀
        features = ["기온", "일사량", "풍속"]

        # 이산화질소 자료가 존재할 경우 추가
        if "이산화질소" in data.columns:
            if data["이산화질소"].notna().all():
                features.append("이산화질소")

        X_multi_train = train[features]
        X_multi_test = test[features]

        multi_model = LinearRegression()

        multi_model.fit(
            X_multi_train,
            y_train
        )

        multi_pred = multi_model.predict(
            X_multi_test
        )

        # 성능 평가
        def evaluate(actual, predicted):

            mae = mean_absolute_error(
                actual, predicted
            )

            r2 = r2_score(
                actual, predicted
            )

            return mae, r2

        base_mae, base_r2 = evaluate(
            y_test, baseline_pred
        )

        simple_mae, simple_r2 = evaluate(
            y_test, simple_pred
        )

        multi_mae, multi_r2 = evaluate(
            y_test, multi_pred
        )

        result = pd.DataFrame({
            "모델": [
                "평균 기준선",
                "단순선형회귀",
                "다중선형회귀"
            ],
            "MAE": [
                base_mae,
                simple_mae,
                multi_mae
            ],
            "R²": [
                base_r2,
                simple_r2,
                multi_r2
            ]
        })

        st.subheader("모델 성능 비교")

        st.dataframe(
            result.style.format({
                "MAE": "{:.5f}",
                "R²": "{:.4f}"
            }),
            use_container_width=True
        )

        fig5 = px.bar(
            result,
            x="모델",
            y="MAE",
            color="모델",
            title="모델별 평균절대오차(MAE) 비교",
            labels={
                "MAE": "평균절대오차",
                "모델": "회귀 모델"
            }
        )

        st.plotly_chart(
            fig5,
            use_container_width=True
        )

        st.write("""
        **평가 지표의 의미**

        - MAE: 실제 오존 농도와 예측값의 평균적인 차이이다.
          값이 작을수록 예측 오차가 작다.
        - R²: 모델이 종속변수의 변동을 얼마나 설명하는지
          나타내는 지표이다. 일반적으로 1에 가까울수록
          설명력이 높다.
        """)

        if multi_mae < simple_mae:
            st.success(
                "다중선형회귀가 단순선형회귀보다 "
                "평가 데이터에서 오차가 작게 나타났습니다."
            )
        else:
            st.info(
                "다중선형회귀가 단순선형회귀보다 "
                "평가 데이터에서 오차가 작지는 않았습니다."
            )

        if multi_mae < base_mae:
            st.write(
                "다중선형회귀는 평균 기준선보다 "
                "예측 오차가 작았습니다."
            )
        else:
            st.write(
                "다중선형회귀는 평균 기준선보다 "
                "예측 오차가 작지 않았습니다."
            )

        st.caption(
            "R²는 평가 데이터에서 계산하므로 음수가 나올 수도 있습니다. "
            "음수는 기준선보다 예측 성능이 낮을 수 있음을 의미합니다."
        )


        # ==================================
        # 13. 탐구 보고서의 기존 수치
        # ==================================

        st.divider()

        st.header("Ⅴ. 보고서에 기록한 월별 주요 관측 결과")

        st.write(
            "아래 수치는 팀이 기존 분석에서 정리한 "
            "월별 최고 기온일과 최고 오존 농도일이다."
        )

        records = pd.DataFrame({
            "월": ["6월", "7월", "8월"],
            "최고 기온 날짜": [
                "6월 19일",
                "7월 24일",
                "8월 24일"
            ],
            "최고 기온": [
                "33℃",
                "기존 기록 참조",
                "기존 기록 참조"
            ],
            "해당 날짜 오존": [
                "0.0276 ppm",
                "0.0231 ppm",
                "0.0247 ppm"
            ],
            "최고 오존 날짜": [
                "6월 5일",
                "7월 3일",
                "8월 16일"
            ],
            "최고 오존 농도": [
                "0.0407 ppm",
                "0.0303 ppm",
                "0.0321 ppm"
            ]
        })

        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True
        )

        st.warning(
            "이 표는 기존에 정리한 보고서 수치를 표시한 것이며, "
            "현재 업로드한 자료로 다시 계산한 결과와는 "
            "측정소 및 집계 기준에 따라 차이가 있을 수 있다."
        )


        # ==================================
        # 14. 인사이트
        # ==================================

        st.divider()

        st.header("Ⅵ. 탐구 결과 및 인사이트")

        st.subheader(
            "인사이트 1. 최고 기온과 최고 오존 농도는 일치하지 않는다."
        )

        st.write("""
        6~8월 모두 최고 기온이 나타난 날짜와
        최고 오존 농도가 나타난 날짜가 달랐다.

        이를 통해 기온만으로 오존 농도의 최고점을
        예측하기 어렵다는 사실을 확인할 수 있다.
        """)

        st.subheader(
            "인사이트 2. 오존 농도의 최고점은 월별로 다르게 나타난다."
        )

        st.write("""
        최고 오존 농도는 6월 5일 0.0407ppm,
        7월 3일 0.0303ppm, 8월 16일 0.0321ppm으로 나타났다.

        월별로 최고 농도가 다르게 나타났다는 점에서
        계절 내 환경 조건의 변화도 고려할 필요가 있다.
        """)

        st.subheader(
            "인사이트 3. 오존 농도는 여러 요인의 영향을 받는다."
        )

        st.write("""
        기온과 오존 농도의 관계를 정확히 파악하려면
        기온뿐 아니라 일사량, 질소산화물 등의 변수도
        함께 분석해야 한다.

        따라서 단일 요인만으로 환경 현상을 설명하는 데에는
        한계가 있음을 알 수 있다.
        """)


        # ==================================
        # 15. 화학적 원리
        # ==================================

        st.divider()

        st.header("Ⅶ. 화학적 원리와 연결")

        st.write("""
        대기 중 오존은 질소산화물(NOx)과 휘발성유기화합물(VOCs)이
        햇빛을 받아 일으키는 광화학 반응과 밀접한 관련이 있다.

        대표적인 과정은 다음과 같다.
        """)

        st.latex(
            r"NO_2 + h\\nu \\rightarrow NO + O"
        )

        st.latex(
            r"O + O_2 + M \\rightarrow O_3 + M"
        )

        st.write("""
        이 과정에서 햇빛은 이산화질소의 광분해를 일으키며,
        생성된 산소 원자는 산소 분자와 결합하여 오존을 형성한다.

        하지만 생성된 오존은 다시 일산화질소와 반응할 수 있으며,
        실제 대기에서는 질소산화물과 휘발성유기화합물의
        복잡한 반응이 함께 일어난다.

        따라서 기온이나 일사량이 높다는 사실만으로
        오존 농도가 반드시 높아진다고 단정할 수 없다.
        """)


        # ==================================
        # 16. 한계
        # ==================================

        st.divider()

        st.header("Ⅷ. 탐구의 한계")

        st.subheader("1. 분석 기간의 한계")

        st.write("""
        2025년 6월부터 8월까지 총 3개월의 자료만을 분석하였다.
        따라서 장기간의 계절적 변화나 연도별 차이까지
        설명하기에는 한계가 있다.
        """)

        st.subheader("2. 변수 통제의 한계")

        st.write("""
        오존 농도는 기온과 일사량뿐 아니라
        질소산화물, 휘발성유기화합물, 풍속 등
        다양한 요인의 영향을 받는다.

        이러한 변수를 모두 수집하고 통제하지 못했으므로
        기온과 일사량의 독립적인 영향을 확정하기 어렵다.
        """)

        st.subheader("3. 자료 결합의 한계")

        st.write("""
        대기오염 측정소와 기상 관측 지점의 위치가
        완전히 일치하지 않을 수 있다.

        또한 시간별 관측 자료의 결측 및 시간 불일치로 인해
        일부 데이터가 분석에서 제외될 수 있다.
        """)

        st.subheader("4. 잘못 해석할 경우의 문제")

        st.write("""
        기온이 높아질수록 오존 농도가 반드시 증가하거나
        감소한다고 단정하면 대기 중 오존 생성 원인을
        잘못 이해할 수 있다.

        또한 기온만으로 오존주의보 발생 가능성을
        판단하는 오류가 생길 수 있다.
        """)


        # ==================================
        # 17. 원자료 다운로드
        # ==================================

        st.divider()

        st.header("Ⅸ. 분석 자료 다운로드")

        csv = data.to_csv(
            index=False,
            encoding="utf-8-sig"
        )

        st.download_button(
            label="결합된 분석 데이터 CSV 다운로드",
            data=csv,
            file_name="2025_ozone_weather_analysis.csv",
            mime="text/csv"
        )

        st.success(
            "분석이 완료되었습니다!"
        )

    except Exception as e:

        st.error(
            f"분석 중 오류가 발생했습니다: {e}"
        )

        st.write("""
        확인 사항:
        1. 엑셀 파일에 측정일시와 오존 농도 열이 있는지 확인
        2. 지역명이 올바른지 확인
        3. 인터넷 연결 상태 확인
        4. 측정소와 기상 자료의 위치가 적절히 대응하는지 확인
        """)

else:

    st.info(
        "분석을 시작하려면 2025년 6월, 7월, 8월 "
        "에어코리아 엑셀 파일을 업로드해 주세요."
    )

    st.markdown("""
    **분석에 사용되는 변수**

    | 구분 | 변수 |
    |---|---|
    | 독립변수 | 기온, 일사량 |
    | 종속변수 | 오존 농도 |
    | 추가 변수 | 풍속, 이산화질소 |
    | 분석 방법 | 단순선형회귀, 다중선형회귀 |
    """)
