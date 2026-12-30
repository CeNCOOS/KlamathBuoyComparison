"""Section 5 (experimental): the last two weeks at the buoy against the WCOFS model.

Left: the Klamath-Yurok Buoy's water temperature over the past 30 days, with
the WCOFS model's sea-surface temperature averaged over the water cells around it: the
nowcast as a solid line and the newest run's 72-hour forecast dashed. Both are
shown raw (faint) and with the tides removed by a Godin low-pass filter (bold).

Right: a square map around the buoy with the model's latest nowcast on its
own 4 km cells, the cells averaged for the line outlined, and the buoy marked.
Same layout as the site maps in the WCOFS project (../WCOFS).

The model comes from NOAA's public WCOFS buckets: the Zarr copy (about 30 days
of nowcasts plus one forecast) and, for any run newer than the Zarr copy, the
hourly surface netCDF files, read a few bytes at a time.

Run with the WCOFS conda environment (needs xarray, zarr>=3, s3fs, h5py, cartopy):

    python s05_wcofs_recent.py
"""

import re
from concurrent.futures import ThreadPoolExecutor

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.img_tiles as cimgt
import cmocean
import fsspec
import h5py
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import shapely
import xarray as xr
from cartopy.mpl.path import shapely_to_path
from matplotlib.patches import Polygon

import common as c

DAYS_BACK = 30
FILL_HOURS = 6  # gaps up to this long are filled in before low-pass filtering
MAP_KM = 20  # the map reaches this far from the buoy each way
ZARR_REF = "https://noaa-nodd-kerchunk-pds.s3.amazonaws.com/zarr3/wcofs/refs/main.json"
NC_BUCKET = "https://noaa-nos-ofs-pds.s3.amazonaws.com"
IMAGERY = (
    "https://basemap.nationalmap.gov/arcgis/rest/services/"
    "USGSImageryOnly/MapServer/tile/{z}/{y}/{x}"
)
IMAGERY_ZOOM = 12
NO_DATA = "#d3d7db"
MODEL = c.ORANGE
MAP_CMAP = cmocean.tools.crop_by_percent(cmocean.cm.thermal, 12, which="min")

NOW = pd.Timestamp.now("UTC").tz_localize(None)  # times are naive UTC until the plot
T0 = (NOW - pd.Timedelta(days=DAYS_BACK)).floor("h")


# ---------------------------------------------------------------- buoy ----


def recent_buoy():
    """Buoy temperature since T0, UTC index; QC good (1) and suspect (3) kept, as elsewhere."""
    v = "sea_water_temperature"
    url = f"{c.BUOY_URL}?time,{v},{v}_qc_agg&time>={T0:%Y-%m-%dT%H:%M:%SZ}"
    path = c.DATA / "buoy_klamath_recent.csv"
    path.write_text(c._get(url).text)
    df = pd.read_csv(path, skiprows=[1], parse_dates=["time"]).set_index("time").sort_index()
    df.index = df.index.tz_localize(None)
    return df[v].where(df[f"{v}_qc_agg"].isin([1, 3])).dropna()


def godin(series):
    """Godin tidal low-pass: 24, 24 and 25 hour centred running means, one after another.

    Removes the daily and twice-daily tides and the daily heating cycle, leaving changes over
    about two days and longer. The series is put on whole hours first, gaps up to FILL_HOURS are
    filled by straight lines, and any window that still has a gap gives no value, so the filtered
    line stops about a day and a half short of each gap and each end.
    """
    hourly = series.resample("1h").mean().interpolate(limit=FILL_HOURS, limit_area="inside")
    for n in (24, 24, 25):
        hourly = hourly.rolling(n, center=True, min_periods=n).mean()
    return hourly.dropna()


# ---------------------------------------------------------- WCOFS model ----
# Adapted from ../WCOFS/wcofs_plots.py (open_wcofs_zarr ... best_available).


def open_zarr():
    ref = requests.get(ZARR_REF, timeout=30).json()
    run = pd.Timestamp(ref["inputs"]["partition_key"]).tz_localize(None)
    return xr.open_zarr(ref["zarr_uri"], storage_options={"anon": True}, chunks=None), run


def s3_objects(prefix):
    """{key: size} for objects under a prefix in the public netCDF bucket."""
    found, token = {}, None
    while True:
        params = {"list-type": "2", "prefix": prefix}
        if token:
            params["continuation-token"] = token
        xml = requests.get(NC_BUCKET, params=params, timeout=60).text
        found.update({k: int(n) for k, n in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", xml)})
        nxt = re.search(r"<NextContinuationToken>([^<]+)", xml)
        if not nxt:
            return dict(sorted(found.items()))
        token = nxt.group(1)


def run_files(run):
    """{key: size} of one 03 UTC run's hourly surface files."""
    return s3_objects(f"wcofs/netcdf/{run:%Y/%m/%d}/wcofs.t03z.{run:%Y%m%d}.2ds.")


def latest_complete_run():
    """Newest run with all 24 nowcast and 72 forecast surface files on the bucket."""
    for back in range(5):
        run = NOW.normalize() - pd.Timedelta(days=back) + pd.Timedelta(hours=3)
        if len(run_files(run)) == 96:
            return run
    raise RuntimeError("no complete WCOFS run found in the last 5 days")


def key_meta(key):
    """Run time, kind and valid time encoded in a file name."""
    m = re.search(r"\.(\d{8})\.2ds\.([nf])(\d{3})\.nc$", key)
    run = pd.Timestamp(m[1]) + pd.Timedelta(hours=3)
    if m[2] == "n":
        return run, "nowcast", run + pd.Timedelta(hours=int(m[3]) - 24)
    return run, "forecast", run + pd.Timedelta(hours=int(m[3]))


def read_2ds(key, read):
    with fsspec.open(f"{NC_BUCKET}/{key}", "rb", block_size=2**18, cache_type="blockcache") as f:
        with h5py.File(f, "r") as h:
            return read(h)


def file_time(h):
    epoch = pd.Timestamp(h["ocean_time"].attrs["units"].decode().split("since")[1].strip())
    return epoch + pd.Timedelta(seconds=float(h["ocean_time"][0]))


def learn_layout(key):
    """Byte offsets of the time stamp and the surface temperature in one file."""

    def read(h):
        t, v = h["ocean_time"], h["temp_sur"]
        assert v.compression is None and v.chunks == (1, *v.shape[1:]) and v.dtype.str == "<f4"
        assert t.compression is None and t.dtype.str == "<f8"
        return {
            "time": t.id.get_chunk_info(0).byte_offset,
            "field": v.id.get_chunk_info(0).byte_offset,
            "n_xi": v.shape[2],
            "epoch": file_time(h) - pd.Timedelta(seconds=float(t[0])),
        }

    return read_2ds(key, read)


SESSION = requests.Session()
SESSION.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=8, max_retries=3))


def fetch(key, offset, dtype):
    last = offset + np.dtype(dtype).itemsize - 1
    r = SESSION.get(f"{NC_BUCKET}/{key}", headers={"Range": f"bytes={offset}-{last}"}, timeout=60)
    r.raise_for_status()
    return np.frombuffer(r.content, dtype)[0]


def read_point(key, layout, cells):
    """The mean surface temperature over a few cells from one file, as a series row."""
    run, kind, valid = key_meta(key)
    stamp = layout["epoch"] + pd.Timedelta(seconds=float(fetch(key, layout["time"], "<f8")))
    if stamp == valid:
        value = float(np.mean([fetch(key, layout["field"] + 4 * (eta * layout["n_xi"] + xi), "<f4")
                               for eta, xi in cells]))
    else:  # not the layout we learned: open the file properly
        value = read_2ds(key, lambda h: float(np.mean([h["temp_sur"][0, eta, xi] for eta, xi in cells])))
    return {"valid_time": valid, "run": run, "kind": kind, "value": value}


def cells_around_buoy(grid):
    """The cell the buoy is in (water or not) and the water cells of the 3 x 3 block around it.

    Returns ((eta, xi) of the centre cell, list of water (eta, xi), their distances from the buoy in km).
    The buoy sits about 2 km offshore, inside a cell the model counts as land, so the line is the mean
    of the water cells next to it.
    """
    p0, p = np.radians(c.BUOY_LAT), np.radians(grid["lat_rho"])
    a = (np.sin((p - p0) / 2) ** 2
         + np.cos(p0) * np.cos(p) * np.sin(np.radians(grid["lon_rho"] - c.BUOY_LON) / 2) ** 2)
    km = 6371 * 2 * np.arcsin(np.sqrt(a))
    eta, xi = (int(n) for n in np.unravel_index(np.argmin(km), km.shape))
    cells = [(j, i) for j in range(eta - 1, eta + 2) for i in range(xi - 1, xi + 2) if grid["mask_rho"][j, i] == 1]
    return (eta, xi), cells, [float(km[j, i]) for j, i in cells]


def model_series(ds, zarr_run, nc_run, cells):
    """Mean surface temperature over the cells since T0: nowcasts, then the newest run's forecast."""
    j0, i0 = min(j for j, _ in cells), min(i for _, i in cells)
    j1, i1 = max(j for j, _ in cells), max(i for _, i in cells)
    block = ds["temp"].isel(eta_rho=slice(j0, j1 + 1), xi_rho=slice(i0, i1 + 1), s_rho=-1)
    block = block.sel(ocean_time=slice(T0, None)).load()
    mean = np.mean([block.values[:, j - j0, i - i0] for j, i in cells], axis=0)
    rows = pd.DataFrame({"valid_time": pd.to_datetime(block.ocean_time.values), "value": mean.astype(float)})
    rows["kind"] = np.where(rows.valid_time <= zarr_run, "nowcast", "forecast")
    rows["run"] = zarr_run
    frames = [rows]
    # Runs newer than the Zarr copy: their nowcasts, and the newest one's forecast.
    files = {}
    for run in pd.date_range(zarr_run + pd.Timedelta(days=1), nc_run, freq="D"):
        files.update({k: n for k, n in run_files(run).items() if key_meta(k)[1] == "nowcast" or run == nc_run})
    if files:
        layouts = {n: learn_layout(k) for n, k in {n: k for k, n in files.items()}.items()}
        with ThreadPoolExecutor(8) as pool:
            frames.append(pd.DataFrame(pool.map(lambda k: read_point(k, layouts[files[k]], cells), files)))
        print(f"  read {len(files)} netCDF files for runs after the Zarr copy")
    rows = pd.concat(frames, ignore_index=True)
    newest = rows.run.max()
    rows = rows[(rows.kind == "nowcast") | (rows.run == newest)]  # older forecasts are superseded
    rows = rows.assign(is_nowcast=rows.kind == "nowcast").sort_values(["valid_time", "is_nowcast", "run"])
    out = rows.drop_duplicates("valid_time", keep="last").set_index("valid_time")
    return out.loc[T0:, ["value", "kind"]], newest


def model_field(nc_run, grid, eta, xi):
    """Surface temperature around the node at the run's last nowcast hour: (time, lon, lat, values)."""
    pad = int(np.ceil(MAP_KM * 1.42 / 4)) + 2
    key = next(k for k in run_files(nc_run) if k.endswith(".n024.nc"))
    rows, cols = slice(eta - pad, eta + pad + 1), slice(xi - pad, xi + pad + 1)
    values = read_2ds(key, lambda h: h["temp_sur"][0, rows, cols])
    values = np.where(grid["mask_rho"][rows, cols] == 1, values, np.nan)
    return key_meta(key)[2], grid["lon_rho"][rows, cols], grid["lat_rho"][rows, cols], values


def cell_corners(grid, eta, xi):
    """Corners of the model cell around a node (each the mean of the four surrounding grid points)."""

    def corner(j, i):
        block = (slice(j, j + 2), slice(i, i + 2))
        return grid["lon_rho"][block].mean(), grid["lat_rho"][block].mean()

    return [corner(eta - 1, xi - 1), corner(eta - 1, xi), corner(eta, xi), corner(eta, xi - 1)]


# ---------------------------------------------------------------- plot ----


def local(t):
    return pd.DatetimeIndex(t).tz_localize("UTC").tz_convert(c.LOCAL_TZ).tz_localize(None)


def with_breaks(series, hours=3):
    """The series with a missing value put in each gap longer than `hours`, so a line plot breaks there."""
    gaps = series.index[1:][np.diff(series.index) > pd.Timedelta(hours=hours)] - pd.Timedelta(minutes=1)
    return series.reindex(series.index.union(gaps))


def draw_lines(ax, buoy, model, run, buoy_lp, model_lp):
    now = local([NOW])[0]
    ax.axvspan(now, local([model.index[-1]])[0], color="#f4f4f4", lw=0, zorder=0)
    ax.axvline(now, color=c.AXIS, lw=1, zorder=1)
    ax.annotate("now", (now, 1), xycoords=("data", "axes fraction"), xytext=(4, -4),
                textcoords="offset points", va="top", fontsize=9, color=c.INK_2)
    # raw values, faint, behind
    raw = with_breaks(buoy)
    ax.plot(local(raw.index), raw.values, color=c.BLUE, lw=0.8, alpha=0.3, zorder=2, label="Buoy, hourly")
    ax.plot(local(model.index), model.value.values, color=MODEL, lw=0.8, alpha=0.35, zorder=2,
            label="WCOFS, every 3 hours")
    # low-passed, bold; the model is dashed from the end of its nowcast on
    lp = with_breaks(buoy_lp, hours=1)
    ax.plot(local(lp.index), lp.values, color=c.BLUE, lw=2.2, label="Buoy, tides removed", zorder=4)
    split = model[model.kind == "nowcast"].index[-1]
    ax.plot(local(model_lp.loc[:split].index), model_lp.loc[:split].values, color=MODEL, lw=2.2,
            label="WCOFS nowcast, tides removed", zorder=4)
    if model_lp.index[-1] > split:
        ax.plot(local(model_lp.loc[split:].index), model_lp.loc[split:].values, color=MODEL, lw=2.2,
                ls=(0, (4, 2.5)), label=f"WCOFS forecast ({run:%b %-d} run), tides removed", zorder=4)
    ax.set_ylabel("Water temperature (°C)")
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 8, 15, 22]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.xaxis.set_minor_locator(mdates.DayLocator())
    ax.set_xlabel("Pacific local time")
    ax.set_xlim(local([T0])[0], local([model.index[-1]])[0])
    f = ax.secondary_yaxis("right", functions=(lambda v: v * 1.8 + 32, lambda v: (v - 32) / 1.8))
    f.set_ylabel("°F")
    f.spines["right"].set_visible(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -0.13), ncols=3)


def draw_map(ax, tiles, grid, centre, cells, field):
    model_time, mlon, mlat, mfield = field
    dlat = MAP_KM / 111.2
    dlon = dlat / np.cos(np.radians(c.BUOY_LAT))
    box = (c.BUOY_LAT - dlat, c.BUOY_LAT + dlat, c.BUOY_LON - dlon, c.BUOY_LON + dlon)
    lonlat = ccrs.PlateCarree()

    frame = shapely.box(box[2], box[0], box[3], box[1])
    cache = c.DATA / f"klamath_land_{MAP_KM}km.wkb"
    if cache.exists():
        land = shapely.from_wkb(cache.read_bytes())
    else:
        coast = cfeature.GSHHSFeature(scale="f", levels=[1])
        land = shapely.unary_union(
            [g.intersection(frame) for g in coast.intersecting_geometries((box[2], box[3], box[0], box[1]))])
        cache.write_bytes(shapely.to_wkb(land))

    def to_map(shape):
        return shapely.transform(shape, lambda xy: tiles.crs.transform_points(lonlat, xy[:, 0], xy[:, 1])[:, :2])

    ocean = to_map(frame.difference(land))
    coastline = to_map(land.boundary.intersection(frame.buffer(-1e-4)))

    ax.set_extent([box[2], box[3], box[0], box[1]], crs=lonlat)
    ax.add_image(tiles, IMAGERY_ZOOM)
    ax.add_geometries([ocean], tiles.crs, facecolor=NO_DATA, edgecolor="none", zorder=1)
    ax.spines["geo"].set_visible(False)

    inside = (mlat > box[0]) & (mlat < box[1]) & (mlon > box[2]) & (mlon < box[3])
    vmin = np.floor(np.nanmin(mfield[inside]) * 10) / 10
    vmax = max(np.ceil(np.nanmax(mfield[inside]) * 10) / 10, vmin + 0.1)
    mesh = ax.pcolormesh(mlon, mlat, mfield, cmap=MAP_CMAP, vmin=vmin, vmax=vmax, shading="nearest",
                         edgecolors="white", linewidth=0.5, transform=lonlat, zorder=2)
    mesh.set_clip_path(shapely_to_path(ocean), transform=ax.transData)
    ax.add_geometries([coastline], tiles.crs, facecolor="none", edgecolor="white", linewidth=0.6, zorder=3)

    for colour, width in [(c.INK, 3.0), ("white", 1.4)]:  # all casings first, so the white lines sit on top
        for eta, xi in cells:
            lon, lat = np.array(cell_corners(grid, eta, xi)).T
            xy = tiles.crs.transform_points(lonlat, lon, lat)[:, :2]
            ax.add_patch(Polygon(xy, closed=True, fill=False, ec=colour, lw=width, joinstyle="round", zorder=5))
    ax.plot(c.BUOY_LON, c.BUOY_LAT, "o", ms=9, color=c.BLUE, mec="white", mew=2, transform=lonlat, zorder=6)

    plate = {"boxstyle": "round,pad=0.25", "fc": "white", "ec": "none", "alpha": 0.9}
    pad = mfield.shape[0] // 2
    j0, i0 = centre[0] - pad, centre[1] - pad
    mean = np.mean([mfield[j - j0, i - i0] for j, i in cells])
    south = min(cells, key=lambda ji: grid["lat_rho"][ji])

    def label(text, xy, offset, ha):
        ax.annotate(text, xy, xycoords=lonlat._as_mpl_transform(ax), xytext=offset, textcoords="offset points",
                    ha=ha, va="center", fontsize=9, color=c.INK, bbox=plate, zorder=7,
                    arrowprops={"arrowstyle": "-", "color": "white", "lw": 1, "shrinkB": 5})

    label(f"Mean of {len(cells)} model cells  {mean:.1f} °C", (grid["lon_rho"][south], grid["lat_rho"][south]),
          (-25, -60), "center")
    label("Klamath-Yurok Buoy", (c.BUOY_LON, c.BUOY_LAT), (-30, 34), "right")

    bar_len = 10 / 111.2 / np.cos(np.radians(c.BUOY_LAT))
    x1, y0 = box[3] - 0.05 * (box[3] - box[2]), box[0] + 0.05 * (box[1] - box[0])
    ax.plot([x1 - bar_len, x1], [y0, y0], color="white", lw=2.5, solid_capstyle="butt", transform=lonlat, zorder=6)
    ax.annotate("10 km", (x1 - bar_len, y0), xycoords=lonlat._as_mpl_transform(ax), xytext=(0, 7),
                textcoords="offset points", fontsize=9, color="white", va="bottom", zorder=6)
    t = local([model_time])[0]
    ax.set_title(f"WCOFS latest nowcast, {t:%a %b %-d, %-I %p} PST\n4 km model cells", fontsize=10,
                 fontweight="normal", loc="left", pad=8)
    return mesh


def main():
    c.apply_style()
    print("buoy: last", DAYS_BACK, "days from ERDDAP")
    buoy = recent_buoy()
    print(f"  {len(buoy)} values, {buoy.index[0]:%Y-%m-%d %H:%M} to {buoy.index[-1]:%Y-%m-%d %H:%M} UTC")

    print("WCOFS:")
    ds, zarr_run = open_zarr()
    nc_run = latest_complete_run()
    print(f"  Zarr copy from the {zarr_run:%Y-%m-%d %H} UTC run; newest complete netCDF run {nc_run:%Y-%m-%d %H} UTC")
    grid = {n: ds[n].values for n in ["lon_rho", "lat_rho", "mask_rho", "h"]}
    centre, cells, km = cells_around_buoy(grid)
    print(f"  buoy is in cell eta={centre[0]}, xi={centre[1]} (water: {grid['mask_rho'][centre] == 1}); "
          f"averaging {len(cells)} water cells around it:")
    for (j, i), d in zip(cells, km):
        print(f"    eta={j}, xi={i}: {grid['lat_rho'][j, i]:.4f} N, {-grid['lon_rho'][j, i]:.4f} W, "
              f"{grid['h'][j, i]:.0f} m deep, {d:.1f} km from the buoy")
    model, run = model_series(ds, zarr_run, nc_run, cells)
    print(f"  {(model.kind == 'nowcast').sum()} nowcast and {(model.kind == 'forecast').sum()} forecast hours; "
          f"forecast from the {run:%Y-%m-%d %H} UTC run")
    field = model_field(nc_run, grid, *centre)

    # Low-pass both the same way. The model (every 3 hours) is put on whole hours by straight lines first.
    # Nowcast and forecast are filtered as one series, so the filtered line runs on into the forecast.
    buoy_lp = godin(buoy)
    model_hourly = model.value.resample("1h").mean().interpolate(limit=2, limit_area="inside")
    model_lp = godin(model_hourly)
    print(f"  low-passed: buoy {len(buoy_lp)} hours, model {len(model_lp)} hours")

    def compare(b, m):
        both = pd.concat([b, m], axis=1, keys=["b", "m"]).dropna()
        return len(both), (both.m - both.b).mean(), np.sqrt(((both.m - both.b) ** 2).mean()), both.corr().iloc[0, 1]

    nowcast_end = model[model.kind == "nowcast"].index[-1]
    raw_n, raw_bias, raw_rmse, raw_r = compare(buoy.resample("1h").mean(), model.loc[:nowcast_end].value)
    n, bias, rmse, r = compare(buoy_lp, model_lp.loc[:nowcast_end])
    print(f"  model minus buoy, raw:         {raw_n} hours, bias {raw_bias:+.2f} °C, RMSE {raw_rmse:.2f} °C, r {raw_r:.2f}")
    print(f"  model minus buoy, low-passed:  {n} hours, bias {bias:+.2f} °C, RMSE {rmse:.2f} °C, r {r:.2f}")

    tiles = cimgt.GoogleTiles(url=IMAGERY, desired_tile_form="RGB", cache=str(c.DATA / "tiles"))
    fig = plt.figure(figsize=(14, 5.6))
    ax = fig.add_axes([0.05, 0.2, 0.56, 0.6])
    m_ax = fig.add_axes([0.66, 0.2, 0.3, 0.6], projection=tiles.crs)
    draw_lines(ax, buoy, model, run, buoy_lp, model_lp)
    c.titled(ax, f"Buoy and WCOFS model, past {DAYS_BACK} days and forecast, tides removed",
             f"Model: mean of the {len(cells)} water cells around the buoy ({min(km):.0f}–{max(km):.0f} km away). "
             f"Bold lines: Godin low-pass (24, 24, 25 h means).\n"
             f"Low-passed nowcast minus buoy over {n} hours: bias {c.signed(bias)} °C, RMSE {rmse:.2f} °C, r = {r:.2f}.")
    mesh = draw_map(m_ax, tiles, grid, centre, cells, field)
    pos = m_ax.get_position()
    bar = fig.colorbar(mesh, cax=fig.add_axes([pos.x0, pos.y0 - 0.09, pos.width, 0.025]), orientation="horizontal")
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=0, labelsize=8.5)
    bar.ax.set_xlabel("°C", fontsize=9)
    fig.text(0.05, 0.97, "Experimental: Klamath-Yurok Buoy against the WCOFS ocean model", fontsize=14,
             fontweight="bold", va="top")
    fig.text(0.96, 0.01, "Model: NOAA WCOFS. Imagery: USGS The National Map. Coastline: GSHHG.",
             fontsize=8, color=c.INK_2, ha="right")
    c.save(fig, "s05_fig1_wcofs_recent.png")


if __name__ == "__main__":
    main()
