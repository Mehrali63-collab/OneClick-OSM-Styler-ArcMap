# -*- coding: utf-8 -*-

import arcpy
import pythonaddins
import os
import sys


class StyleAllOSMButton(object):

    def __init__(self):
        self.enabled = True
        self.checked = False

    def onClick(self):

        try:
            # -------------------------------------------------
            # Find Install\scripts relative to this Add-In file
            # -------------------------------------------------
            install_folder = os.path.dirname(
                os.path.abspath(__file__)
            )

            scripts_folder = os.path.join(
                install_folder,
                "scripts"
            )

            if scripts_folder not in sys.path:
                sys.path.insert(0, scripts_folder)

            # -------------------------------------------------
            # Load latest OSM backend
            # -------------------------------------------------
            import arcpy_osm_toolkit
            reload(arcpy_osm_toolkit)

            # -------------------------------------------------
            # Current ArcMap document
            # -------------------------------------------------
            mxd = arcpy.mapping.MapDocument("CURRENT")

            dfs = arcpy.mapping.ListDataFrames(mxd)

            if len(dfs) == 0:
                pythonaddins.MessageBox(
                    "No Data Frame found in current ArcMap document.",
                    "OneClick OSM Styler",
                    0
                )
                return

            df = dfs[0]

            # -------------------------------------------------
            # ONE-CLICK AUTO STYLE
            # detect -> OSM_CAT -> OSM_SYMBOL -> .style -> renderer
            # -------------------------------------------------
            result = (
                arcpy_osm_toolkit
                .auto_style_all_osm_layers(
                    mxd,
                    df,
                    force=False
                )
            )

            msg = (
                str(result["styled"])
                + " OSM layer(s) styled automatically.\n\n"
                + "Detected: " + str(result["detected"]) + "\n"
                + "Prepared: " + str(result["prepared"]) + "\n"
                + "Styled: " + str(result["styled"])
            )

            if result["missing"]:
                msg += "\n\nMissing style symbols:\n"
                for layer_name in sorted(result["missing"].keys()):
                    msg += layer_name + ": " + ", ".join(result["missing"][layer_name]) + "\n"

            if result["failures"]:
                msg += "\nFailures:\n" + "\n".join(result["failures"])

            msg += "\n\n----------------------------------------\n"
            msg += "OneClick OSM Styler for ArcMap - Developed by Mehr Ali\n"
            msg += "github.com/Mehrali63-collab/OneClick-OSM-Styler-ArcMap"

            pythonaddins.MessageBox(
                msg,
                "OneClick OSM Styler",
                0
            )

        except Exception as e:

            pythonaddins.MessageBox(
                "OneClick OSM Styler - Error:\n\n"
                + repr(e),
                "OneClick OSM Styler",
                0
            )
