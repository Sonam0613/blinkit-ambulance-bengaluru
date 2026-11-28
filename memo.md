# Blinkit Ambulance, Bengaluru Phase 2: where the next depots should go, and how many paramedics they need

*Sonam Oberoi · outside-in estimate from public data, not Blinkit's data · 29 Nov 2026*

## Three numbers

| | Figure | What it means |
|---|---|---|
| **With 4 added depots** | **14.5%** of Bengaluru (BBMP) residents within 10 minutes at 6 pm (47.5% at night) | Four well-placed depots lift peak coverage about 14 times. |
| **Today, 6 pm** | **about 1%** (7.8% at night) | The 2 live depots sit in a small, dense pocket of south-east Bengaluru. |
| **Paramedics needed** | **about 75** on the roster (57 paramedic shifts a day) | For the 2 live plus 4 new depots serving all of BBMP, at 1 emergency per 100,000 people a day. |

All three are outside-in estimates. The 6 pm speed is calibrated on 20 Google Maps routes. Demand is the least certain input.

A note on the metric: Blinkit reports the share of *its own cases* reached in 10 minutes (83% of the first 594 in Gurugram). I measure something different: the share of *all residents* an ambulance could reach in 10 minutes. That shows how far the network has to grow before the promise holds city-wide.

## Context

- Blinkit Ambulance launched in Gurugram in January 2025 with 5 Basic Life Support ambulances, each with a paramedic, an assistant and a trained driver, booked through the Blinkit app. It grew to 12 vehicles there. *(Franchise India, Outlook Business, Business Standard)*
- It reached patients within 10 minutes in 83% of its first 594 cases, and handled more than 4,200 emergencies across Delhi NCR in its first year. *(Storyboard18, Jan 2026)*
- Bengaluru launched on 18 Nov 2026 with 4 ambulances across 2 depots, serving Domlur, Indiranagar, BTM Layout and Bommanahalli. *(MediaNews4U, 18 Nov 2026; NewKerala and YourStory, Nov 2026)*
- In November 2026 Blinkit started charging ₹2,500 for non-emergency transfers. Emergency rides stay free, and the money goes to the Eternal Foundation. *([Deepinder Goyal, post on X, Nov 2026](https://x.com/deepigoyal/status/2118233615473541361); also reported by NewKerala and YourStory, Nov 2026)*
- Paramedic availability is the main bottleneck, and the training academy is scaling as fast as quality allows. *(Deepinder Goyal)*

## What I did

1. **Split the city into hexagons.** 942 hexagons of about 0.74 km² each over the 243 BBMP wards, with WorldPop's 2020 population grid summed into them (11.7 million people).
2. **Built a drive-time model** on the OpenStreetMap road network (one-way streets respected), with a speed for each road type. A hexagon is covered if an ambulance reaches it in 10 minutes: 2 minutes to dispatch plus the drive.
3. **Placed the 2 live depots.** The exact sites aren't public, so I put Depot A at Domlur and Depot B at BTM Layout. The other pairings (Indiranagar or Bommanahalli instead) give 0.7% to 1.0% today, and the same 4 added depots.
4. **Calibrated 6 pm traffic.** For 20 cross-city routes I took Google Maps' typical range for a weekday at 6 pm and used a cautious value within it. Peak speeds come out at 49% of free-flow (my first guess was 55%). After calibration the model is off by 3.9 minutes per route on average, with almost no bias. These routes are 26 to 55 minutes long, while a 10-minute response is a short local trip, so short trips may behave a little differently.
5. **Placed depots with an optimiser.** The model picks the spot that brings the most new people inside 10 minutes, then the next, and so on (a maximal covering location model, the standard method for siting ambulances). An exact solve of the 4-depot case picks the same 4 sites.
6. **Sized the crews with a queueing model** (Erlang C, the same maths call centres use): for each depot and hour, the fewest crews so that 9 in 10 calls find a crew free.
7. **Prototyped a booking triage step** and modelled how much 6 pm crew load it frees.

## Where the next four depots should go

| Order | Model pick (BBMP ward) | 6 pm coverage after this pick |
|---|---|---|
| 1 | Nagapura (next to Malleshwaram) | 5.0% |
| 2 | Chamrajapet | 8.3% |
| 3 | Vijayanagar | 11.5% |
| 4 | Sampangiram Nagar | 14.5% |

Picks 5 to 10 (Pulikeshinagar, Yediyur, Shakthi Ganapathi Nagar, Peenya, Maruthi Mandir ward, Srinagar) take 6 pm coverage to 30.2%.

What this tells me:

1. **The next depots should go west and central, not further south-east.** Both live depots sit in the same south-east pocket, so the biggest gains are in the dense west and centre.
2. **Of my original 10 areas, Malleshwaram is the strongest single add** (+2.5% of BBMP at 6 pm), then Jayanagar (+2.0%), Hebbal (+1.6%) and Koramangala (+1.2%). HSR Layout and JP Nagar add under 0.6% each.
3. **Whitefield, Bellandur and Marathahalli score low here, and I don't fully trust that.** The population grid comes from Census 2011 projections and likely undercounts the IT corridor. Electronic City is outside BBMP, so the model gives it zero. I'd check these against newer data, or Blinkit's own order density, before ruling them out.

## Paramedics are the real limit

Each hexagon goes to its fastest depot. Demand is 1 emergency per 100,000 people a day (assumption). The hourly pattern and the 44-minute average job come from my simulated trip file (made-up, illustrative).

- The 2 live plus 4 new depots need 18 crews overnight, 18 by day and 21 in the evening: **57 paramedic shifts a day**. With 1.3 people on the roster per daily shift, for weekly offs, leave and training (assumption), that's **about 75 paramedics**.
- The new depots carry most of the load. Nagapura is the nearest depot for about 4.7 million people, so it needs the most crews of any site.
- At 2 emergencies per 100,000 a day it rises to about 108 paramedics, and at 5 to about 194.

So paramedic hiring has to be planned depot by depot, alongside the site search. The map lets you move the demand rate and see the roster change.

## Keeping crews for emergencies

The ₹2,500 fee changes behaviour after the fact. A 3-question step at booking sorts the call before a crew moves:

1. Is the patient awake and breathing normally?
2. Any time-critical signs (chest pain, stroke signs, heavy bleeding, serious accident, severe breathing trouble, seizure, pregnancy emergency)?
3. Is the hospital needed now, or is this a planned visit, discharge or transfer?

"Not sure" always dispatches, and nothing is refused. Only planned trips move to a scheduled slot. At one depot with 2 crews and 1.2 calls an hour at 6 pm, moving 80% of a 27% planned share out of the peak cuts the chance that an emergency finds no crew free from about 27% to about 18%. *(Illustrative: the share and job time are from the simulated file.)*

## What I'd do in my first 30 days

1. Swap my assumptions for real numbers: depot sites, the hourly call curve, job times and the demand rate.
2. Re-run the depot ranking with newer population data and Blinkit's order density for the east.
3. Turn the crew planner into a weekly roster sheet for the training academy: paramedics needed per depot, per shift.
4. Pilot the triage step at one depot and track under-triage and the 6 pm 10-minute rate.

## Assumptions and sources

- **Population:** WorldPop 2020 constrained 100 m grid, India. **Ward boundaries:** DataMeet Municipal_Spatial_Data (BBMP, 243 wards). **Roads and hospitals:** OpenStreetMap via the Overpass API, Nov 2026.
- **Live depot locations:** Domlur and BTM Layout (assumption; exact sites aren't public).
- **Speeds (assumption):** motorway 60, trunk 50, primary 40, secondary 35, tertiary 30, unclassified 22, residential 20, living street 12, link roads 25 to 35 km/h; 15 km/h from a hexagon centre to the nearest road.
- **6 pm traffic:** 49% of free-flow, fitted to 20 routes using a cautious value within Google Maps' typical weekday 6 pm range. Google gives car times; ambulances may be a little faster, so this is cautious.
- **Dispatch (assumption):** 2 minutes. **Demand (assumption):** 1 emergency per 100,000 people a day. **Hourly pattern and job time:** simulated trip file, illustrative only. **Roster factor (assumption):** 1.3.
- **Methods:** H3 hex grid, Dijkstra drive times, greedy maximal covering location with an exact check (HiGHS), Erlang C crew sizing. Full results: data/results_calibrated.json.

---

**Sonam Oberoi** · sonamoberoi9560@gmail.com · +91 95604 82161 · Live site: https://sonam0613.github.io/blinkit-ambulance-bengaluru/
