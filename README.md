# Bengaluru 10-minute ambulance coverage study

An outside-in study of Blinkit Ambulance's Bengaluru Phase 2: where the next depots should go, how many paramedics they need, and a booking triage step that keeps crews free for real emergencies.

**Live site:** https://sonam0613.github.io/blinkit-ambulance-bengaluru/

Built from public data only. Every modelled number is an estimate, not Blinkit's data. Not affiliated with Blinkit.

## Headline numbers (6 pm, calibrated)

| | |
|---|---|
| With 4 depots added where the optimiser picks | 14.5% of residents within 10 minutes (47.5% at night) |
| Today, from the 2 live depots | about 1% (7.8% at night) |
| Paramedics on the roster for those 6 depots | about 75, at 1 emergency per 100,000 people a day |

## Pages

- `index.html`: the case study (question, logic, findings, limits)
- `map.html`: interactive coverage map and crew planner
- `triage.html`: 3-question booking triage prototype and its crew-load model
- `memo.html` / `memo.md`: the 2-page memo

## Method

1. **Grid:** 942 H3 hexagons (resolution 8, about 0.74 km²) over the 243 BBMP wards. Population from WorldPop 2020 (constrained, 100 m).
2. **Drive times:** Dijkstra on the OpenStreetMap road network, one-way streets respected, with a speed per road type. Response = 2 min dispatch + drive.
3. **Calibration:** 20 cross-city routes, using a cautious value within Google Maps' typical weekday 6 pm range (`data/calibration_routes_google_6pm.csv`). Fitted peak factor: 0.49 of free-flow. Mean absolute error after the fit: 3.9 min.
4. **Depot placement:** 2 live depots placed at Domlur and BTM Layout (exact sites aren't public; other pairings give 0.7% to 1.0% today). New depots by a greedy maximal covering location model, checked with an exact 4-depot solve (HiGHS).
5. **Crew sizing:** Erlang C per depot per hour, with at most a 10% chance that a call waits. Roster = paramedic shifts × 1.3.
6. **Triage:** a clickable flow plus an Erlang C model of 6 pm crew load with and without planned trips moved out of the peak.

## Code

`code/` holds the pipeline: `analysis.py` (grid, population, road graph, drive times), `model.py` (coverage, optimiser, crew planner, calibration template), and `build.py` (bakes the results into `map.html`). `final_run.py` reproduces the final numbers (2 live depots, 0.49 peak speed, exact 4-depot check) from the matrices baked into `map.html`. The first run treated the 4 live areas as 4 stations at a 0.55 guess; it's kept in `data/` for the record. See `code/fetch_data.md` for the raw data, which is about 640 MB and isn't stored in this repo. Install with `pip install -r code/requirements.txt`.

## Data and assumptions

- © OpenStreetMap contributors (ODbL), via the Overpass API, Nov 2026.
- WorldPop 2020, CC BY 4.0. It's projected from Census 2011, so it likely undercounts fast-grown eastern Bengaluru.
- DataMeet Municipal_Spatial_Data, BBMP ward boundaries.
- `data/SIMULATED_ambulance_trips.csv` is **made-up data**, used only for the hourly call pattern and job time. It is not Blinkit data.
- Live depots: public reports say 4 ambulances across 2 depots. I placed them at Domlur and BTM Layout (estimate).
- `data/results_calibrated.json` holds the final results. `data/initial_run_superseded_peak055_4points.json` is the first run (0.55 speed guess, 4 areas as stations) and is kept only for the record. Demand of 1 emergency per 100,000 people a day is an assumption.

Public facts: Storyboard18 (Jan 2026), MediaNews4U (18 Nov 2026), NewKerala and YourStory (Nov 2026), Franchise India, Outlook Business, Business Standard, and [Deepinder Goyal's post on X](https://x.com/deepigoyal/status/2118233615473541361) about the ₹2,500 non-emergency fee (Nov 2026), also reported by NewKerala and YourStory.

By Sonam Oberoi, BA (Hons) Geography, Miranda House, University of Delhi · sonamoberoi9560@gmail.com · +91 95604 82161
