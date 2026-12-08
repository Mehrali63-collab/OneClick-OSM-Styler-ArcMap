# -*- coding: utf-8 -*-
"""
OneClick OSM Styler - DIRECT .STYLE ArcObjects backend
Developed by Mehr Ali
ArcMap 10.8 / Python 2.7

IMPORTANT:
- No .lyr template is referenced anywhere in this backend.
- Master symbology source is OSM_Custom_2026.style.
- ArcObjects/comtypes applies the final renderer automatically.
- OSM_CAT remains the standardized source-category field.
- OSM_SYMBOL stores the exact custom style symbol name to match.
"""

import arcpy
import os

STANDARD_FIELD = "OSM_CAT"
SYMBOL_FIELD = "OSM_SYMBOL"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_INSTALL_DIR = os.path.dirname(_THIS_DIR)
STYLE_FILE = os.path.join(_INSTALL_DIR, "symbology", "OSM_Custom_2026.style")

LAYER_TYPE_CONFIG = {
    "roads": {
        "match_keywords": ["road", "roads"],
        "candidate_fields": ["highway", "fclass", "road_type", "type", "class"],
    },
    "railways": {
        "match_keywords": ["railway", "railways", "rail"],
        "candidate_fields": ["railway", "fclass", "type"],
    },
    "waterways": {
        "match_keywords": ["waterway", "waterways"],
        "candidate_fields": ["waterway", "fclass", "type"],
    },
    "buildings": {
        "match_keywords": ["building", "buildings"],
        "candidate_fields": ["building", "fclass", "type", "bldg_type"],
    },
    "places": {
        "match_keywords": ["populated_places", "osm_places", "places", "place"],
        "candidate_fields": ["place", "fclass", "type"],
    },
    "pois": {
        "match_keywords": ["points_of_interest", "osm_pois", "pois", "poi"],
        "candidate_fields": ["amenity", "shop", "tourism", "man_made", "fclass"],
    },
}

ROAD_SYMBOLS = {
    "motorway": "Road_motorway",
    "motorway_link": "Road_motorway",
    "trunk": "Road_trunk",
    "trunk_link": "Road_trunk",
    "primary": "Road_primary",
    "primary_link": "Road_primary",
    "secondary": "Road_secondary",
    "secondary_link": "Road_secondary",
    "tertiary": "Road_tertiary",
    "tertiary_link": "Road_tertiary",
    "residential": "Road_residential",
    "living_street": "Road_residential",
    "service": "Road_service",
    "track": "Road_track",
    "path": "Road_path",
    "footway": "Road_path",
    "cycleway": "Road_path",
    "bridleway": "Road_path",
    "pedestrian": "Road_path",
    "steps": "Road_path",
    "unclassified": "Road_unclassified",
}

WATER_SYMBOLS = {
    "river": "Water_river",
    "stream": "Water_stream",
    "canal": "Water_canal",
    "drain": "Water_drain",
}

BUILDING_SYMBOLS = {
    "commercial": "Building_commercial",
    "retail": "Building_commercial",
    "industrial": "Building_industrial",
    "warehouse": "Building_industrial",
}

PLACE_SYMBOLS = {
    "city": "place_city",
    "town": "place_town",
    "village": "place_village",
    "locality": "Place_locality",
}

POI_SYMBOLS = {
    "hospital": "POI_hospital",
    "clinic": "POI_hospital",
    "doctors": "POI_hospital",
    "school": "POI_school",
    "college": "POI_college",
    "university": "POI_college",
    "mosque": "POI_mosque",
    "place_of_worship": "POI_mosque",
    "police": "POI_police",
    "government": "POI_government",
    "townhall": "POI_government",
    "public_building": "POI_government",
}

RAILWAY_SYMBOLS = {
    "station": "Railway_station",
    "halt": "Railway_station",
    "stop": "Railway_station",
}


def inspect_layer(layer):
    field_names = [f.name for f in arcpy.ListFields(layer)]
    print("Layer: " + str(layer.name if hasattr(layer, "name") else layer))
    print("Fields found: " + str(field_names))


def _safe_value(value, max_length=254):
    if value is None:
        return None
    try:
        text = unicode(value)
    except Exception:
        try:
            text = str(value)
        except Exception:
            return None
    try:
        text = text.encode("ascii", "ignore")
    except Exception:
        pass
    text = str(text).strip()
    if not text:
        return None
    if len(text) > max_length:
        text = text[:max_length]
    return text


def _field_names(layer):
    return [f.name for f in arcpy.ListFields(layer)]


def _ensure_text_field(layer, field_name):
    if field_name not in _field_names(layer):
        arcpy.AddField_management(layer, field_name, "TEXT", field_length=254)
        print("  Added " + field_name + " to " + layer.name)


def _find_available_candidate_fields(layer, candidate_fields):
    existing = _field_names(layer)
    return [f for f in candidate_fields if f in existing]


def standardize_category_field(layer, layer_type, force=False):
    if layer_type not in LAYER_TYPE_CONFIG:
        print("ERROR: Unknown layer_type " + layer_type)
        return False

    existing = _field_names(layer)
    candidates = LAYER_TYPE_CONFIG[layer_type]["candidate_fields"]
    available = _find_available_candidate_fields(layer, candidates)

    # Existing OSM_CAT is valid when there are no source category fields.
    if STANDARD_FIELD in existing and not force and not available:
        print("  Using existing " + STANDARD_FIELD + " on " + layer.name)
        return True

    # Preserve already-populated OSM_CAT unless force=True.
    if STANDARD_FIELD in existing and not force:
        nonempty = False
        try:
            with arcpy.da.SearchCursor(layer, [STANDARD_FIELD]) as cur:
                for row in cur:
                    if _safe_value(row[0]):
                        nonempty = True
                        break
        except Exception:
            pass
        if nonempty:
            print("  " + layer.name + " already has populated " + STANDARD_FIELD)
            return True

    if not available:
        print("ERROR: " + layer.name + " has no usable category field.")
        print("Expected one of: " + str(candidates))
        return False

    _ensure_text_field(layer, STANDARD_FIELD)

    cursor_fields = available + [STANDARD_FIELD]
    updated = 0

    with arcpy.da.UpdateCursor(layer, cursor_fields) as cursor:
        for row in cursor:
            category = None
            for i in range(len(available)):
                v = _safe_value(row[i])
                if v:
                    category = v.lower()
                    break
            row2 = list(row)
            row2[-1] = category
            cursor.updateRow(row2)
            updated += 1

    print("  Standardized " + layer.name + ": " + str(updated) + " row(s)")
    return True


def _symbol_name(layer_type, category, geometry_type=None):
    cat = (_safe_value(category) or "").lower()

    if layer_type == "roads":
        return ROAD_SYMBOLS.get(cat, "Road_other")

    if layer_type == "waterways":
        return WATER_SYMBOLS.get(cat, "Water_other")

    if layer_type == "buildings":
        return BUILDING_SYMBOLS.get(cat, "Building_general")

    if layer_type == "places":
        return PLACE_SYMBOLS.get(cat, "Place_locality")

    if layer_type == "pois":
        return POI_SYMBOLS.get(cat, "POI_other")

    if layer_type == "railways":
        # HOTOSM railway source in this project is normally point geometry.
        if geometry_type and geometry_type.lower() in ("point", "multipoint"):
            return RAILWAY_SYMBOLS.get(cat, "Railway_other_point")
        if cat in ("rail", "main", "subway", "light_rail"):
            return "Railway_main"
        return "Railway_other"

    return None


def populate_symbol_field(layer, layer_type, force=False):
    """
    Populate OSM_SYMBOL efficiently.

    ArcMap OSM datasets can contain >1 million features.  The old version
    rewrote every row on every button click.  This version first validates
    the existing values and updates only rows whose expected symbol differs.
    """
    _ensure_text_field(layer, SYMBOL_FIELD)

    geometry_type = None
    try:
        geometry_type = arcpy.Describe(layer).shapeType
    except Exception:
        pass

    # Fast validation: if every sampled/non-empty row already contains the
    # expected symbol, avoid opening an UpdateCursor over the whole dataset.
    if not force:
        checked = 0
        mismatch = False
        try:
            with arcpy.da.SearchCursor(
                    layer, [STANDARD_FIELD, SYMBOL_FIELD]) as cursor:
                for row in cursor:
                    expected = _symbol_name(layer_type, row[0], geometry_type)
                    current = _safe_value(row[1])
                    if current != expected:
                        mismatch = True
                        break
                    checked += 1

            if checked > 0 and not mismatch:
                print("  " + layer.name + " already has valid " + SYMBOL_FIELD +
                      "; no rows rewritten.")
                return True
        except Exception:
            pass

    updated = 0
    unchanged = 0
    with arcpy.da.UpdateCursor(
            layer, [STANDARD_FIELD, SYMBOL_FIELD]) as cursor:
        for row in cursor:
            expected = _symbol_name(layer_type, row[0], geometry_type)
            current = _safe_value(row[1])

            if force or current != expected:
                row2 = list(row)
                row2[1] = expected
                cursor.updateRow(row2)
                updated += 1
            else:
                unchanged += 1

    print("  " + SYMBOL_FIELD + ": " + str(updated) +
          " updated; " + str(unchanged) + " unchanged.")
    return True


def _match_style_with_native_tool(target_layer):
    """
    ArcMap 10.8 does not expose MatchLayerSymbologyToAStyle through ArcPy.
    The custom .style remains the master source.  This function deliberately
    refuses to pretend that ArcPy can perform the final style match.

    The layer is already prepared with OSM_SYMBOL.  In ArcMap use:
      Layer Properties > Symbology > Categories >
      Match to symbols in a style
    Value field: OSM_SYMBOL
    Style: OSM_Custom_2026.style

    The manual match has been verified to work on the roads layer.
    """
    if not os.path.exists(STYLE_FILE):
        raise Exception("Custom style not found: " + STYLE_FILE)

    raise RuntimeError(
        "ArcMap 10.8 ArcPy cannot automate 'Match to symbols in a style'. "
        "Layer '" + target_layer.name + "' is prepared. "
        "Use Value Field = " + SYMBOL_FIELD +
        " and Style = " + STYLE_FILE
    )

def apply_symbology(target_layer, layer_type, df=None):
    if not standardize_category_field(target_layer, layer_type):
        return False

    populate_symbol_field(target_layer, layer_type)

    try:
        _match_style_with_native_tool(target_layer)
        print("Applied DIRECT .style symbology to " + target_layer.name)
        return True
    except Exception as e:
        # Do not hide renderer errors. Let the Add-In catch this and show
        # the exact ArcMap 10.8 failure in its MessageBox.
        raise RuntimeError(
            "DIRECT STYLE RENDERER ERROR on " +
            target_layer.name +
            "\n\n" +
            repr(e)
        )


def _detect_layer_type(layer):
    name = layer.name.lower()
    try:
        data_source = layer.dataSource.lower()
    except Exception:
        data_source = ""

    haystack = name + " " + data_source

    # More specific names first.
    order = ["pois", "places", "waterways", "railways", "buildings", "roads"]
    for layer_type in order:
        for keyword in LAYER_TYPE_CONFIG[layer_type]["match_keywords"]:
            if keyword in haystack:
                return layer_type
    return None


def apply_symbology_to_all_osm_layers(mxd, df):
    if not os.path.exists(STYLE_FILE):
        raise Exception("STYLE FILE NOT FOUND: " + STYLE_FILE)

    applied_count = 0
    detected_count = 0

    print("STYLE SOURCE:")
    print(STYLE_FILE)

    for layer in arcpy.mapping.ListLayers(mxd, "", df):
        try:
            if not layer.isFeatureLayer:
                continue
        except Exception:
            continue

        layer_type = _detect_layer_type(layer)
        if not layer_type:
            continue

        detected_count += 1
        print("------------------------------------------")
        print("Detected " + layer_type + ": " + layer.name)

        if apply_symbology(layer, layer_type, df):
            applied_count += 1

    arcpy.RefreshTOC()
    arcpy.RefreshActiveView()

    print("------------------------------------------")
    print("Detected OSM layers: " + str(detected_count))
    print("Styled layers: " + str(applied_count))
    return applied_count


def prepare_all_osm_layers(mxd, df, force=False):
    """
    Recommended ArcMap 10.8 batch preparation entry point.

    Detects every supported OSM feature layer, prepares OSM_CAT and
    OSM_SYMBOL, and DOES NOT invoke the unsupported ArcPy style matcher.
    Returns the number of prepared layers.
    """
    if not os.path.exists(STYLE_FILE):
        raise Exception("STYLE FILE NOT FOUND: " + STYLE_FILE)

    prepared_count = 0
    detected_count = 0

    print("STYLE SOURCE:")
    print(STYLE_FILE)

    for layer in arcpy.mapping.ListLayers(mxd, "", df):
        try:
            if not layer.isFeatureLayer:
                continue
        except Exception:
            continue

        layer_type = _detect_layer_type(layer)
        if not layer_type:
            continue

        detected_count += 1
        print("------------------------------------------")
        print("Detected " + layer_type + ": " + layer.name)

        if standardize_category_field(layer, layer_type, force=force):
            populate_symbol_field(layer, layer_type, force=force)
            prepared_count += 1

    arcpy.RefreshTOC()
    arcpy.RefreshActiveView()

    print("------------------------------------------")
    print("Detected OSM layers: " + str(detected_count))
    print("Prepared layers: " + str(prepared_count))
    print("Final ArcMap step: Match OSM_SYMBOL to OSM_Custom_2026.style.")
    return prepared_count



def _load_arcobjects_modules():
    """Load the ArcObjects wrapper modules required by the automatic renderer."""
    try:
        import comtypes.client
    except ImportError:
        raise Exception(
            "The Python package 'comtypes' is not installed for ArcMap.\n"
            "Install it once from a Command Prompt (as Administrator):\n"
            "C:\\Python27\\ArcGIS10.x\\Scripts\\pip install \"comtypes<1.2\"\n"
            "(replace 10.x with your ArcGIS version, e.g. 10.8)"
        )

    # Find the ArcGIS Desktop "com" folder for any 10.x version
    base = r"C:\Program Files (x86)\ArcGIS\Desktop10.8\com"
    try:
        install_dir = arcpy.GetInstallInfo()["InstallDir"]
        if install_dir and os.path.isdir(os.path.join(install_dir, "com")):
            base = os.path.join(install_dir, "com")
    except Exception:
        pass
    required = [
        "esriDisplay.olb",
        "esriFramework.olb",
        "esriGeoDatabase.olb",
        "esriCarto.olb",
        "esriArcMapUI.olb",
    ]

    for name in required:
        path = os.path.join(base, name)
        if os.path.exists(path):
            comtypes.client.GetModule(path)

    import comtypes.gen.esriDisplay as esriDisplay
    import comtypes.gen.esriFramework as esriFramework
    import comtypes.gen.esriGeoDatabase as esriGeoDatabase
    import comtypes.gen.esriCarto as esriCarto
    import comtypes.gen.esriArcMapUI as esriArcMapUI

    return (comtypes.client, esriDisplay, esriFramework,
            esriGeoDatabase, esriCarto, esriArcMapUI)


def _next_style_item(enum_items):
    try:
        return enum_items.Next()
    except TypeError:
        items = enum_items.Next(1)
        if not items:
            return None
        return items[0]


def _style_class_for_layer(layer):
    try:
        shape = (arcpy.Describe(layer).shapeType or "").lower()
    except Exception:
        shape = ""

    if shape in ("point", "multipoint"):
        return "Marker Symbols"
    if shape in ("polygon",):
        return "Fill Symbols"
    return "Line Symbols"


def _build_style_lookup(style_file, class_name,
                        comtypes_client, esriDisplay):
    if not os.path.exists(style_file):
        raise Exception("Custom style not found: " + style_file)

    sg = comtypes_client.CreateObject(
        "esriFramework.StyleGallery",
        interface=esriDisplay.IStyleGallery
    )

    storage = sg.QueryInterface(esriDisplay.IStyleGalleryStorage)

    try:
        storage.AddFile(style_file)
    except Exception:
        pass

    try:
        sg.LoadStyle(style_file, class_name)
    except Exception:
        pass

    lookup = {}
    style_sets = [
        style_file,
        os.path.basename(style_file),
        os.path.splitext(os.path.basename(style_file))[0],
        ""
    ]

    for style_set in style_sets:
        try:
            enum_items = sg.Items(class_name, style_set, "")
        except Exception:
            continue

        while True:
            item = _next_style_item(enum_items)
            if not item:
                break

            try:
                name = unicode(item.Name)
            except Exception:
                name = str(item.Name)

            if name and name not in lookup:
                lookup[name] = item.Item

        if lookup:
            break

    return lookup


def _get_real_arcobjects_layer(arcpy_layer,
                               comtypes_client,
                               esriFramework,
                               esriCarto,
                               esriArcMapUI):
    """Return the real IGeoFeatureLayer from the running ArcMap FocusMap."""
    app = comtypes_client.CreateObject(
        esriFramework.AppRef,
        interface=esriFramework.IApplication
    )

    mxdoc = app.Document.QueryInterface(esriArcMapUI.IMxDocument)
    amap = mxdoc.FocusMap

    target_name = unicode(arcpy_layer.name).lower()

    for i in range(amap.LayerCount):
        try:
            ao_layer = amap.Layer[i]
        except Exception:
            try:
                ao_layer = amap.get_Layer(i)
            except Exception:
                continue

        # Compare name before/after QI; some layer types expose Name differently.
        try:
            ao_name = unicode(ao_layer.Name).lower()
        except Exception:
            ao_name = ""

        if ao_name and ao_name != target_name:
            continue

        try:
            geo = ao_layer.QueryInterface(esriCarto.IGeoFeatureLayer)
        except Exception:
            continue

        try:
            geo_name = unicode(geo.Name).lower()
        except Exception:
            geo_name = ao_name

        if geo_name == target_name:
            return geo

    raise Exception(
        "ArcObjects feature layer not found in FocusMap: " +
        arcpy_layer.name
    )


def apply_style_with_arcobjects(target_layer):
    """
    Apply OSM_Custom_2026.style automatically using OSM_SYMBOL.

    Returns a dict containing matched and missing style symbol names.
    """
    (comtypes_client, esriDisplay, esriFramework,
     esriGeoDatabase, esriCarto, esriArcMapUI) = _load_arcobjects_modules()

    class_name = _style_class_for_layer(target_layer)
    lookup = _build_style_lookup(
        STYLE_FILE,
        class_name,
        comtypes_client,
        esriDisplay
    )

    if not lookup:
        raise Exception(
            "No style items found in '" + class_name +
            "' from " + STYLE_FILE
        )

    values = sorted(set([
        row[0]
        for row in arcpy.da.SearchCursor(target_layer, [SYMBOL_FIELD])
        if row[0]
    ]))

    uvr = comtypes_client.CreateObject(
        "esriCarto.UniqueValueRenderer",
        interface=esriCarto.IUniqueValueRenderer
    )

    uvr.FieldCount = 1
    try:
        uvr.set_Field(0, SYMBOL_FIELD)
    except Exception:
        uvr.Field[0] = SYMBOL_FIELD

    uvr.UseDefaultSymbol = False

    matched = []
    missing = []
    first_symbol = None

    for value in values:
        symbol = lookup.get(value)
        if symbol is None:
            missing.append(value)
            continue

        if first_symbol is None:
            first_symbol = symbol

        uvr.AddValue(value, SYMBOL_FIELD, symbol)
        matched.append(value)

    if first_symbol is None:
        raise Exception(
            "None of the OSM_SYMBOL values in layer '" +
            target_layer.name + "' exist in the custom style."
        )

    # Missing categories remain visible rather than disappearing.
    uvr.DefaultSymbol = first_symbol
    uvr.UseDefaultSymbol = True

    geo_layer = _get_real_arcobjects_layer(
        target_layer,
        comtypes_client,
        esriFramework,
        esriCarto,
        esriArcMapUI
    )

    feature_renderer = uvr.QueryInterface(esriCarto.IFeatureRenderer)
    geo_layer.Renderer = feature_renderer

    print("  AUTO STYLE APPLIED: " + target_layer.name)
    print("  Style class: " + class_name)
    print("  Style items available: " + str(len(lookup)))
    print("  Matched symbols: " + str(len(matched)))
    if missing:
        print("  Missing style symbols: " + str(missing))

    return {
        "layer": target_layer.name,
        "style_class": class_name,
        "style_items": len(lookup),
        "matched": matched,
        "missing": missing,
    }


def auto_style_all_osm_layers(mxd, df, force=False):
    """
    One-click OSM workflow:
      detect -> OSM_CAT -> OSM_SYMBOL -> custom .style -> renderer -> refresh.

    Returns a result dictionary suitable for the Python Add-In popup.
    """
    if not os.path.exists(STYLE_FILE):
        raise Exception("STYLE FILE NOT FOUND: " + STYLE_FILE)

    detected = 0
    prepared = 0
    styled = 0
    failures = []
    missing_by_layer = {}

    print("STYLE SOURCE:")
    print(STYLE_FILE)

    for layer in arcpy.mapping.ListLayers(mxd, "", df):
        try:
            if not layer.isFeatureLayer:
                continue
        except Exception:
            continue

        layer_type = _detect_layer_type(layer)
        if not layer_type:
            continue

        detected += 1
        print("------------------------------------------")
        print("Detected " + layer_type + ": " + layer.name)

        try:
            if not standardize_category_field(layer, layer_type, force=force):
                failures.append(layer.name + ": category preparation failed")
                continue

            populate_symbol_field(layer, layer_type, force=force)
            prepared += 1

            result = apply_style_with_arcobjects(layer)
            styled += 1

            if result["missing"]:
                missing_by_layer[layer.name] = result["missing"]

        except Exception as e:
            failures.append(layer.name + ": " + repr(e))
            print("ERROR on " + layer.name + ": " + repr(e))

    arcpy.RefreshTOC()
    arcpy.RefreshActiveView()

    print("------------------------------------------")
    print("Detected OSM layers: " + str(detected))
    print("Prepared layers: " + str(prepared))
    print("Automatically styled layers: " + str(styled))

    return {
        "detected": detected,
        "prepared": prepared,
        "styled": styled,
        "missing": missing_by_layer,
        "failures": failures,
    }

def select_all(layer):
    arcpy.SelectLayerByAttribute_management(layer, "NEW_SELECTION", "1=1")
    count = int(arcpy.GetCount_management(layer).getOutput(0))
    print("Selected all features in " + layer.name + ": " + str(count))
    return count


def select_by_value(layer, field, value):
    field_delimited = arcpy.AddFieldDelimiters(layer, field)
    safe = str(value).replace("'", "''")
    where_clause = field_delimited + " = '" + safe + "'"
    arcpy.SelectLayerByAttribute_management(layer, "NEW_SELECTION", where_clause)
    count = int(arcpy.GetCount_management(layer).getOutput(0))
    print("Selected " + str(count) + " feature(s) where " + field + " = " + str(value))
    return count


def select_by_category(layer, category_value):
    return select_by_value(layer, STANDARD_FIELD, category_value)


def clear_selection(layer):
    arcpy.SelectLayerByAttribute_management(layer, "CLEAR_SELECTION")
    print("Selection cleared on " + layer.name)


def clear_selection_on_all_layers(mxd, df):
    for layer in arcpy.mapping.ListLayers(mxd, "", df):
        if layer.isFeatureLayer:
            arcpy.SelectLayerByAttribute_management(layer, "CLEAR_SELECTION")
    print("Selection cleared on all layers.")
