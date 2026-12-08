r"""ArcGIS Enterprise / ArcGIS Server: publish the "Licensing tracker" map made by arcgis_pro_setup.py.

Two targets, chosen with --target:

* "federated": an ArcGIS Enterprise portal with a federated ArcGIS Server. Publishes a map image
  layer; the portal item can then be shared with your organisation's groups. Sign in to the portal
  in ArcGIS Pro first, or pass --portal and --user and the script signs in with the password you
  type when prompted.
* "standalone": a stand-alone ArcGIS Server site, through an ArcGIS Server connection file (.ags)
  made in ArcGIS Pro (Insert > Connections > Server > New ArcGIS Server). Publishes a map service
  (needs ArcGIS Pro 3.2 or later).

The data are copied to the server (copyDataToServer = True), so no data-store registration is
needed. After publishing, turn on the WMS, WFS or OGC Features capabilities in ArcGIS Server
Manager or the portal item settings if your users need them.

Run from the ArcGIS Pro command prompt:

    propy arcgis_publish.py --aprx "C:\Projects\Licensing.aprx" --target federated ^
        --portal https://portal.example.com/portal --server https://gis.example.com/server

    propy arcgis_publish.py --aprx "C:\Projects\Licensing.aprx" --target standalone ^
        --ags "C:\Projects\gis_server.ags"

Not tested in this project's CI (no ArcGIS licence there); please report problems at
https://github.com/mvittorio-dev/licensing-rounds-tracker/issues.
"""
import argparse
import getpass
import os
import sys
import tempfile

import arcpy

MAP_NAME = "Licensing tracker"
SERVICE = "Licensing_tracker"
SUMMARY = ("Oil and gas licensing rounds, blocks, country acreage systems, and awarded licences, wells, "
           "pipelines, facilities and fields from official open data. Every feature links to its source.")
TAGS = "oil and gas, licensing rounds, licences, wells, pipelines"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--aprx", required=True, help="ArcGIS Pro project with the 'Licensing tracker' map")
    ap.add_argument("--target", choices=["federated", "standalone"], required=True)
    ap.add_argument("--portal", help="portal URL (federated), e.g. https://portal.example.com/portal")
    ap.add_argument("--user", help="portal user name (federated; prompted if the project is not signed in)")
    ap.add_argument("--server", help="federated server URL, e.g. https://gis.example.com/server")
    ap.add_argument("--ags", help="ArcGIS Server connection file (.ags) for a stand-alone server")
    ap.add_argument("--name", default=SERVICE, help="service name")
    ap.add_argument("--folder", default="", help="server folder")
    a = ap.parse_args(argv)

    aprx = arcpy.mp.ArcGISProject(a.aprx)
    maps = aprx.listMaps(MAP_NAME)
    if not maps:
        sys.exit(f"No map named '{MAP_NAME}' in {a.aprx}: run arcgis_pro_setup.py first.")
    m = maps[0]
    out = tempfile.mkdtemp(prefix="licensing_tracker_")
    sddraft, sd = os.path.join(out, a.name + ".sddraft"), os.path.join(out, a.name + ".sd")

    if a.target == "federated":
        if not a.server:
            sys.exit("--server (the federated server URL) is required for --target federated")
        if a.portal and a.user:
            arcpy.SignInToPortal(a.portal, a.user, getpass.getpass(f"Password for {a.user}: "))
        draft = m.getWebLayerSharingDraft("FEDERATED_SERVER", "MAP_IMAGE", a.name)
        draft.federatedServerUrl = a.server
        target = a.server
    else:
        if not a.ags:
            sys.exit("--ags (an ArcGIS Server connection file) is required for --target standalone")
        draft = m.getWebLayerSharingDraft("STANDALONE_SERVER", "MAP_SERVICE", a.name)
        draft.targetServer = a.ags
        target = a.ags
    draft.copyDataToServer = True
    draft.overwriteExistingService = True
    draft.summary, draft.tags = SUMMARY, TAGS
    draft.credits = "National regulators and EMODnet (see each feature's source and feature_url)"
    if a.folder:
        draft.serverFolder = a.folder
    draft.exportToSDDraft(sddraft)
    print("Staging", sddraft)
    arcpy.server.StageService(sddraft, sd)
    print("Uploading to", target)
    arcpy.server.UploadServiceDefinition(sd, target)
    print(f"Published '{a.name}'.")


if __name__ == "__main__":
    main()
