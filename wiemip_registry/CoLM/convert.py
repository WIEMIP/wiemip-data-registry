from __future__ import annotations

import numpy as np
import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, Factorial

MODEL = "CoLM"
_OUTPUT = DATA_ROOT

_CRUJRA_FORCED_SIMULATIONS = ("hist", "ctrl")

# uploaded positive downward; CLM and CLM-FATES upload lwnet positive upward
_NEGATED = {"lwnet"}


class CoLM(core.WIEAdapter):
    model = MODEL
    LAT, LON = "latitude", "longitude"
    DECODE = True
    FACTORIALS = {Factorial.baseline.name: "", Factorial.noFire.name: "_noFire"}
    LAYERED_VARIABLES = {"soilT", "soilIce", "mrsoLayer", "cSoilLayers"}
    FRACTION_TO_PERCENT = {"burntArea"}

    # annual on disk but not in const.ANNUAL
    ANNUAL = {"burntArea"}
    # fixed fields, `_fx_` on disk and no time axis
    FIXED = {"sftlf"}

    def land_carbon_variables(self) -> list[str]:
        """
        Confirmed with Qian 12/8/2026
        """
        return ["cLitter", "cVeg", "cSoil", "cProduct"]

    def _cadence(self, variable: str) -> str:
        if variable in self.FIXED:
            return "fx"
        return "yr" if variable in self.ANNUAL or core.is_annual(variable) else "mon"

    def _fname(self, run: str, variable: str, factorial_token: str = "") -> str:
        cadence = self._cadence(variable)
        return f"{MODEL}_{run}_{variable}_{cadence}{factorial_token}_1.nc"

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        factorial_token = self.FACTORIALS[factorial]
        # the noFire bgc/ctrl runs are spelled ukesm, the baseline ones stable
        if factorial_token and forcing == "stable":
            forcing = "ukesm"
        run = f"{forcing}_{simulation}"
        return str(
            _OUTPUT
            / "1pctCO2"
            / "output"
            / MODEL
            / f"{MODEL}_{run}{factorial_token}"
            / self._fname(run, variable, factorial_token)
        )

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        run = (
            simulation
            if simulation in _CRUJRA_FORCED_SIMULATIONS
            else f"{forcing}_{simulation}"
        )
        return str(
            _OUTPUT
            / "overshoot"
            / "output"
            / MODEL
            / f"{MODEL}_{run}"
            / self._fname(run, variable)
        )

    def _time(self, ds: xr.Dataset, variable: str):
        time = core.to_datetime64(ds["time"].values)
        if self._cadence(variable) == "yr":
            return time - np.timedelta64(1, "D")
        return time

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[variable])
        if variable == "burntArea":
            da = (da / 12).assign_attrs(da.attrs)
        if variable in _NEGATED:
            da = (-da).assign_attrs(da.attrs)
        if variable in self.FIXED:
            return core.rename_latlon(da, self.LAT, self.LON)
        return core.standardize(da, self.LAT, self.LON, self._time(ds, variable))

    @property
    def area_weight_path(self):
        return str(
            _OUTPUT
            / "1pctCO2"
            / "output"
            / MODEL
            / "CoLM_stable_bgc"
            / "CoLM_stable_bgc_sftlf_fx_1.nc"
        )

    def _compute_weights(self) -> xr.DataArray:
        """Spherical cell area × land fraction (`sftlf`, shipped in %)."""
        ref = xr.open_dataset(self.area_weight_path)
        cell = core.spherical_area(ref, self.LAT, self.LON)
        weights = (cell * ref["sftlf"] / 100.0).astype("float32").load()
        ref.close()
        return core.rename_latlon(weights, self.LAT, self.LON)
