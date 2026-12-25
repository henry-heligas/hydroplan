"""The QGIS project writer: CRS and measurement."""

from hydroplan import qgis

UTM_18N = ('PROJCS["WGS 84 / UTM zone 18N",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,'
           'AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],'
           'AUTHORITY["EPSG","4326"]],PROJECTION["Transverse_Mercator"],UNIT["metre",1],AUTHORITY["EPSG","32618"]]')


def test_ellipsoid_from_the_crs():
    assert qgis.ellipsoid_of(UTM_18N) == "EPSG:7030"
    wkt2 = 'GEOGCRS["x",DATUM["y",ELLIPSOID["GRS 1980",6378137,298.257222101,LENGTHUNIT["metre",1],ID["EPSG",7019]]]]'
    assert qgis.ellipsoid_of(wkt2) == "EPSG:7019"
    assert qgis.ellipsoid_of('GEOGCS["x",DATUM["y",SPHEROID["Custom",6378137,298.257223563]]]') == \
        "PARAMETER:6378137.000000:6356752.314245"  # no authority: QGIS takes the two axes
    assert qgis.ellipsoid_of('LOCAL_CS["a local grid"]') == "NONE"  # no ellipsoid: QGIS measures on the plane


def test_every_layer_with_geometry_carries_its_crs():
    layers = [qgis.Layer("streams", "Streams", "MULTILINESTRING"), qgis.Layer("layer_catalog", "Catalogue", None)]
    xml = qgis.build_project_xml("t", "t.gpkg", [qgis.Group("g", layers)], UTM_18N, "EPSG:32618", (0, 0, 1, 1))
    streams, catalogue = xml.split("<maplayer ")[1:]
    assert "<srs><spatialrefsys><wkt>" in streams and "<description>WGS 84 / UTM zone 18N</description>" in streams
    assert "<srs>" not in catalogue  # a table has no CRS to give
    assert '<Ellipsoid type="QString">EPSG:7030</Ellipsoid>' in xml
