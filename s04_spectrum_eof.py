"""Section 4: how much of the buoy's temperature swing is daily (diel) warming?

Two ways of pulling the sun apart from the tide:

  Spectrum. The sun repeats every 24.0 hours. The moon's tides repeat every
  12.4 and 25.8 hours. A power spectrum shows which of those periods the
  temperature actually varies at.

  EOF by hour of day. Each day becomes one row of 24 hourly temperatures
  (minus that day's average). The EOF finds the within-day shapes that
  repeat most often, and how strongly each one shows up on each day.

Figures:

  1. Power spectrum of buoy temperature.
  2. The spectrum close up around one day and half a day, above the tide's.
  3. The leading EOF patterns by hour of day.
  4. Every day by hour: measured, the daily warming mode, and the rest, with
     the times of the higher high and lower low tides.
  5. The size of daily warming through the record.

Run:  python s04_spectrum_eof.py [--refresh]
"""

import argparse

import matplotlib.dates as mdates
import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from scipy import signal, stats

import common as c

SEGMENT_DAYS = 30  # spectrum segment: long enough to split 24.0 h from 25.8 h, 12.0 h from 12.4 h
SMOOTH_DAYS = 15  # one spring-neap cycle, so the tide's effect on any one day averages out
PST = pd.Timedelta(hours=-8)  # fixed clock (no daylight saving) so every day has 24 hours

# Periods in hours. The K1 tide (23.93 h) cannot be told from 24.0 h in a record this long.
SUN_DAY, MOON_DAY = 24.0, 25.82  # sun; O1 tide
MOON_HALF, SUN_HALF = 12.42, 12.0  # M2 tide; S2 tide and the sun's second harmonic

WARM_COOL = LinearSegmentedColormap.from_list(
    "warm_cool", ["#0b4a94", c.BLUE, "#eeeeee", c.ORANGE, "#a8400f"]
)


# ---------------------------------------------------------------- data ----


def hourly_temperature(refresh=False):
    """Buoy temperature on whole hours (UTC), short gaps filled, with the tide alongside."""
    sst = c.load_buoy(refresh)["sst"].resample("1h").mean().interpolate(limit=6).dropna()
    tide = c.load_tides(
        sst.index[0] - pd.Timedelta(days=2), sst.index[-1] + pd.Timedelta(days=2), refresh
    )
    table = sst.to_frame("sst")
    table["tide"] = np.interp(c.to_hours(sst.index), c.to_hours(tide.index), tide.values)
    # Same "daily average" as section 1: a 25-hour mean centred on each hour.
    table["anom"] = table["sst"] - table["sst"].rolling(25, center=True, min_periods=20).mean()
    return table


def spectrum(values):
    """Welch power spectrum of an hourly series: frequency (cycles per day), power, 95% range."""
    n = SEGMENT_DAYS * 24
    f, p = signal.welch(values, fs=24, nperseg=n, noverlap=n // 2, window="hann", detrend="linear")
    k = (len(values) - n) // (n // 2) + 1  # number of half-overlapping segments
    dof = 36 * k**2 / (19 * k - 1)  # Hann window, 50% overlap (Percival and Walden)
    low, high = dof / stats.chi2.ppf([0.975, 0.025], dof)
    return f[1:], p[1:], (low, high), k


def at_period(f, p, hours):
    return p[np.argmin(np.abs(f - 24 / hours))]


def band_variance(f, p, low, high):
    keep = (f >= low) & (f < high)
    return p[keep].sum() * (f[1] - f[0])


def day_by_hour(table):
    """Days (rows) by hour of day in Pacific Standard Time (columns), complete days only."""
    clock = (table.index + PST).tz_localize(None)
    frame = pd.DataFrame({"day": clock.normalize(), "hour": clock.hour})
    for name in ("anom", "sst"):
        frame[name] = table[name].values
    anom = frame.pivot(index="day", columns="hour", values="anom").dropna()
    sst = frame.pivot(index="day", columns="hour", values="sst").reindex(anom.index)
    return anom, sst


def extreme_tide_times(table, kind, refresh=False):
    """Clock time (PST) of each higher high tide (kind "H") or lower low tide (kind "L").

    The higher high tide is the taller of each pair of high tides; the lower
    low tide is the lower of each pair of low tides. Returns day and decimal
    hour, with a blank row wherever the line should break: when the time wraps
    past midnight, or when the more extreme tide of the pair switches from one
    tide to the other.
    """
    hilo = c.load_high_low(
        table.index[0] - pd.Timedelta(days=2), table.index[-1] + pd.Timedelta(days=2), refresh
    )
    tides = hilo[hilo["type"] == kind]
    height = tides["height"] if kind == "H" else -tides["height"]
    extreme = tides[(height > height.shift(1)) & (height > height.shift(-1))]
    clock = (extreme.index + PST).tz_localize(None)
    out = pd.DataFrame({"day": clock.normalize(), "hour": clock.hour + clock.minute / 60})
    jump = out["hour"].diff().abs() > 3
    out.loc[jump, "segment"] = 1
    out["segment"] = out["segment"].fillna(0).cumsum()
    rows = []
    for _, part in out.groupby("segment"):
        rows += [part, pd.DataFrame({"day": [part["day"].iloc[-1]], "hour": [np.nan]})]
    return pd.concat(rows, ignore_index=True)[["day", "hour"]]


def eof(anom):
    """EOFs of the day-by-hour table.

    Each row already has its own daily average removed. The average day is NOT
    removed, so that mode 1 holds the whole daily cycle and its amplitude on
    each day is that day's daily warming (not its departure from a typical day).

    Returns patterns (mode x hour, deg C on a typical day), amplitudes
    (day x mode, 1 = typical day), and each mode's share of the variation.
    """
    u, s, vt = np.linalg.svd(anom.values, full_matrices=False)
    typical = s / np.sqrt(len(anom))
    patterns, amps = vt * typical[:, None], u * np.sqrt(len(anom))
    flip = np.sign(patterns[:, 12:18].sum(axis=1))  # make each mode positive in the afternoon
    patterns, amps = patterns * flip[:, None], amps * flip
    share = s**2 / np.sum(s**2)
    return patterns, pd.DataFrame(amps, index=anom.index), share


def daily_sizes(anom, sst, patterns, amps):
    """Per day: the total swing and the part that belongs to the daily warming mode."""
    swing = patterns[0].max() - patterns[0].min()
    out = pd.DataFrame(
        {
            "total": sst.max(axis=1) - sst.min(axis=1),  # warmest minus coolest hour
            "diel": amps[0] * swing,  # afternoon peak minus dawn low, in mode 1
        }
    )
    mode1 = np.outer(amps[0], patterns[0])
    out["var_all"] = (anom.values**2).mean(axis=1)
    out["var_diel"] = (mode1**2).mean(axis=1)
    return out


# ------------------------------------------------------------- figures ----


def period_ticks(ax, hours, labels):
    ax.set_xticks([24 / h for h in hours], labels=labels)
    ax.xaxis.set_minor_locator(plt.NullLocator())


def mark_period(ax, hours, text, y=0.97, ha="left"):
    ax.axvline(24 / hours, color=c.AXIS, lw=1.0, zorder=1)
    ax.annotate(
        text, xy=(24 / hours, y), xycoords=("data", "axes fraction"),
        xytext=(4 if ha == "left" else -4, 0), textcoords="offset points",
        ha=ha, va="top", fontsize=8.5, color=c.INK_2,
    )


def fig1_spectrum(f, p, ci, shares):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    mark_period(ax, SUN_DAY, "24 h\nthe sun", ha="right")
    mark_period(ax, MOON_HALF, "12.4 h tide\nand 12 h")
    ax.loglog(f, p, color=c.BLUE, lw=1.5)

    # 95% range: on a log axis the same bar applies to every point.
    x, y = 6.5, 0.4
    ax.plot([x, x], [y * ci[0], y * ci[1]], color=c.INK_2, lw=1.2)
    ax.plot([x], [y], "o", color=c.INK_2, ms=3.5)
    ax.annotate(
        "95% range\nof any point", xy=(x, y), xytext=(7, 0), textcoords="offset points",
        va="center", fontsize=8.5, color=c.INK_2,
    )

    period_ticks(
        ax, [720, 240, 120, 48, 24, 12, 6, 3],
        ["30 days", "10 days", "5 days", "2 days", "1 day", "12 h", "6 h", "3 h"],
    )
    ax.set_xlim(f[0], 12)
    ax.set_xlabel("Period (how long one cycle takes)")
    ax.set_ylabel("Power spectral density\n(°C² per cycle per day)")
    c.titled(
        ax,
        "Buoy temperature varies most over days to weeks; the one sharp peak is at 24 hours",
        f"Share of all variation: slower than 2 days {shares['slow']:.0%}, "
        f"around 1 day {shares['day']:.0%}, around half a day {shares['half']:.0%}, "
        f"faster than 10 hours {shares['fast']:.0%}",
    )
    fig.tight_layout()
    c.save(fig, "s04_fig1_temperature_spectrum.png")


def fig2_sun_or_tide(f, p_temp, p_tide):
    bands = [
        ("Around one day", (0.8, 1.2), [28, 26, 24, 22, 20],
         [(MOON_DAY, "25.8 h\ntide only", "right"), (SUN_DAY, "24 h: sun\n(and a tide)", "left")]),
        ("Around half a day", (1.8, 2.2), [13, 12.5, 12, 11.5, 11],
         [(MOON_HALF, "12.4 h\nmain tide", "right"), (SUN_HALF, "12 h: sun\n(and a small tide)", "left")]),
    ]
    rows = [
        ("Buoy temperature", p_temp, c.BLUE, "°C² per cycle per day"),
        (f"Predicted tide, {c.TIDE_STATION_NAME}", p_tide, c.INK_2, "m² per cycle per day"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.6), sharex="col")
    for col, (band, (low, high), ticks, marks) in enumerate(bands):
        keep = (f >= low - 1e-9) & (f <= high + 1e-9)
        for row, (name, p, color, unit) in enumerate(rows):
            ax = axes[row, col]
            for hours, text, ha in marks:
                mark_period(ax, hours, text if row == 0 else "", ha=ha)
            ax.plot(f[keep], p[keep], "-o", color=color, lw=1.5, ms=3.5)
            ax.set_ylim(0, p[keep].max() * 1.45)
            ax.set_title(f"{name}: {band.lower()}")
            ax.set_ylabel(unit)
        axes[1, col].set_xlabel("Period (hours)")
        period_ticks(axes[1, col], ticks, [f"{t:g}" for t in ticks])
        for ax in axes[:, col]:
            ax.set_xlim(low, high)
    fig.suptitle(
        "The 24-hour peak belongs to the sun: the tide's 25.8-hour peak is missing "
        "and its 12.4-hour peak is small",
        x=0.01, y=0.985, ha="left", fontsize=12, fontweight="bold",
    )
    fig.text(
        0.01, 0.925,
        "Top: buoy temperature. Bottom: the tide, to show where its peaks sit. "
        "Left and right panels have different vertical scales.",
        color=c.INK_2, fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    c.save(fig, "s04_fig2_spectrum_sun_or_tide.png")


def hour_axis(ax):
    ax.set_xlim(0, 23)
    ax.set_xticks([0, 6, 12, 18], labels=["midnight", "6 am", "noon", "6 pm"])
    ax.set_xlabel("Hour of day (Pacific Standard Time)")


def fig3_patterns(patterns, share):
    hours = np.arange(24)
    names = ["Mode 1: the daily warming cycle", "Mode 2", "Mode 3"]
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True)
    for k, ax in enumerate(axes):
        c.zero_line(ax)
        ax.plot(hours, patterns[k], color=c.BLUE if k == 0 else c.INK_2, lw=1.8)
        c.titled(ax, names[k], f"{share[k]:.0%} of within-day variation")
        hour_axis(ax)
    axes[0].set_ylabel("°C from the daily average\non a typical day")
    cool, warm = patterns[0].argmin(), patterns[0].argmax()
    fig.suptitle(
        f"One within-day shape stands out: coolest near {cool} am, warmest near {warm - 12} pm",
        x=0.01, y=0.98, ha="left", fontsize=12, fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    c.save(fig, "s04_fig3_eof_patterns.png")


def fig4_split(anom, patterns, amps, high_tide, low_tide):
    mode1 = np.outer(amps[0], patterns[0])
    panels = [
        ("Measured: temperature minus its daily average", anom.values),
        ("Mode 1: the daily warming cycle", mode1),
        ("Everything else: tide, weather, passing water masses", anom.values - mode1),
    ]
    days = mdates.date2num(anom.index)
    x = np.append(days, days[-1] + 1)
    y = np.arange(25)
    limit = 2.0
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), sharex=True, sharey=True)
    for ax, (title, values) in zip(axes, panels):
        mesh = ax.pcolormesh(x, y, values.T, cmap=WARM_COOL, vmin=-limit, vmax=limit, rasterized=True)
        ax.set_title(title)
        ax.set_yticks([0, 6, 12, 18, 24], labels=["midnight", "6 am", "noon", "6 pm", "midnight"])
        ax.grid(False)
    # Tide times on the measured and leftover panels. Each day is one column,
    # so the lines sit at the middle of the column.
    tides = [
        (high_tide, "-", "Higher high tide"),
        (low_tide, (0, (3, 2)), "Lower low tide"),
    ]
    halo = [patheffects.withStroke(linewidth=3, foreground="white")]
    for ax in (axes[0], axes[2]):
        for times, style, _ in tides:
            shown = times[(times["day"] >= anom.index[0]) & (times["day"] <= anom.index[-1])]
            ax.plot(
                mdates.date2num(shown["day"]) + 0.5, shown["hour"], color=c.INK, lw=1.3,
                ls=style, path_effects=halo,
            )
    axes[0].legend(
        handles=[Line2D([], [], color=c.INK, lw=1.3, ls=style, label=label) for _, style, label in tides],
        title=f"Predicted tide time\n({c.TIDE_STATION_NAME})", alignment="left",
        loc="upper left", bbox_to_anchor=(1.01, 1.02), handlelength=2.4,
    )
    axes[1].set_ylabel("Hour of day (Pacific Standard Time)")
    axes[2].xaxis_date()
    axes[2].xaxis.set_major_locator(mdates.MonthLocator())
    axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    bar = fig.colorbar(mesh, ax=axes, shrink=0.5, pad=0.02, extend="both")
    bar.set_label("°C from the daily average")
    bar.outline.set_visible(False)
    fig.suptitle(
        "Every day by hour: the daily warming cycle, and what is left when it is taken out",
        x=0.01, y=0.94, ha="left", fontsize=12, fontweight="bold",
    )
    c.save(fig, "s04_fig4_day_by_hour_split.png")


def fig5_diel_size(sizes):
    smooth = sizes[["total", "diel"]].rolling(SMOOTH_DAYS, center=True, min_periods=8).mean()
    series = [
        ("total", "Total daily swing (warmest minus coolest hour)", c.INK_2),
        ("diel", "Daily warming (afternoon peak minus dawn low, mode 1)", c.BLUE),
    ]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    c.zero_line(ax)
    for key, label, color in series:
        ax.plot(sizes.index, sizes[key], color=color, lw=0.7, alpha=0.4)
        ax.plot(smooth.index, smooth[key], color=color, lw=2.0, label=label)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
    ax.set_ylabel("°C")
    ax.legend(loc="upper right")
    monthly = sizes["diel"].groupby(sizes.index.to_period("M")).agg(["mean", "size"])
    monthly = monthly[monthly["size"] >= 15]
    means = ", ".join(f"{m.strftime('%B')} {v:.1f}" for m, v in monthly["mean"].items())
    c.titled(
        ax,
        "Daily warming fades from summer to late autumn; the swing that is left is something else",
        f"Average daily warming (°C): {means}.\n"
        f"Thin lines: each day. Thick lines: {SMOOTH_DAYS}-day average. "
        "Below zero: the afternoon was cooler than dawn.",
    )
    fig.tight_layout()
    c.save(fig, "s04_fig5_daily_warming_size.png")


# ---------------------------------------------------------------- main ----


def print_summary(table, f, p_temp, p_tide, ci, segments, shares, share, sizes, patterns):
    print(f"\nHourly temperature: {table.index[0]:%Y-%m-%d} to {table.index[-1]:%Y-%m-%d}, "
          f"{len(table) / 24:.0f} days")
    print(f"Spectrum: {segments} half-overlapping {SEGMENT_DAYS}-day segments, "
          f"95% range x{ci[0]:.2f} to x{ci[1]:.2f}")
    print("Share of variation: " + ", ".join(f"{k} {v:.0%}" for k, v in shares.items()))

    print("\nSpectral peaks            temperature   tide")
    rows = [("24.0 h (sun, K1 tide)", SUN_DAY), ("25.8 h (O1 tide)", MOON_DAY),
            ("12.4 h (M2 tide)", MOON_HALF), ("12.0 h (sun, S2 tide)", SUN_HALF)]
    for name, hours in rows:
        print(f"  {name:<24}{at_period(f, p_temp, hours):>8.2f}{at_period(f, p_tide, hours):>9.2f}")
    side = ((f > 0.75) & (f < 0.88)) | ((f > 1.06) & (f < 1.25))
    floor = np.median(p_temp[side])
    tide_ratio = at_period(f, p_tide, SUN_DAY) / at_period(f, p_tide, MOON_DAY)
    excess = max(at_period(f, p_temp, MOON_DAY) - floor, 0)
    tidal_part = excess * tide_ratio / (at_period(f, p_temp, SUN_DAY) - floor)
    print(f"  background near one day {floor:.2f}; if the daily tide moved temperature as much at "
          f"23.9 h as at 25.8 h,\n  it would supply about {tidal_part:.0%} of the 24 h peak")
    print(f"  12.4 h over 12.0 h: tide {at_period(f, p_tide, MOON_HALF) / at_period(f, p_tide, SUN_HALF):.1f}x, "
          f"temperature {at_period(f, p_temp, MOON_HALF) / at_period(f, p_temp, SUN_HALF):.1f}x")

    print(f"\nEOF over {len(sizes)} complete days. Share of within-day variation: "
          + ", ".join(f"mode {k + 1} {share[k]:.0%}" for k in range(4)))
    print(f"Mode 1: coolest at {patterns[0].argmin()}:00, warmest at {patterns[0].argmax()}:00 PST")
    monthly = sizes.groupby(sizes.index.strftime("%Y-%m")).agg(
        days=("diel", "size"), total=("total", "mean"), diel=("diel", "mean"),
        var_all=("var_all", "sum"), var_diel=("var_diel", "sum"),
    )
    monthly["mode1_share"] = monthly.pop("var_diel") / monthly.pop("var_all")
    print("\nBy month: mean total swing (C), mean daily warming (C), mode 1 share of within-day variation")
    print(monthly.round(2).to_string())
    print(f"Days with daily warming below zero: {(sizes['diel'] < 0).mean():.0%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--refresh", action="store_true", help="download data again")
    args = parser.parse_args()

    c.apply_style()
    c.DATA.mkdir(exist_ok=True)
    c.FIGURES.mkdir(exist_ok=True)

    table = hourly_temperature(args.refresh)
    f, p_temp, ci, segments = spectrum(table["sst"].values)
    _, p_tide, _, _ = spectrum(table["tide"].values)
    total = band_variance(f, p_temp, 0, 99)
    shares = {
        "slow": band_variance(f, p_temp, 0, 0.5) / total,
        "day": band_variance(f, p_temp, 0.9, 1.1) / total,
        "half": band_variance(f, p_temp, 1.85, 2.1) / total,
        "fast": band_variance(f, p_temp, 2.4, 99) / total,
    }
    anom, sst = day_by_hour(table)
    patterns, amps, share = eof(anom)
    sizes = daily_sizes(anom, sst, patterns, amps)

    fig1_spectrum(f, p_temp, ci, shares)
    fig2_sun_or_tide(f, p_temp, p_tide)
    fig3_patterns(patterns, share)
    fig4_split(
        anom, patterns, amps,
        extreme_tide_times(table, "H", args.refresh), extreme_tide_times(table, "L", args.refresh),
    )
    fig5_diel_size(sizes)
    print_summary(table, f, p_temp, p_tide, ci, segments, shares, share, sizes, patterns)


if __name__ == "__main__":
    main()
