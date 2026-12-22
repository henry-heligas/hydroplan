import numpy as np
import pytest

from hydroplan import climate, flood, runoff, sealevel, terrain
from hydroplan.raster import Raster, read_ascii_grid, write_ascii_grid


def tilted_valley(n=21, cs=10.0):
    r, c = np.indices((n, n))
    z = 100.0 - 2.0 * r + 1.0 * np.abs(c - n // 2)  # drains south along the centre column
    return Raster(z, cs)


# --- terrain ---------------------------------------------------------------

def test_fill_removes_pit_and_keeps_drainage():
    z = np.full((7, 7), 10.0)
    z[3, 3] = 2.0
    z[:, 0] = 5.0  # outlet side
    filled = terrain.fill_depressions(Raster(z, 1.0))
    assert filled.data[3, 3] > 9.99
    fdir = terrain.flow_direction(filled)
    interior = fdir[1:-1, 1:-1]
    assert (interior >= 0).all(), "every interior cell must drain after filling"


def test_accumulation_collects_whole_valley_at_outlet():
    dem = tilted_valley()
    filled = terrain.fill_depressions(dem)
    g = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    acc = g.accumulate()
    n = dem.data.size
    assert acc.max() == pytest.approx(acc[-1, dem.shape[1] // 2])
    # Only edge cells can be outlets, so the outlet total is a large share of the grid
    assert acc.max() > 0.5 * n
    # Mass balance: sum over outlets equals cell count
    outlets = g.order[g.down[g.order] < 0]
    assert acc.ravel()[outlets].sum() == pytest.approx(n)


def test_hand_zero_on_streams_and_positive_on_slopes():
    dem = tilted_valley()
    filled = terrain.fill_depressions(dem)
    g = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    acc = g.accumulate()
    streams = terrain.extract_streams(acc, dem.cellsize, threshold_km2=20 * dem.cell_area / 1e6)
    hand, drain = terrain.height_above_nearest_drainage(filled, g, streams)
    assert np.allclose(hand[streams], 0.0)
    assert np.nanmax(hand) > 5


def test_watershed_and_basins():
    dem = tilted_valley()
    filled = terrain.fill_depressions(dem)
    g = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    acc = g.accumulate()
    r, c = dem.shape[0] - 1, dem.shape[1] // 2
    ws = terrain.watershed(g, r, c)
    assert ws.sum() == acc[r, c]
    basins = terrain.label_basins(g)
    assert basins[r, c] == 1  # largest basin ranked first
    assert (basins > 0).all()


def test_slope_of_plane():
    r, c = np.indices((10, 10))
    s = terrain.slope(Raster(0.1 * c * 5.0, 5.0))  # 10% grade along x
    assert np.allclose(s[2:-2, 2:-2], 10.0)


# --- runoff ----------------------------------------------------------------

def test_scs_runoff_known_value():
    q = runoff.scs_runoff_depth(100.0, np.array([80.0]))
    s = 25400 / 80 - 254
    assert q[0] == pytest.approx((100 - 0.2 * s) ** 2 / (100 + 0.8 * s))


def test_scs_no_runoff_below_initial_abstraction_and_water_passes_all():
    q = runoff.scs_runoff_depth(5.0, np.array([60.0, 100.0]))
    assert q[0] == 0.0 and q[1] == 5.0


def test_curve_number_lookup_and_nlcd():
    lc = runoff.reclassify_nlcd(np.array([[24, 41], [11, 82]]))
    cn = runoff.curve_number(lc, np.array([[4, 1], [3, 2]]))
    assert cn.tolist() == [[95, 30], [100, 78]]


# --- climate ---------------------------------------------------------------

def test_rain_rate_is_duration_dependent():
    t = climate.RAIN_TIERS["central"]
    assert t.rate(0.5) == 0.15 and t.rate(48) == 0.08
    assert 0.08 < t.rate(6) < 0.15


def test_uplift_applied_from_baseline_gwl():
    case = climate.ClimateCase("x", "x", gwl_c=2.0, rain_tier="central")
    assert case.rain_multiplier(24, baseline_gwl_c=2.0) == pytest.approx(1.0)
    assert case.rain_multiplier(24, baseline_gwl_c=1.0) == pytest.approx(1.08)
    assert case.rain_multiplier(1, baseline_gwl_c=0.0) == pytest.approx(1.15 ** 2)
    assert climate.ClimateCase("p", "p").rain_multiplier(1, 1.0) == 1.0


def test_tiers_are_ordered():
    for d in (0.5, 3, 24):
        lo, mid, hi = (climate.RAIN_TIERS[k].rate(d) for k in ("lower", "central", "upper"))
        assert lo <= mid <= hi


def test_pathway_lookup_and_crossing():
    p = climate.PATHWAYS["ssp245"]
    assert p.gwl_at(2050) == pytest.approx(2.0)
    assert p.crossing_year(1.5) <= 2030
    assert climate.PATHWAYS["ssp126"].crossing_year(2.5) is None
    with pytest.raises(ValueError):
        p.gwl_at(2200)


def test_default_cases_and_custom_spec():
    cases = climate.default_cases()
    assert set(cases) == {"present", "2050-central", "2100-upper", "high-end"}
    assert cases["high-end"].slr_m > cases["2100-upper"].slr_m > cases["2050-central"].slr_m
    c = climate.parse_case("mine:2.5:upper:0.4", cases)
    assert (c.gwl_c, c.rain_tier, c.slr_m) == (2.5, "upper", 0.4)
    with pytest.raises(ValueError):
        climate.parse_case("nope", cases)


def test_loaders(tmp_path):
    pw = tmp_path / "pw.csv"
    pw.write_text("pathway,year,gwl_c\nM,2025,1.4\nM,2100,2.9\n")
    assert climate.load_pathways(str(pw))["M"].gwl_at(2100) == pytest.approx(2.9)
    sl = tmp_path / "sl.csv"
    sl.write_text("scenario,year,slr_m\nint,2020,0.05\nint,2100,1.0\n")
    curve = sealevel.load_curves(str(sl))["user:int"]
    assert curve.at(2060) == pytest.approx(0.05 + 0.95 * 0.5)


# --- flood -----------------------------------------------------------------

def test_coastal_fill_respects_berm():
    z = np.array([[-1, 0.5, 2.0, 0.5, 0.5]], dtype=float).repeat(3, axis=0)
    sea = z < 0
    d = flood.coastal_depth(z, sea, water_level=1.0)
    assert d[0, 1] == pytest.approx(0.5)
    assert d[0, 3] == 0.0, "low land behind a berm must stay dry"


def test_riverine_depth():
    hand = np.array([[0.0, 0.5, 3.0, np.nan]])
    d = flood.riverine_depth(hand, np.full(hand.shape, 1.0))
    assert d.tolist() == [[1.0, 0.5, 0.0, 0.0]]


# --- raster I/O --------------------------------------------------------------

def test_ascii_roundtrip(tmp_path):
    data = np.arange(12, dtype=float).reshape(3, 4)
    data[1, 1] = np.nan
    r = Raster(data, 2.5, 100.0, 200.0, crs="EPSG:32617")
    p = tmp_path / "a.asc"
    write_ascii_grid(r, str(p))
    back = read_ascii_grid(str(p))
    assert back.cellsize == 2.5 and back.xll == 100.0 and back.crs == "EPSG:32617"
    assert np.allclose(back.data, data, equal_nan=True)
    assert back.index_of(*r.cell_center(2, 3)) == (2, 3)


def test_strahler_order_known_network():
    # Two pairs of headwaters (order 1) join into two order-2 channels, which join into order 3.
    #   0 ─┐            3 ─┐
    #      2 (2) ─┐        5 (2) ─┐
    #   1 ─┘      │     4 ─┘      │
    #             └──── 6 (3) ◀───┘
    # Cell 7 is an order-1 tributary entering 6: it doesn't raise the order.
    down = np.array([2, 2, 6, 5, 5, 6, -1, 6])
    order = np.array([0, 1, 3, 4, 7, 2, 5, 6])
    g = terrain.FlowGraph(down, order, (1, 8))
    got = terrain.strahler_order(g, np.ones((1, 8), bool)).ravel()
    assert got.tolist() == [1, 1, 2, 1, 1, 2, 3, 1]
    # Off-network cells are 0 and don't count as inflows.
    streams = np.array([[False, True, True, True, True, True, True, True]])
    assert terrain.strahler_order(g, streams).ravel().tolist() == [0, 1, 1, 1, 1, 2, 2, 1]


def test_strahler_order_never_drops_downstream():
    from hydroplan.synthetic import coastal_valley

    dem = coastal_valley(n=80).dem
    filled = terrain.fill_depressions(dem)
    g = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    streams = terrain.extract_streams(g.accumulate(), dem.cellsize, 0.05)
    so = terrain.strahler_order(g, streams)
    assert (so[streams] >= 1).all() and (so[~streams] == 0).all() and so.max() >= 2
    flat, down = so.ravel(), g.down
    for i in np.flatnonzero(streams.ravel()):
        if down[i] >= 0 and streams.ravel()[down[i]]:
            assert flat[down[i]] >= flat[i]
