import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

DARK_BG = "#0f172a"
CARD_BG = "#1e293b"
GRID = "#334155"
TEXT = "#f8fafc"

API_URL = "http://localhost:8000"

@st.cache_data(ttl=300)
def load_data(token):
    return pd.DataFrame(
        requests.get(
            f"{API_URL}/data",
            params={"token": token}
        ).json()
    )

COLORS = {
    "Sangat memuaskan":  "#86efac",
    "Memuaskan": "#93c5fd",
    "Cukup":     "#fde68a",
    "Perhatian": "#fca5a5",
}
TREND = "#94a3b8"

def style(fig):
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor=CARD_BG,
        paper_bgcolor=CARD_BG,
        font=dict(
            family="sans-serif",
            size=12,
            color=TEXT
        ),
        title_font=dict(
            size=14,
            color=TEXT
        ),
        margin=dict(
            t=48,
            b=36,
            l=48,
            r=16
        ),
        legend=dict(
            title_text="",
            bgcolor="rgba(0,0,0,0)"
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor=GRID,
            linecolor=GRID,
            zeroline=False
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=GRID,
            linecolor=GRID,
            zeroline=False
        ),
    )
    return fig

st.set_page_config(page_title="Student Performance Predictor", layout="wide")

st.markdown("""
<style>

.stApp{
    background-color:#0f172a;
}

[data-testid="stMetric"]{
    background-color:#1e293b;
}

[data-testid="stDataFrame"]{
    background-color:#111827;
}

div[data-testid="stPlotlyChart"]{
    background-color:#1e293b;
    border-radius:12px;
    padding:10px;
}

</style>
""", unsafe_allow_html=True)

if "prediction" not in st.session_state:
    st.session_state.prediction = None

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.role     = None
    st.session_state.username = None
    st.session_state.token    = None

if not st.session_state.authenticated:
    st.title("Student Performance Predictor")
    st.caption("Departemen Teknik Informatika")
    st.divider()

    col, _ = st.columns([1, 2])
    with col:
        st.subheader("Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login", use_container_width=True):
            try:
                res = requests.post(f"{API_URL}/login",
                                    json={"username": username, "password": password})
                if res.status_code == 200:
                    data = res.json()
                    st.session_state.authenticated = True
                    st.session_state.role     = data["role"]
                    st.session_state.username = data["username"]
                    st.session_state.token    = data["token"]
                    st.rerun()
                else:
                    st.error("Username atau password salah.")
            except Exception:
                st.error("Tidak dapat terhubung ke backend.")

       
    st.stop()

role     = st.session_state.role
username = st.session_state.username
token    = st.session_state.token

header_left, header_right = st.columns([5, 1])
with header_left:
    st.title("Student Performance Predictor")
    st.caption(f"Login sebagai: **{username}** ({role})")
with header_right:
    st.write("")
    if st.button("Logout", use_container_width=True):
        for key in ["authenticated", "role", "username", "token"]:
            st.session_state[key] = None
        st.session_state.authenticated = False
        st.rerun()

st.divider()

if role == "admin":
    try:
        s = requests.get(f"{API_URL}/summary", params={"token": token}).json()
        c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
        c1.metric("Total Mahasiswa",  s["total_mahasiswa"])
        c2.metric("Rata-Rata IPK",    s["rata_rata_ipk"])
        c3.metric("Avg Kepanitiaan",  s["avg_kepanitiaan"])
        c4.metric("Avg Jam Tidur",    f"{s['avg_jam_tidur']} jam")
        c5.metric("Avg Jam Belajar",  f"{s['avg_jam_belajar']} jam")
        c6.metric("Angkatan",         s["angkatan_range"])
        c7.metric("Semester",         s["semester_range"])
        st.divider()
    except Exception:
        st.warning("Tidak dapat memuat summary.")

def show_predictor():
    col_in, col_out = st.columns(2, gap="large")

    with col_in:
        kepanitiaan = st.number_input("Jumlah Kepanitiaan & Organisasi", min_value=0, max_value=10, value=3, step=1)
        jam_tidur = st.slider("Jam Tidur per Hari", 1.0, 10.0, 7.0, 0.5)        
        jam_belajar = st.slider("Jam Belajar per Hari", 1.0, 10.0, 4.0, 0.5)
        angkatan    = st.selectbox("Angkatan", [2021, 2022, 2023, 2024, 2025])
        semester    = st.selectbox("Semester", list(range(1, 9)))
        predict_btn = st.button("Predict Score", use_container_width=True)

    with col_out:

        if predict_btn:

            try:

                res = requests.post(
                    f"{API_URL}/predict",
                    params={"token": token},
                    json={
                        "kepanitiaan_org": kepanitiaan,
                        "jam_tidur": jam_tidur,
                        "jam_belajar": jam_belajar,
                        "angkatan": angkatan,
                        "semester": semester,
                    }
                ).json()

                st.session_state.prediction = res

            except Exception as e:
                st.error(f"Prediksi gagal: {e}")

        if st.session_state.prediction:

            st.metric(
                "Prediksi IPK",
                f"{st.session_state.prediction['predicted_ipk']:.2f} / 4.00"
            )

            st.metric(
                "Predikat",
                st.session_state.prediction["predikat"]
            )

        else:
            st.info("Isi input di kiri dan klik Predict Score.")

if role == "admin":
    tab1, tab2 = st.tabs(["Data Explorer", "Score Predictor"])

    with tab1:
        try:
            df = load_data(token)
        except Exception as e:
            st.error(f"Gagal memuat data: {e}")
            st.stop()

        col1, col2 = st.columns(2)

        with col1:
            fig1 = px.scatter(
                df, x="jam_belajar", y="ipk", color="predikat",
                color_discrete_map=COLORS,
                trendline="ols", trendline_scope="overall",
                trendline_color_override=TREND, opacity=0.75,
                title="Jam Belajar vs IPK",
                labels={"jam_belajar": "Jam Belajar/Hari", "ipk": "IPK", "predikat": "Predikat"},
            )
            fig1.update_traces(marker=dict(size=7, line=dict(width=0)))
            st.plotly_chart(style(fig1), use_container_width=True, config={"displayModeBar": False})

        with col2:
            fig2 = px.histogram(
                df, x="ipk", color="predikat", nbins=20, barmode="overlay",
                color_discrete_map=COLORS,
                title="Distribusi IPK",
                labels={"ipk": "IPK", "predikat": "Predikat"},
                opacity=0.85,
            )
            fig2.update_traces(marker_line_width=0)
            fig2.update_layout(bargap=0.05)
            st.plotly_chart(style(fig2), use_container_width=True, config={"displayModeBar": False})

        col3, col4 = st.columns(2)

        with col3:
            avg_angkatan = df.groupby("angkatan")["ipk"].mean().reset_index()
            avg_angkatan["angkatan"] = avg_angkatan["angkatan"].astype(str).str[-2:]
            fig3 = px.bar(
                avg_angkatan, x="angkatan", y="ipk",
                title="Rata-Rata IPK per Angkatan",
                labels={"angkatan": "Angkatan", "ipk": "Rata-Rata IPK"},
                color="angkatan",
                color_discrete_sequence=["#a5b4fc","#c4b5fd","#93c5fd","#86efac","#f9a8d4",]
            )
            fig3.update_traces(marker_line_width=0)
            st.plotly_chart(style(fig3), use_container_width=True, config={"displayModeBar": False})

        with col4:
            counts = df["predikat"].value_counts().reset_index()
            counts.columns = ["Predikat", "Jumlah"]
            fig4 = go.Figure(go.Pie(
                labels=counts["Predikat"],
                values=counts["Jumlah"],
                hole=0.55,
                textfont=dict(
                    color="white",
                    size=12
                ),
                marker=dict(
                    colors=[COLORS.get(p, "#ccc") for p in counts["Predikat"]],
                    line=dict(
                        color=CARD_BG,
                        width=3
                    ),
                ),
            ))
            fig4.update_layout(
            template="plotly_dark",
            title="Distribusi Predikat IPK",
            plot_bgcolor=CARD_BG,
            paper_bgcolor=CARD_BG,
            font=dict(
                family="sans-serif",
                size=12,
                color=TEXT,
            ),
            title_font=dict(
                size=14,
                color=TEXT,
            ),
            margin=dict(
                t=48,
                b=36,
                l=16,
                r=16,
            ),
            legend=dict(
                title_text="",
                bgcolor="rgba(0,0,0,0)",
                font=dict(color=TEXT),
            ),
            annotations=[
                dict(
                    text=f"<b>{len(df)}</b><br>mahasiswa",
                    x=0.5,
                    y=0.5,
                    font=dict(
                        size=13,
                        color=TEXT
                    ),
                    showarrow=False,
                )
            ],
        )
            st.plotly_chart(fig4, use_container_width=True, config={"displayModeBar": False})

        with st.expander("Data Mahasiswa"):

            styled_df = (
                df.style
                .set_properties(
                    **{
                        "background-color": "#111827",
                        "color": "#ffffff",
                        "border-color": "#374151"
                    }
                )
                .set_table_styles([
                    {
                        "selector": "th",
                        "props": [
                            ("background-color", "#1f2937"),
                            ("color", "white"),
                            ("font-weight", "bold")
                        ]
                    }
                ])
            )

            st.dataframe(
                styled_df,
                use_container_width=True,
                hide_index=True
            )

    with tab2:
        st.subheader("Prediksi IPK Semester")
        show_predictor()

else:
    st.subheader("Prediksi IPK Semester")
    st.write("Masukkan data kebiasaan belajar kamu untuk memprediksi IPK.")
    show_predictor()

