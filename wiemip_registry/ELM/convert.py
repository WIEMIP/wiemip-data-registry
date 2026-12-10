"""ELM (E3SM Land Model) adapter.

Flat layout, `ELM_<forcing>_<sim>[_nofire]_<VAR>_<mon|yr>_05.nc`. The 2026-10-19 rerun
replaced the baseline bgc/ctrl and added ukesm cou/rad. ELM uploaded no cHarvest outside
the NMIP3 files deleted from the bucket on 2026-12-01.

burntArea and burntareaTotal were uploaded one 1800 s timestep short: E3SM labels
FAREA_BURNED "timestep fractional area burned" but computes it per second.
"""

from __future__ import annotations

import numpy as np
import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import ANNUAL, DATA_ROOT, Factorial

MODEL = "ELM"
_OUTPUT = DATA_ROOT

_UNDECLARED_FILL = 1e20

_TIMESTEP_SECONDS = 1800.0
_SHORT_BY_ONE_TIMESTEP = {"burntArea", "burntareaTotal"}

# uploaded positive downward; CLM and CLM-FATES upload lwnet positive upward
_NEGATED = {"lwnet"}

# pulled directly from their layered files
_SOIL_LAYER_DEPTHS = (
    0.007101,
    0.027925,
    0.062259,
    0.118865,
    0.212193,
    0.366066,
    0.619758,
    1.038027,
    1.727635,
    2.864607,
    4.739157,
    7.829766,
    12.925321,
    21.326469,
    35.17762,
)


class ELM(core.WIEAdapter):
    model = MODEL
    LAT, LON = "lat", "lon"
    DECODE = False
    FACTORIALS = {
        Factorial.baseline.name: "",
        Factorial.noFire.name: "_nofire",  # trails the sim token
    }
    LAYERED_VARIABLES = {
        "soilT",
        "soilTemp",
        "soilIce",
        "soilMoist",
        "mrsoLayer",
        "soilRh",
        "rhLayers",
        "cSoilLayers",
        "nOrgSoilLayer",
        "nInorgSoilLayer",
    }
    FRACTION_TO_PERCENT = {"burntArea", "sftlf"}
    # cells burn up to 496% in a month, and the x1800 is not confirmed by E3SM:
    # if the upload is the rate x the 1800 s timestep, x(days x 48) is right instead
    PROVISIONAL_DATA = (("1pctCO2", "burntArea"), ("1pctCO2", "burntareaTotal"))

    wiemip_to_elm_variable_mapping = {
        "sftlf": "landfrac",
    }

    # fixed fields: one raster at the model dir top serves every run
    FIXED = {"sftlf"}

    ELM_ANNUAL = (ANNUAL | {"cOther"}) - {"wetfrac"}

    def land_carbon_variables(self) -> list[str]:
        """Confirmed with Qing Zhu 12/6/2026"""
        return ["cLitter", "cVeg", "cSoil", "cCwd"]

    def _get_variable(self, wiemip_variable: str) -> str:
        return self.wiemip_to_elm_variable_mapping.get(wiemip_variable, wiemip_variable)

    def _cadence(self, wiemip_variable: str) -> str:
        return "yr" if wiemip_variable in self.ELM_ANNUAL else "mon"

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        if variable in self.FIXED:
            return self.area_weight_path
        fname = (
            f"{MODEL}_{forcing}_{simulation}{self.FACTORIALS[factorial]}_"
            f"{self._get_variable(variable)}_{self._cadence(variable)}_05.nc"
        )
        return str(_OUTPUT / "1pctCO2" / "output" / MODEL / fname)

    def _time(self, ds: xr.Dataset, step: str):
        epoch = core.cf_reference_month(ds["time"].attrs["units"])
        return epoch + np.arange(ds.sizes["time"]).astype(f"timedelta64[{step}]")

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[self._get_variable(variable)])
        da = da.where(da < _UNDECLARED_FILL)
        if variable in _SHORT_BY_ONE_TIMESTEP:
            da = (da * _TIMESTEP_SECONDS).assign_attrs(da.attrs)
        if variable in _NEGATED:
            da = (-da).assign_attrs(da.attrs)
        if variable in self.FIXED:
            return core.rename_latlon(da, self.LAT, self.LON)
        if variable in self.LAYERED_VARIABLES:
            level = "levdcmp" if "levdcmp" in da.dims else "levgrnd"
            da = da.assign_coords(
                {level: (level, list(_SOIL_LAYER_DEPTHS), {"units": "m"})}
            )
        step = "Y" if self._cadence(variable) == "yr" else "M"
        return core.standardize(da, self.LAT, self.LON, self._time(ds, step))

    @property
    def area_weight_path(self):
        return str(_OUTPUT / "1pctCO2" / "output" / MODEL / "landfrac.360x720.nc")

    def _compute_weights(self) -> xr.DataArray:
        """Land area per cell [m²] from the shipped `area` (km²) and `landfrac`."""
        ref = xr.open_dataset(self.area_weight_path)
        weights = (ref["area"] * 1e6 * ref["landfrac"]).load()
        ref.close()
        return core.rename_latlon(weights, self.LAT, self.LON)
