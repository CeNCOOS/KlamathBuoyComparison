"""Section 1: is warm water at the Klamath-Yurok Buoy tied to the river?

The river leaves the mouth on the ebb, so if the buoy sees river water its
temperature should follow the tide. This script makes five figures:

  1. A month of buoy temperature above the predicted tide.
  2. Temperature change over each ebb and flood, against the tidal range.
  3. Temperature minus its daily average (the "anomaly"), above the tide.
  4. How the anomaly lines up with the time of day and with the tide.
  5. The tidal pattern month by month, with the river temperature for context.

Run:  python s01_river_tides.py [--month 2026-08] [--refresh]
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as c

NIGHT_START, NIGHT_END = 21, 6  # local hours counted as night (9 pm to 6 am)


# ---------------------------------------------------------------- data ----


def build_table(refresh=False):
    """Hourly buoy table with the tide, daily average, anomaly and tidal timing."""
    buoy = c.load_buoy(refresh)
    start = buoy.index[0] - pd.Timedelta(days=2)
    end = buoy.index[-1] + pd.Timedelta(days=2)
    tide = c.load_tides(start, end, refresh)
    hilo = c.load_high_low(start, end, refresh)
    river = c.load_river(start, end, refresh)

    t = c.to_hours(buoy.index)
    buoy["tide"] = np.interp(t, c.to_hours(tide.index), tide.values)

    # Daily average: a 25-hour mean centred on each sample. It spans one full
    # day and one full tidal day, so it holds neither cycle.
    buoy["daily_mean"] = buoy["sst"].rolling("25h", center=True, min_periods=20).mean()
    buoy["anom"] = buoy["sst"] - buoy["daily_mean"]

    local = buoy.index.tz_convert(c.LOCAL_TZ)
    buoy["local_hour"] = local.hour
    buoy["night"] = (local.hour >= NIGHT_START) | (local.hour < NIGHT_END)
    buoy["month"] = local.strftime("%Y-%m")

    # Hours from the nearest predicted low water (negative = before, ebbing).
    lows = c.to_hours(hilo.index[hilo["type"] == "L"])
    i = np.clip(np.searchsorted(lows, t), 1, len(lows) - 1)
    before, after = t - lows[i - 1], t - lows[i]
    buoy["h_from_low"] = np.where(np.abs(before) < np.abs(after), before, after)
    return buoy, tide, hilo, river


def ebb_flood_changes(buoy, hilo):
    """Temperature change and tidal range for every ebb and flood."""
    t, e = c.to_hours(buoy.index), c.to_hours(hilo.index)
    i = np.clip(np.searchsorted(t, e), 1, len(t) - 1)
    gap = np.minimum(np.abs(t[i] - e), np.abs(t[i - 1] - e))

    ev = hilo.copy()
    ev["sst"] = np.interp(e, t, buoy["sst"].values)
    ev.loc[gap > 1.0, "sst"] = np.nan  # no buoy sample within an hour
    ev["dT"] = ev["sst"].diff()  # this high/low minus the one before it
    ev["range"] = ev["height"].diff().abs()
    ev["kind"] = ev["type"].map({"L": "ebb", "H": "flood"})  # named by where it ends
    ev["month"] = ev.index.tz_convert(c.LOCAL_TZ).strftime("%Y-%m")
    return ev.dropna(subset=["dT"])


def binned_mean(x, y, bins):
    """Mean of y in each bin of x, with a 95% interval (1.96 standard errors)."""
    g = y.groupby(pd.cut(x, bins), observed=False)
    out = pd.DataFrame({"mean": g.mean(), "n": g.count(), "se": g.sem()})
    out["x"] = [b.mid for b in out.index]
    out["lo"] = out["mean"] - 1.96 * out["se"]
    out["hi"] = out["mean"] + 1.96 * out["se"]
    return out.reset_index(drop=True)


def cycle_fit(df):
    """Share of anomaly variance explained by the daily cycle and by the tide.

    Least squares on a 24 h + 12 h daily wave and one wave per tidal cycle,
    fitted together so each is judged with the other accounted for.
    """
    d = df.dropna(subset=["anom"])
    y = d["anom"].values
    day = 2 * np.pi * (d["local_hour"].values + 0.5) / 24
    tid = 2 * np.pi * d["h_from_low"].values / 12.42
    daily = [np.cos(day), np.sin(day), np.cos(2 * day), np.sin(2 * day)]
    tidal = [np.cos(tid), np.sin(tid)]

    def fit(cols):
        X = np.column_stack([np.ones(len(y)), *cols])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        return beta, 1 - ((y - X @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()

    beta, r2_both = fit(daily + tidal)
    amp = np.hypot(beta[-2], beta[-1])
    warmest = (np.arctan2(beta[-1], beta[-2]) / (2 * np.pi) * 12.42 + 6.21) % 12.42 - 6.21
    return {
        "r2_daily": fit(daily)[1],
        "r2_tide": fit(tidal)[1],
        "r2_both": r2_both,
        "tide_amp": amp,
        "warmest_h_from_low": warmest,
    }


# --------------------------------------------------------------- plots ----


def tide_panel(ax, tide, start, end):
    tm = tide[(tide.index >= start) & (tide.index < end)]
    ax.plot(c.local_naive(tm.index), tm.values, color=c.INK_2, lw=1.2)
    ax.set_title(f"Predicted tide at {c.TIDE_STATION_NAME} (NOAA {c.TIDE_STATION})")
    ax.set_ylabel("m above MLLW")
    c.date_axis(ax)
    ax.set_xlim(start.tz_localize(None), end.tz_localize(None))


def fig1_month(buoy, tide, month):
    start, end = c.month_window(month)
    b = buoy[(buoy.index >= start) & (buoy.index < end)]
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11, 5.6), sharex=True, height_ratios=[1.5, 1]
    )
    ax1.plot(c.local_naive(b.index), b["sst"], color=c.BLUE, label="Hourly")
    ax1.plot(
        c.local_naive(b.index), b["daily_mean"], color=c.INK, lw=1.2, label="Daily average"
    )
    ax1.set_title(f"Klamath-Yurok Buoy water temperature, {c.month_label(month)}")
    ax1.set_ylabel("°C")
    ax1.legend(loc="upper right", ncols=2)
    tide_panel(ax2, tide, start, end)
    fig.tight_layout()
    c.save(fig, "s01_fig1_month_sst_tide.png")


def fig2_tidal_range(ev, month):
    e = ev[ev["month"] == month]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.2), sharey=True, sharex=True)
    panels = [
        ("ebb", "Ebbs: high water to the next low"),
        ("flood", "Floods: low water to the next high"),
    ]
    for ax, (kind, title) in zip(axes, panels):
        d = e[e["kind"] == kind]
        c.zero_line(ax)
        ax.scatter(
            d["range"], d["dT"], s=34, color=c.BLUE, edgecolor="white", lw=0.8, zorder=3
        )
        ax.set_xlabel("Tidal range (m)")
        c.titled(
            ax,
            title,
            f"{len(d)} {kind}s, {(d['dT'] > 0).mean():.0%} warmed, "
            f"mean change {c.signed(d['dT'].mean())} °C",
        )
    axes[0].set_ylabel("Temperature change (°C)")
    fig.suptitle(
        f"Temperature change across each tide, {c.month_label(month)}",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    c.save(fig, "s01_fig2_temp_change_vs_tidal_range.png")


def fig3_anomaly_month(buoy, tide, month):
    start, end = c.month_window(month)
    b = buoy[(buoy.index >= start) & (buoy.index < end)]
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(11, 5.6), sharex=True, height_ratios=[1.5, 1]
    )
    c.zero_line(ax1)
    ax1.plot(c.local_naive(b.index), b["anom"], color=c.BLUE)
    ax1.set_title(f"Temperature minus its daily average, {c.month_label(month)}")
    ax1.set_ylabel("°C from daily average")
    tide_panel(ax2, tide, start, end)
    fig.tight_layout()
    c.save(fig, "s01_fig3_anomaly_month.png")


def tide_phase_axis(ax):
    ax.set_xlim(-6, 6)
    ax.set_xticks(range(-6, 7, 2))
    ax.set_xlabel("Hours from low water\n← ebbing        flooding →")


def band_line(ax, comp, color, label=None):
    ax.fill_between(comp["x"], comp["lo"], comp["hi"], color=color, alpha=0.15, lw=0)
    ax.plot(comp["x"], comp["mean"], color=color, label=label)


def fig4_daily_vs_tidal(buoy, month):
    b = buoy[buoy["month"] == month].dropna(subset=["anom"])
    phase_bins = np.arange(-6.5, 7, 1)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), sharey=True)

    ax = axes[0]
    c.zero_line(ax)
    band_line(ax, binned_mean(b["local_hour"] + 0.5, b["anom"], np.arange(0, 25)), c.BLUE)
    ax.set_title("By time of day")
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 6))
    ax.set_xlabel("Pacific local hour")
    ax.set_ylabel("°C from daily average")

    ax = axes[1]
    c.zero_line(ax)
    band_line(ax, binned_mean(b["h_from_low"], b["anom"], phase_bins), c.BLUE)
    ax.set_title("By tide")
    tide_phase_axis(ax)

    # Same tidal view for night and day samples apart, each around its own mean,
    # so a pattern made by afternoon sun would vanish at night.
    ax = axes[2]
    c.zero_line(ax)
    wide_bins = np.arange(-7, 8, 2)
    groups = [(True, c.INK, "Night (9 pm to 6 am)"), (False, c.ORANGE, "Day")]
    for is_night, color, label in groups:
        d = b[b["night"] == is_night]
        comp = binned_mean(d["h_from_low"], d["anom"] - d["anom"].mean(), wide_bins)
        band_line(ax, comp, color, label)
    ax.set_title("By tide, night and day apart")
    ax.legend(loc="upper left")
    tide_phase_axis(ax)

    fig.suptitle(
        f"Average departure from the daily average, {c.month_label(month)}",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    c.save(fig, "s01_fig4_anomaly_daily_vs_tidal.png")


def full_months(buoy, min_days=25):
    days = buoy.groupby("month")["sst"].apply(lambda s: s.index.normalize().nunique())
    return list(days[days >= min_days].index)


def monthly_context(buoy, river, month):
    r = river[river.index.strftime("%Y-%m") == month]
    return {
        "buoy_temp": buoy.loc[buoy["month"] == month, "sst"].mean(),
        "river_temp": r["river_temp"].mean(),
        "discharge_cfs": r["discharge_cfs"].mean(),
    }


def fig5_by_month(buoy, river):
    months = full_months(buoy)
    fig, axes = plt.subplots(
        1, len(months), figsize=(3.1 * len(months), 4.3), sharey=True, squeeze=False
    )
    for ax, month in zip(axes[0], months):
        b = buoy[buoy["month"] == month].dropna(subset=["anom"])
        c.zero_line(ax)
        band_line(ax, binned_mean(b["h_from_low"], b["anom"], np.arange(-6.5, 7, 1)), c.BLUE)
        ctx = monthly_context(buoy, river, month)
        diff = ctx["river_temp"] - ctx["buoy_temp"]
        c.titled(
            ax,
            pd.Period(month).strftime("%B"),
            f"River {abs(diff):.1f} °C {'warmer' if diff > 0 else 'colder'} than buoy\n"
            f"{ctx['river_temp']:.1f} vs {ctx['buoy_temp']:.1f} °C, "
            f"flow {ctx['discharge_cfs']:,.0f} cfs",
        )
        tide_phase_axis(ax)
    axes[0][0].set_ylabel("°C from daily average")
    fig.suptitle(
        "Tidal pattern in buoy temperature, month by month",
        x=0.01,
        ha="left",
        fontweight="bold",
    )
    fig.tight_layout()
    c.save(fig, "s01_fig5_tidal_pattern_by_month.png")


# ---------------------------------------------------------------- main ----


def print_summary(buoy, ev, river):
    print("\nSummary by month")
    rows = []
    for month in full_months(buoy):
        b = buoy[buoy["month"] == month]
        e = ev[ev["month"] == month]
        ebb = e[e["kind"] == "ebb"]
        rows.append(
            {
                "month": month,
                **monthly_context(buoy, river, month),
                "ebbs": len(ebb),
                "ebbs_warmed": (ebb["dT"] > 0).mean(),
                "ebb_mean_dT": ebb["dT"].mean(),
                **cycle_fit(b),
            }
        )
    print(pd.DataFrame(rows).set_index("month").round(2).T.to_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--month", default="2026-08", help="month to plot, YYYY-MM")
    parser.add_argument("--refresh", action="store_true", help="download data again")
    args = parser.parse_args()

    c.apply_style()
    c.DATA.mkdir(exist_ok=True)
    c.FIGURES.mkdir(exist_ok=True)

    buoy, tide, hilo, river = build_table(args.refresh)
    if args.month not in set(buoy["month"]):
        parser.error(f"no buoy temperature in {args.month}")
    ev = ebb_flood_changes(buoy, hilo)

    print(f"Buoy temperature: {buoy.index[0]:%Y-%m-%d} to {buoy.index[-1]:%Y-%m-%d}")
    fig1_month(buoy, tide, args.month)
    fig2_tidal_range(ev, args.month)
    fig3_anomaly_month(buoy, tide, args.month)
    fig4_daily_vs_tidal(buoy, args.month)
    fig5_by_month(buoy, river)
    print_summary(buoy, ev, river)


if __name__ == "__main__":
    main()
