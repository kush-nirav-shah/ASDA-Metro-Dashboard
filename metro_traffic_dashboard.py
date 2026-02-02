import marimo

__generated_with = "0.10.14"
app = marimo.App(width="medium")

# ======================================================
# Imports
# ======================================================
@app.cell
def __():
    import marimo as mo
    return mo,


@app.cell
def __():
    import pandas as pd
    import numpy as np
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    import plotly.io as pio
    return pd, np, px, go, make_subplots, pio


# ======================================================
# GLOBAL FONT THEME (PLOTLY)
# ======================================================
@app.cell
def __(pio):
    pio.templates["dashboard_font"] = pio.templates["plotly_white"]
    pio.templates["dashboard_font"].layout.font.size = 16
    pio.templates["dashboard_font"].layout.title.font.size = 22
    pio.templates["dashboard_font"].layout.legend.font.size = 14
    pio.templates.default = "dashboard_font"
    return


# ======================================================
# GLOBAL FONT STYLING (MARIMO UI)
# ======================================================
@app.cell
def __(mo):
    mo.md(
        """
        <style>
        h1 { font-size: 2.4rem; }
        h2 { font-size: 1.9rem; margin-top: 1.4rem; }
        p  { font-size: 1.15rem; }
        label { font-size: 1.05rem; }
        </style>
        """
    )
    return


# ======================================================
# USER-FRIENDLY LABELS (CENTRAL MAP)
# ======================================================
@app.cell
def __():
    LABELS = {
        "traffic_volume": "Traffic Volume (vehicles/hour)",
        "temp_c": "Temperature (°C)",
        "hour": "Hour of Day",
        "day_name": "Day of Week",
        "month_name": "Month",
        "year": "Year",
        "weather_type": "Weather Condition",
        "type": "Day Type",
    }
    return LABELS,


# ======================================================
# Data Loading & Processing
# ======================================================
@app.cell
def __(pd):
    df = pd.read_csv("metro_traffic_clean.csv")

    df["date_time"] = pd.to_datetime(df["date_time"], format="%d-%m-%Y %H:%M")
    df["year"] = df["date_time"].dt.year

    weather_cols = [c for c in df.columns if c.startswith("weather_")]
    df["weather_type"] = df[weather_cols].idxmax(axis=1).str.replace("weather_", "")

    day_map = {
        0: "Monday", 1: "Tuesday", 2: "Wednesday",
        3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"
    }
    df["day_name"] = df["day_of_week"].map(day_map)

    month_map = {
        1: "January", 2: "February", 3: "March", 4: "April",
        5: "May", 6: "June", 7: "July", 8: "August",
        9: "September", 10: "October", 11: "November", 12: "December"
    }
    df["month_name"] = df["month"].map(month_map)

    return df,


# ======================================================
# Header
# ======================================================
@app.cell
def __(mo):
    mo.md("""
    # 🚦 Metro Traffic Analytics Dashboard  
    **Interactive analysis of traffic patterns, weather impact, and temporal trends**
    """)
    return


# ======================================================
# Filters
# ======================================================
@app.cell
def __(df, mo):
    mo.md("## 🔍 Filters")

    year_filter = mo.ui.multiselect(
        options={str(y): str(y) for y in sorted(df["year"].unique())},
        value=[str(y) for y in sorted(df["year"].unique())],
        label="Year(s)"
    )

    month_filter = mo.ui.multiselect(
        options={str(m): m for m in sorted(df["month"].unique())},
        value=[str(m) for m in sorted(df["month"].unique())],
        label="Month(s)"
    )

    weather_filter = mo.ui.multiselect(
        options={w: w for w in sorted(df["weather_type"].unique())},
        value=list(sorted(df["weather_type"].unique())),
        label="Weather Condition"
    )

    focus_day = mo.ui.dropdown(
        options=["All"] + sorted(df["day_name"].unique()),
        value="All",
        label="Focus Day (Global Filter)"
    )

    hour_slider = mo.ui.range_slider(
        start=0, stop=23, value=[0, 23], label="Hour Range"
    )

    return year_filter, month_filter, weather_filter, focus_day, hour_slider


@app.cell
def __(mo, year_filter, month_filter, weather_filter, focus_day, hour_slider):
    mo.hstack(
        [
            mo.vstack([year_filter, month_filter]),
            mo.vstack([weather_filter, focus_day]),
            hour_slider
        ],
        justify="space-around"
    )
    return


# ======================================================
# Filtering Logic
# ======================================================
@app.cell
def __(df, year_filter, month_filter, weather_filter, focus_day, hour_slider):
    filtered_df = df.copy()

    filtered_df = filtered_df[
        filtered_df["year"].isin(map(int, year_filter.value))
    ]

    filtered_df = filtered_df[
        filtered_df["month"].isin(map(int, month_filter.value))
    ]

    filtered_df = filtered_df[
        filtered_df["weather_type"].isin(weather_filter.value)
    ]

    start, end = hour_slider.value
    filtered_df = filtered_df[
        (filtered_df["hour"] >= start) &
        (filtered_df["hour"] <= end)
    ]

    filtered_df = filtered_df[
        (filtered_df["temp_c"] >= -20) &
        (filtered_df["temp_c"] <= 50)
    ]

    if focus_day.value != "All":
        filtered_df = filtered_df[
            filtered_df["day_name"] == focus_day.value
        ]

    return filtered_df,


# ======================================================
# KPIs
# ======================================================
@app.cell
def __(filtered_df, mo):
    mo.md("## 📊 Key Performance Indicators")

    mo.hstack(
        [
            mo.stat(f"{len(filtered_df):,}", "Records"),
            mo.stat(f"{filtered_df['traffic_volume'].mean():,.0f}", "Avg Traffic Volume"),
            mo.stat(f"{filtered_df['traffic_volume'].max():,.0f}", "Peak Traffic"),
            mo.stat(f"{filtered_df['temp_c'].mean():.1f} °C", "Avg Temperature"),
            mo.stat(
                f"{filtered_df[filtered_df['is_weekend']==0]['traffic_volume'].mean():,.0f}",
                "Weekday Avg Traffic"
            ),
            mo.stat(
                f"{filtered_df[filtered_df['is_weekend']==1]['traffic_volume'].mean():,.0f}",
                "Weekend Avg Traffic"
            ),
        ],
        justify="space-around"
    )
    return


# ======================================================
# VISUALIZATIONS
# ======================================================

@app.cell
def __(filtered_df, mo, px, LABELS):
    mo.md("## ⏰ Hourly Traffic Pattern")

    hourly = filtered_df.groupby("hour")["traffic_volume"].mean().reset_index()

    _fig = px.line(
        hourly,
        x="hour",
        y="traffic_volume",
        labels={
            "hour": LABELS["hour"],
            "traffic_volume": LABELS["traffic_volume"],
        },
        markers=True
    )
    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, go, make_subplots, LABELS):
    mo.md("## 📅 Weekly Traffic Analysis")

    days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    _fig = make_subplots(1, 2, subplot_titles=["Average Traffic", "Traffic Distribution"])

    avg = filtered_df.groupby("day_name")["traffic_volume"].mean().reindex(days)
    _fig.add_bar(x=avg.index, y=avg.values, row=1, col=1)

    for d in days:
        if d in filtered_df["day_name"].values:
            _fig.add_box(
                y=filtered_df[filtered_df["day_name"] == d]["traffic_volume"],
                name=d[:3],
                row=1, col=2
            )

    _fig.update_xaxes(title_text=LABELS["day_name"], row=1, col=1)
    _fig.update_yaxes(title_text=LABELS["traffic_volume"], row=1, col=1)

    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, px, LABELS):
    mo.md("## 📈 Monthly Traffic Trends")

    monthly = filtered_df.groupby(
        ["year", "month_name"]
    )["traffic_volume"].mean().reset_index()

    _fig = px.bar(
        monthly,
        x="month_name",
        y="traffic_volume",
        color="year",
        labels={
            "month_name": LABELS["month_name"],
            "traffic_volume": LABELS["traffic_volume"],
            "year": LABELS["year"],
        },
        barmode="group"
    )
    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, go, make_subplots, LABELS):
    mo.md("## 🌤️ Weather Impact on Traffic")

    stats = filtered_df.groupby("weather_type")["traffic_volume"].agg(["mean", "count"])

    _fig = make_subplots(1, 2, specs=[[{"type": "bar"}, {"type": "pie"}]])
    _fig.add_bar(x=stats.index, y=stats["mean"], row=1, col=1)
    _fig.add_pie(labels=stats.index, values=stats["count"], row=1, col=2)

    _fig.update_xaxes(title_text=LABELS["weather_type"], row=1, col=1)
    _fig.update_yaxes(title_text=LABELS["traffic_volume"], row=1, col=1)

    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, px, LABELS):
    mo.md("## 🌡️ Temperature vs Traffic Volume")

    _fig = px.scatter(
        filtered_df.sample(min(5000, len(filtered_df))),
        x="temp_c",
        y="traffic_volume",
        color="weather_type",
        labels={
            "temp_c": LABELS["temp_c"],
            "traffic_volume": LABELS["traffic_volume"],
            "weather_type": LABELS["weather_type"],
        },
        trendline="lowess",
        opacity=0.6
    )
    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, go, LABELS):
    mo.md("## 🔥 Traffic Heatmap")

    pivot = filtered_df.pivot_table(
        values="traffic_volume",
        index="hour",
        columns="day_name",
        aggfunc="mean"
    )

    _fig = go.Figure(
        data=go.Heatmap(
            z=pivot.values,
            x=pivot.columns,
            y=pivot.index,
            colorbar=dict(title=LABELS["traffic_volume"])
        )
    )

    _fig.update_layout(
        xaxis_title=LABELS["day_name"],
        yaxis_title=LABELS["hour"]
    )

    mo.ui.plotly(_fig)
    return


@app.cell
def __(filtered_df, mo, px, LABELS):
    mo.md("## 🆚 Weekend vs Weekday Traffic Pattern")

    comp = filtered_df.groupby(
        ["hour", "is_weekend"]
    )["traffic_volume"].mean().reset_index()

    comp["type"] = comp["is_weekend"].map({0: "Weekday", 1: "Weekend"})

    _fig = px.line(
        comp,
        x="hour",
        y="traffic_volume",
        color="type",
        labels={
            "hour": LABELS["hour"],
            "traffic_volume": LABELS["traffic_volume"],
            "type": LABELS["type"],
        },
        markers=True
    )
    mo.ui.plotly(_fig)
    return


# ======================================================
# TABLE + STATS
# ======================================================
@app.cell
def __(filtered_df, mo):
    mo.md("## 📋 Detailed Data Table")
    mo.ui.table(
        filtered_df.sort_values("date_time", ascending=False).head(1000),
        page_size=20
    )
    return


@app.cell
def __(filtered_df, mo):
    mo.md("## 📊 Summary Statistics")
    mo.ui.table(
        filtered_df[["traffic_volume", "temp_c", "clouds_all"]]
        .describe()
        .round(2)
    )
    return


# ======================================================
# Run
# ======================================================
if __name__ == "__main__":
    app.run()
