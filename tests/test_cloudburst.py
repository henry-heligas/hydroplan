import numpy as np
import pytest

from hydroplan import cloudburst, terrain
from hydroplan.raster import Raster


def _slope_with_two_pits():
    # A plane falling east-to-west (outlet at the west edge) with an upper pit and a lower pit.
    nr, nc = 7, 12
    z = np.tile(np.arange(nc, dtype=float), (nr, 1)) * 0.5 + 10.0
    z[3, 9] -= 1.0   # upper pit, 1 m deep below its rim
    z[3, 3] -= 2.0   # lower pit, 2 m deep
    return Raster(z, 10.0, 0.0, 0.0)


def test_bluespots_fill_and_spill_down_the_slope():
    dem = _slope_with_two_pits()
    filled = terrain.fill_depressions(dem)
    graph = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    bs = cloudburst.find_bluespots(dem.data, cloudburst.hollow_level(dem).data, dem.valid, graph, dem.cell_area)
    assert bs.count == 2
    upper, lower = bs.labels[3, 9], bs.labels[3, 3]
    assert upper and lower and bs.next_spot[upper] == lower
    assert bs.capacity_m3[upper] == pytest.approx(0.5 * 100, rel=0.05)  # filled to the downhill rim, 0.5 m
    # Pour more into the upper pit than it holds: the rest spills into the lower one.
    local = np.zeros(bs.count + 1)
    local[upper] = 80.0
    stored, out = cloudburst.fill_and_spill(bs, local)
    assert stored[upper] == pytest.approx(bs.capacity_m3[upper])
    assert stored[lower] == pytest.approx(80.0 - bs.capacity_m3[upper])
    assert out == 0.0
    depth = cloudburst.ponding_depth(bs, stored, dem.shape, dem.cell_area)
    assert depth[3, 9] == pytest.approx(0.5, rel=0.05)
    assert depth.sum() * dem.cell_area == pytest.approx(80.0, rel=1e-6)  # mass is conserved


def test_overflowing_the_last_bluespot_leaves_the_area():
    dem = _slope_with_two_pits()
    filled = terrain.fill_depressions(dem)
    graph = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    bs = cloudburst.find_bluespots(dem.data, cloudburst.hollow_level(dem).data, dem.valid, graph, dem.cell_area)
    local = np.zeros(bs.count + 1)
    local[0], local[bs.labels[3, 3]] = 5.0, 1000.0
    stored, out = cloudburst.fill_and_spill(bs, local)
    assert out == pytest.approx(5.0 + 1000.0 - bs.capacity_m3[bs.labels[3, 3]])


def _flat_corridor(length, pit_m=0.0):
    # A 1-cell-wide, perfectly flat corridor between high walls, draining west off the grid edge; an optional pit at
    # its far (east) end. Lakes in the Copernicus DEM are flattened like this.
    z = np.full((3, length + 2), 100.0)
    z[1, :length + 1] = 0.0
    z[1, length] -= pit_m
    return Raster(z, 30.0, 0.0, 0.0)


def _screen(dem):
    filled = terrain.fill_depressions(dem)
    graph = terrain.FlowGraph.from_direction(terrain.flow_direction(filled), filled)
    return cloudburst.find_bluespots(dem.data, cloudburst.hollow_level(dem).data, dem.valid, graph, dem.cell_area)


def test_a_long_flat_does_not_swell_the_hollow_beside_it():
    # On the fill used for routing, 2,000 flat cells rise 2 cm and joined the pit: capacity 13,954 m3, not 450.
    bs = _screen(_flat_corridor(2000, pit_m=0.5))
    assert bs.count == 1
    assert int((bs.labels > 0).sum()) == 1
    assert bs.capacity_m3[1] == pytest.approx(0.5 * 900.0)


def test_a_long_flat_is_not_a_hollow():
    # On the routing fill, 11,000 flat cells rise 11 cm and were reported as a 540,000 m3 bluespot.
    assert _screen(_flat_corridor(11000)).count == 0
