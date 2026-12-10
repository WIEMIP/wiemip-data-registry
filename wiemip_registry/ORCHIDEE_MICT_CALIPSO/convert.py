"""ORCHIDEE-MICT-CALIPSO adapter."""

from __future__ import annotations

import numpy as np
import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, Factorial, GCMPattern

MODEL = "ORCHIDEE-MICT-CALIPSO"
_PREFIX = "ORCHIDEE"
_OUTPUT = DATA_ROOT

_SIMULATION_TOKENS = {"bgc": "bgc", "cou": "cou", "ctrl": "stable_ctrl"}

_OVERSHOOT_SIMULATION_TOKENS = {"l": "low"}

# fixed fields exist only in our 2026-10-22 split of the original bundles
_FIXED_RUN = "stable_ctrl_deepsoc"

_GLOBAL_LATITUDES = np.arange(89.5, -90, -1.0)

# g and per-day strings: the superseded 2026-10 bundles
_TO_KG_PER_SECOND = {
    "kg C m-2 s-1": (1.0, "kg C m-2 s-1"),
    "kg m-2 s-1": (1.0, "kg m-2 s-1"),
    "gC/m^2/s": (1e-3, "kg C m-2 s-1"),
    "gC/m^2 tot/pft/day": (1e-3 / 86400, "kg C m-2 s-1"),
    "mm/d": (1 / 86400, "kg m-2 s-1"),
}

_NOT_MASS_FLUX_UNITS = {"1", "-", "K", "W m-2", "W/m^2"}


class ORCHIDEE_MICT_CALIPSO(core.WIEAdapter):
    model = MODEL
    LAT, LON = "lat", "lon"
    DECODE = False  # bgc/ctrl time_counter restarts at 1850 every 240 months
    FACTORIALS = {
        Factorial.baseline.name: "deepsoc",
        # no peatlands and no yedoma, standard spin-up (group's run table, 2026-11-30)
        # correspondence w/ Julien says that this should be the no permafrost factorial
        Factorial.noPermafrost.name: "conventionnal",
    }

    LAYERED_VARIABLES = {"soilT"}

    FIXED = {"sftlf", "Areas", "CONTFRAC", "RESOLUTION_X", "RESOLUTION_Y"}
    FRACTION_TO_PERCENT = {"sftlf"}
    # sum over PFTs is 6.7-7.8x the grid-cell variable, 1.000 once weighted by landCoverFrac
    PER_PFT_AREA = {"cSoilpft", "rhpft"}

    wiemip_to_orchidee_variable_mapping = {"sftlf": "CONTFRAC"}

    def land_carbon_variables(self) -> list[str]:
        return ["cVeg", "cSoil", "cLitter"]

    def _get_variable(self, wiemip_variable: str) -> str:
        return self.wiemip_to_orchidee_variable_mapping.get(
            wiemip_variable, wiemip_variable
        )

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        if variable in self.FIXED:
            run = f"{_PREFIX}_{_FIXED_RUN}"
            fname = f"{run}_{self._get_variable(variable)}_fx.nc"
            return str(_OUTPUT / "1pctCO2" / "output" / MODEL / run / fname)
        simulation_token = _SIMULATION_TOKENS.get(simulation, simulation)
        # cou is UKESM-forced and its files carry no forcing token
        if simulation == "cou" and forcing != GCMPattern.ukesm.name:
            simulation_token = f"cou_{forcing}"
        soil = self.FACTORIALS[factorial]
        fname = f"{variable}_{_PREFIX}_{simulation_token}_day_{soil}.nc"
        return str(_OUTPUT / "1pctCO2" / "output" / MODEL / fname)

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        simulation_token = _OVERSHOOT_SIMULATION_TOKENS.get(simulation, simulation)
        if forcing != GCMPattern.ukesm.name:
            simulation_token = f"{forcing}_{simulation_token}"
        fname = f"{variable}_{_PREFIX}_{simulation_token}_day_1deg.nc"
        return str(_OUTPUT / "overshoot" / "output" / MODEL / fname)

    def _time(self, ds: xr.Dataset):
        epoch = core.cf_reference_month(ds["time_counter"].attrs["units"])
        return epoch + np.arange(ds.sizes["time_counter"]).astype("timedelta64[M]")

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[self._get_variable(variable)])
        if variable in self.FIXED:
            return core.rename_latlon(da, self.LAT, self.LON).transpose("lat", "lon")
        units = da.attrs.get("units", "")
        if core.kind_of(variable) == "flux" and units not in _NOT_MASS_FLUX_UNITS:
            if units not in _TO_KG_PER_SECOND:
                raise ValueError(f"{MODEL} {variable}: unknown flux units {units!r}")
            factor, per_second = _TO_KG_PER_SECOND[units]
            da = (da * factor).assign_attrs({**da.attrs, "units": per_second})
        da = da.drop_vars("time_centered", errors="ignore").rename(time_counter="time")
        if variable == "cSoilpft":
            da = da.sum("pool", min_count=1, keep_attrs=True)
        return core.standardize(da, self.LAT, self.LON, self._time(ds))

    @property
    def area_weight_path(self):
        return self.path("1pctCO2", "ctrl", "stable", "baseline", "Areas")

    def _compute_weights(self) -> xr.DataArray:
        """Provided cell area [m²] × continental fraction, spherical cell area elsewhere."""
        cell_area = self.read("1pctCO2", "ctrl", "stable", "baseline", "Areas").load()
        land_fraction = self.read(
            "1pctCO2", "ctrl", "stable", "baseline", "CONTFRAC"
        ).load()
        globe = xr.DataArray(
            dims=("lat", "lon"),
            coords={"lat": _GLOBAL_LATITUDES, "lon": cell_area["lon"]},
        )
        return (cell_area * land_fraction).combine_first(
            core.spherical_area(globe, "lat", "lon")
        )
