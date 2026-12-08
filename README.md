# OneClick OSM Styler – ArcMap Add-In

One-click cartographic styling for OpenStreetMap (OSM) layers in **ArcMap 10.x**.

The add-in adds a **OneClick OSM Styler** toolbar with a **Style All OSM Layers** button. One click detects every OSM layer in the map and applies a custom cartographic style from `OSM_Custom_2026.style`.

## How it works

1. **Detects** OSM layers by their names: roads, railways, waterways, buildings, places and POIs.
2. **Reads the category** of each feature from the OSM fields (`highway`, `fclass`, `railway`, `waterway`, `building`, `place`, `amenity`, `shop`, ...) and stores it in a standard field, `OSM_CAT`.
3. **Chooses a symbol** for each category (for example `Road_motorway`) and stores its name in `OSM_SYMBOL`.
4. **Applies the symbols** from `OSM_Custom_2026.style` to each layer and refreshes the map.
5. Shows a summary of how many layers were detected, prepared and styled.

Works with HOT-OSM / Humanitarian Data Exchange shapefiles (e.g. `hotosm_pak_roads_lines_shp`) and Geofabrik shapefiles (`fclass` field).

## Requirements

- ArcGIS Desktop (ArcMap) **10.x**, tested on **10.8**
- The Python package **comtypes** for ArcMap's Python 2.7 (one-time install, see below)

## Installation

1. Download **`OneClick_OSM_Styler_ArcMap.esriaddin`** from the [Releases](../../releases) page.
2. Close ArcMap and **double-click** the `.esriaddin` file → **Install Add-In**.
3. Open ArcMap. If the **OneClick OSM Styler** toolbar is not visible: **Customize → Toolbars → OneClick OSM Styler**.

### One-time setup: comtypes

Open a **Command Prompt as Administrator** and run (change `10.8` to your ArcGIS version):

```
C:\Python27\ArcGIS10.8\Scripts\pip install "comtypes<1.2"
```

## Usage

1. Add your OSM layers to the map (roads, railways, waterways, buildings, places, POIs).
2. Click **Style All OSM Layers** on the OneClick OSM Styler toolbar.
3. Read the summary message.

> **Note:** the tool adds two text fields, `OSM_CAT` and `OSM_SYMBOL`, to each OSM layer's attribute table. Make a copy of your data first if you want to keep it unchanged.

## Building the add-in from source

The repository contains the add-in source (`config.xml`, `Images/`, `Install/`). To rebuild the `.esriaddin` file, run `makeaddin.py` with ArcMap's Python 2.7.

## License

MIT License. See [LICENSE](LICENSE).

## Author

**Mehr Ali** – [github.com/Mehrali63-collab](https://github.com/Mehrali63-collab)
