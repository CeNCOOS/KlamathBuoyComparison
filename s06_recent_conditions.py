"""Section 6 (experimental): the past 30 days of ocean and river conditions.

Two panels sharing one time axis:

  1. Sea-surface temperature at the Klamath-Yurok Buoy and at the CDIP
     Humboldt Bay North Spit buoy (CDIP 168, NDBC 46244), with the WCOFS
     model's surface temperature at the buoy (the mean of the water cells
     around it, as in section 5: nowcast solid, newest forecast dashed),
     in °F (left) and °C (right).
  2. Water level at Crescent City (NOAA 9419750), predicted and observed, in
     feet above MLLW (left), with Klamath River discharge at the USGS gauge
     near Klamath (11530500) in cubic feet per second (right). Observed water
     levels are verified for the older part of the record and preliminary
     for the newest days; the two are drawn differently.

The tide predictions run 3 days past now; everything else stops at now.

Run:  python s06_recent_conditions.py                # figures/s06_fig1_recent_conditions.png
      python s06_recent_conditions.py --embed embed  # embed/klamath_recent.png, data.json and status.json

The WCOFS line needs the WCOFS conda environment (xarray, zarr, h5py, ...);
without it the figure is drawn without the model. With --embed the model is
required: if anything fails, nothing is written, so the last good plot stays.

--embed is the hourly job behind the embeddable plot (embed/index.html and
deploy/publish_embed.sh). It writes the full data credits and the time of the
update into the image, so the picture stands on its own wherever it is shown,
and the same series as data.json for the interactive version of the page.
"""

import argparse
import json
from io import StringIO
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

import common as c

DAYS_BACK = 30
DAYS_AHEAD = 3  # tide predictions only

CDIP_URL = "https://erddap.cencoos.org/erddap/tabledap/edu_ucsd_cdip_168.csv"
CDIP_NAME = "Humboldt Bay North Spit buoy (CDIP 168)"
USGS_IV_URL = "https://waterservices.usgs.gov/nwis/iv/"

NOW = pd.Timestamp.now("UTC")
T0 = (NOW - pd.Timedelta(days=DAYS_BACK)).floor("h")
T1 = (NOW + pd.Timedelta(days=DAYS_AHEAD)).ceil("h")

EMBED_PNG = "klamath_recent.png"
# Credits for the embeddable plot. Backyard Buoys data are CC BY-NC 4.0; CDIP asks for its
# short-form acknowledgment on figures; NOAA asks that its data not be presented as official.
EMBED_CREDIT = (
    "Klamath-Yurok Backyard Buoy: Yurok Tribe Marine Department and UC Davis Coastal Oceanography Group, "
    "via Backyard Buoys (backyardbuoys.org), CC BY-NC 4.0.\n"
    "Humboldt Bay buoy: data from CDIP, Scripps Institution of Oceanography, via CeNCOOS. "
    "Tides and WCOFS model: NOAA. River: USGS (provisional). Not an official NOAA product."
)

TIDE_PRED = "#9a9a9a"
RIVER = c.AQUA
CDIP = "#ee7fac"
MODEL = c.ORANGE  # as in section 5


# ---------------------------------------------------------------- data ----


def erddap_temperature(url):
    """sea_water_temperature since T0 from an IOOS ERDDAP dataset, UTC index; QC good (1) and suspect (3) kept."""
    v = "sea_water_temperature"
    text = c._get(f"{url}?time,{v},{v}_qc_agg&time%3E={T0:%Y-%m-%dT%H:%M:%SZ}").text
    df = pd.read_csv(StringIO(text), skiprows=[1], parse_dates=["time"]).set_index("time").sort_index()
    return df[v].where(df[f"{v}_qc_agg"].isin([1, 3])).dropna()


def water_level():
    """Observed 6-minute water level (ft above MLLW) at Crescent City since T0, with its quality (v or p)."""
    params = {
        "product": "water_level", "station": c.TIDE_STATION, "datum": "MLLW", "units": "english",
        "time_zone": "gmt", "format": "csv", "application": "klamath_buoy_comparison",
        "begin_date": f"{T0:%Y%m%d %H:%M}", "end_date": f"{NOW:%Y%m%d %H:%M}",
    }
    df = pd.read_csv(StringIO(c._get(c.TIDE_URL, params).text), skipinitialspace=True)
    df.columns = [col.strip() for col in df.columns]
    df["time"] = pd.to_datetime(df["Date Time"]).dt.tz_localize("UTC")
    return df.set_index("time")[["Water Level", "Quality"]].rename(columns={"Water Level": "level", "Quality": "quality"})


def tide_predictions():
    """Predicted 6-minute water level (ft above MLLW) at Crescent City from T0 to T1."""
    params = {
        "product": "predictions", "station": c.TIDE_STATION, "datum": "MLLW", "units": "english",
        "time_zone": "gmt", "format": "csv", "interval": "6", "application": "klamath_buoy_comparison",
        "begin_date": f"{T0:%Y%m%d %H:%M}", "end_date": f"{T1:%Y%m%d %H:%M}",
    }
    df = pd.read_csv(StringIO(c._get(c.TIDE_URL, params).text), skipinitialspace=True)
    df.columns = [col.strip() for col in df.columns]
    return pd.Series(df["Prediction"].values, index=pd.to_datetime(df["Date Time"]).dt.tz_localize("UTC"))


def river_discharge():
    """15-minute Klamath River discharge (cubic feet per second) since T0, UTC index."""
    params = {"sites": c.RIVER_SITE, "parameterCd": "00060", "format": "rdb",
              "startDT": f"{T0:%Y-%m-%dT%H:%MZ}", "endDT": f"{NOW:%Y-%m-%dT%H:%MZ}"}
    lines = [ln for ln in c._get(USGS_IV_URL, params).text.splitlines() if not ln.startswith("#")]
    df = pd.read_csv(StringIO("\n".join([lines[0]] + lines[2:])), sep="\t")
    value = next(col for col in df.columns if col.endswith("_00060"))
    # USGS gives local standard or daylight time with its zone name
    offsets = {"PST": "-08:00", "PDT": "-07:00"}
    times = pd.to_datetime(df["datetime"] + df["tz_cd"].map(offsets), format="%Y-%m-%d %H:%M%z").dt.tz_convert("UTC")
    return pd.Series(pd.to_numeric(df[value], errors="coerce").values, index=times).dropna()


def wcofs_temperature():
    """WCOFS surface temperature at the buoy since T0, from section 5: (series with a kind column, run) or None."""
    try:
        import s05_wcofs_recent as wc
    except ImportError as err:
        print(f"  WCOFS skipped: {err} (run in the WCOFS conda environment to include it)")
        return None
    ds, zarr_run = wc.open_zarr()
    nc_run = wc.latest_complete_run()
    grid = {n: ds[n].values for n in ["lon_rho", "lat_rho", "mask_rho"]}
    _, cells, _ = wc.cells_around_buoy(grid)
    model, run = wc.model_series(ds, zarr_run, nc_run, cells)
    model.index = model.index.tz_localize("UTC")
    return model.loc[T0:], run


def series_json(series, digits, gap_hours=3):
    """{"t": Pacific local times, "v": values} for the interactive plot; a null breaks the line at each gap."""
    s = with_breaks(series, gap_hours)
    times = c.local_naive(s.index).strftime("%Y-%m-%dT%H:%M")
    values = [None if np.isnan(v) else round(float(v), digits) for v in s.values]
    return {"t": list(times), "v": values}


# ---------------------------------------------------------------- plot ----


def with_breaks(series, hours=3):
    """The series with a missing value put in each gap longer than `hours`, so a line plot breaks there."""
    gaps = series.index[1:][np.diff(series.index) > pd.Timedelta(hours=hours)] - pd.Timedelta(minutes=1)
    return series.reindex(series.index.union(gaps))


def plot_line(ax, series, **kw):
    s = with_breaks(series)
    return ax.plot(c.local_naive(s.index), s.values, **kw)[0]


def to_f(v):
    return v * 1.8 + 32


def to_c(v):
    return (v - 32) / 1.8


def main(embed_dir=None):
    c.apply_style()
    print(f"window {T0:%Y-%m-%d %H:%M} to {NOW:%Y-%m-%d %H:%M} UTC (tide predictions to {T1:%Y-%m-%d})")
    klamath = erddap_temperature(c.BUOY_URL)
    cdip = erddap_temperature(CDIP_URL)
    obs = water_level()
    pred = tide_predictions()
    river = river_discharge()
    wcofs = wcofs_temperature()
    if embed_dir and wcofs is None:
        raise SystemExit("--embed needs the WCOFS model; nothing written")
    for name, s in [("Klamath-Yurok Buoy", klamath), (CDIP_NAME, cdip), ("water level, observed", obs.level),
                    ("water level, predicted", pred), ("river discharge", river)]:
        print(f"  {name:42s} {len(s):5d} values, {s.index[0]:%Y-%m-%d %H:%M} to {s.index[-1]:%Y-%m-%d %H:%M} UTC")
    verified = obs[obs.quality == "v"].level
    prelim = obs[obs.quality != "v"].level
    if len(verified):
        print(f"  water level verified to {verified.index[-1]:%Y-%m-%d %H:%M} UTC, preliminary after")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 8.5), sharex=True, gridspec_kw={"hspace": 0.42})
    fig.subplots_adjust(top=0.88)
    now = c.local_naive(pd.DatetimeIndex([NOW]))[0]
    for ax in (ax1, ax2):
        ax.axvspan(now, c.local_naive(pd.DatetimeIndex([T1]))[0], color="#f4f4f4", lw=0, zorder=0)
        ax.axvline(now, color=c.AXIS, lw=1, zorder=1)
    ax1.annotate("now", (now, 1), xycoords=("data", "axes fraction"), xytext=(4, -4),
                 textcoords="offset points", va="top", fontsize=9, color=c.INK_2)

    # Panel 1: temperatures, plotted in °F with a °C scale on the right
    plot_line(ax1, to_f(cdip), color=CDIP, lw=1.3, label=CDIP_NAME, zorder=3)
    plot_line(ax1, to_f(klamath), color=c.BLUE, lw=1.3, label="Klamath-Yurok Buoy", zorder=4)
    if wcofs is not None:
        model, run = wcofs
        nowcast = model[model.kind == "nowcast"].value
        forecast = pd.concat([nowcast.iloc[-1:], model[model.kind == "forecast"].value])
        print(f"  WCOFS: {len(nowcast)} nowcast and {len(forecast) - 1} forecast values, forecast from the "
              f"{run:%Y-%m-%d %H} UTC run")
        ax1.plot(c.local_naive(nowcast.index), to_f(nowcast.values), color=MODEL, lw=1.8,
                 label="WCOFS model at the Klamath buoy", zorder=5)
        ax1.plot(c.local_naive(forecast.index), to_f(forecast.values), color=MODEL, lw=1.8, ls=(0, (4, 2.5)),
                 label=f"WCOFS forecast ({run:%b %-d} run)", zorder=5)
    ax1.set_ylabel("Sea-surface temperature (°F)")
    right = ax1.secondary_yaxis("right", functions=(to_c, to_f))
    right.set_ylabel("°C")
    right.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", bbox_to_anchor=(0, -0.03), ncols=4)  # in the gap below the panel
    c.titled(ax1, "Sea-surface temperature",
             "Klamath-Yurok Buoy (2 km off the Klamath River mouth) and the CDIP wave buoy off Humboldt Bay "
             "(75 km south), QC good and suspect values.\n"
             "WCOFS: mean of the 4 model water cells around the Klamath buoy, every 3 hours.")

    # Panel 2: water level (left) and river discharge (right)
    ax2.plot(c.local_naive(pred.index), pred.values, color=TIDE_PRED, lw=1.0, label="Predicted tide", zorder=2)
    if len(verified):
        plot_line(ax2, verified, color=c.INK, lw=1.0, label="Observed, verified", zorder=3)
    if len(prelim):
        plot_line(ax2, prelim, color=c.INK, lw=1.0, alpha=0.55, ls=(0, (3, 1.5)), label="Observed, preliminary",
                  zorder=3)
    ax2.set_ylabel("Water level (ft above MLLW)")
    ax2.grid(axis="y", visible=False)
    ax2.grid(axis="x")

    axr = ax2.twinx()
    axr.spines["right"].set_visible(True)
    axr.spines["right"].set_color(RIVER)
    axr.plot(c.local_naive(river.index), river.values, color=RIVER, lw=2.0, label="Klamath River discharge", zorder=4)
    axr.set_ylim(0, river.max() * 1.1)
    axr.set_ylabel("River discharge (cubic feet per second)", color=RIVER)
    axr.tick_params(axis="y", colors=RIVER)
    axr.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    axr.grid(False)
    lines = ax2.get_legend_handles_labels()[0] + axr.get_legend_handles_labels()[0]
    ax2.legend(lines, [h.get_label() for h in lines], loc="upper left", ncols=4)
    ax2.set_ylim(top=ax2.get_ylim()[1] + 2)  # room for the legend above the high tides
    c.titled(ax2, f"Water level at {c.TIDE_STATION_NAME} and Klamath River discharge",
             f"NOAA tide station {c.TIDE_STATION} (24 km north of the river mouth). "
             f"USGS gauge {c.RIVER_SITE}, Klamath River near Klamath (provisional data).")

    ax2.set_xlim(c.local_naive(pd.DatetimeIndex([T0]))[0], c.local_naive(pd.DatetimeIndex([T1]))[0])
    ax2.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 8, 15, 22]))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax2.xaxis.set_minor_locator(mdates.DayLocator())
    ax2.set_xlabel("Pacific local time")
    fig.suptitle(f"Experimental: the past {DAYS_BACK} days off the Klamath River", x=0.125, ha="left",
                 fontsize=14, fontweight="bold")
    if not embed_dir:
        fig.text(0.9, 0.035, "Data: Backyard Buoys, CDIP via CeNCOOS, NOAA CO-OPS, USGS.", fontsize=8,
                 color=c.INK_2, ha="right")
        c.save(fig, "s06_fig1_recent_conditions.png")
        return

    updated = NOW.tz_convert(c.LOCAL_TZ)
    fig.text(0.125, 0.045, EMBED_CREDIT, fontsize=7.5, color=c.INK_2, va="top", linespacing=1.4)
    fig.text(0.9, 0.935, f"Updated {updated:%b %-d, %Y, %-I:%M %p} {updated:%Z}", fontsize=9, color=c.INK_2,
             ha="right", va="bottom")
    out = Path(embed_dir)
    out.mkdir(parents=True, exist_ok=True)
    # Write to temporary names and rename at the end, so a web server never serves half a file.
    fig.savefig(out / f".{EMBED_PNG}.tmp", format="png", dpi=150)
    plt.close(fig)
    model, run = wcofs
    status = {
        "updated_utc": f"{NOW:%Y-%m-%dT%H:%M:%SZ}",
        "window_start_utc": f"{T0:%Y-%m-%dT%H:%M:%SZ}",
        "wcofs_run_utc": f"{run:%Y-%m-%dT%H:%M:%SZ}",
        "latest": {
            "klamath_buoy_c": {"time_utc": f"{klamath.index[-1]:%Y-%m-%dT%H:%M:%SZ}", "value": round(float(klamath.iloc[-1]), 2)},
            "cdip_168_c": {"time_utc": f"{cdip.index[-1]:%Y-%m-%dT%H:%M:%SZ}", "value": round(float(cdip.iloc[-1]), 2)},
            "river_cfs": {"time_utc": f"{river.index[-1]:%Y-%m-%dT%H:%M:%SZ}", "value": round(float(river.iloc[-1]))},
        },
    }
    (out / ".status.json.tmp").write_text(json.dumps(status, indent=2) + "\n")

    # The interactive page draws from this. Times are Pacific local time, so every reader sees the same clock.
    nowcast = model[model.kind == "nowcast"].value
    forecast = pd.concat([nowcast.iloc[-1:], model[model.kind == "forecast"].value])
    local = lambda t: f"{c.local_naive(pd.DatetimeIndex([t]))[0]:%Y-%m-%dT%H:%M}"
    data = {
        "updated_utc": status["updated_utc"],
        "start": local(T0), "now": local(NOW), "end": local(T1),
        "wcofs_run": f"{run:%b %-d}",
        "series": {
            "klamath_c": series_json(klamath, 2),
            "cdip_c": series_json(cdip, 2),
            "wcofs_nowcast_c": series_json(nowcast, 2, gap_hours=6),
            "wcofs_forecast_c": series_json(forecast, 2, gap_hours=6),
            "tide_predicted_ft": series_json(pred, 2),
            "water_level_verified_ft": series_json(verified, 2),
            "water_level_preliminary_ft": series_json(prelim, 2),
            "river_cfs": series_json(river, 0),
        },
    }
    (out / ".data.json.tmp").write_text(json.dumps(data, separators=(",", ":")))

    (out / f".{EMBED_PNG}.tmp").replace(out / EMBED_PNG)
    (out / ".data.json.tmp").replace(out / "data.json")
    (out / ".status.json.tmp").replace(out / "status.json")
    print(f"  wrote {out / EMBED_PNG}, {out / 'data.json'} and {out / 'status.json'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--embed", metavar="DIR", help="write the embeddable plot and status.json to DIR")
    main(parser.parse_args().embed)
