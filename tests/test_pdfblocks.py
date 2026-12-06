from bidrounds.pdfblocks import parse_blocks, polygons, section



# Verbatim rows from the official documents used in block_feeds.json
def test_polish_pl1992_space_thousands_northing_first():
    t = "III. Area\n1 458 612,86 329 000,37\n2 449 098,43 390 925,24\n3 434 350,20 388 236,63\nIV. Other"
    b = parse_blocks(section(t, r"III\.", r"\nIV"), None, "projected", "y_x", " ", "Gostyń", (1, 7))
    assert b["Gostyń"][0] == (329000.37, 458612.86)
    lon, lat = polygons(b, "EPSG:2180").geometry.iloc[0].exterior.coords[0]
    assert 16 < lon < 18 and 51 < lat < 53


def test_croatian_dot_thousands_and_border_star():
    t = "Exploration Block DR-02/2\n1* 524.811,29 5.137.121,94\n2* 572.197,66 5.087.994,54\n3 503.089,00 5.110.426,00\n1* 524.811,29 5.137.121,94"
    b = parse_blocks(t, r"Exploration Block\s+([A-Z]{2,3}-\d{2}(?:/\d)?)", "projected", "x_y", ".")
    assert b["DR-02/2"] == [(524811.29, 5137121.94), (572197.66, 5087994.54), (503089.0, 5110426.0)]


def test_angolan_sentence_form_with_o_degree_typo():
    t = ("temos o ponto 1 com as coordenadas de Latitude 9º 33' 02.42\"S e Longitude 13º 52' 00.33\"E\n"
         "temos o ponto 2 com as coordenadas de Latitude 9o 33’ 02.43’’S e Longitude 14o 09’ 17.36’’E")
    pts = parse_blocks(t, None, "dms", "lat_lon", None, "KON 13")["KON 13"]
    assert abs(pts[0][1] + 9.55067) < 1e-4 and abs(pts[1][0] - 14.15482) < 1e-4


def test_greek_block_name_on_first_row_only():
    t = "South of Crete 1 | 23° 34' 57.84\"E | 34° 39' 56.19\"N\n | 24° 44' 57.94\"E | 34° 39' 56.22\"N"
    b = parse_blocks(t, r"^\s*(South of Crete \d|South of the Peloponnese|A2)\b", "dms", "lon_lat")
    assert len(b["South of Crete 1"]) == 2 and abs(b["South of Crete 1"][0][0] - 23.58273) < 1e-4


def test_lebanon_block_number_is_not_a_vertex_label():
    t = "BLOCK 2- COORDINATES\n2 A2 35.919039 34.614231 761652.55 3834139.11\n2 A3 35.950000 34.700000 764000.00 3843000.00"
    b = parse_blocks(t, r"BLOCK\s*(\d{1,2})\s*-\s*COORDINATES", "decimal", "lon_lat")
    assert b["2"] == [(35.919039, 34.614231), (35.95, 34.7)]
