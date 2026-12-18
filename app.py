import streamlit as st
import pandas as pd
import json

from agent import ask_engineer
from simulation import simulate_strategy, strategy_chart
st.set_page_config(
    page_title="PITWALL AI",
    page_icon="🏎️",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Titillium+Web:ital,wght@0,400;0,600;0,700;0,900;1,900&family=JetBrains+Mono:wght@500;700;800&display=swap');

/* ---------- base ---------- */
.stApp {
    background:
        radial-gradient(1200px 600px at -10% -20%, rgba(255,30,45,.28), transparent 60%),
        radial-gradient(900px 500px at 110% 10%, rgba(0,146,70,.14), transparent 60%),
        repeating-linear-gradient(45deg, rgba(255,255,255,.015) 0 2px, transparent 2px 8px),
        #06080c;
    color: #f2f4f8;
}
.stApp p, .stApp label, .stApp li, .stApp input, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp [data-testid="stMarkdownContainer"] {
    font-family: 'Titillium Web', sans-serif !important;
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], footer, #MainMenu { display: none !important; }
.block-container { padding-top: 2.2rem; max-width: 1500px; }

/* animated racing stripe on top of the page */
.stApp::before {
    content: ""; position: fixed; top: 0; left: 0; right: 0; height: 4px; z-index: 1000;
    background: linear-gradient(90deg, #009246, #ffffff, #ce2b37, #ff1e2d, #009246);
    background-size: 300% 100%;
    animation: stripe 6s linear infinite;
}
@keyframes stripe { to { background-position: 300% 0; } }

/* ---------- title ---------- */
h1 {
    font-size: 78px !important; font-weight: 900 !important; font-style: italic;
    letter-spacing: 8px !important; line-height: 1 !important; padding: 0 !important;
    background: linear-gradient(100deg, #ffffff 0%, #ffffff 45%, #ff1e2d 55%, #ff6a00 100%);
    -webkit-background-clip: text; background-clip: text; color: transparent !important;
    filter: drop-shadow(0 0 28px rgba(255,30,45,.35));
}
h1 a, h2 a, h3 a { display: none !important; }

[data-testid="stCaptionContainer"] p {
    font-size: 12px !important; letter-spacing: 4px; text-transform: uppercase;
    color: #8f99ad !important; font-weight: 700;
}

/* race name with Italian flag */
h3 {
    text-transform: uppercase; letter-spacing: 3px !important; font-weight: 900 !important;
    font-size: 20px !important; position: relative; padding-left: 18px !important;
}
h3::before {
    content: ""; position: absolute; left: 0; top: 18%; bottom: 18%; width: 6px; border-radius: 3px;
    background: linear-gradient(180deg, #009246 0 33%, #ffffff 33% 66%, #ce2b37 66% 100%);
}

/* ---------- metric cards ---------- */
[data-testid="stMetric"] {
    background: linear-gradient(145deg, rgba(30,36,50,.85), rgba(14,17,24,.85));
    backdrop-filter: blur(8px);
    border: 1px solid rgba(255,255,255,.07);
    border-top: 3px solid #ff1e2d;
    border-radius: 16px; padding: 18px 22px;
    box-shadow: 0 10px 30px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.05);
    transition: transform .2s ease, box-shadow .2s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 16px 40px rgba(255,30,45,.22), inset 0 1px 0 rgba(255,255,255,.06);
}
[data-testid="stMetricLabel"] p {
    font-size: 11px !important; letter-spacing: 3px; color: #8f99ad !important; font-weight: 700;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
    font-family: 'JetBrains Mono', monospace !important;
    font-weight: 800 !important; font-size: 34px !important; color: #ffffff;
}

/* ---------- section headers ---------- */
[data-testid="stHeadingWithActionElements"] h2,
.stApp h3 { color: #ffffff; }

/* ---------- slider ---------- */
[data-testid="stSlider"] label p {
    font-size: 11px !important; letter-spacing: 4px; color: #8f99ad !important; font-weight: 700;
}
[data-testid="stSlider"] [role="slider"] {
    width: 22px !important; height: 22px !important;
    background: #ffffff !important; border: 4px solid #ff1e2d !important;
    box-shadow: 0 0 0 6px rgba(255,30,45,.25), 0 0 24px rgba(255,30,45,.8) !important;
}
[data-testid="stSliderThumbValue"] {
    font-family: 'JetBrains Mono', monospace !important; font-weight: 800;
    color: #ff1e2d !important; font-size: 16px;
}

/* ---------- leaderboard ---------- */
[data-testid="stDataFrame"] {
    border-radius: 16px; overflow: hidden;
    border: 1px solid rgba(255,255,255,.08);
    box-shadow: 0 0 0 1px rgba(255,30,45,.15), 0 18px 50px rgba(0,0,0,.55);
}

/* ---------- inputs ---------- */
[data-baseweb="select"] > div,
[data-testid="stTextInput"] input {
    background: #0f131b !important; border: 1px solid #2a3242 !important;
    border-radius: 12px !important; color: #fff !important;
    font-weight: 700; letter-spacing: 1px;
}
[data-baseweb="select"] > div:focus-within,
[data-testid="stTextInput"] input:focus {
    border-color: #ff1e2d !important; box-shadow: 0 0 0 3px rgba(255,30,45,.25) !important;
}
[data-testid="stSelectbox"] label p, [data-testid="stTextInput"] label p {
    font-size: 11px !important; letter-spacing: 3px; color: #8f99ad !important;
    font-weight: 700; text-transform: uppercase;
}

/* ---------- buttons: racing parallelogram with light sweep ---------- */
.stButton > button {
    position: relative; overflow: hidden; width: 100%; height: 54px;
    background: linear-gradient(135deg, #ff1e2d 0%, #b0000f 100%) !important;
    color: #fff !important; border: none !important; border-radius: 6px !important;
    clip-path: polygon(14px 0, 100% 0, calc(100% - 14px) 100%, 0 100%);
    font-weight: 900 !important; font-size: 15px !important;
    letter-spacing: 3px; text-transform: uppercase;
    box-shadow: 0 8px 24px rgba(255,30,45,.35);
    transition: transform .15s ease, filter .15s ease;
}
.stButton > button p { font-weight: 900 !important; letter-spacing: 3px; }
.stButton > button::after {
    content: ""; position: absolute; top: 0; left: -60%; width: 40%; height: 100%;
    background: linear-gradient(100deg, transparent, rgba(255,255,255,.45), transparent);
    transform: skewX(-20deg); transition: left .5s ease;
}
.stButton > button:hover { transform: translateY(-2px); filter: brightness(1.12); }
.stButton > button:hover::after { left: 120%; }
.stButton > button:active { transform: scale(.98); }

/* ---------- alerts ---------- */
[data-testid="stAlert"] {
    background: rgba(18,23,34,.9) !important; border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,.06); border-left: 4px solid #2f8cff;
}
[data-testid="stAlertContentSuccess"] { color: #00e6a0 !important; }
[data-testid="stAlertContentError"] { color: #ff5a67 !important; }

/* ---------- charts & dividers ---------- */
[data-testid="stPlotlyChart"] {
    background: rgba(14,17,24,.8); border: 1px solid rgba(255,255,255,.07);
    border-radius: 16px; padding: 8px; box-shadow: 0 18px 50px rgba(0,0,0,.5);
}
hr {
    border: none !important; height: 2px !important; margin: 28px 0 !important;
    background: linear-gradient(90deg, transparent, #ff1e2d, transparent) !important;
}

/* ---------- spinner & scrollbar ---------- */
[data-testid="stSpinner"] p { letter-spacing: 2px; color: #ff6a00 !important; font-weight: 700; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: #2a3242; border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: #ff1e2d; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data(name):
    with open(f"data/{name}.json") as f:
        return pd.DataFrame(json.load(f))

drivers = load_data("drivers")
laps = load_data("laps")
stints = load_data("stints")
positions = load_data("position")
intervals = load_data("intervals")


st.title("PITWALL AI")
st.caption("INTELLIGENT RACE STRATEGY SYSTEM")

st.markdown("### 🇮🇹 Italian Grand Prix 2024")
st.caption("MONZA • HISTORICAL RACE REPLAY")

lap = st.slider("RACE TIMELINE", 1, 53, 40)

c1, c2, c3, c4 = st.columns(4)

c1.metric("CURRENT LAP", f"{lap}/53")
c2.metric("LAPS REMAINING", 53-lap)
c3.metric("DRIVERS", len(drivers))
c4.metric("AI ENGINEER", "Online" if False else "Standby")

st.divider()

left, right = st.columns([1.5, 1])

with left:
    st.subheader("🏁 Race Leaderboard")

    current = laps[
        laps["lap_number"] == lap
    ].copy()

    current = current.merge(
        drivers[["driver_number",
                 "name_acronym",
                 "team_name"]],
        on="driver_number",
        how="left"
    )

    tyres = stints[
        (stints["lap_start"] <= lap) &
        (stints["lap_end"] >= lap)
    ].copy()

    tyres["age"] = (
        lap - tyres["lap_start"]
        + tyres["tyre_age_at_start"] + 1
    )

    current = current.merge(
        tyres[["driver_number", "compound", "age"]],
        on="driver_number",
        how="left"
    )

    current["date_start"] = pd.to_datetime(
        current["date_start"], utc=True
    )

    cutoff = (
        current["date_start"]
        + pd.to_timedelta(
            current["lap_duration"], unit="s"
        )
    ).min()
    positions["date"] = pd.to_datetime(
        positions["date"], utc=True
    )

    latest = (
        positions[positions["date"] <= cutoff]
        .sort_values("date")
        .drop_duplicates("driver_number", keep="last")
    )

    current = current.merge(
        latest[["driver_number", "position"]],
        on="driver_number",
        how="left"
    )

    intervals["date"] = pd.to_datetime(
        intervals["date"],
        format="mixed",
        utc=True,
        errors="coerce"
    )

    latest_gaps = (
        intervals[intervals["date"] <= cutoff]
        .sort_values("date")
        .drop_duplicates("driver_number", keep="last")
    )

    current = current.merge(
        latest_gaps[[
            "driver_number",
            "gap_to_leader",
            "interval"
        ]],
        on="driver_number",
        how="left"
    )

    current.loc[
        current["position"] == 1,
        "gap_to_leader"
    ] = 0

    history = laps.copy()

    history["date_start"] = pd.to_datetime(
        history["date_start"],
        format="mixed",
        utc=True,
        errors="coerce"
    )

    history["finish_time"] = (
        history["date_start"]
        + pd.to_timedelta(
            history["lap_duration"], unit="s"
        )
    )

    recent = history[
        (history["finish_time"] <= cutoff) &
        (history["lap_duration"].between(70, 100)) &
        (history["is_pit_out_lap"] != True)
    ]

    pace = (
        recent.sort_values("lap_number")
        .groupby("driver_number")
        .tail(5)
        .groupby("driver_number")["lap_duration"]
        .median()
        .round(3)
    )

    current["pace"] = current["driver_number"].map(pace)

    table = current[[
        "position",
        "name_acronym",
        "team_name",
        "compound",
        "age",
        "gap_to_leader",
        "interval",
        "pace"
    ]].copy()

    table.columns = [
        "POS",
        "DRIVER",
        "TEAM",
        "TYRE",
        "AGE",
        "GAP",
        "INTERVAL",
        "PACE"
    ]

    for column in ["GAP", "INTERVAL"]:
        table[column] = (
            table[column].astype("string").fillna("—")
        )

    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        height=500
    )

with right:
    st.subheader("🎧 AI Race Engineer")

    driver = st.selectbox(
        "SELECT YOUR DRIVER",
        drivers["name_acronym"].tolist(),
        index=drivers["name_acronym"].tolist().index("LEC")
    )

    st.info("Race strategy analysis ready.")

    question = st.text_input(
        "Ask your engineer",
        placeholder="Should we pit now?"
    )

    if st.button("ASK GROK"):

        if question.strip():

            with st.spinner("Analysing race strategy..."):

                try:
                    race_data = table.to_string(index=False)


                    answer = ask_engineer(
                        question,
                        driver,
                        lap,
                        race_data
                    )

                    st.session_state["engineer"] = {
                        "answer": answer,
                        "driver": driver,
                        "lap": lap
                    }

                except Exception as e:
                    st.error(
                        f"Connection error: {type(e).__name__}"
                    )

        else:
            st.warning("Enter a question first.")

    result = st.session_state.get("engineer")

    if result and result["driver"] == driver and result["lap"] == lap:

        st.markdown("### 🎧 TEAM RADIO")

        st.markdown(result["answer"])

    st.divider()

    st.subheader("STRATEGY CONTROL")

    simulation = simulate_strategy(
        table,
        driver,
        lap
    )

    if st.button("🔴 BOX NOW"):

        st.session_state["strategy"] = {
            "choice": "BOX NOW",
            "driver": driver,
            "lap": lap
        }

    if st.button("🟢 STAY OUT"):

        st.session_state["strategy"] = {
            "choice": "STAY OUT",
            "driver": driver,
            "lap": lap
        }

    if st.button("📊 COMPARE STRATEGIES"):

        st.session_state["strategy"] = {
            "choice": "COMPARE",
            "driver": driver,
            "lap": lap
        }


st.divider()

decision = st.session_state.get("strategy")

if (
    decision
    and decision["driver"] == driver
    and decision["lap"] == lap
):

    if simulation is None:

        st.warning(
            "Not enough data for this simulation."
        )

    else:

        st.markdown("## STRATEGY SIMULATOR")

        st.caption(
            f"{driver} • LAP {lap}/53 • "
            f"{53-lap} LAPS REMAINING"
        )

        a, b, c = st.columns(3)

        a.metric(
            "BOX NOW — PROJECTED FINISH",
            f"P{simulation['box_position']}"
        )

        b.metric(
            "STAY OUT — PROJECTED FINISH",
            f"P{simulation['stay_position']}"
        )

        c.metric(
            "TIME DIFFERENCE",
            f"{simulation['difference']} s"
        )

        st.success(
            f"OPTIMAL STRATEGY: {simulation['best']}"
        )

        if decision["choice"] != "COMPARE":

            if decision["choice"] == simulation["best"]:

                st.success(
                    "Excellent decision! "
                    "You selected the fastest strategy."
                )

            else:

                st.error(
                    f"Your decision costs approximately "
                    f"{simulation['difference']} seconds."
                )

        fig = strategy_chart(simulation)

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "Positive values mean BOX NOW is slower. "
            "Negative values mean BOX NOW is faster."
        )

        st.markdown("### STRATEGY BREAKDOWN")

        comparison = pd.DataFrame({
            "Strategy": [
                "BOX NOW",
                "STAY OUT"
            ],
            "Remaining time (s)": [
                simulation["box_time"],
                simulation["stay_time"]
            ],
            "Predicted finish": [
                f"P{simulation['box_position']}",
                f"P{simulation['stay_position']}"
            ],
            "Pit loss (s)": [
                23,
                0
            ]
        })

        st.dataframe(
            comparison,
            hide_index=True,
            width="stretch"
        )

        st.caption(
            f"Simulation based on "
            f"{simulation['drivers_modelled']} drivers "
            "with valid data. Assumes fixed tyre "
            "degradation, a 23-second pit loss, "
            "no further rival stops and no safety cars."
        )

