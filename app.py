from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from api_client import WeatherDataClient


DATA_FILE = Path(__file__).with_name("weather_data.csv")
LIVE_LOCATIONS: dict[str, tuple[float, float]] = {
    "Riga": (56.9496, 24.1052),
    "Liepaja": (56.5047, 21.0108),
    "Daugavpils": (55.8747, 26.5362),
    "Ventspils": (57.3894, 21.5606),
    "Oslo": (59.9139, 10.7522),
    "Rome": (41.9028, 12.4964),
}


class WeatherDataSeries:
    def __init__(self, column_name: str, display_name: str) -> None:
        self.column_name = column_name
        self.display_name = display_name

    def get_values(self, df: pd.DataFrame) -> pd.Series:
        return pd.to_numeric(df[self.column_name], errors="coerce")

    def axis_label(self) -> str:
        return self.display_name

    def line_style(self) -> dict[str, str | float]:
        return {"marker": "o", "linewidth": 2}

    def format_average(self, average: float) -> str:
        return f"{average:.2f}"


class TemperatureSeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Temperature (C)"


class HumiditySeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Humidity (%)"


class WindSpeedSeries(WeatherDataSeries):
    def axis_label(self) -> str:
        return "Wind speed (m/s)"


def find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    normalized = {c.lower().strip(): c for c in df.columns}
    for candidate in candidates:
        key = candidate.lower().strip()
        if key in normalized:
            return normalized[key]
    return None


def prepare_dataframe(csv_path: Path) -> tuple[pd.DataFrame | None, str | None]:
    if not csv_path.exists():
        return None, f"CSV file was not found: {csv_path.name}"

    try:
        # Auto-detect delimiter (comma, tab, semicolon) used by the input file.
        df = pd.read_csv(csv_path, sep=None, engine="python")
    except Exception as exc:
        return None, f"Failed to read CSV: {exc}"

    if df.empty:
        return None, (
            "CSV file is empty. Add weather rows and these columns: "
            "city, temperature, humidity, wind_speed."
        )

    time_col = find_column(df, ["date", "datetime", "timestamp", "time", "datums", "laiks"])
    if time_col is not None:
        df[time_col] = pd.to_datetime(df[time_col], errors="coerce")

    return df, None


def main() -> None:
    st.set_page_config(page_title="Weather Simulator", page_icon="🌤", layout="wide")
    st.title("Weather Simulator")

    source_mode = st.radio("Data source", ["CSV file", "Live Open-Meteo"], horizontal=True)

    if source_mode == "Live Open-Meteo":
        with st.expander("Live data settings", expanded=True):
            location_options = list(LIVE_LOCATIONS.keys()) + ["Custom"]
            selected_location = st.selectbox("Select location", location_options)

            if selected_location == "Custom":
                city_name = st.text_input("Location label", value="Custom location")
                lat_col, lon_col = st.columns(2)
                with lat_col:
                    latitude = st.number_input("Latitude", value=56.9496, format="%.4f")
                with lon_col:
                    longitude = st.number_input("Longitude", value=24.1052, format="%.4f")
            else:
                city_name = selected_location
                latitude, longitude = LIVE_LOCATIONS[selected_location]
                st.caption(f"Coordinates: {latitude:.4f}, {longitude:.4f}")

            if st.button("Fetch live data"):
                live_df, live_error = WeatherDataClient().fetch_weather(latitude=latitude, longitude=longitude)
                if live_error:
                    st.error(live_error)
                    return
                assert live_df is not None
                live_df["city"] = city_name.strip() or "Live location"
                df = live_df
            else:
                st.info("Click 'Fetch live data' to load real-time weather values.")
                return
    else:
        df, error = prepare_dataframe(DATA_FILE)
        if error:
            st.error(error)
            st.info("Create or update weather_data.csv and reload the app.")
            return

    assert df is not None

    city_col = find_column(df, ["city", "pilsēta", "pilseta"])
    temperature_col = find_column(
        df,
        [
            "temperature",
            "temp",
            "temperatura",
            "temperatura_c",
            "temperature_2m (°c)",
            "temperature_2m",
        ],
    )
    humidity_col = find_column(df, ["humidity", "mitrums", "relative_humidity_2m (%)", "relative_humidity_2m"])
    wind_col = find_column(
        df,
        [
            "wind_speed",
            "wind speed",
            "windspeed",
            "veja_atrums",
            "veja atrums",
            "wind_speed_10m (m/s)",
            "wind_speed_10m",
        ],
    )
    time_col = find_column(df, ["date", "datetime", "timestamp", "time", "datums", "laiks"])

    if city_col is None:
        st.error("City column is missing. Expected: city (or pilsēta/pilseta).")
        return

    available_metrics: dict[str, WeatherDataSeries] = {}
    if temperature_col is not None:
        available_metrics["Temperature"] = TemperatureSeries(temperature_col, "Temperature")
    if humidity_col is not None:
        available_metrics["Humidity"] = HumiditySeries(humidity_col, "Humidity")
    if wind_col is not None:
        available_metrics["Wind speed"] = WindSpeedSeries(wind_col, "Wind speed")

    if not available_metrics:
        st.error(
            "No weather metric columns were found. Add at least one: "
            "temperature, humidity, wind_speed."
        )
        return

    cities = sorted(df[city_col].dropna().astype(str).unique())
    if not cities:
        st.error("No city values found in the CSV file.")
        return

    col_left, col_right = st.columns([1, 1])
    with col_left:
        selected_city = st.selectbox("Select city", cities)
    with col_right:
        selected_metric_name = st.selectbox("Select data type", list(available_metrics.keys()))

    selected_series = available_metrics[selected_metric_name]
    metric_col = selected_series.column_name

    filtered = df[df[city_col].astype(str) == selected_city].copy()
    filtered[metric_col] = selected_series.get_values(filtered)
    filtered = filtered.dropna(subset=[metric_col]).copy()

    if filtered.empty:
        st.warning("No valid values for this city and data type.")
        return

    if time_col is not None and time_col in filtered.columns:
        filtered[time_col] = pd.to_datetime(filtered[time_col], errors="coerce")

    if time_col is not None and time_col in filtered.columns and filtered[time_col].notna().any():
        filtered = filtered.sort_values(time_col)
        min_time = filtered[time_col].min()
        max_time = filtered[time_col].max()

        if pd.notna(min_time) and pd.notna(max_time):
            start_dt, end_dt = st.slider(
                "Select period",
                min_value=min_time.to_pydatetime(),
                max_value=max_time.to_pydatetime(),
                value=(min_time.to_pydatetime(), max_time.to_pydatetime()),
                format="YYYY-MM-DD HH:mm",
            )
            filtered = filtered[(filtered[time_col] >= start_dt) & (filtered[time_col] <= end_dt)].copy()

            if filtered.empty:
                st.warning("No data in the selected period.")
                return

    if time_col is not None and filtered[time_col].notna().any():
        filtered = filtered.sort_values(time_col)
        x_values = filtered[time_col]
        x_label = time_col
    else:
        x_values = filtered.index
        x_label = "Record index"

    avg_value = filtered[metric_col].mean()

    st.subheader(f"{selected_metric_name} in {selected_city}")
    st.metric(
        label=f"Average {selected_metric_name}",
        value=selected_series.format_average(float(avg_value)),
    )

    fig, ax = plt.subplots(figsize=(10, 4))
    # Polymorphism: each subclass can customize labels/styles through overridden methods.
    ax.plot(x_values, filtered[metric_col], **selected_series.line_style())
    ax.set_xlabel(x_label)
    ax.set_ylabel(selected_series.axis_label())
    ax.set_title(f"{selected_metric_name} trend for {selected_city}")
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.autofmt_xdate()

    st.pyplot(fig)

    with st.expander("Show filtered data"):
        display_cols = [city_col, metric_col]
        if time_col is not None:
            display_cols = [time_col] + display_cols
        st.dataframe(filtered[display_cols], use_container_width=True)


if __name__ == "__main__":
    main()
