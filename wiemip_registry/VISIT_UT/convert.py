"""VISIT-UT adapter."""

from __future__ import annotations

import warnings

import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, ONE_PERCENT_CO2_KEY, Factorial

MODEL = "VISIT-UT"
_OUTPUT = DATA_ROOT

_FACTORIALS = {
    Factorial.baseline.name: "",
    Factorial.noBVOC.name: "_noBVOC",
    Factorial.noFire.name: "_noFire",
}

_UNITS_NOTE = {}

_OVERSHOOT_SCALE = {"fFire": 1e-3}

_ONE_PCT_YEARS = slice("1850", "2000")

_OVERSHOOT_VARIABLE_NAMES = {"fch4soil": "fch4soilnat", "soilT": "tsoil"}
# 1pct fch4soil stays on the fch4soil files: they already cover 1850-2000
_ONE_PCT_VARIABLE_NAMES = {"soilT": "tsoil"}

# Layer middles [m] from the file's `layer` units: "soil layer: 0=0-10cm, 1=10-200cm".
# The files carry bare indices 0, 1.
_SOIL_LAYER_DEPTHS = (0.05, 1.05)


def _bare_run(simulation, forcing) -> str:
    """The factorial-free run token (file prefix). The factorial is NOT here —
    it suffixes the dir and trails the cadence in the filename (see path())."""
    if simulation in ("cou", "rad"):
        return f"VISIT-UT_{forcing}_{simulation.upper()}"
    return f"VISIT-UT_{simulation.upper()}"  # BGC, CTRL


class VISIT_UT(core.WIEAdapter):
    model = MODEL
    LAT, LON = "lat", "lon"
    # uploaded as kg C m-2 s-1; their global sums (~22, 75, 460 Pg C) are stocks
    UNITS = {"cLeaf": "kg C m-2", "cRoot": "kg C m-2", "cWood": "kg C m-2"}
    DECODE = False  # "years since AD 0" fractional -> floor
    FACTORIALS = _FACTORIALS
    FRACTION_TO_PERCENT = {"burntArea"}
    LAYERED_VARIABLES = {"soilT"}
    # these runs' own 1850-2023 wetland extent and methane sit ~40% above the hist run
    # and the ml runs, the only scenario re-uploaded (2026-11-30). ml_ctap and ctrl are
    # still the July files with the larger extent
    PROVISIONAL_DATA = tuple(
        ("overshoot", variable, factorial, simulation, forcing)
        for variable in ("ch4", "wetCH4", "wetfrac")
        for simulation in (
            "vl",
            "vl_ctap",
            "l",
            "m",
            "hl",
            "hl_ctap",
            "ml_ctap",
            "ctrl",
        )
        for forcing in ("gfdl", "ipsl", "ukesm")
        for factorial in (None, Factorial.baseline.name)
    )

    def land_carbon_variables(self) -> list[str]:
        """
        Assuming the following.
        """
        return ["cLitter", "cVeg", "cSoil"]

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        suf = self.FACTORIALS[factorial]  # "" | "_noBVOC" | "_noFire"
        bare = _bare_run(simulation, forcing)
        run = f"{bare}{suf}"  # dir carries the factorial
        variable = _ONE_PCT_VARIABLE_NAMES.get(variable, variable)
        fname = f"{bare}_{variable}_mon{suf}_05.nc"  # file: factorial AFTER cadence
        return str(_OUTPUT / "1pctCO2" / "output" / "VISIT-UT" / run / fname)

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        sim = simulation.lower()
        if sim == "hist":
            run = prefix = "VISIT-UT_hist"
        else:
            run = f"VISIT-UT_{forcing.lower()}_{'control' if sim == 'ctrl' else sim}"
            prefix = f"VISIT-UT_{forcing.lower()}_{'CTRL' if sim == 'ctrl' else sim}"
        variable = _OVERSHOOT_VARIABLE_NAMES.get(variable, variable)
        fname = f"{prefix}_{variable}_mon_05.nc"
        return str(_OUTPUT / "overshoot" / "output" / "VISIT-UT" / run / fname)

    def _time(self, ds: xr.Dataset):
        # "years since AD 0" (fractional for monthly) -> datetime64
        return core.years_to_datetime(ds["time"].values)

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        name = variable
        if experiment == "overshoot":
            name = _OVERSHOOT_VARIABLE_NAMES.get(variable, variable)
        else:
            name = _ONE_PCT_VARIABLE_NAMES.get(variable, variable)
        da = core.mask_fill(ds[name])
        file_units = ds[name].attrs.get("units", "")
        if experiment == "overshoot" and variable in _OVERSHOOT_SCALE:
            da = da * _OVERSHOOT_SCALE[variable]
        da.attrs["units"] = file_units
        if variable in self.LAYERED_VARIABLES:
            da = da.assign_coords(
                layer=("layer", list(_SOIL_LAYER_DEPTHS), {"units": "m"})
            )
        if variable in _UNITS_NOTE:
            warnings.warn(
                f"VISIT-UT {variable}: {_UNITS_NOTE[variable]} "
                f"(file declares units={file_units!r})",
                stacklevel=2,
            )
        da = core.standardize(da, self.LAT, self.LON, self._time(ds))
        if experiment == ONE_PERCENT_CO2_KEY:
            da = da.sel(time=_ONE_PCT_YEARS)
        return da

    def _compute_weights(self) -> xr.DataArray:
        """Computed spherical cell area [m²]."""
        ref = xr.open_dataset(
            self.path("1pctCO2", "bgc", "ukesm", "baseline", "cVeg"),
            decode_times=self.DECODE,
        )
        a = core.spherical_area(ref, self.LAT, self.LON)
        ref.close()
        return core.rename_latlon(a, self.LAT, self.LON)
