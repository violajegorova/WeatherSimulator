import matplotlib.pyplot as plt
import pandas as pd

from models import WeatherDataSeries


def resolve_x_axis(filtered: pd.DataFrame, time_col: str | None) -> tuple[pd.Series | pd.Index, str, pd.DataFrame]:
    if time_col is not None and time_col in filtered.columns and filtered[time_col].notna().any():
        sorted_df = filtered.sort_values(time_col)
        return sorted_df[time_col], time_col, sorted_df

    return filtered.index, "Record index", filtered


class ChartStrategy:
    def render(
        self,
        filtered: pd.DataFrame,
        selected_series: WeatherDataSeries,
        selected_metric_name: str,
        selected_city: str,
        time_col: str | None,
    ):
        raise NotImplementedError


class DefaultChartStrategy(ChartStrategy):
    def render(
        self,
        filtered: pd.DataFrame,
        selected_series: WeatherDataSeries,
        selected_metric_name: str,
        selected_city: str,
        time_col: str | None,
    ):
        x_values, x_label, chart_df = resolve_x_axis(filtered, time_col)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(x_values, chart_df[selected_series.column_name], **selected_series.line_style())
        ax.set_xlabel(x_label)
        ax.set_ylabel(selected_series.axis_label())
        ax.set_title(f"{selected_metric_name} trend for {selected_city}")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return fig


class TemperatureChartStrategy(ChartStrategy):
    def render(
        self,
        filtered: pd.DataFrame,
        selected_series: WeatherDataSeries,
        selected_metric_name: str,
        selected_city: str,
        time_col: str | None,
    ):
        x_values, x_label, chart_df = resolve_x_axis(filtered, time_col)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(x_values, chart_df[selected_series.column_name], color="#d9480f", **selected_series.line_style())
        ax.set_xlabel(x_label)
        ax.set_ylabel(selected_series.axis_label())
        ax.set_title(f"{selected_metric_name} trend for {selected_city}")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return fig


class HumidityChartStrategy(ChartStrategy):
    def render(
        self,
        filtered: pd.DataFrame,
        selected_series: WeatherDataSeries,
        selected_metric_name: str,
        selected_city: str,
        time_col: str | None,
    ):
        x_values, x_label, chart_df = resolve_x_axis(filtered, time_col)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(
            x_values,
            chart_df[selected_series.column_name],
            color="#1c7ed6",
            linestyle="--",
            **selected_series.line_style(),
        )
        ax.set_xlabel(x_label)
        ax.set_ylabel(selected_series.axis_label())
        ax.set_title(f"{selected_metric_name} trend for {selected_city}")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return fig


class WindChartStrategy(ChartStrategy):
    def render(
        self,
        filtered: pd.DataFrame,
        selected_series: WeatherDataSeries,
        selected_metric_name: str,
        selected_city: str,
        time_col: str | None,
    ):
        x_values, x_label, chart_df = resolve_x_axis(filtered, time_col)
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(x_values, chart_df[selected_series.column_name], color="#2b8a3e", **selected_series.line_style())
        ax.scatter(x_values, chart_df[selected_series.column_name], s=20, color="#2b8a3e")
        ax.set_xlabel(x_label)
        ax.set_ylabel(selected_series.axis_label())
        ax.set_title(f"{selected_metric_name} trend for {selected_city}")
        ax.grid(True, linestyle="--", alpha=0.4)
        fig.autofmt_xdate()
        return fig


def get_chart_strategy(selected_metric_name: str) -> ChartStrategy:
    normalized = selected_metric_name.strip().lower()
    if normalized == "temperature":
        return TemperatureChartStrategy()
    if normalized == "humidity":
        return HumidityChartStrategy()
    if normalized == "wind speed":
        return WindChartStrategy()
    return DefaultChartStrategy()


def create_metric_chart(
    filtered: pd.DataFrame,
    selected_series: WeatherDataSeries,
    selected_metric_name: str,
    selected_city: str,
    time_col: str | None,
):
    strategy = get_chart_strategy(selected_metric_name)
    return strategy.render(
        filtered=filtered,
        selected_series=selected_series,
        selected_metric_name=selected_metric_name,
        selected_city=selected_city,
        time_col=time_col,
    )
