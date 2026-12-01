import os
from enum import Enum
from pathlib import Path

from periodictable import formula

# where the data lives. Can overwrite with export WIEMIP_DATA_ROOT=/your/value/here,
# though you'll have to run it in every session, so you can also add to .bashrc.
DATA_ROOT = Path(os.environ.get("WIEMIP_DATA_ROOT", "/mnt/wiemip"))

CSV_ROOT = Path(os.environ.get("WIEMIP_CSV_PATH", "/srv/wiemip-csv"))


SPY = 365 * 86400.0  # seconds per year: flux rate -> annual integral
PG = 1e12  # 1 Pg = 1e12 kg
# mass ratios from standard atomic weights (periodictable)
N2O_PER_N = formula("N2O").mass / formula("N2").mass  # kg N2O per kg of N in N2O
CH4_PER_CARBON = formula("CH4").mass / formula("C").mass  # kg CH4 per kg of C in CH4
CO2_PER_CARBON = formula("CO2").mass / formula("C").mass  # kg CO2 per kg of C in CO2

# kg C per kg of the emitted species
CARBON_FRACTION_OF_SPECIES = {
    "isopr": formula("C5").mass / formula("C5H8").mass,  # isoprene
    "terp": formula("C10").mass / formula("C10H16").mass,  # monoterpenes
    "acetone": formula("C3").mass / formula("C3H6O").mass,
    "methanol": formula("C").mass / formula("CH4O").mass,
}
FILL_FLOOR = -1e3  # no physical stock/flux is below this; sentinel fills
# (BiomeE -1e5, JULES -9999, stray -99999) -> NaN.

STOCKS = {
    # carbon pools [kg C m-2]
    "cVeg",
    "cSoil",
    "cLitter",
    "cWood",
    "cLeaf",
    "cRoot",
    "cCwd",
    "cOther",
    "cProduct",
    "cPoolVr",
    "cVegpft",
    "cSoilpft",
    "cLitterpft",
    "cLeafpft",
    "cRootpft",
    "cWoodpft",
    "cSoilPools",
    "cSoilLayers",
    "cSoilAbove1m",
    "cSoilFrozen",
    "cSoilBelow1m",
    "cfuelTotal",
    # nitrogen pools [kg N m-2]
    "nVeg",
    "nSoil",
    "nLitter",
    "nOrgSoil",
    "nInorgSoil",
    "nProduct",
    "nVegpft",
    "nSoilpft",
    "nLitterpft",
    "nOrgSoilpft",
    "nInOrgSoilpft",
    "nOrgSoilLayer",
    "nInorgSoilLayer",
    # water pools [kg m-2]
    "mrso",
    "mrsoLayer",
    "swe",
    "soilMoist",
    "soilIce",
}
ONE_PERCENT_CO2_KEY = "1pctCO2"

# fire gases derived from fFire with NEIVA emission ratios (fire_emissions.py), for every model
NEIVA_VARIABLES = {
    "fCH4Fire_neiva": "CH4",
    "fN2OFire_neiva": "N2O",
    "fCO2Fire_neiva": "CO2",
}

# Variables written at ANNUAL cadence (the `yr`/`ann` filename token); everything
# else is monthly (`mon`). Cadence is INDEPENDENT of the STOCKS split above: a pool
# is usually annual but `landCoverFrac`/`wetfrac` are annual without being amounts,
# and some models write pools monthly. Derived from the bucket filenames. Per-model overrides win — VISIT-UT writes everything
# monthly and JULES everything annual, so their adapters ignore this set.
ANNUAL = {
    "cVeg",
    "cSoil",
    "cLitter",
    "cWood",
    "cLeaf",
    "cRoot",
    "cCwd",
    "cProduct",
    "cVegpft",
    "cSoilpft",
    "cLitterpft",
    "cSoilPools",
    "cSoilLayers",
    "cSoilAbove1m",
    "cSoilFrozen",
    "cSoilBelow1m",
    "nVeg",
    "nSoil",
    "nLitter",
    "nOrgSoil",
    "nInorgSoil",
    "nProduct",
    "nVegpft",
    "nSoilpft",
    "nLitterpft",
    "nOrgSoilpft",
    "nInOrgSoilpft",
    "nInorgSoilLayer",
    "nOrgSoilLayer",
    "landCoverFrac",
    "oceanCoverFrac",
    "wetfrac",
}


class Cadence(Enum):
    mon = "mon"
    yr = "yr"


class Resolution(Enum):
    half_degree = "05deg"
    one_degree = "1deg"


class GCMPattern(Enum):
    ukesm = "ukesm"
    ipsl = "ipsl"
    gfdl = "gfdl"
    stable = "stable"


class OnePctSimulation(Enum):

    bgc = 0
    cou = 1
    ctrl = 2
    rad = 3
    bgc_ndep = 4
    cou_ndep = 5
    rad_ndep = 6
    ctrl_ndep = 7


class OvershootSimulation(Enum):
    l = 7  # noqa: E741 -- the ScenarioMIP "L" scenario, spelled as the protocol does
    hl = 8
    hl_ctap = 9
    m = 10
    hist = 11
    hist_ctrl = 12
    vl = 13
    vl_ctap = 14
    ctrl = 15
    # Not required by the protocol, but driver data was provided for the rest of
    # ScenarioMIP and both LPX-Bern and VISIT-UT submitted ml (+ VISIT-UT ml_ctap).
    ml = 16
    ml_ctap = 17
    # VL variants, added 2026-10-15
    vl_1p5_ctap = 18
    vl_cf_polmip = 19


# The three CTAP runs were called counterfactuals (`hl_cf`, ...) until 2026-10-15, and
# every group's files and our own drivers (`overshoot/input/hl_cf/`) still spell them
# that way. `WIEAdapter.disk_simulation` turns a request back into these tokens.
CTAP_DISK_TOKENS = {"hl_ctap": "hl_cf", "ml_ctap": "ml_cf", "vl_ctap": "vl_cf"}


# Line colors for the overshoot runs. The scenario hexes are the ScenarioMIP-CMIP7
# paper's own (van Vuuren et al. 2026, GMD 19:2627; `scenario_colors` in
# github.com/chrisroadmap/cmip7-scenariomip scripts/plotting.py). A CTAP run shares
# its scenario's color, so draw `_ctap` runs dashed to tell them apart.
# hist and the controls are not ScenarioMIP scenarios: black and grey.
SCENARIO_COLORS = {
    "vl": "#16188F",
    "vl_ctap": "#16188F",
    # VL variants, not in ScenarioMIP's palette: lighter blues off VL's navy.
    "vl_1p5_ctap": "#3f6fd8",
    "vl_cf_polmip": "#6cb4ee",
    "l": "#20A359",
    "ml": "#dec820",
    "ml_ctap": "#dec820",
    "m": "#fc7b03",
    "hl": "#E744F6",
    "hl_ctap": "#E744F6",
    "hist": "#000000",
    "hist_ctrl": "#9a9993",
    "ctrl": "#9a9993",
}


class Factorial(Enum):

    baseline = 0
    noFire = 1
    # no nitrogen limitation
    noNitrogen = 2
    noPermafrost = 3
    noFire_noNitrogen = 4
    noFire_noPermafrost = 5
    noBVOC = 6
    noDynVeg = 7
    noFire_noDynVeg = 8


class Experiment(Enum):
    one_percent_co2 = "one_pct_co2"
    overshoot = "overshoot"


extra_factorials: tuple[str, ...] = (
    # fire
    "Fire0005",
    "Fire0249",
    "Fire0304",
    "Fire0336",
    "Fire0317",
    "noBVOC",
    "noPermafrostC",
    "noPeat",
    "noNitrogen_noPermafrost",
    "addPermafrostC",
    "flat",
    "noWetland",
    "noFire_noWetland",
    "dynVeg",
    "dynVeg_noNitrogen",
    "dynVeg_noFire_noNitrogen",
)
