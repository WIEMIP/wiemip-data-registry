"""LPJmL6 adapter."""

from __future__ import annotations

import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, ONE_PERCENT_CO2_KEY, Factorial

MODEL = "LPJmL6"
_OUTPUT = DATA_ROOT

_ONE_PCT_YEARS = slice("1850", "2000")

# labelled kg N m-2 but holds g N m-2: 2,800-4,000 Pg N globally in all six runs
_GRAMS_LABELLED_KILOGRAMS = {"nVeg"}


# Token suffixes the run dir AND trails the cadence in the filename:
# ukesm_cou_noNitrogen/LPJmL6_ukesm_cou_albedo_mon_noNitrogen_05.nc
_FACTORIALS = {
    Factorial.baseline.name: "",
    Factorial.noNitrogen.name: "_noNitrogen",
}


class LPJmL6(core.WIEAdapter):
    model = MODEL
    LAT, LON = "lat", "lon"
    UNITS = {"laipft": "1"}
    DECODE = True
    FACTORIALS = _FACTORIALS
    LAYERED_VARIABLES = {
        "soilT",
        "mrsoLayer",
        "cSoilLayers",
        "nOrgSoilLayer",
        "nInorgSoilLayer",
    }
    FRACTION_TO_PERCENT = {"burntArea"}
    # a fraction of natural vegetation that reaches 2.0: 19-25 Mkm2 burnt a year
    PROVISIONAL_DATA = (("1pctCO2", "burntArea"),) + tuple(
        # per m2 of PFT (sum of cVegpft is 2.0-2.3x cVeg), on 46 PFTs where
        # landCoverFrac has 14 classes, so PER_PFT_AREA cannot weight them
        ("1pctCO2", variable)
        for variable in (
            "cVegpft",
            "cLeafpft",
            "cRootpft",
            "cWoodpft",
            "nVegpft",
            "npppft",
        )
    )

    def land_carbon_variables(self) -> list[str]:
        """
        cLitter, cVeg, and cSoil.
        """
        return ["cLitter", "cVeg", "cSoil"]

    yearly = {"alt", "fNHarvest", "cLeafpft", "cRootpft", "cWoodpft"}

    def _get_variable(self, wiemip_variable: str) -> str:
        return wiemip_variable

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        return "null"

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        if simulation in ("ctrl", "bgc"):
            run = f"stable_{simulation}"
        else:
            run = f"{forcing}_{simulation}"

        cadence = "yr" if core.is_annual(variable) else "mon"

        if variable in self.yearly:
            cadence = "yr"

        prefix = f"LPJmL6_{run}"
        post = self.FACTORIALS[factorial]

        z = str(
            _OUTPUT
            / "1pctCO2"
            / "output"
            / "LPJmL6"
            / f"{run}{post}"
            / f"{prefix}_{variable}_{cadence}{post}_05.nc"
        )
        return z

    def _time(self, ds: xr.Dataset):
        return ds["time"].values  # already datetime64 (decode_times=True)

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[self._get_variable(variable)])
        if variable in _GRAMS_LABELLED_KILOGRAMS:
            da = (da / 1000).assign_attrs(da.attrs)
        da = core.standardize(da, self.LAT, self.LON, self._time(ds))
        if experiment == ONE_PERCENT_CO2_KEY:
            da = da.sel(time=_ONE_PCT_YEARS)
        return da

    @property
    def area_weight_path(self):
        return _OUTPUT / "1pctCO2" / "output" / "LPJmL6" / "terr_area.nc"

    def _compute_weights(self) -> xr.DataArray:
        """Terrestrial area including lakes [m²], from the group (2026-12-22). Their
        README integrates with it; `land_area` in the run directories excludes lakes."""
        ref = xr.open_dataset(self.area_weight_path)
        a = ref["terr_area"].load()
        ref.close()
        return core.rename_latlon(a, self.LAT, self.LON)
