"""Section 2: how do waves at the Klamath-Yurok Buoy compare with other sources?

Compares the buoy's measured waves with two others:

  - the CDIP MOP wave model at its nearest alongshore point (15 m deep,
    0.7 km inshore of the buoy), and
  - the nearest offshore wave buoy, NDBC 46027 St Georges (41 km northwest).

Figures:

  1. Wave height from all three, whole record, with a wave rose for each.
  2. Wave height from the model and from NDBC, each against the Klamath-Yurok Buoy.
  3. One month up close: wave height, peak period and peak direction.

Run:  python s02_waves.py [--month 2026-11] [--refresh]
"""

import argparse

import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c

# name, column prefix, color; drawn back to front so the Klamath-Yurok Buoy sits on top
SOURCES = [
    (c.NDBC_NAME, "ndbc", c.AQUA),
    (f"MOP model ({c.MOP_SITE})", "mop", c.ORANGE),
    ("Klamath-Yurok Buoy", "buoy", c.BLUE),
]

# Wave roses: direction sectors (degrees) and wave-height classes (m)
SECTOR = 10
HS_EDGES = [0, 2, 4, np.inf]
HS_LABELS = ["under 2 m", "2 to 4 m", "over 4 m"]

# ---------------------------------------------------------------- data ----


def hourly(df):
    """Average onto whole hours; directions (dp, dm) as circular means."""
    out = {}
    for col in df.columns:
        by_hour = df[col].dropna().groupby(lambda t: t.round("h"))
        if col in ("dp", "dm"):
            rad = np.deg2rad(df[col].dropna())
            s = np.sin(rad).groupby(lambda t: t.round("h")).mean()
            co = np.cos(rad).groupby(lambda t: t.round("h")).mean()
            out[col] = np.rad2deg(np.arctan2(s, co)) % 360
        else:
            out[col] = by_hour.mean()
    return pd.DataFrame(out)


def build_table(refresh=False):
    """One row per hour, columns like buoy_hs, mop_hs, ndbc_hs."""
    buoy = c.load_buoy_waves(refresh)
    start, end = buoy.index[0], buoy.index[-1]
    mop = c.load_mop(start, end, refresh)
    ndbc = c.load_ndbc(start, end, refresh)
    table = pd.concat(
        [
            hourly(buoy).add_prefix("buoy_"),
            hourly(mop).add_prefix("mop_"),
            hourly(ndbc).add_prefix("ndbc_"),
        ],
        axis=1,
        sort=True,
    )
    return table[(table.index >= start.floor("h")) & (table.index <= end.ceil("h"))]


def compare(other, buoy, circular=False):
    """How another source differs from the Klamath-Yurok Buoy over their shared hours."""
    d = pd.concat([other, buoy], axis=1).dropna()
    diff = d.iloc[:, 0] - d.iloc[:, 1]
    if circular:
        diff = (diff + 180) % 360 - 180
    return {
        "hours": len(d),
        "bias": diff.mean(),
        "rmse": np.sqrt((diff**2).mean()),
        "r": np.nan if circular else d.iloc[:, 0].corr(d.iloc[:, 1]),
    }


# --------------------------------------------------------------- plots ----


def shades(color):
    """Three steps of one hue, light to dark, for small to large waves."""
    rgb = np.array(mcolors.to_rgb(color))
    return [tuple(rgb), tuple(rgb * 0.68), tuple(rgb * 0.4)]


def rose_shares(hs, dp):
    """Percent of hours in each direction sector, split by wave-height class."""
    sector = (((dp + SECTOR / 2) % 360) // SECTOR).astype(int)
    size = pd.cut(hs, HS_EDGES, labels=False, right=False)
    counts = pd.crosstab(sector, size).reindex(
        index=range(360 // SECTOR), columns=range(len(HS_LABELS)), fill_value=0
    )
    return 100 * counts / len(hs)


def draw_rose(ax, shares, color, name, r_max):
    angles = np.deg2rad(np.arange(0, 360, SECTOR))
    bottom = np.zeros(len(angles))
    for k, shade in enumerate(shades(color)):
        ax.bar(
            angles,
            shares[k].values,
            width=np.deg2rad(SECTOR),
            bottom=bottom,
            color=shade,
            edgecolor="white",
            lw=0.6,
            zorder=3,
        )
        bottom += shares[k].values
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_thetagrids(range(0, 360, 45), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"])
    ticks = np.arange(10, r_max + 1, 10)
    ax.set_rgrids(ticks, [f"{t:.0f}%" for t in ticks], angle=135, color=c.INK_2, fontsize=8)
    ax.set_ylim(0, r_max)
    ax.spines["polar"].set_edgecolor(c.AXIS)
    ax.set_title(name, loc="center", pad=14)


def fig1_height_record(table):
    """Wave height through the record, then a wave rose for each source."""
    fig = plt.figure(figsize=(12, 9), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.2)
    top, bottom = fig.subfigures(2, 1, height_ratios=[1, 1.25], hspace=0.06)

    ax = top.subplots()
    for name, key, color in SOURCES:
        s = table[f"{key}_hs"].dropna()
        ax.plot(c.local_naive(s.index), s.values, color=color, lw=1.1, label=name)
    ax.set_title("Significant wave height")
    ax.set_ylabel("m")
    ax.set_ylim(0, None)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.xaxis.set_minor_locator(mdates.DayLocator(bymonthday=[8, 15, 22]))
    ax.set_xlabel("Pacific local time")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper left", ncols=3)

    # Roses use only the hours when all three sources reported, so they compare like with like.
    cols = [f"{key}_{var}" for _, key, _ in SOURCES for var in ("hs", "dp")]
    shared = table[cols].dropna()
    roses = {
        key: rose_shares(shared[f"{key}_hs"], shared[f"{key}_dp"]) for _, key, _ in SOURCES
    }
    r_max = 5 * np.ceil(max(r.sum(axis=1).max() for r in roses.values()) / 5)
    axes = bottom.subplots(1, 3, subplot_kw={"projection": "polar"})
    for ax, (name, key, color) in zip(axes, SOURCES[::-1]):
        draw_rose(ax, roses[key], color, name, r_max)
    bottom.suptitle(
        "Wave height by the direction the peak waves come from\n",
        x=0.01,
        ha="left",
        fontweight="bold",
        fontsize=11,
    )
    greys = shades("#b0b0b0")
    fig.legend(
        [plt.Rectangle((0, 0), 1, 1, color=g) for g in greys],
        HS_LABELS,
        title=(
            f"Share of the {len(shared):,} hours when all three reported, in {SECTOR}° sectors.\n"
            "Darker shade = bigger waves, in each source's own color."
        ),
        loc="outside lower center",
        ncols=3,
    )
    c.save(fig, "s02_fig1_wave_height_record.png")


def fig2_height_scatter(table):
    top = np.ceil(table[["buoy_hs", "mop_hs", "ndbc_hs"]].max().max())
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 5.2), sharex=True, sharey=True)
    for ax, (name, key, color) in zip(axes, SOURCES[1::-1]):
        d = table[["buoy_hs", f"{key}_hs"]].dropna()
        st = compare(table[f"{key}_hs"], table["buoy_hs"])
        ax.plot([0, top], [0, top], color=c.AXIS, lw=1.0, zorder=1)
        ax.scatter(
            d["buoy_hs"], d[f"{key}_hs"], s=7, color=color, alpha=0.35, lw=0, zorder=2
        )
        c.titled(
            ax,
            name,
            f"{st['hours']:,} hours, bias {c.signed(st['bias'])} m, "
            f"RMSE {st['rmse']:.2f} m, r = {st['r']:.2f}",
        )
        ax.set_xlabel("Klamath-Yurok Buoy wave height (m)")
        ax.set_ylabel(f"{name.split(' (')[0]} wave height (m)")
        ax.set_xlim(0, top)
        ax.set_ylim(0, top)
        ax.set_aspect("equal")
        ax.yaxis.set_tick_params(labelleft=True)
        ax.text(top * 0.98, top * 0.9, "equal", color=c.INK_2, fontsize=9, ha="right")
    fig.suptitle(
        "Wave height against the Klamath-Yurok Buoy, hour by hour",
        x=0.01,
        y=0.98,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    c.save(fig, "s02_fig2_wave_height_scatter.png")


def fig3_month(table, month):
    start, end = c.month_window(month)
    t = table[(table.index >= start) & (table.index < end)]
    panels = [
        ("hs", "Significant wave height", "m", "line"),
        ("tp", "Peak period", "s", "dots"),
        ("dp", "Peak direction (where the waves come from)", "degrees", "dots"),
    ]
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, (var, title, unit, kind) in zip(axes, panels):
        for name, key, color in SOURCES:
            s = t[f"{key}_{var}"].dropna()
            x = c.local_naive(s.index)
            if kind == "line":
                ax.plot(x, s.values, color=color, lw=1.4, label=name)
            else:
                ax.scatter(x, s.values, s=9, color=color, lw=0, label=name)
        ax.set_title(title)
        ax.set_ylabel(unit)
    axes[0].set_ylim(0, None)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles[::-1], labels[::-1], loc="upper right", ncols=3, bbox_to_anchor=(0.99, 1.0)
    )
    axes[2].set_yticks([180, 225, 270, 315, 360])
    axes[2].set_yticklabels(["S 180", "SW 225", "W 270", "NW 315", "N 360"])
    c.date_axis(axes[2])
    axes[2].set_xlim(start.tz_localize(None), end.tz_localize(None))
    fig.suptitle(
        f"Waves up close, {c.month_label(month)}", x=0.01, ha="left", fontweight="bold"
    )
    fig.tight_layout()
    c.save(fig, "s02_fig3_month_height_period_direction.png")


# ---------------------------------------------------------------- main ----


def print_summary(table):
    print("\nDifference from the Klamath-Yurok Buoy (other source minus buoy)")
    checks = [
        ("wave height (m)", "hs", "hs", False),
        ("peak period (s)", "tp", "tp", False),
        ("mean period (s)", "ta", "tm", False),
        ("peak direction (deg)", "dp", "dp", True),
    ]
    rows = []
    for label, other_var, buoy_var, circular in checks:
        for name, key, _ in SOURCES[1::-1]:
            st = compare(table[f"{key}_{other_var}"], table[f"buoy_{buoy_var}"], circular)
            rows.append({"measure": label, "source": name, **st})
    print(pd.DataFrame(rows).set_index(["measure", "source"]).round(2).to_string())

    print("\nWave height difference by how big the waves were at the Klamath-Yurok Buoy")
    size = pd.cut(
        table["buoy_hs"], [0, 2, 4, np.inf], labels=["under 2 m", "2 to 4 m", "over 4 m"]
    )
    rows = []
    for label in size.cat.categories:
        part = table[size == label]
        for name, key, _ in SOURCES[1::-1]:
            st = compare(part[f"{key}_hs"], part["buoy_hs"])
            rows.append({"buoy waves": label, "source": name, **st})
    print(pd.DataFrame(rows).set_index(["buoy waves", "source"]).round(2).to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--month", default="2026-11", help="month for figure 3, YYYY-MM")
    parser.add_argument("--refresh", action="store_true", help="download data again")
    args = parser.parse_args()

    c.apply_style()
    c.DATA.mkdir(exist_ok=True)
    c.FIGURES.mkdir(exist_ok=True)

    table = build_table(args.refresh)
    print(f"Buoy waves: {table.index[0]:%Y-%m-%d} to {table.index[-1]:%Y-%m-%d}")
    fig1_height_record(table)
    fig2_height_scatter(table)
    fig3_month(table, args.month)
    print_summary(table)


if __name__ == "__main__":
    main()
