# Bengaluru 10-minute ambulance coverage study

An outside-in study of Blinkit Ambulance's Bengaluru Phase 2: where the next depots should go, how many paramedics they need, and a booking triage step that keeps crews free for real emergencies.

**Live site:** https://sonam0613.github.io/blinkit-ambulance-bengaluru/

Built from public data only. Every modelled number is an estimate, not Blinkit's data. Not affiliated with Blinkit.

## Headline numbers (6 pm, calibrated)

| | |
|---|---|
| Residents within 10 minutes of the 4 live depots | 1.2% (8.1% at night) |
| With 4 depots added where the optimiser picks | 14.7% |
| Paramedics on the roster for those 8 depots | about 81, at 1 emergency per 100,000 people a day |

## Pages

- `index.html`: the case study (question, logic, findings, limits)
- `map.html`: interactive coverage map and crew planner
- `triage.html`: 3-question booking triage prototype and its crew-load model
- `memo.html` / `memo.md`: the 2-page memo

## Method

1. **Grid:** 942 H3 hexagons (resolution 8, about 0.74 km²) over the 243 BBMP wards. Population from WorldPop 2020 (constrained, 100 m).
2. **Drive times:** Dijkstra on the OpenStreetMap road network, one-way streets respected, with a speed per road type. Response = 2 min dispatch + drive.
3. **Calibration:** 20 cross-city routes timed in Google Maps for a weekday at 6 pm (`data/calibration_routes_google_6pm.csv`). Fitted peak factor: 0.49 of free-flow. Mean absolute error after the fit: 3.9 min.
4. **Depot placement:** greedy maximal covering location model, checked with an exact 4-depot solve (PuLP + HiGHS).
5. **Crew sizing:** Erlang C per depot per hour, with at most a 10% chance that a call waits. Roster = paramedic shifts × 1.3.
6. **Triage:** a clickable flow plus an Erlang C model of 6 pm crew load with and without planned trips moved out of the peak.

## Code

`code/` holds the pipeline: `analysis.py` (grid, population, road graph, drive times), `model.py` (coverage, optimiser, crew planner, calibration template), and `build.py` (bakes the results into `map.html`). See `code/fetch_data.md` for the raw data, which is about 640 MB and isn't stored in this repo. Install with `pip install -r code/requirements.txt`.

## Data and assumptions

- © OpenStreetMap contributors (ODbL), via the Overpass API, Nov 2026.
- WorldPop 2020, CC BY 4.0. It's projected from Census 2011, so it likely undercounts fast-grown eastern Bengaluru.
- DataMeet Municipal_Spatial_Data, BBMP ward boundaries.
- `data/SIMULATED_ambulance_trips.csv` is **made-up data**, used only for the hourly call pattern and job time. It is not Blinkit data.
- Live depot locations are approximate area centres, because exact sites aren't public. Demand of 1 emergency per 100,000 people a day is an assumption.

Public facts: Storyboard18 (Jan 2026), MediaNews4U (18 Nov 2026), NewKerala and YourStory (Nov 2026), Franchise India, Outlook Business, Business Standard, and [Deepinder Goyal's post on X](https://x.com/deepigoyal/status/2118233615473541361) about the ₹2,500 non-emergency fee (Nov 2026).

By Sonam Oberoi, BA (Hons) Geography, Miranda House, University of Delhi.
