# Blinkit Ambulance, Bengaluru Phase 2: where the next depots should go, and how many paramedics they need

*Sonam Oberoi · outside-in estimate from public data, not Blinkit's data · 29 Nov 2026*

## Three numbers

| | Figure | What it means |
|---|---|---|
| **Today, 6 pm** | **1.2%** of Bengaluru (BBMP) residents within 10 minutes (8.1% at night) | The four live areas cover a small, dense pocket of south-east Bengaluru. |
| **With 4 added depots** | **14.7%** at 6 pm (47.7% at night) | Four well-placed depots take peak coverage up about 12 times. |
| **Paramedics needed** | **about 81** on the roster (62 paramedic shifts a day) | For 8 depots serving all of BBMP, at 1 emergency per 100,000 people a day. |

All three are outside-in estimates. The 6 pm speed is calibrated against 20 routes I timed in Google Maps. Demand is the least certain input.

A note on the metric: Blinkit reports the share of *its own cases* reached in 10 minutes (83% of the first 594 in Gurugram). I measure something different, the share of *all residents* an ambulance could reach in 10 minutes. That shows how far the network has to grow before the promise holds city-wide.

## Context

- Blinkit Ambulance launched in Gurugram in January 2025 with 5 Basic Life Support ambulances, each with a paramedic, an assistant and a trained driver, booked through the Blinkit app. It grew to 12 vehicles there. *(Franchise India, Outlook Business, Business Standard)*
- It reached patients within 10 minutes in 83% of its first 594 cases, and handled more than 4,200 emergencies across Delhi NCR in its first year. *(Storyboard18, Jan 2026)*
- Bengaluru launched on 18 Nov 2026 in Domlur, Indiranagar, BTM Layout and Bommanahalli, with 4 ambulances across 2 depots. *(MediaNews4U, 18 Nov 2026; NewKerala and YourStory, Nov 2026)*
- In November 2026 Blinkit started charging ₹2,500 for non-emergency transfers. Emergency rides stay free, and the money goes to the Eternal Foundation. *([Deepinder Goyal, post on X, Nov 2026](https://x.com/deepigoyal/status/2118233615473541361))*
- Paramedic availability is the main bottleneck, and the training academy is scaling as fast as quality allows. *(Deepinder Goyal)*

## What I did

1. **Split the city into hexagons.** 942 hexagons of about 0.74 km² each over the 243 BBMP wards, with WorldPop's 2020 population grid summed into them (11.7 million people).
2. **Built a drive-time model** on the OpenStreetMap road network (one-way streets respected), with a speed for each road type. A hexagon is covered if an ambulance reaches it in 10 minutes: 2 minutes to dispatch plus the drive.
3. **Calibrated 6 pm traffic.** I timed 20 routes across the city in Google Maps on a weekday at 6 pm. Peak speeds come out at 49% of free-flow (my starting guess was 55%). After calibration the model is off by 3.9 minutes per route on average, with almost no bias, on routes of 26 to 55 minutes.
4. **Placed depots with an optimiser.** The model picks the spot that brings the most new people inside 10 minutes, then the next, and so on (a maximal covering location model, the standard method for siting ambulances). At my first guess of 55% I also solved the 4-depot case exactly. It picked the same 4 sites as the step-by-step method.
5. **Sized the crews with a queueing model** (Erlang C, the same maths call centres use): for each depot and hour, the fewest crews so that 9 in 10 calls find a crew free.
6. **Prototyped a booking triage step** and modelled how much 6 pm crew load it frees.

## Where the next four depots should go

| Order | Model pick (BBMP ward) | 6 pm coverage after this pick |
|---|---|---|
| 1 | Nagapura (next to Malleshwaram) | 5.2% |
| 2 | Chamrajapet | 8.5% |
| 3 | Vijayanagar | 11.7% |
| 4 | Sampangiram Nagar | 14.7% |

Picks 5 to 10 (Pulikeshinagar, Yediyur, Shakthi Ganapathi Nagar, Peenya, Maruthi Mandir ward, Srinagar) take 6 pm coverage to 30.5%.

What this tells me:

1. **The next depots should go west and central, not further south-east.** All four live areas sit within about 7 km of each other. Domlur and Indiranagar are only about 1.2 km apart, so a second depot there adds little.
2. **Of my original 10 areas, Malleshwaram is the strongest single add** (+2.5% of BBMP at 6 pm), then Jayanagar (+2.0%), Hebbal (+1.6%) and Koramangala (+1.2%). HSR Layout and JP Nagar add under 0.6% each, because BTM and Bommanahalli already cover them.
3. **Whitefield, Bellandur and Marathahalli score low here, and I don't fully trust that.** The population grid comes from Census 2011 projections and likely undercounts the IT corridor. Electronic City is outside BBMP, so the model gives it zero. I'd check these against newer data, or Blinkit's own order density, before ruling them out.

## Paramedics are the real limit

Each hexagon goes to its fastest depot. Demand is 1 emergency per 100,000 people a day (assumption). The hourly pattern and the 44-minute average job come from my simulated trip file (made-up, illustrative).

- 4 live plus 4 new depots need 19 crews overnight, 19 by day and 24 in the evening: **62 paramedic shifts a day**. With 1.3 people on the roster per daily shift, for weekly offs, leave and training (assumption), that's **about 81 paramedics**.
- The new depots carry most of the load. Nagapura alone serves about 3.6 million people and needs 4 to 5 crews at a time.
- At 2 emergencies per 100,000 a day it rises to about 119 paramedics, and at 5 to about 206.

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
4. Pilot the triage step on one depot and track under-triage and the 6 pm 10-minute rate.

## Assumptions and sources

- **Population:** WorldPop 2020 constrained 100 m grid, India. **Ward boundaries:** DataMeet Municipal_Spatial_Data (BBMP, 243 wards). **Roads and hospitals:** OpenStreetMap via the Overpass API, Nov 2026.
- **Live depot locations:** approximate area centres for Domlur, Indiranagar, BTM Layout and Bommanahalli (assumption; exact sites aren't public).
- **Speeds (assumption):** motorway 60, trunk 50, primary 40, secondary 35, tertiary 30, unclassified 22, residential 20, living street 12, link roads 25 to 35 km/h; 15 km/h from a hexagon centre to the nearest road.
- **6 pm traffic:** 49% of free-flow, fitted to 20 Google Maps routes I timed for a weekday at 6 pm. Google gives car times; ambulances may be a little faster, so this is cautious.
- **Dispatch (assumption):** 2 minutes. **Demand (assumption):** 1 emergency per 100,000 people a day. **Hourly pattern and job time:** simulated trip file, illustrative only. **Roster factor (assumption):** 1.3.
- **Methods:** H3 hex grid, Dijkstra drive times, greedy maximal covering location with an exact check in PuLP + HiGHS, Erlang C crew sizing.
