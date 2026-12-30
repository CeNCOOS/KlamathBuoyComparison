"""Shared data loading and plot styling for the Klamath Yurok Backyard Buoy comparisons.

Downloads are cached as CSV in data/. A cached file is reused while it covers
the dates asked for; pass refresh=True (or delete the file) to download again.
"""

import time
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIGURES = ROOT / "figures"

LOCAL_TZ = "America/Los_Angeles"

# Klamath Yurok Backyard Buoy (Sofar Spotter, moored at 41.540 N, 124.104 W)
BUOY_URL = "https://erddap.backyardbuoys.org/erddap/tabledap/backyardbuoys_klamath.csv"
BUOY_LAT, BUOY_LON = 41.5398, -124.1041
# ERDDAP variable name -> short name used in this project
BUOY_VARS = {
    "sea_water_temperature": "sst",
    "sea_surface_wave_significant_height": "hs",
    "sea_surface_wave_mean_period": "tm",
    "sea_surface_wave_period_at_variance_spectral_density_maximum": "tp",
    "sea_surface_wave_from_direction": "dm",
    "sea_surface_wave_from_direction_at_variance_spectral_density_maximum": "dp",
}

# Nearest NOAA harmonic tide-prediction station: Crescent City, 24 km north.
TIDE_STATION = "9419750"
TIDE_STATION_NAME = "Crescent City"
TIDE_URL = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"

# CDIP MOP wave model: nearest alongshore point, 15 m deep, 0.7 km inshore of the buoy.
MOP_SITE = "DN045"
MOP_URL = "https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/model/MOP_alongshore/{site}_nowcast.nc"

# Nearest offshore wave buoy: NDBC 46027 St Georges, 41 km northwest, via ERDDAP.
NDBC_STATION = "46027"
NDBC_NAME = "NDBC 46027 St Georges"
NDBC_URL = "https://coastwatch.pfeg.noaa.gov/erddap/tabledap/cwwcNDBCMet.csv"

# USGS gauge: Klamath River near Klamath, CA (daily discharge and temperature).
RIVER_SITE = "11530500"
RIVER_URL = "https://waterservices.usgs.gov/nwis/dv/"

# Satellite water clarity: VIIRS Kd490, 750 m, one early-afternoon pass a day from each
# of two satellites. The NIR-SWIR version is the one meant for turbid coastal water.
KD490_URL = "https://coastwatch.noaa.gov/erddap/griddap/{dataset}.nc"
KD490_DATASETS = {
    "NOAA-20": "noaacwN20VIIRSkd490NSWUSDaily",
    "NOAA-21": "noaacwN21VIIRSkd490NSWUSDaily",
}
KD490_BOX = (-124.40, -124.03, 41.38, 41.72)  # west, east, south, north

# Where everything is: key -> (label, what it provides, latitude, longitude)
SITES = {
    "buoy": ("Klamath-Yurok Buoy", "temperature and waves", BUOY_LAT, BUOY_LON),
    "mop": (f"MOP model point {MOP_SITE}", "modelled waves", 41.54029, -124.09578),
    "ndbc": (NDBC_NAME, "offshore waves", 41.840, -124.382),
    "tide": (f"{TIDE_STATION_NAME} tide station", "predicted tide", 41.74561, -124.18439),
    "river": (f"USGS gauge {RIVER_SITE}", "river flow and temperature", 41.51093, -123.97948),
    # Not an instrument: the satellite pixel used as "coast away from the river" in section 3.
    "south": ("Kd490 comparison point", "satellite only", 41.46, -124.085),
}

# Colors (categorical slots, checked for colorblind separation)
BLUE = "#257de0"  # buoy temperature, everywhere
ORANGE = "#f47230"
AQUA = "#00b894"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"


def apply_style():
    """One look for every figure: thin lines, light grid, no box."""
    mpl.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "font.family": "sans-serif",
            "font.size": 10,
            "text.color": INK,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 10,
            "axes.labelcolor": INK_2,
            "axes.edgecolor": AXIS,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "lines.linewidth": 1.6,
            "legend.frameon": False,
            "legend.fontsize": 9,
        }
    )


def local_naive(index):
    """Pacific local time without the timezone, for plotting."""
    return index.tz_convert(LOCAL_TZ).tz_localize(None)


def month_label(month):
    return pd.Period(month).strftime("%B %Y")


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 8, 15, 22, 29]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.xaxis.set_minor_locator(mdates.DayLocator())
    ax.set_xlabel("Pacific local time")


def zero_line(ax):
    ax.axhline(0, color=AXIS, lw=1.0, zorder=1)


def titled(ax, title, subtitle):
    """Bold panel title with a grey subtitle underneath, both above the plot."""
    lines = subtitle.count("\n") + 1
    ax.set_title(title, pad=8 + 12 * lines)
    ax.annotate(
        subtitle,
        xy=(0, 1),
        xycoords="axes fraction",
        xytext=(0, 5),
        textcoords="offset points",
        va="bottom",
        color=INK_2,
        fontsize=9,
    )


def signed(x, digits=2):
    return f"{x:+.{digits}f}".replace("-", "\u2212")


def save(fig, name):
    path = FIGURES / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  wrote {path.relative_to(ROOT)}")


def month_window(month):
    start = pd.Timestamp(f"{month}-01", tz=LOCAL_TZ)
    return start, start + pd.offsets.MonthBegin(1)


def _get(url, params=None, tries=4, timeout=120):
    """GET with a few retries; the data servers time out now and then."""
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def to_hours(index):
    """A DatetimeIndex as hours since 1970, for interpolation and time differences."""
    return index.as_unit("ns").asi8 / 3.6e12


def _read_buoy(refresh=False):
    """The buoy file with short column names; values failing QC set to missing.

    Keeps QC "good" (1) and "suspect" (3) values. The suspect flags come from
    the spike, rate-of-change and flat-line tests, and the temperature spikes
    are the sharp warm pulses section 1 is about, so they stay in. Failed (4)
    and missing (9) values are dropped.
    """
    path = DATA / "buoy_klamath.csv"
    if refresh or not path.exists():
        names = list(BUOY_VARS) + [f"{v}_qc_agg" for v in BUOY_VARS]
        path.write_text(_get(f"{BUOY_URL}?time,{','.join(names)}").text)
    raw = pd.read_csv(path, skiprows=[1], parse_dates=["time"]).set_index("time")
    raw = raw.sort_index()
    out = pd.DataFrame(index=raw.index)
    for long_name, short in BUOY_VARS.items():
        out[short] = raw[long_name].where(raw[f"{long_name}_qc_agg"].isin([1, 3]))
        out[f"{short}_qc"] = raw[f"{long_name}_qc_agg"]
    return out


def load_buoy(refresh=False):
    """Hourly buoy temperature (deg C) and its QC flag, indexed by UTC time."""
    df = _read_buoy(refresh).rename(columns={"sst_qc": "qc"})
    return df[["sst", "qc"]].dropna(subset=["sst"])


def load_buoy_waves(refresh=False):
    """Buoy waves, UTC index: height hs (m), mean and peak period tm, tp (s),
    mean and peak direction dm, dp (degrees the waves come from)."""
    df = _read_buoy(refresh)
    return df[["hs", "tm", "tp", "dm", "dp"]].dropna(how="all")


def _covers(path, start, end):
    """True if the cached CSV at path spans start..end (both UTC days)."""
    if not path.exists():
        return False
    index = pd.read_csv(path, usecols=["time"], parse_dates=["time"])["time"]
    return index.min() <= start and index.max() >= end


def _utc_day(t):
    t = pd.Timestamp(t)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return t.floor("D")


def _fetch_tides(start, end, interval):
    params = {
        "product": "predictions",
        "station": TIDE_STATION,
        "datum": "MLLW",
        "time_zone": "gmt",
        "units": "metric",
        "interval": interval,
        "format": "csv",
        "begin_date": start.strftime("%Y%m%d"),
        "end_date": end.strftime("%Y%m%d"),
    }
    r = _get(TIDE_URL, params)
    df = pd.read_csv(StringIO(r.text), skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]
    if "Date Time" not in df.columns:
        raise RuntimeError(f"Unexpected NOAA response: {r.text[:200]}")
    df["time"] = pd.to_datetime(df["Date Time"], utc=True)
    return df.drop(columns="Date Time").set_index("time")


def load_tides(start, end, refresh=False):
    """NOAA predicted tide height (m above MLLW) every 6 minutes, UTC index."""
    start, end = _utc_day(start), _utc_day(end)
    path = DATA / f"tide_{TIDE_STATION}.csv"
    if refresh or not _covers(path, start, end):
        # The API limits 6-minute requests, so ask for one month at a time.
        chunks = []
        for month_start in pd.date_range(start.replace(day=1), end, freq="MS"):
            month_end = month_start + pd.offsets.MonthEnd(0)
            chunks.append(_fetch_tides(max(start, month_start), min(end, month_end), "6"))
        pd.concat(chunks).to_csv(path)
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    return df["Prediction"].rename("tide")


def load_high_low(start, end, refresh=False):
    """NOAA predicted high and low waters: height (m, MLLW) and type "H"/"L"."""
    start, end = _utc_day(start), _utc_day(end)
    path = DATA / f"hilo_{TIDE_STATION}.csv"
    if refresh or not _covers(path, start, end):
        _fetch_tides(start, end, "hilo").to_csv(path)
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    df = df.rename(columns={"Prediction": "height", "Type": "type"})
    df["type"] = df["type"].str.strip()
    return df[["height", "type"]]


def load_river(start, end, refresh=False):
    """USGS daily mean river temperature (deg C) and discharge (cfs), by local date."""
    start, end = _utc_day(start), _utc_day(end)
    path = DATA / f"river_usgs_{RIVER_SITE}.csv"
    if refresh or not _covers(path, start, end):
        params = {
            "format": "rdb",
            "sites": RIVER_SITE,
            "parameterCd": "00060,00010",  # discharge, water temperature
            "statCd": "00003",  # daily mean
            "startDT": start.strftime("%Y-%m-%d"),
            "endDT": end.strftime("%Y-%m-%d"),
        }
        r = _get(RIVER_URL, params)
        lines = [ln for ln in r.text.splitlines() if not ln.startswith("#")]
        # Line 0 is the header, line 1 a column-format row, then the data.
        raw = pd.read_csv(StringIO("\n".join(lines[:1] + lines[2:])), sep="\t")
        cols = {}
        for c in raw.columns:
            if c.endswith("_00010_00003"):
                cols[c] = "river_temp"
            elif c.endswith("_00060_00003"):
                cols[c] = "discharge_cfs"
        if len(cols) != 2:
            raise RuntimeError(f"Unexpected USGS columns: {list(raw.columns)}")
        out = raw.rename(columns=cols)[["datetime", *cols.values()]]
        out = out.rename(columns={"datetime": "time"})
        out["time"] = pd.to_datetime(out["time"], utc=True)
        out.to_csv(path, index=False)
    df = pd.read_csv(path, parse_dates=["time"]).set_index("time")
    return df.apply(pd.to_numeric, errors="coerce")


def load_mop(start, end, refresh=False):
    """CDIP MOP model nowcast at the point nearest the buoy, hourly, UTC index.

    hs (m), peak period tp and mean period ta (s), peak and mean direction
    dp, dm (degrees the waves come from).
    """
    start, end = _utc_day(start), _utc_day(end)
    path = DATA / f"mop_{MOP_SITE}.csv"
    if refresh or not _covers(path, start, end):
        import netCDF4  # only needed for this download

        ds = netCDF4.Dataset(MOP_URL.format(site=MOP_SITE))
        t = ds["waveTime"][:]
        i = int(np.searchsorted(t, start.timestamp()))
        names = {"hs": "waveHs", "tp": "waveTp", "ta": "waveTa", "dp": "waveDp", "dm": "waveDm"}
        out = pd.DataFrame(
            {k: np.ma.filled(ds[v][i:].astype(float), np.nan) for k, v in names.items()},
            index=pd.to_datetime(t[i:], unit="s", utc=True).rename("time"),
        )
        good = np.ma.filled(ds["waveFlagPrimary"][i:], 9) == 1
        ds.close()
        out[good].to_csv(path)
    return pd.read_csv(path, parse_dates=["time"]).set_index("time")


def load_ndbc(start, end, refresh=False):
    """NDBC buoy waves, UTC index: hs (m), peak period tp and average period ta (s),
    and dp, the direction of the peak-period waves (degrees they come from)."""
    start, end = _utc_day(start), _utc_day(end)
    path = DATA / f"ndbc_{NDBC_STATION}.csv"
    if refresh or not _covers(path, start, end):
        query = (
            "?time,WVHT,DPD,APD,MWD"
            f"&station=%22{NDBC_STATION}%22&time%3E={start:%Y-%m-%dT%H:%M:%SZ}"
        )
        raw = pd.read_csv(StringIO(_get(NDBC_URL + query).text), skiprows=[1])
        raw.columns = ["time", "hs", "tp", "ta", "dp"]
        raw.to_csv(path, index=False)
    return pd.read_csv(path, parse_dates=["time"]).set_index("time")


def load_kd490(start, refresh=False):
    """Satellite Kd490 (1/m) around the river mouth: {satellite: DataArray}.

    Each DataArray is kd_490(time, latitude, longitude), one image per day,
    missing where cloud or the quality checks removed the pixel. The download
    is slow (about a minute per satellite per month), so the cached files in
    data/ are reused until --refresh.
    """
    import xarray as xr  # only needed for the satellite section

    start = _utc_day(start)
    west, east, south, north = KD490_BOX
    out = {}
    for satellite, dataset in KD490_DATASETS.items():
        path = DATA / f"kd490_{satellite}.nc"
        if refresh or not path.exists():
            box = f"[(0.0)][({north}):1:({south})][({west}):1:({east})]"
            months = pd.date_range(start.replace(day=1), pd.Timestamp.now("UTC"), freq="MS")
            parts = []
            for i, month in enumerate(months):
                a = max(start, month)
                b = month + pd.offsets.MonthBegin(1) - pd.Timedelta(seconds=1)
                last = i == len(months) - 1
                when = f"[({a:%Y-%m-%dT%H:%M:%SZ}):1:({'last' if last else f'{b:%Y-%m-%dT%H:%M:%SZ}'})]"
                url = KD490_URL.format(dataset=dataset) + f"?kd_490{when}{box}"
                try:
                    content = _get(url, timeout=900).content
                except requests.HTTPError as err:
                    if last and err.response.status_code == 404:
                        continue  # nothing published yet for the current month
                    raise
                part = DATA / "kd490_part.nc"
                part.write_bytes(content)
                parts.append(xr.open_dataset(part).load())
                part.unlink()
            merged = xr.concat(parts, dim="time").drop_duplicates("time").sortby("time")
            merged.to_netcdf(path)
        ds = xr.open_dataset(path).load()
        out[satellite] = ds["kd_490"].squeeze("altitude", drop=True).sortby("latitude")
    return out
