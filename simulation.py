import pandas as pd
import plotly.graph_objects as go


def simulate_strategy(table, driver, lap):

    remaining = 53 - lap

    data = table.copy()

    for column in ["GAP", "PACE", "AGE", "POS"]:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    data = data.dropna(
        subset=["PACE", "GAP", "AGE"]
    )

    selected = data[data["DRIVER"] == driver]

    if selected.empty or remaining <= 0:
        return None

    selected = selected.iloc[0]

    pit_loss = 23.0

    degradation = {
        "HARD": 0.035,
        "MEDIUM": 0.055,
        "SOFT": 0.085
    }

    def get_deg(tyre):
        return degradation.get(tyre, 0.05)

    pace = selected["PACE"]
    age = selected["AGE"]
    gap = selected["GAP"]

    deg = get_deg(selected["TYRE"])

    fresh_pace = pace - min(age * deg, 2.0)

    stay_times = [0.0]
    box_times = [0.0]
    lap_numbers = [lap]

    stay_total = 0.0
    box_total = pit_loss

    for i in range(1, remaining + 1):

        stay_total += pace + deg * i

        box_total += fresh_pace + deg * (i - 1)

        stay_times.append(round(stay_total, 3))
        box_times.append(round(box_total, 3))

        lap_numbers.append(lap + i)

    rivals = []

    for _, rival in data.iterrows():

        if rival["DRIVER"] == driver:
            continue

        rival_deg = get_deg(rival["TYRE"])

        rival_time = (
            rival["GAP"]
            + rival["PACE"] * remaining
            + rival_deg * remaining
            * (remaining + 1) / 2
        )

        rivals.append(rival_time)

    stay_position = 1 + sum(
        t < gap + stay_total for t in rivals
    )

    box_position = 1 + sum(
        t < gap + box_total for t in rivals
    )

    difference = box_total - stay_total

    best = (
        "STAY OUT"
        if difference >= 0
        else "BOX NOW"
    )

    return {
        "stay_time": round(stay_total, 2),
        "box_time": round(box_total, 2),
        "stay_position": int(stay_position),
        "box_position": int(box_position),
        "difference": round(abs(difference), 2),
        "best": best,
        "laps": lap_numbers,
        "stay_times": stay_times,
        "box_times": box_times,
        "pit_loss": pit_loss,
        "drivers_modelled": len(data)
    }


def strategy_chart(result):

    relative = [
        round(box - stay, 2)
        for box, stay in zip(
            result["box_times"],
            result["stay_times"]
        )
    ]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=result["laps"],
        y=[0] * len(relative),
        mode="lines",
        name="STAY OUT",
        line=dict(
            color="#00E6A0",
            width=4
        )
    ))

    fig.add_trace(go.Scatter(
        x=result["laps"],
        y=relative,
        mode="lines+markers",
        name="BOX NOW",
        line=dict(
            color="#FF3045",
            width=4
        ),
        marker=dict(size=6)
    ))

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#10141D",
        plot_bgcolor="#10141D",
        height=400,
        title="STRATEGY TIME COMPARISON",
        xaxis_title="Race Lap",
        yaxis_title="Time lost vs Stay Out (s)",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            y=1.12
        ),
        margin=dict(
            l=40,
            r=30,
            t=90,
            b=50
        )
    )

    return fig