"""Site map: where the buoy and every comparison source are.

Left panel is the region; right panel zooms in on the Klamath River mouth,
where the buoy and the wave-model point sit 0.7 km apart.

Run:  python s00_site_map.py
Needs cartopy, and a network connection the first time (basemap tiles are
then kept in data/map_tiles).
"""

import cartopy.crs as ccrs
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from cartopy.io.img_tiles import GoogleTiles

import common as c

TILES = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
    "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
)
LONLAT = ccrs.PlateCarree()
HALO = [pe.withStroke(linewidth=3, foreground="white")]

# key -> (color, marker); colors match the figures in the other sections
MARKS = {
    "buoy": (c.BLUE, "o"),
    "mop": (c.ORANGE, "D"),
    "ndbc": (c.AQUA, "o"),
    "tide": (c.INK, "^"),
    "river": (c.INK, "s"),
    "south": (c.INK_2, "o"),
}

REGION = (-124.62, -123.85, 41.42, 41.92)  # west, east, south, north
MOUTH = (-124.150, -123.955, 41.445, 41.575)


def km_from_buoy(lat, lon):
    """Great-circle distance from the Klamath-Yurok Buoy, km."""
    lat1, lon1, lat2, lon2 = np.radians([c.BUOY_LAT, c.BUOY_LON, lat, lon])
    a = np.sin((lat2 - lat1) / 2) ** 2
    a += np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def site_label(key):
    name, what, lat, lon = c.SITES[key]
    if key == "buoy":
        return f"{name}\n{what}"
    return f"{name}\n{what}, {km_from_buoy(lat, lon):.1f} km away"


def mark(ax, key, text=None, offset=(8, 8), ha="left", va="bottom"):
    """Draw one site and label it next to the marker (text="" for no label)."""
    _, _, lat, lon = c.SITES[key]
    color, marker = MARKS[key]
    ax.plot(
        lon, lat, marker, color=color, ms=9, mec="white", mew=1.5, transform=LONLAT, zorder=5
    )
    ax.annotate(
        site_label(key) if text is None else text,
        xy=(lon, lat),
        xycoords=LONLAT._as_mpl_transform(ax),
        xytext=offset,
        textcoords="offset points",
        ha=ha,
        va=va,
        fontsize=9,
        color=c.INK,
        path_effects=HALO,
        zorder=6,
    )


def scale_bar(ax, extent, km):
    """A plain scale bar in the lower-left corner."""
    west, east, south, north = extent
    lat = south + 0.06 * (north - south)
    lon0 = west + 0.04 * (east - west)
    lon1 = lon0 + km / (111.32 * np.cos(np.radians(lat)))
    ax.plot([lon0, lon1], [lat, lat], color=c.INK, lw=2, transform=LONLAT, zorder=5)
    ax.annotate(
        f"{km} km",
        xy=((lon0 + lon1) / 2, lat),
        xycoords=LONLAT._as_mpl_transform(ax),
        xytext=(0, 4),
        textcoords="offset points",
        ha="center",
        fontsize=9,
        color=c.INK,
        path_effects=HALO,
    )


def panel(fig, position, tiles, extent, zoom, title, tick_step):
    ax = fig.add_subplot(position, projection=tiles.crs)
    ax.set_extent(extent, LONLAT)
    ax.add_image(tiles, zoom)
    ax.annotate(
        title,
        xy=(0, 1),
        xycoords="axes fraction",
        xytext=(0, 6),
        textcoords="offset points",
        fontsize=11,
        fontweight="bold",
    )
    ax.spines["geo"].set_edgecolor(c.AXIS)
    grid = ax.gridlines(draw_labels=True, color="white", lw=0.6, alpha=0.7)
    grid.top_labels = grid.right_labels = False
    grid.xlocator = mticker.MultipleLocator(tick_step)
    grid.ylocator = mticker.MultipleLocator(tick_step / 2)
    grid.xlabel_style = grid.ylabel_style = {"size": 8, "color": c.INK_2}
    return ax


def main():
    c.apply_style()
    c.FIGURES.mkdir(exist_ok=True)
    tiles = GoogleTiles(url=TILES, cache=str(c.DATA / "map_tiles"))

    fig = plt.figure(figsize=(12.5, 5.6))
    grid = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.12], wspace=0.14)

    ax = panel(fig, grid[0], tiles, REGION, 10, "Region", 0.2)
    w, e, s, n = MOUTH
    ax.plot(
        [w, e, e, w, w], [s, s, n, n, s], color=c.INK, lw=1.0, transform=LONLAT, zorder=4
    )
    mark(ax, "ndbc", offset=(0, 11), ha="center")
    mark(ax, "tide", offset=(-10, 0), ha="right", va="center")
    mark(ax, "river", text="")
    mark(ax, "south", text="")
    mark(ax, "mop", text="")
    mark(
        ax,
        "buoy",
        text="Klamath-Yurok Buoy and\nnearby sites (see right)",
        offset=(-24, 0),
        ha="right",
        va="center",
    )
    scale_bar(ax, REGION, 10)

    ax = panel(fig, grid[1], tiles, MOUTH, 13, "Klamath River mouth (boxed area)", 0.05)
    mark(ax, "buoy", offset=(-6, 11))
    mark(ax, "mop", offset=(-6, -11), va="top")
    mark(ax, "river", offset=(8, -10), ha="right", va="top")
    mark(ax, "south", offset=(10, 0), va="center")
    scale_bar(ax, MOUTH, 2)

    fig.suptitle(
        "Where the Klamath-Yurok Buoy and the comparison sources are",
        x=0.01,
        y=1.0,
        ha="left",
        fontweight="bold",
    )
    fig.text(
        0.99, 0.02, "Basemap: Esri Light Gray Canvas", ha="right", fontsize=7, color=c.INK_2
    )
    c.save(fig, "s00_site_map.png")

    print("\nSites")
    for key, (name, what, lat, lon) in c.SITES.items():
        print(f"  {name:32s} {lat:9.5f} {lon:11.5f}  {km_from_buoy(lat, lon):5.1f} km  {what}")


if __name__ == "__main__":
    main()
