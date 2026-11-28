# Getting the raw data (not stored in this repo, about 640 MB)

Put these in a folder called `raw/` next to `code/`.

| File | Source |
|---|---|
| `roads.json` | OpenStreetMap via the Overpass API: every way tagged `highway` = motorway to living_street (and their links) in the box 12.80,77.40,13.20,77.85. Query in `roads.overpassql` below. |
| `hospitals.json` | Overpass: `amenity=hospital` or `healthcare=hospital` nodes and ways in the same box, `out center tags`. |
| `ind_pop_2020_100m_constrained.tif` | WorldPop 2020 constrained 100 m population, India: https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/IND/ind_ppp_2020_constrained.tif |
| `code/dl/BBMP.geojson` | DataMeet Municipal_Spatial_Data, Bangalore/BBMP.geojson (243 wards) |
| `code/dl/leaflet.css` | Leaflet 1.9.4 stylesheet |

roads.overpassql:

```
[out:json][timeout:300];
way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|living_street)$"](12.80,77.40,13.20,77.85);
out body;
>;
out skel qt;
```

Then run `python code/analysis.py`, `python code/model.py`, `python code/build.py`.
