import pandas as pd

from climate_domino.analysis.pakistan import build_seasonal_rainfall_panel, extract_drought_events


def test_seasonal_panel_uses_configured_preceding_enso_windows():
    dates = pd.date_range("2000-01-01", "2002-12-01", freq="MS")
    monthly = pd.DataFrame({"date": dates, "roni": 0.7, "enso_phase": "El_Nino"})
    rainfall = pd.DataFrame({"date": dates, "region": "Pakistan", "rain_anom_mm": 2.0, "spi_3": -0.2})
    panel = build_seasonal_rainfall_panel(
        rainfall, monthly, ["Pakistan"],
        {"Kharif": [6, 7, 8, 9], "Rabi": [12, 1, 2, 3]},
        {"Kharif": [2, 3, 4, 5], "Rabi": [6, 7, 8, 9]},
    )
    kharif = panel.loc[panel.season.eq("Kharif")]
    rabi = panel.loc[panel.season.eq("Rabi")]
    assert not panel.duplicated(["region", "season", "season_year"]).any()
    assert (kharif.season_rain_anom_mm == 8.0).all()
    assert (rabi.season_rain_anom_mm == 8.0).all()
    assert kharif.preceding_enso_phase.eq("El_Nino").all()


def test_drought_events_break_across_missing_months_and_flag_history():
    dates = pd.date_range("1998-01-01", "1998-05-01", freq="MS")
    rainfall = pd.DataFrame({
        "date": dates,
        "region": "Pakistan",
        "spi_3": [-1.2, -1.4, float("nan"), -1.1, -0.4],
        "rain_anom_mm": [-4.0, -5.0, float("nan"), -3.0, 0.0],
    })
    monthly = pd.DataFrame({"date": dates, "roni": 0.6, "enso_phase": "El_Nino"})
    events = extract_drought_events(rainfall, monthly, ["Pakistan"], -1.0, (1998, 2002))
    assert len(events) == 2
    assert events.duration_months.tolist() == [2, 1]
    assert events.historical_1998_2002.all()
    assert events.start_date.tolist() == ["1998-01-01", "1998-04-01"]
