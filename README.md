# Klamath Yurok Backyard Buoy comparisons

The [Klamath Yurok Backyard Buoy](https://erddap.backyardbuoys.org/erddap/tabledap/backyardbuoys_klamath.html)
is a Sofar Spotter moored about 2 km off the mouth of the Klamath River in
northern California. The [Yurok Tribe Marine Department](https://www.yuroktribe.org/marine-department)
runs the buoy as part of [Backyard Buoys](https://backyardbuoys.org). It reports water temperature and waves every hour. This
page compares the buoy with other data sources to answer four questions:

1. Is warm water at the buoy tied to the river?
2. How do the buoy's waves compare with a wave model and the nearest offshore buoy?
3. Can satellite images show river water passing over the buoy?
4. How much of the buoy's daily temperature swing is the sun?

Data run from 30 June to 8 December 2026 (waves) and from 16 July (temperature).

**On this page:** [Summary](#summary) ·
[Sites and data](#sites-and-data) ·
[Temperature, tide and river](#temperature-tide-and-river) ·
[Waves](#waves) ·
[Satellite view of the river plume](#satellite-view-of-the-river-plume) ·
[How much of the daily swing is the sun?](#how-much-of-the-daily-swing-is-the-sun) ·
[Embed the live plot](#embed-the-live-plot) ·
[Reproduce](#reproduce) ·
[Credits and license](#credits-and-license)

## Summary

- **River water does reach the buoy when the river is high.** After flow rose
  above 4,000 cfs in mid-November, every clear satellite image shows murky
  river water spreading from the mouth over the buoy.
- **At low flow the river's mark on the buoy is small.** From July to October
  the satellite shows no plume at the buoy. The buoy's temperature does carry
  a small tidal signal (about 0.3 °C in August) that is warm when the river is
  warmer than the sea and cool when it is colder, which is what river water
  arriving after the ebb would do.
- **Most hour-to-hour temperature change is the daily cycle, not the tide.**
  In August the time of day explains 34% of it and the tide 11%. The
  temperature spectrum agrees: its one sharp peak is at 24 hours, and the
  tide's own 25.8-hour peak is missing.
- **Daily warming fades with the season.** It averaged 1.6 °C from dawn to
  afternoon in July, 0.8 °C in October, and was gone by mid-November. It makes
  up 50 to 60% of the buoy's total daily swing from July to October. From
  late November the buoy's temperature follows the tide instead: warmest near
  the higher high tide and coolest around the lower low tide.
- **The CDIP MOP wave model matches the buoy well** (wave height correlation
  0.97, average difference 0.10 m). The offshore NDBC buoy reads 0.36 m higher
  on average.
- **One thing to look into:** in the largest storm the buoy peaked near 7.9 m
  while the model and the offshore buoy both reached about 10 m.

## Sites and data

![Map of the Klamath-Yurok Buoy and the comparison sites](figures/s00_site_map.png)

| Site | Provides | Distance from buoy | Source |
|---|---|---|---|
| Klamath-Yurok Buoy (41.540 N, 124.104 W) | temperature, waves | | Backyard Buoys ERDDAP |
| Crescent City, NOAA 9419750 | predicted tide | 23.8 km | NOAA CO-OPS predictions |
| USGS 11530500, Klamath River near Klamath | river flow, river temperature | 10.9 km | USGS daily values |
| MOP point DN045 (15 m depth) | modelled waves | 0.7 km | CDIP MOP alongshore nowcast |
| NDBC 46027 St Georges | offshore waves | 40.6 km | NDBC, via CoastWatch ERDDAP |
| VIIRS Kd490, NOAA-20 and NOAA-21 | water murkiness in 750 m pixels, one midday pass a day each | covers the buoy | NOAA CoastWatch ERDDAP |
| Kd490 comparison point (41.460 N, 124.085 W) | a satellite pixel, not an instrument: coast away from the river | 9.0 km | same Kd490 data |

## Temperature, tide and river

The working theory is that warm water seen by the buoy comes from the river.
The river leaves the mouth on the ebb tide, so river water should show up at
the buoy as a temperature signal that follows the tide.

### A month of temperature and tide

![August water temperature at the buoy above the predicted tide](figures/s01_fig1_month_sst_tide.png)

August is the first full month of data and has the largest daily swings.
Temperature typically moves 2 to 3 °C within a day (up to nearly 5 °C), on top
of slower changes that last several days. By eye, the swings do not simply follow the tide.

### Temperature change across each tide

![Temperature change over each ebb and flood against tidal range](figures/s01_fig2_temp_change_vs_tidal_range.png)

Each dot is one ebb or one flood: how much the water warmed or cooled between
high and low water, against the size of that tide. If the ebb reliably brought
warm river water, the ebb dots would sit above zero. They do not. Of 59 August
ebbs, 56% warmed and the average change was −0.03 °C.

### Removing the daily average

![Temperature minus its daily average, above the tide](figures/s01_fig3_anomaly_month.png)

Subtracting each day's average removes the slow multi-day changes and leaves
only what happens within a day.

![Average departure from the daily average by time of day and by tide](figures/s01_fig4_anomaly_daily_vs_tidal.png)

- **Left: the daily cycle is the biggest signal.** The water is coolest around
  6 am (0.6 °C below the daily average) and warmest around 2 pm (0.8 °C above).
- **Middle: there is a smaller tidal pattern.** The water runs about 0.3 °C
  cool 3 to 5 hours before low water and about 0.3 °C warm 2 to 4 hours after.
- **Right: the tidal pattern is not the sun.** It looks the same in night-only
  and day-only samples.

Fitted together, the time of day explains 34% of the hour-to-hour variation in
August and the tide explains 11%.

### The pattern through the season

![Tidal pattern in buoy temperature for each month, with river temperature and flow](figures/s01_fig5_tidal_pattern_by_month.png)

In August the river was 7.4 °C warmer than the buoy, and the buoy warmed after
low water. In November the river was 3.5 °C colder, and the buoy cooled after
low water (by about 0.1 °C). A river signal arriving after the ebb would
change sign in just this way.

**Limits.** September and October are weak, and October does not fit neatly:
the river was still warmer on average but the pattern looks more like
November's. The signal is small, and other tidal processes could produce it.
River flow was low and steady until mid-November (monthly averages 2,400 to
4,000 cfs), so this record cannot yet show how the signal grows with flow.

**Method notes.** The daily average is a 25-hour average centred on each
sample. Tide times are predictions for Crescent City, 24 km north, not for
the river mouth. Temperatures that the buoy's quality checks flag as "suspect"
are kept, because the spike check flags the sharp warm pulses this section is
about; values that fail the checks are dropped.

## Waves

The buoy's measured waves are compared with two other sources: the CDIP MOP
wave model at its nearest point (15 m deep, 0.7 km inshore of the buoy) and
the nearest offshore wave buoy, NDBC 46027 St Georges (41 km northwest).

### Wave height and direction through the record

![Wave height from all three sources, with a wave rose for each](figures/s02_fig1_wave_height_record.png)

The three sources rise and fall together. The offshore buoy runs higher in
ordinary conditions. The roses show where the peak waves come from: at the
Klamath-Yurok Buoy and in the model they arrive from a narrow arc between west and
west-northwest, while offshore the most common direction is northwest.

### Hour-by-hour agreement

![Model and NDBC wave height against the Klamath-Yurok Buoy](figures/s02_fig2_wave_height_scatter.png)

Differences from the Klamath-Yurok Buoy, hour by hour (other source minus buoy):

| | MOP model DN045 | NDBC 46027 |
|---|---|---|
| Wave height: average difference / RMS error / correlation | −0.10 m / 0.28 m / 0.97 | +0.36 m / 0.49 m / 0.96 |
| Mean period: average difference / RMS error / correlation | +0.16 s / 0.60 s / 0.97 | −0.99 s / 1.24 s / 0.93 |
| Peak period: average difference / RMS error / correlation | +0.32 s / 2.41 s / 0.78 | −0.83 s / 2.39 s / 0.79 |
| Peak direction: average difference / RMS difference | −4° / 15° | +11° / 25° |

- **The model tracks the buoy closely.** It runs slightly low, more so in
  bigger seas: 0.05 m low when buoy waves are under 2 m, 0.28 m low when they
  are over 4 m.
- **The offshore buoy sees larger waves in ordinary conditions** (0.39 m
  higher when the Klamath-Yurok Buoy reads under 2 m), as expected in deeper, more
  exposed water.

### A stormy month up close

![November wave height, peak period and peak direction](figures/s02_fig3_month_height_period_direction.png)

In the largest storm, on 14 November, the Klamath-Yurok Buoy peaked near 7.9 m while
the model and the offshore buoy both reached about 10 m. Quality control did
not remove any buoy data there. Possible causes worth checking are waves
breaking at the buoy's depth, the limits of the mooring, or the model.

The offshore buoy's peak direction swings south at times when the Klamath
buoy's does not.

**Method notes.** Everything is averaged onto whole hours. NDBC's "average
period" is defined differently from the mean period reported by the buoy and
the model, which likely explains part of its 1 s offset.

## Satellite view of the river plume

Kd490 measures how quickly blue-green light fades with depth. It is low in
clear ocean water and high in muddy river water. It measures murkiness, not
salt, so the test for river water is the shape of the murky area: it should
start at the river mouth and cover the buoy, while the coast away from the
mouth stays clear.

### Maps on the clearest days

![Kd490 maps on the clearest days at low and high river flow](figures/s03_fig1_kd490_maps.png)

The first four maps are the clearest day in each of July to October, when the
river was low. The buoy sits in water that looks like everything around it.
On 15 October a murky pixel or two appears right at the mouth but does not
reach the buoy. The last two maps are the clearest days after the river rose:
bright, murky water spreads from the mouth over the buoy.

### Murkiness at the buoy through the record

![Kd490 at the buoy and 9 km south, with river flow and wave height](figures/s03_fig2_kd490_at_buoy.png)

The satellites had a clear view of the buoy on 57 days between 29 June and
2 December. Median Kd490 (1/m):

| River flow | Clear days | At the buoy | 9 km south | 9 km north | 5 km offshore |
|---|---|---|---|---|---|
| Under 4,000 cfs (July to mid-November) | 51 | 0.23 | 0.25 | 0.26 | 0.25 |
| Over 4,000 cfs (16 November to 2 December) | 6 | 1.57 | 0.30 | 1.38 | 0.30 |

- **At high flow the plume covers the buoy.** On all six clear high-flow days
  the buoy sat in water 1.5 to 13 times murkier than the water 5 km offshore.
  The murky water spreads mostly northward from the mouth.
- **At low flow there is no visible plume at the buoy.** It reads the same as
  the water to the south, to the north and offshore.
- **It is the river, not just waves.** The high-flow days also had big waves,
  which stir up the bottom. But the coast 9 km south has the same exposure and
  mostly stayed clear. On 6 and 7 November, with waves of 3 to 4 m and the
  river still low, the buoy read 0.22 and 0.62, against 1.3 to 2.3 on five of
  the six high-flow days.
- **It agrees with the temperature record.** Late November, when the plume
  covers the buoy, is when the buoy cooled after low water and the river was
  about 5 °C colder than the sea.

**Limits.** There are only six clear high-flow days. The satellites pass once
a day near midday, so the images say nothing about tidal timing. Pixels are
750 m across, so a small or thin summer plume could reach the buoy without
showing. Warm river water at low flow may also be too clear to see this way.

**Method notes.** Each day's image is the average of whichever of the two
satellites saw it. "At the buoy" is the single pixel that contains the buoy.
The NIR-SWIR version of the product is used because it is the one meant for
murky coastal water.

## How much of the daily swing is the sun?

The buoy's temperature rises and falls by 1 to 3 °C within most days. Some of
that is the sun warming the surface (diel warming) and some is water moving
past the buoy with the tide. Two methods pull them apart.

### Power spectrum

A power spectrum shows how much the temperature varies at each period. The sun
repeats every 24.0 hours. The moon's tides repeat every 12.4 and 25.8 hours.

![Power spectrum of buoy temperature](figures/s04_fig1_temperature_spectrum.png)

Most of the variation (57%) is slower than two days: water masses and weather
that last days to weeks. On top of that sit two peaks. The one at 24 hours
holds 17% of the variation. The one near half a day holds 6%.

![The spectrum close up around one day and half a day, above the tide's](figures/s04_fig2_spectrum_sun_or_tide.png)

The close-up shows which peaks belong to the sun.

- **Around one day.** The tide has two peaks, at 25.8 and 23.9 hours. The
  23.9-hour one cannot be told from the sun's 24.0 hours in a record this
  long, but the 25.8-hour one can. Temperature has no peak at 25.8 hours: the
  value there (0.23) is within the noise of the background (0.11). If the tide
  moved temperature as much at 23.9 hours as at 25.8, it would supply at most
  about 14% of the 24-hour peak. The rest is the sun.
- **Around half a day.** The tide is ten times stronger at 12.4 hours than at
  12.0. Temperature is about equal at the two. So the 12.0-hour peak is mostly
  the sun again (a daily cycle that is not a smooth wave repeats at 12 hours
  too), and the 12.4-hour peak is the tide's real mark on temperature. It is
  about six times smaller than the 24-hour peak.

### EOF by hour of day

Each day is laid out as 24 hourly temperatures, each minus that day's average.
An EOF then finds the within-day shapes that repeat most across the 144 days,
and how strongly each shape shows on each day.

![The three leading EOF patterns by hour of day](figures/s04_fig3_eof_patterns.png)

Mode 1 holds 53% of the within-day variation. It is the daily warming cycle:
coolest near 5 am and warmest near 2 pm standard time (6 am and 3 pm on summer
clocks). Modes 2 and 3 hold 16% and 7%. They are not clean. They mix the tide,
which arrives about 50 minutes later each day, with weather.

![Every day by hour: measured, the daily warming mode, and the rest](figures/s04_fig4_day_by_hour_split.png)

The top panel is the measurement. The middle panel is mode 1 alone: the same
shape every day, stronger or weaker. The bottom panel is what is left. It has
no steady time of day, which is what the tide and passing water masses would
leave.

The lines on the top and bottom panels are tide times (Crescent City
prediction). The solid line is the higher high tide, the taller of each day's
two high tides. The dashed line is the lower low tide, the lower of the two
low tides, about seven hours later. Both arrive about 50 minutes later each
day, then jump back roughly every two weeks when the other tide of the pair
takes over. From July to October the warm afternoon band in the top panel
stays put while the lines sweep through it. From late November the pattern
follows the lines instead: the buoy is warmest near the higher high tide,
when the sea has pushed the colder river water back, and coolest around the
lower low tide.

### The size of daily warming through the record

![Total daily swing and the daily warming part, July to December](figures/s04_fig5_daily_warming_size.png)

| Month | Total daily swing (°C) | Daily warming (°C) |
|---|---|---|
| July (from the 17th) | 3.0 | 1.6 |
| August | 2.6 | 1.3 |
| September | 1.9 | 1.1 |
| October | 1.4 | 0.8 |
| November | 1.0 | 0.1 |

- **Daily warming is 50 to 60% of the total swing from July to October.** The
  rest is the tide, weather and passing water.
- **It fades steadily and is gone by mid-November.** The 15-day average
  reaches zero on 14 November and stays there.
- **After that the buoy still swings by 1 to 1.5 °C a day, but not on the
  sun's schedule.** This is when the first large storm arrived (14 November),
  the river rose (16 November) and the satellite shows the river plume over
  the buoy.

**Limits.** On any one day a tidal change that happens to fall in the
afternoon is counted as daily warming, and one that falls at dawn is counted
against it. That is why single days scatter, and why 18% of days come out
below zero. The 15-day average spans one spring-neap cycle, so this averages
out. Shorter days, more cloud and bigger waves all arrive together in autumn,
so this record cannot say which one ends the daily warming. The spectrum
treats the record as one piece, although the daily cycle is much stronger in
summer than in autumn.

**Method notes.** The spectrum uses Welch's method: eight half-overlapping
30-day segments with a Hann window, which is just long enough to separate
24.0 from 25.8 hours and 12.0 from 12.4 hours. The 95% range of any one point
is 0.55 to 2.4 times its value. For the EOF, the daily average is the same
25-hour centred average used above, days run midnight to midnight in Pacific
Standard Time, and the average day is not removed first, so mode 1 holds the
whole daily cycle rather than each day's departure from a typical day. "Daily
warming" is mode 1's afternoon peak minus its dawn low on that day. "Total
daily swing" is the warmest hour minus the coolest.

## Embed the live plot

An hourly-updated plot of the past 30 days off the Klamath River:
sea-surface temperature at the Klamath-Yurok Backyard Buoy and the CDIP
Humboldt Bay North Spit buoy, with the NOAA WCOFS ocean model and its 3-day
forecast; Crescent City water level, predicted and observed; and Klamath River
discharge. It is experimental: the model comparison is still being checked.

The page is interactive: hover to read every line's value at one time (in °F
and °C for temperature), drag to zoom (both panels follow), double-click to
zoom back out, and click a legend entry to hide or show that line. It draws
from [`data.json`](https://cencoos.github.io/KlamathBuoyComparison/embed/data.json),
rewritten each hour, using [Plotly](https://plotly.com/javascript/) loaded from
its CDN; if that cannot load, the page shows the static picture instead.

**[See it live](https://cencoos.github.io/KlamathBuoyComparison/embed/)**

To show it on your own website, copy one of these into your page's HTML.

**As a frame** (interactive, updates itself while the page is open, with the
credits and links underneath):

```html
<iframe src="https://cencoos.github.io/KlamathBuoyComparison/embed/"
        title="Klamath River ocean conditions, past 30 days"
        style="width: 100%; height: 780px; border: 0;"
        loading="lazy"></iframe>
```

The two panels stretch to fill the frame's height, so `height` can be changed
to suit the page; below about 720px the credits start to need scrolling.

**As a picture** (not interactive; for sites that do not allow frames or
scripts). Keep the credit line with it:

```html
<a href="https://cencoos.github.io/KlamathBuoyComparison/embed/">
  <img src="https://cencoos.github.io/KlamathBuoyComparison/embed/klamath_recent.png"
       alt="Past 30 days off the Klamath River: sea-surface temperature at the Klamath-Yurok Backyard Buoy and the Humboldt Bay buoy with the NOAA WCOFS model, Crescent City water level and Klamath River discharge"
       style="width: 100%; max-width: 1000px; height: auto;">
</a>
<p>Klamath-Yurok Backyard Buoy run by the
  <a href="https://www.yuroktribe.org/marine-department">Yurok Tribe Marine Department</a> with
  <a href="https://backyardbuoys.org">Backyard Buoys</a>
  (<a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a>).
  Data courtesy of <a href="https://cdip.ucsd.edu/">CDIP</a>, NOAA and USGS.
  Not an official NOAA product.</p>
```

The time of the last update is printed in the top right of the picture. The
latest values are also in
[`status.json`](https://cencoos.github.io/KlamathBuoyComparison/embed/status.json).

**Terms.** The buoy data are licensed CC BY-NC 4.0: the plot may be shown on
non-commercial sites, with the credits. CDIP asks web pages showing its data
to link to [cdip.ucsd.edu](https://cdip.ucsd.edu/); both snippets do.

## Reproduce

```
conda env create -f environment.yml
conda activate klamath-buoy
python s00_site_map.py        # site map
python s01_river_tides.py     # temperature, tide and river
python s02_waves.py           # waves
python s03_kd490_plume.py     # satellite Kd490
python s04_spectrum_eof.py    # temperature spectrum and EOF by hour of day
```

- Figures are written to `figures/`.
- Downloads are cached in `data/` (not committed). Add `--refresh` to any
  script to download again and pick up new data.
- `s01_river_tides.py` and `s02_waves.py` take `--month YYYY-MM` for their
  one-month figures. The defaults are August for temperature and November for
  waves.
- The first run of `s03_kd490_plume.py` downloads about ten minutes of
  satellite data.
- `common.py` holds the data loaders, site coordinates and plot style shared
  by all five scripts.

The numbers quoted on this page are printed by the scripts each time they run.
After a `--refresh`, check them against the text before publishing.

Two experimental scripts are not part of the page above. They need the
[WCOFS environment](https://github.com/CeNCOOS/wcofs-temperature-forecast#setup)
(`xarray`, `zarr`, `h5py`, `s3fs`, `cartopy`, `cmocean`):

```
python s05_wcofs_recent.py             # buoy against WCOFS, with a map of the model cells
python s06_recent_conditions.py        # the two-panel plot behind the embed
python s06_recent_conditions.py --embed embed   # the embeddable version, into embed/
```

**Serving this page.** GitHub Pages serves the `gh-pages` branch (repository
settings, Pages, "Deploy from a branch", `gh-pages`, root folder). Nobody
edits that branch: the hourly job below rebuilds it from main plus the newest
plot. Changes pushed to main appear on the site at the next hourly run. GitHub
serves this README as the home page, using the settings in `_config.yml`.

### Hourly update

`deploy/publish_embed.sh` runs every hour on concave. It brings the checkout up
to date with main, draws the plot with `s06_recent_conditions.py --embed`, and
replaces the `gh-pages` branch with one commit holding main's files and the new
plot, so the hourly pictures never build up in the history. If any step fails
it stops, and the plot already published stays; the embed page marks the time
in red once the plot is more than 3 hours old.

On concave the checkout is `~/klamath-buoy/KlamathBuoyComparison`, the Python
environment is `~/anaconda3/envs/klamath-embed`, and the deploy key (write
access to this repository only) is `~/.ssh/klamath_buoy_pages`. The crontab
line:

```
25 * * * * KLAMATH_PYTHON=/home/pdaniel/anaconda3/envs/klamath-embed/bin/python KLAMATH_PAGES_KEY=/home/pdaniel/.ssh/klamath_buoy_pages /home/pdaniel/klamath-buoy/KlamathBuoyComparison/deploy/publish_embed.sh > /home/pdaniel/klamath-buoy/embed.log 2>&1
```

The log is overwritten each run. A run takes about a minute.

To set it up on another machine:

```
git clone https://github.com/CeNCOOS/KlamathBuoyComparison.git
conda create -n klamath-embed --override-channels -c conda-forge python=3.12 pip
conda activate klamath-embed
python -s -m pip install xarray "zarr>=3" s3fs fsspec aiohttp h5py numpy pandas matplotlib cartopy shapely cmocean requests
ssh-keygen -t ed25519 -N "" -f ~/.ssh/klamath_buoy_pages
# add ~/.ssh/klamath_buoy_pages.pub to the repository as a deploy key with write access
```

## Credits and license

Data come from their providers and remain theirs:

- Klamath Yurok Backyard Buoy: the [Yurok Tribe Marine Department](https://www.yuroktribe.org/marine-department)
  and UC Davis Coastal Oceanography Group, through [Backyard Buoys](https://backyardbuoys.org/) and CeNCOOS.
- Tide predictions: NOAA Center for Operational Oceanographic Products and
  Services.
- River flow and temperature: U.S. Geological Survey.
- Wave model: Coastal Data Information Program (CDIP), Scripps Institution of
  Oceanography.
- Offshore buoy: NOAA National Data Buoy Center.
- Satellite Kd490: NOAA CoastWatch.
- Humboldt Bay North Spit buoy (embed only): CDIP, Scripps Institution of
  Oceanography, via CeNCOOS.
- Ocean model (experimental scripts and embed): NOAA West Coast Operational
  Forecast System (WCOFS). Not an official NOAA product.
- Basemap: Esri Light Gray Canvas.

The code in this repository is released under the MIT No Attribution license;
see `LICENSE`.
