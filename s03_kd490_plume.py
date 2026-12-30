"""Section 3: does the river plume pass over the buoy? (satellite Kd490)

Kd490 is how quickly blue-green light fades with depth: clear ocean is low,
muddy river water is high. It measures murkiness, not salt, so the test for
"river water" is the shape: murky water that starts at the river mouth and
covers the buoy while the coast away from the mouth stays clear.

Figures:

  1. Maps on the clearest days: one each for July to October (low river flow)
     and the two clearest days after the river rose in mid-November.
  2. Kd490 at the buoy through the record, against the same distance offshore
     9 km south of the mouth, with river flow and wave height underneath.

Run:  python s03_kd490_plume.py [--refresh]
The first run downloads about ten minutes of satellite data.
"""

import argparse

import cartopy.crs as ccrs
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from cartopy.io.img_tiles import GoogleTiles
from matplotlib.colors import LogNorm

import common as c

HIGH_FLOW = 4000  # cfs; the river stayed below this until mid-November
OVERPASS = pd.Timedelta(hours=19.5)  # the satellites pass at about 19:30 UTC, near midday
MAP_BOX = (-124.33, -124.03, 41.43, 41.67)  # west, east, south, north
KD_RANGE = (0.1, 3.0)  # color scale, 1/m

# Places to read Kd490: name -> (latitude, longitude)
POINTS = {
    "buoy": (c.BUOY_LAT, c.BUOY_LON),
    "south": c.SITES["south"][2:],  # 9 km south of the mouth, same distance offshore
    "north": (41.62, -124.125),  # 9 km north of the mouth
    "offshore": (c.BUOY_LAT, -124.165),  # 5 km seaward of the buoy
}

MURK = "viridis"  # dark purple = clear water, through teal and green to yellow = murkiest
LONLAT = ccrs.PlateCarree()
TILES = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
    "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
)


# ---------------------------------------------------------------- data ----


def daily_images(refresh=False):
    """One Kd490 image per day: the average of whichever satellites saw it."""
    buoy_start = c.load_buoy_waves(refresh).index[0]
    images = xr.concat(list(c.load_kd490(buoy_start, refresh).values()), dim="time")
    images = images.sortby("time")
    return images.groupby(images["time"].dt.floor("D")).mean().rename(floor="time")


def at_points(images):
    """Kd490 at each named point, one row per day, plus river flow and waves."""
    table = pd.DataFrame(
        {
            name: images.sel(latitude=lat, longitude=lon, method="nearest").to_series()
            for name, (lat, lon) in POINTS.items()
        }
    )
    table.index = table.index.tz_localize("UTC")
    river = c.load_river(table.index[0], table.index[-1])
    table["flow"] = river["discharge_cfs"].reindex(table.index)
    return table


def clear_share(images):
    """Share of sea pixels in the map box that each day's image can see."""
    west, east, south, north = MAP_BOX
    box = images.sel(latitude=slice(south, north), longitude=slice(west, east))
    sea = box.notnull().any("time")
    return (box.notnull() & sea).sum(("latitude", "longitude")) / sea.sum()


def pick_days(images, table):
    """Clearest day of each low-flow month, then the two clearest high-flow days."""
    days = pd.DataFrame({"clear": clear_share(images).to_series()})
    days.index = days.index.tz_localize("UTC")
    days = days.join(table[["buoy", "flow"]]).dropna(subset=["buoy"])
    low = days[days["flow"] < HIGH_FLOW]
    high = days[days["flow"] >= HIGH_FLOW]
    picks = [g["clear"].idxmax() for _, g in low.groupby(low.index.strftime("%Y-%m"))]
    picks = sorted(picks, key=lambda d: low.loc[d, "clear"], reverse=True)[:4]
    picks += list(high["clear"].nlargest(2).index)
    return sorted(picks)


# --------------------------------------------------------------- plots ----


def fig1_maps(images, table):
    days = pick_days(images, table)
    tiles = GoogleTiles(url=TILES, cache=str(c.DATA / "map_tiles"))
    fig = plt.figure(figsize=(11, 8.6), layout="constrained")
    axes = fig.subplots(2, 3, subplot_kw={"projection": tiles.crs})
    for ax, day in zip(axes.flat, days):
        ax.set_extent(MAP_BOX, LONLAT)
        ax.add_image(tiles, 11)
        image = images.sel(time=day.tz_localize(None))
        mesh = ax.pcolormesh(
            image["longitude"],
            image["latitude"],
            image.values,
            transform=LONLAT,
            cmap=MURK,
            norm=LogNorm(*KD_RANGE),
        )
        for key, color in (("south", c.INK_2), ("buoy", c.BLUE)):
            lat, lon = POINTS[key]
            ax.plot(
                lon, lat, "o", color=color, ms=9, mec="white", mew=2, transform=LONLAT, zorder=5
            )
        ax.spines["geo"].set_edgecolor(c.AXIS)
        flow = table.loc[day, "flow"]
        ax.annotate(
            f"{day:%B %-d}",
            xy=(0, 1), xycoords="axes fraction", xytext=(0, 19), textcoords="offset points",
            fontsize=11, fontweight="bold",
        )
        ax.annotate(
            f"River flow {flow:,.0f} cfs, Kd490 at buoy {table.loc[day, 'buoy']:.2f}",
            xy=(0, 1), xycoords="axes fraction", xytext=(0, 5), textcoords="offset points",
            fontsize=9, color=c.INK_2,
        )
    for ax in axes.flat[len(days):]:
        ax.set_visible(False)
    bar = fig.colorbar(mesh, ax=axes, orientation="horizontal", shrink=0.5, aspect=40, pad=0.03)
    bar.set_label("Kd490 (1/m): brighter = murkier water. Grey sea = cloud or no data.")
    bar.set_ticks([0.1, 0.2, 0.5, 1, 2, 3], labels=["0.1", "0.2", "0.5", "1", "2", "3"])
    bar.outline.set_visible(False)
    fig.suptitle(
        "Murky water at the Klamath mouth on the clearest days\n"
        "Blue dot = buoy, grey dot = comparison point 9 km south",
        x=0.01, ha="left", fontweight="bold",
    )
    c.save(fig, "s03_fig1_kd490_maps.png")


def fig2_record(table):
    waves = c.load_buoy_waves()["hs"].dropna()
    river = c.load_river(table.index[0], table.index[-1])["discharge_cfs"]
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, height_ratios=[1.5, 1, 1])

    ax = axes[0]
    series = [
        ("south", "9 km south of the mouth, same distance offshore", c.INK_2),
        ("buoy", "At the buoy", c.BLUE),
    ]
    for key, label, color in series:
        s = table[key].dropna()
        ax.scatter(
            c.local_naive(s.index + OVERPASS), s.values, s=34, color=color, edgecolor="white",
            lw=0.8, label=label, zorder=3,
        )
    ax.set_yscale("log")
    ax.set_yticks([0.1, 0.2, 0.5, 1, 2], labels=["0.1", "0.2", "0.5", "1", "2"])
    ax.set_ylim(0.08, 3.5)
    ax.set_title("Satellite Kd490 (murkiness), on days clear enough to see")
    ax.set_ylabel("1/m")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper left")

    ax = axes[1]
    ax.plot(c.local_naive(river.index), river.values, color=c.INK_2, lw=1.4)
    ax.axhline(HIGH_FLOW, color=c.AXIS, lw=1.0)
    ax.annotate(
        f"{HIGH_FLOW:,} cfs", xy=(c.local_naive(river.index)[0], HIGH_FLOW),
        xytext=(2, 4), textcoords="offset points", fontsize=8.5, color=c.INK_2,
    )
    ax.set_title(f"Klamath River flow (USGS {c.RIVER_SITE})")
    ax.set_ylabel("cfs")
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter("{x:,.0f}")

    ax = axes[2]
    ax.plot(c.local_naive(waves.index), waves.values, color=c.INK_2, lw=1.0)
    ax.set_title("Wave height at the buoy")
    ax.set_ylabel("m")
    ax.set_ylim(0, None)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.set_xlabel("Pacific local time")

    fig.tight_layout()
    c.save(fig, "s03_fig2_kd490_at_buoy.png")


# ---------------------------------------------------------------- main ----


def print_summary(table):
    seen = table.dropna(subset=["buoy"])
    regime = np.where(seen["flow"] >= HIGH_FLOW, "high flow", "low flow")
    print(f"\nDays with a clear view of the buoy: {len(seen)}")
    print("Median Kd490 (1/m) by river flow")
    summary = seen.groupby(regime)[list(POINTS)].median()
    summary.insert(0, "days", seen.groupby(regime).size())
    print(summary.round(2).to_string())
    print("\nHigh-flow days")
    print(seen[regime == "high flow"][[*POINTS, "flow"]].round(2).to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--refresh", action="store_true", help="download data again")
    args = parser.parse_args()

    c.apply_style()
    c.DATA.mkdir(exist_ok=True)
    c.FIGURES.mkdir(exist_ok=True)

    images = daily_images(args.refresh)
    table = at_points(images)
    print(f"Satellite images: {table.index[0]:%Y-%m-%d} to {table.index[-1]:%Y-%m-%d}")
    fig1_maps(images, table)
    fig2_record(table)
    print_summary(table)


if __name__ == "__main__":
    main()
