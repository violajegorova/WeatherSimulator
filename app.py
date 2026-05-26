from pathlib import Path

import pandas as pd
import streamlit as st

from api_client import WeatherDataClient
from chart_strategy import create_metric_chart
from models import (
    WeatherDataSeries,
    build_available_metrics,
    compute_average,
    detect_columns,
    filter_by_city_and_metric,
    prepare_dataframe,
)


DATA_FILE = Path(__file__).with_name("weather_data.csv")
LIVE_LOCATIONS: dict[str, tuple[float, float]] = {
    "Riga": (56.9496, 24.1052),
    "Liepaja": (56.5047, 21.0108),
    "Daugavpils": (55.8747, 26.5362),
    "Ventspils": (57.3894, 21.5606),
    "Oslo": (59.9139, 10.7522),
    "Rome": (41.9028, 12.4964),
}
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

    columns = detect_columns(df)
    city_col = columns.city_col
    time_col = columns.time_col

    if city_col is None:
        st.error("City column is missing. Expected: city (or pilsēta/pilseta).")
        return

    available_metrics: dict[str, WeatherDataSeries] = build_available_metrics(columns)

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

    filtered = filter_by_city_and_metric(df, city_col, selected_city, selected_series)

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

    avg_value = compute_average(filtered, selected_series)
    if avg_value is None:
        st.warning("No valid numeric values to calculate average.")
        return

    st.subheader(f"{selected_metric_name} in {selected_city}")
    st.metric(
        label=f"Average {selected_metric_name}",
        value=selected_series.format_average(float(avg_value)),
    )

    fig = create_metric_chart(
        filtered=filtered,
        selected_series=selected_series,
        selected_metric_name=selected_metric_name,
        selected_city=selected_city,
        time_col=time_col,
    )

    st.pyplot(fig)

    with st.expander("Show filtered data"):
        display_cols = [city_col, metric_col]
        if time_col is not None:
            display_cols = [time_col] + display_cols
        st.dataframe(filtered[display_cols], use_container_width=True)


if __name__ == "__main__":
    main()
