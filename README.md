# Klamath Backyard Buoy comparisons

The [Klamath Backyard Buoy](https://erddap.backyardbuoys.org/erddap/tabledap/backyardbuoys_klamath.html)
is a Sofar Spotter moored about 2 km off the mouth of the Klamath River in
northern California. It reports water temperature and waves every hour. This
page compares the buoy with other data sources to answer three questions:

1. Is warm water at the buoy tied to the river?
2. How do the buoy's waves compare with a wave model and the nearest offshore buoy?
3. Can satellite images show river water passing over the buoy?

Data run from 30 June to 8 December 2026 (waves) and from 16 July (temperature).

**On this page:** [Summary](#summary) ·
[Sites and data](#sites-and-data) ·
[Temperature, tide and river](#temperature-tide-and-river) ·
[Waves](#waves) ·
[Satellite view of the river plume](#satellite-view-of-the-river-plume) ·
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
  In August the time of day explains 34% of it and the tide 11%.
- **The CDIP MOP wave model matches the buoy well** (wave height correlation
  0.97, average difference 0.10 m). The offshore NDBC buoy reads 0.36 m higher
  on average.
- **One thing to look into:** in the largest storm the buoy peaked near 7.9 m
  while the model and the offshore buoy both reached about 10 m.

## Sites and data

![Map of the Klamath buoy and the comparison sites](figures/s00_site_map.png)

| Site | Provides | Distance from buoy | Source |
|---|---|---|---|
| Klamath buoy (41.540 N, 124.104 W) | temperature, waves | | Backyard Buoys ERDDAP |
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
Klamath buoy and in the model they arrive from a narrow arc between west and
west-northwest, while offshore the most common direction is northwest.

### Hour-by-hour agreement

![Model and NDBC wave height against the Klamath buoy](figures/s02_fig2_wave_height_scatter.png)

Differences from the Klamath buoy, hour by hour (other source minus buoy):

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
  higher when the Klamath buoy reads under 2 m), as expected in deeper, more
  exposed water.

### A stormy month up close

![November wave height, peak period and peak direction](figures/s02_fig3_month_height_period_direction.png)

In the largest storm, on 14 November, the Klamath buoy peaked near 7.9 m while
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

## Reproduce

```
conda env create -f environment.yml
conda activate klamath-buoy
python s00_site_map.py        # site map
python s01_river_tides.py     # temperature, tide and river
python s02_waves.py           # waves
python s03_kd490_plume.py     # satellite Kd490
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
  by all four scripts.

The numbers quoted on this page are printed by the scripts each time they run.
After a `--refresh`, check them against the text before publishing.

**Serving this page.** In the GitHub repository settings, open Pages, choose
"Deploy from a branch", and pick the main branch and the root folder. GitHub
then serves this README as the home page, using the settings in `_config.yml`.

## Credits and license

Data come from their providers and remain theirs:

- Klamath buoy: UC Davis Coastal Oceanography Group and the Yurok Marine
  Department, through [Backyard Buoys](https://backyardbuoys.org/) and CeNCOOS.
- Tide predictions: NOAA Center for Operational Oceanographic Products and
  Services.
- River flow and temperature: U.S. Geological Survey.
- Wave model: Coastal Data Information Program (CDIP), Scripps Institution of
  Oceanography.
- Offshore buoy: NOAA National Data Buoy Center.
- Satellite Kd490: NOAA CoastWatch.
- Basemap: Esri Light Gray Canvas.

The code in this repository is released under the MIT No Attribution license;
see `LICENSE`.
