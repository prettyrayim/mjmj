import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="기온·일사량과 오존 농도 탐구",
    page_icon="🌤️",
    layout="wide"
)

# =====================================
# 1. 기본 설정 및 탐구 요약 데이터
# =====================================

st.title("🌤️ 기온과 일사량은 대기 중 오존 농도에 영향을 미칠까?")
st.caption("데이터 과학 탐구 | 화학·환경화학")

st.markdown("""
이 앱은 **2025년 6~8월의 기온과 일사량, 오존 농도**를 바탕으로
기온이 가장 높았던 날과 오존 농도가 가장 높았던 날을 비교하고,
전체 관측 CSV를 업로드하면 추가적인 통계 분석을 수행합니다.
""")

summary = pd.DataFrame({
    "월": ["6월", "7월", "8월"],
    "최고 기온 날짜": [
        "2025-06-19",
        "2025-07-24",
        "2025-08-24"
    ],
    "최고 기온(℃)": [
        33.0,
        34.0,
        34.0
    ],
    "최고 기온일 오존 농도(ppm)": [
        0.0276,
        0.0231,
        0.0247
    ],
    "최고 오존 날짜": [
        "2025-06-05",
        "2025-07-03",
        "2025-08-16"
    ],
    "최고 오존일 기온(℃)": [
        27.0,
        32.0,
        32.0
    ],
    "최고 오존 농도(ppm)": [
        0.0407,
        0.0303,
        0.0321
    ]
})

with st.sidebar:
    st.header("탐구 안내")

    page = st.radio(
        "화면 선택",
        [
            "탐구 개요",
            "월별 결과 비교",
            "CSV 데이터 분석",
            "결론 및 한계"
        ]
    )

    st.divider()
    st.caption("기본 요약 데이터: 사용자가 제공한 관측 결과")
    st.caption("전체 상관관계 분석은 원자료 CSV가 필요합니다.")


# =====================================
# 2. 데이터 분석 함수
# =====================================

def read_csv_safely(uploaded_file):

    for encoding in ["utf-8-sig", "cp949", "euc-kr", "utf-8"]:

        try:
            uploaded_file.seek(0)
            return pd.read_csv(
                uploaded_file,
                encoding=encoding
            )

        except UnicodeDecodeError:
            continue

    uploaded_file.seek(0)
    return pd.read_csv(uploaded_file)


def normalize_columns(df):

    aliases = {
        "날짜": "날짜",
        "일시": "날짜",
        "측정일시": "날짜",

        "기온": "기온",
        "기온(℃)": "기온",
        "평균기온": "기온",
        "기온(도)": "기온",
        "ta": "기온",

        "일사량": "일사량",
        "일사량(MJ/㎡)": "일사량",
        "일사": "일사량",
        "icsr": "일사량",

        "오존": "오존농도",
        "오존농도": "오존농도",
        "오존 농도": "오존농도",
        "오존(ppm)": "오존농도",
        "O3": "오존농도",
        "O₃": "오존농도",

        "풍속": "풍속",
        "풍속(m/s)": "풍속",
        "ws": "풍속",

        "측정소": "측정소",
        "측정소명": "측정소"
    }

    renamed = {}

    for col in df.columns:
        cleaned = str(col).strip()
        renamed[col] = aliases.get(cleaned, cleaned)

    return df.rename(columns=renamed)


def prepare_data(df):

    df = normalize_columns(df.copy())

    required = [
        "날짜",
        "기온",
        "오존농도"
    ]

    missing = [
        c for c in required
        if c not in df.columns
    ]

    if missing:
        raise ValueError(
            "필수 열이 없습니다: "
            + ", ".join(missing)
            + "\n필수 열 이름은 날짜, 기온, 오존농도입니다. "
            "일사량은 선택 항목입니다."
        )

    df = df.replace(
        [-999, -9999, "-"],
        np.nan
    )

    df["날짜"] = pd.to_datetime(
        df["날짜"],
        errors="coerce"
    )

    numeric_cols = [
        "기온",
        "오존농도",
        "일사량",
        "풍속"
    ]

    for col in numeric_cols:

        if col in df.columns:

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

    df = df.dropna(
        subset=[
            "날짜",
            "기온",
            "오존농도"
        ]
    )

    df = df.sort_values(
        "날짜"
    ).reset_index(drop=True)

    return df


def corr_label(value):

    if pd.isna(value):
        return "계산할 수 없음"

    strength = abs(value)

    if strength < 0.2:
        level = "매우 약한"

    elif strength < 0.4:
        level = "약한"

    elif strength < 0.6:
        level = "중간 정도의"

    elif strength < 0.8:
        level = "강한"

    else:
        level = "매우 강한"

    direction = (
        "양의" if value > 0
        else "음의" if value < 0
        else "상관관계가 거의 없는"
    )

    return f"{level} {direction} 상관관계"


# =====================================
# 3. 탐구 개요
# =====================================

if page == "탐구 개요":

    st.header("1. 탐구 주제와 선정 이유")

    st.info(
        "기온과 일사량이 높아질수록 대기 중 오존 농도는 정말 증가할까?"
    )

    st.markdown("""
    평소 대기오염 문제가 우리의 일상생활과 건강에 미치는 영향에 관심이 있었으며,
    특히 여름철에 오존주의보가 자주 발령되는 현상에 주목하였다.

    오존은 햇빛에 의한 광화학 반응을 통해 생성되는 물질이라는 점에서
    기온과 일사량이 오존 농도에 미치는 영향을 구체적으로 알아보고자 하였다.

    이에 실제 관측 데이터를 활용해 기온과 일사량이 높아질수록 대기 중 오존 농도도
    증가하는지 분석하고, 화학적 반응 원리와 실제 환경 현상의 관계를 탐구하고자
    본 주제를 선정하였다.
    """)

    st.header("2. 화학적 배경")

    st.markdown("""
    지표면 오존은 대기 중 질소산화물(NOx)과 휘발성유기화합물(VOCs)이
    햇빛에 의해 일으키는 광화학 반응과 관련이 있다.

    따라서 오존 농도는 기온만으로 결정되지 않으며,
    일사량, 전구물질의 농도, 풍속과 대기 정체 등
    여러 요인의 영향을 받을 수 있다.
    """)

    c1, c2, c3 = st.columns(3)

    c1.metric("분석 기간", "2025년 6~8월")
    c2.metric("월별 비교", "3개월")
    c3.metric("핵심 변수", "기온·일사량·오존")

    st.subheader("분석에 사용할 변수")

    variable_table = pd.DataFrame({
        "변수": [
            "기온",
            "일사량",
            "오존 농도",
            "풍속(선택)"
        ],

        "역할": [
            "독립변수",
            "독립변수",
            "종속변수",
            "추가 설명변수"
        ],

        "단위": [
            "℃",
            "MJ/㎡ 또는 W/㎡",
            "ppm",
            "m/s"
        ]
    })

    st.dataframe(
        variable_table,
        use_container_width=True,
        hide_index=True
    )


# =====================================
# 4. 월별 결과 비교
# =====================================

elif page == "월별 결과 비교":

    st.header(
        "3. 월별 최고 기온일과 최고 오존 농도일 비교"
    )

    st.info(
        "아래 표는 사용자가 제공한 월별 요약값입니다. "
        "전체 시간별 자료의 회귀분석 결과와는 구분해서 해석해야 합니다."
    )

    display = summary.copy()

    for col in [
        "최고 기온일 오존 농도(ppm)",
        "최고 오존 농도(ppm)"
    ]:

        display[col] = display[col].map(
            lambda x: f"{x:.4f}"
        )

    for col in [
        "최고 기온(℃)",
        "최고 오존일 기온(℃)"
    ]:

        display[col] = display[col].map(
            lambda x: f"{x:.1f}"
        )

    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True
    )

    # 그래프 1
    st.subheader("월별 최고 오존 농도")

    fig = px.bar(
        summary,
        x="월",
        y="최고 오존 농도(ppm)",
        text="최고 오존 농도(ppm)",
        labels={
            "최고 오존 농도(ppm)": "오존 농도(ppm)",
            "월": "월"
        },
        title="각 월의 최고 오존 농도"
    )

    fig.update_traces(
        texttemplate="%{text:.4f}",
        textposition="outside"
    )

    fig.update_layout(
        yaxis_title="오존 농도(ppm)",
        xaxis_title="월"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # 그래프 2
    st.subheader(
        "최고 기온일의 오존 농도와 월별 최고 오존 농도"
    )

    compare = summary.melt(
        id_vars="월",

        value_vars=[
            "최고 기온일 오존 농도(ppm)",
            "최고 오존 농도(ppm)"
        ],

        var_name="구분",
        value_name="오존 농도(ppm)"
    )

    fig2 = px.bar(
        compare,
        x="월",
        y="오존 농도(ppm)",
        color="구분",
        barmode="group",
        text="오존 농도(ppm)",
        title="최고 기온일과 최고 오존 농도의 비교"
    )

    fig2.update_traces(
        texttemplate="%{text:.4f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    # 결과 해석
    st.subheader("월별 결과 해석")

    st.markdown("""
    **6월**

    6월 19일에 최고 기온인 33℃가 관측되었으며,
    당시 오존 농도는 0.0276ppm이었다.

    반면 최고 오존 농도는 6월 5일에 0.0407ppm으로 나타났고,
    당시 기온은 27℃였다.

    **7월**

    7월 24일에 최고 기온인 34℃가 관측되었으며,
    당시 오존 농도는 0.0231ppm이었다.

    반면 최고 오존 농도는 7월 3일에 0.0303ppm으로 나타났고,
    당시 기온은 32℃였다.

    **8월**

    8월 24일에 최고 기온인 34℃가 관측되었으며,
    당시 오존 농도는 0.0247ppm이었다.

    반면 최고 오존 농도는 8월 16일에 0.0321ppm으로 나타났고,
    당시 기온은 32℃였다.

    **종합 분석**

    세 달 모두 최고 기온이 나타난 날짜와 최고 오존 농도가
    나타난 날짜가 서로 달랐다.

    또한 최고 오존 농도가 관측된 날의 기온은 해당 월의
    최고 기온보다 낮았다.

    이를 통해 기온이 높다는 사실만으로 오존 농도가
    가장 높아지는 것은 아니라는 점을 확인할 수 있다.

    오존 농도에는 기온뿐 아니라 일사량, 질소산화물,
    휘발성유기화합물, 풍속 등 다양한 요인이 복합적으로 작용할 수 있다.
    """)

    st.caption(
        "이 비교는 각 달의 극값 날짜를 비교한 것입니다. "
        "전체 날짜의 상관관계나 인과관계를 증명하지는 않습니다."
    )


# =====================================
# 5. CSV 데이터 분석
# =====================================

elif page == "CSV 데이터 분석":

    st.header("4. 전체 관측 데이터 분석")

    st.markdown("""
    에어코리아와 기상청에서 내려받은 자료를
    날짜·시간 기준으로 결합한 CSV를 업로드하세요.

    최소한 `날짜`, `기온`, `오존농도` 열이 있어야 하며
    `일사량`은 선택 항목입니다.

    일사량까지 분석하려면 CSV에 `일사량` 열을 포함해야 합니다.
    """)

    template = pd.DataFrame({
        "날짜": [
            "2025-06-01 12:00",
            "2025-06-01 13:00"
        ],

        "기온": [
            28.0,
            29.0
        ],

        "일사량": [
            1.2,
            1.5
        ],

        "오존농도": [
            0.025,
            0.027
        ],

        "풍속": [
            2.1,
            2.4
        ]
    })

    st.download_button(
        "CSV 예시 양식 다운로드",
        data=template.to_csv(
            index=False
        ).encode("utf-8-sig"),

        file_name="ozone_data_template.csv",
        mime="text/csv"
    )

    uploaded = st.file_uploader(
        "결합한 관측 CSV 파일 업로드",
        type=["csv"]
    )

    if uploaded is not None:

        try:

            raw = read_csv_safely(uploaded)
            df = prepare_data(raw)

            if df.empty:

                st.error(
                    "분석할 수 있는 유효한 관측값이 없습니다."
                )

                st.stop()

            st.success(
                f"전처리 완료: 유효한 관측값 {len(df):,}개"
            )

            st.write("전처리된 데이터 미리보기")

            st.dataframe(
                df.head(20),
                use_container_width=True
            )

            # 기온과 오존 농도
            st.subheader(
                "기온과 오존 농도의 관계"
            )

            fig_temp = px.scatter(
                df,
                x="기온",
                y="오존농도",
                trendline="ols",
                hover_data=["날짜"],

                labels={
                    "기온": "기온(℃)",
                    "오존농도": "오존 농도(ppm)"
                },

                title="기온과 오존 농도의 산점도 및 회귀선"
            )

            st.plotly_chart(
                fig_temp,
                use_container_width=True
            )

            corr_temp = df["기온"].corr(
                df["오존농도"]
            )

            a, b = st.columns(2)

            a.metric(
                "기온-오존 상관계수",
                f"{corr_temp:.3f}"
                if pd.notna(corr_temp)
                else "계산 불가"
            )

            a.write(
                corr_label(corr_temp)
            )

            # 일사량과 오존 농도
            if (
                "일사량" in df.columns
                and df["일사량"].notna().sum() > 1
            ):

                sun_df = df.dropna(
                    subset=[
                        "일사량",
                        "오존농도"
                    ]
                ).copy()

                corr_sun = sun_df["일사량"].corr(
                    sun_df["오존농도"]
                )

                b.metric(
                    "일사량-오존 상관계수",
                    f"{corr_sun:.3f}"
                    if pd.notna(corr_sun)
                    else "계산 불가"
                )

                b.write(
                    corr_label(corr_sun)
                )

                fig_sun = px.scatter(
                    sun_df,
                    x="일사량",
                    y="오존농도",
                    trendline="ols",
                    hover_data=["날짜"],

                    labels={
                        "일사량": "일사량",
                        "오존농도": "오존 농도(ppm)"
                    },

                    title="일사량과 오존 농도의 산점도 및 회귀선"
                )

                st.plotly_chart(
                    fig_sun,
                    use_container_width=True
                )

            else:

                b.info(
                    "일사량 열이 없거나 유효한 값이 부족해 "
                    "일사량 분석을 생략했습니다."
                )

            # 시간에 따른 오존 농도
            st.subheader(
                "시간에 따른 오존 농도 변화"
            )

            time_fig = px.line(
                df,
                x="날짜",
                y="오존농도",

                labels={
                    "날짜": "날짜 및 시간",
                    "오존농도": "오존 농도(ppm)"
                },

                title="전체 관측 기간의 오존 농도 변화"
            )

            st.plotly_chart(
                time_fig,
                use_container_width=True
            )

            # 월별 요약
            st.subheader("월별 요약")

            monthly_df = df.copy()

            monthly_df["월"] = (
                monthly_df["날짜"].dt.month
            )

            monthly = monthly_df.groupby("월").agg(
                평균기온=("기온", "mean"),
                평균오존=("오존농도", "mean"),
                최고오존=("오존농도", "max"),
                관측수=("오존농도", "count")
            ).reset_index()

            st.dataframe(
                monthly,
                use_container_width=True,
                hide_index=True
            )

            monthly_fig = px.line(
                monthly,
                x="월",
                y="평균오존",
                markers=True,

                labels={
                    "월": "월",
                    "평균오존": "평균 오존 농도(ppm)"
                },

                title="월별 평균 오존 농도"
            )

            st.plotly_chart(
                monthly_fig,
                use_container_width=True
            )

            # 기온 단순 회귀
            st.subheader(
                "기온과 오존 농도의 단순 선형회귀"
            )

            if (
                len(df) >= 3
                and df["기온"].nunique() > 1
            ):

                slope, intercept = np.polyfit(
                    df["기온"],
                    df["오존농도"],
                    1
                )

                predicted = (
                    slope * df["기온"] + intercept
                )

                ss_res = (
                    (df["오존농도"] - predicted) ** 2
                ).sum()

                ss_tot = (
                    (df["오존농도"] - df["오존농도"].mean()) ** 2
                ).sum()

                r2 = (
                    1 - ss_res / ss_tot
                    if ss_tot != 0
                    else np.nan
                )

                m1, m2 = st.columns(2)

                m1.metric(
                    "회귀 기울기",
                    f"{slope:.6f} ppm/℃"
                )

                m2.metric(
                    "결정계수 R²",
                    f"{r2:.3f}"
                    if pd.notna(r2)
                    else "계산 불가"
                )

                st.write(
                    f"단순 선형회귀식: 오존 농도 = "
                    f"{slope:.6f} × 기온 + ({intercept:.6f})"
                )

            else:

                st.info(
                    "회귀분석에는 서로 다른 기온값을 포함한 "
                    "유효 관측값이 3개 이상 필요합니다."
                )

            # 기온과 일사량 다중회귀
            st.subheader(
                "기온과 일사량을 함께 고려한 다중회귀"
            )

            if (
                "일사량" in df.columns
                and df[
                    ["기온", "일사량", "오존농도"]
                ].dropna().shape[0] >= 3
            ):

                model_df = df[
                    ["기온", "일사량", "오존농도"]
                ].dropna()

                if (
                    model_df["기온"].nunique() > 1
                    and model_df["일사량"].nunique() > 1
                ):

                    X = np.column_stack([
                        np.ones(len(model_df)),
                        model_df["기온"].to_numpy(),
                        model_df["일사량"].to_numpy()
                    ])

                    y = model_df[
                        "오존농도"
                    ].to_numpy()

                    coefficients, _, _, _ = np.linalg.lstsq(
                        X,
                        y,
                        rcond=None
                    )

                    y_pred = X @ coefficients

                    ss_res = np.sum(
                        (y - y_pred) ** 2
                    )

                    ss_tot = np.sum(
                        (y - np.mean(y)) ** 2
                    )

                    r2_multi = (
                        1 - ss_res / ss_tot
                        if ss_tot != 0
                        else np.nan
                    )

                    mae = np.mean(
                        np.abs(y - y_pred)
                    )

                    r1, r2_col, r3 = st.columns(3)

                    r1.metric(
                        "다중회귀 R²",
                        f"{r2_multi:.3f}"
                        if pd.notna(r2_multi)
                        else "계산 불가"
                    )

                    r2_col.metric(
                        "평균절대오차(MAE)",
                        f"{mae:.5f} ppm"
                    )

                    r3.metric(
                        "분석 관측 수",
                        f"{len(model_df):,}개"
                    )

                    st.write(
                        "회귀식: 오존 농도 = "
                        f"{coefficients[0]:.6f} "
                        f"+ ({coefficients[1]:.6f} × 기온) "
                        f"+ ({coefficients[2]:.6f} × 일사량)"
                    )

                else:

                    st.info(
                        "다중회귀를 계산하려면 기온과 일사량에 "
                        "서로 다른 값이 필요합니다."
                    )

            else:

                st.info(
                    "다중회귀를 수행하려면 유효한 "
                    "기온·일사량·오존 농도 자료가 "
                    "3개 이상 필요합니다."
                )

            # 전처리 데이터 다운로드
            st.download_button(
                "전처리 데이터 다운로드",

                data=df.to_csv(
                    index=False
                ).encode("utf-8-sig"),

                file_name="ozone_cleaned_data.csv",
                mime="text/csv"
            )

        except Exception as e:

            st.error(
                f"파일을 읽거나 분석하는 중 문제가 발생했습니다: {e}"
            )

            st.markdown("""
            **확인 사항**

            - CSV 파일인지 확인하세요.
            - 필수 열 이름은 `날짜`, `기온`, `오존농도`입니다.
            - 일사량 분석을 하려면 `일사량` 열도 있어야 합니다.
            - 날짜와 시간 정보가 올바르게 입력되어 있는지 확인하세요.
            """)

    else:

        st.info(
            "아직 전체 관측 CSV가 업로드되지 않았습니다. "
            "월별 요약 결과는 '월별 결과 비교'에서 확인할 수 있습니다."
        )


# =====================================
# 6. 결론 및 한계
# =====================================

elif page == "결론 및 한계":

    st.header("5. 결론")

    st.markdown("""
    2025년 6~8월의 월별 최고 기온일과 최고 오존 농도일을
    비교한 결과, 세 달 모두 두 날짜가 서로 일치하지 않았다.

    따라서 기온이 가장 높은 날에 오존 농도도 반드시
    가장 높게 나타나는 것은 아니라는 점을 확인했다.

    오존 농도는 기온뿐 아니라 일사량, 질소산화물,
    휘발성유기화합물 등 여러 환경 요인의 영향을 받을 수 있다.

    전체 날짜의 자료를 함께 분석해야 기온 및 일사량과
    오존 농도 사이의 통계적 관계를 더 정확하게 파악할 수 있다.
    """)

    st.header("6. 탐구의 한계")

    st.markdown("""
    - 2025년 6~8월의 3개월 자료만을 대상으로 했으므로 다른 계절이나 연도에 일반화하기 어렵다.
    - 기본 요약 자료는 각 달의 최고 기온일과 최고 오존 농도일만 비교하므로 전체 상관관계를 보여주지는 않는다.
    - 일사량, 질소산화물, 휘발성유기화합물, 풍속 등 다른 요인의 영향을 충분히 통제하지 못했다.
    - 대기오염 측정소와 기상 관측소의 위치 차이 및 관측 시간 차이가 결과에 영향을 줄 수 있다.
    """)

    st.header("7. 후속 탐구 방향")

    st.markdown("""
    1. 6~8월 전체 시간별 자료를 결합해 기온·일사량과 오존 농도의 상관관계를 분석한다.
    2. 질소산화물과 풍속을 추가하여 여러 요인을 함께 고려한 회귀분석을 수행한다.
    3. 다른 계절이나 여러 해의 자료로 분석 범위를 확장해 결과가 반복되는지 확인한다.
    """)


st.divider()

st.caption(
    "자료 해석 시 유의: 상관관계는 인과관계를 의미하지 않습니다. "
    "실제 관측값과 출처를 확인해 사용하세요."
)
