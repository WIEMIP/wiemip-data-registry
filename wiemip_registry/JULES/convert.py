"""JULES adapter."""

from __future__ import annotations

import re

import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, SPY, Factorial

MODEL = "JULES"
_OUTPUT = DATA_ROOT

_NC_FILL_FLOAT = 9.969209968386869e36

_SOIL_LAYER_DEPTHS = (0.05, 0.175, 0.36, 0.635, 1.05, 1.67, 2.59, 3.96, 6.005, 9.06)

# Factorial name -> the JULES config string baked into the run dir AND filename.
_FACTORIALS = {
    Factorial.baseline.name: "Nitrogen_DynVeg_Permafrost_FireP0317",
    Factorial.noFire_noNitrogen.name: "noNitrogen_DynVeg_Permafrost_noFire",
    Factorial.noFire.name: "Nitrogen_DynVeg_Permafrost_noFire",
    Factorial.noFire_noDynVeg.name: "Nitrogen_noDynVeg_Permafrost_noFire",
    Factorial.noFire_noPermafrost.name: "Nitrogen_DynVeg_noPermafrostC_noFire",
    "addPermafrostC": "Nitrogen_DynVeg_addPermafrostC_noFire",
}


_OVERSHOOT_CONFIGS = {
    Factorial.baseline.name: "FireP0317",
    Factorial.noFire.name: "noFire",
}

# hist and the control are CRUJRA-driven, so their run token carries no GCM pattern.
_UNFORCED_OVERSHOOT_SIMS = {"hist": "hist", "ctrl": "ctl"}


def _sim_tok(simulation, forcing) -> str:
    base, _, suffix = simulation.partition("_")
    if base in ("cou", "rad"):
        tok = f"{forcing}_{base}"
    elif base == "ctrl":
        tok = "ctl"
    else:
        tok = base
    return f"{tok}_{suffix}" if suffix else tok


class JULES(core.WIEAdapter):
    """JULES submitted a bunch of factorials which have to be accessed by name in the
    retrieve_one_pct_variable() function. See the factorials dict in wiemip_registry/JULES/convert.py for a
    listing.
    """

    model = MODEL
    LAT, LON = "latitude", "longitude"
    DECODE = True
    FACTORIALS = _FACTORIALS
    OVERSHOOT_FACTORIALS = _OVERSHOOT_CONFIGS
    # qle: all 48 1pctCO2 uploads (2026-11-27) are 458,507 bytes and hold no finite value
    PROVISIONAL_DATA = (
        (("1pctCO2", "qle"),)
        + tuple(
            ("1pctCO2", variable, factorial)
            for variable, factorial in (
                ("methanol", "addPermafrostC"),
                ("methanolpft", "Fire0304"),
                ("methanolpft", "baseline"),
                ("terppft", "baseline"),
                ("fNloss", "noFire_noNitrogen"),
            )
        )
        + tuple(
            ("overshoot", variable, "noFire", "vl", "gfdl")
            for variable in (
                "acetonepft",
                "burntareaPft",
                "cVegpft",
                "fFirepft",
                "gpppft",
                "isoprpft",
                "laipft",
                "methanolpft",
                "terppft",
            )
        )
    )
    LAYERED_VARIABLES = {
        "soilT",
        "soilIce",
        "mrsoLayer",
        "cSoilLayers",
        "rhLayers",
        "nOrgSoilLayer",
        "nInorgSoilLayer",
    }
    FRACTION_TO_PERCENT = {"burntArea", "burntareaPft", "sftlf"}
    # 32 of the 48 1pctCO2 files declare none; every other run's file declares these
    UNITS = {"wetCH4": "kg CH4 m-2 s-1"}
    # per m2 of PFT: the PFT sum matches the gridcell total only after x pftfrac
    # (Thomas Gasser, 2026-11-13)
    PER_PFT_AREA = {
        "acetonepft",
        "burntareaPft",
        "cVegpft",
        "fFirepft",
        "gpppft",
        "isoprpft",
        "laipft",
        "methanolpft",
        "terppft",
    }

    ANNUAL = {"fFireCveg", "fFireCsoil", "fFirepft"}
    MONTHLY = {"wetfrac"}
    # fixed fields: one raster at the 1pctCO2 dir top serves every run in both arms
    FIXED = {"sftlf"}

    wiemip_to_jules_variable_mapping = {
        "fFireCveg": "fVegFire",
        "fFireCsoil": "fSoilFire",
        # JULES spells wetland methane `fwetch4`; the vocab name is `wetCH4`.
        "wetCH4": "fwetch4",
        "landCoverFrac": "pftfrac",
        # "fN2O": "fNgas",
        "sftlf": "land",
    }

    def _get_variable(self, wiemip_variable: str) -> str:
        return self.wiemip_to_jules_variable_mapping.get(
            wiemip_variable, wiemip_variable
        )

    def _cadence(self, variable: str) -> str:
        if variable in self.MONTHLY:
            return "mon"
        return "yr" if variable in self.ANNUAL or core.is_annual(variable) else "mon"

    def land_carbon_variables(self) -> list[str]:
        """
        # No cLitter was submitted (0 files across every combo), so the land carbon
        # total is veg + soil and litter is presumed folded into the reported cSoil.
        # Confirmed with the JULES group.
        """
        return ["cVeg", "cSoil"]

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        if variable in self.FIXED:
            return str(self.area_weight_path)
        config = self.FACTORIALS[factorial]
        tok = _sim_tok(simulation, forcing)
        run = f"JULESwiemipV2_{tok}_{config}"
        var, cad = self._get_variable(variable), self._cadence(variable)
        fname = f"JULESwiemipV2_{tok}_{var}_{cad}_{config}_n96.nc"
        return str(_OUTPUT / "1pctCO2" / "output" / "JULES" / run / fname)

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        config = self.OVERSHOOT_FACTORIALS.get(factorial or Factorial.baseline.name)
        if config is None:
            raise core.MissingFactorialError(
                f"{MODEL} ran no '{factorial}' overshoot config "
                f"(has: {sorted(self.OVERSHOOT_FACTORIALS)})"
            )
        if variable in self.FIXED:
            return str(self.area_weight_path)
        # Scenario tokens are hyphenated on disk (hl-cf, vl-1p5-ctap, vl-cf-polmip).
        tok = _UNFORCED_OVERSHOOT_SIMS.get(
            simulation, f"{forcing}_{simulation.replace('_', '-')}"
        )
        run = f"JULESwiemipV2{config}_{tok}"
        var = self._get_variable(variable)
        fname = f"{run}_{var}_{self._cadence(variable)}_n96.nc"
        return str(_OUTPUT / "overshoot" / "output" / MODEL / run / fname)

    def _time(self, ds: xr.Dataset):
        return ds[
            "time"
        ].values  # datetime64 (decode_times=True); ignore the `year` coord

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[self._get_variable(variable)])
        da = da.where(da < _NC_FILL_FLOAT)  # undeclared fill, see _NC_FILL_FLOAT
        if variable in self.FIXED:
            return core.rename_latlon(da, self.LAT, self.LON)
        if "sclayer" in da.dims:
            da = da.rename({"sclayer": "depth"}).assign_coords(
                depth=("depth", list(_SOIL_LAYER_DEPTHS), {"units": "m"})
            )
        if "depth" in da.dims and not da.indexes["depth"].is_unique:
            da = da.assign_coords(
                depth=("depth", list(_SOIL_LAYER_DEPTHS), {"units": "m"})
            )
        # Some JULES runs express mass fluxes per 365-day year.
        units = da.attrs.get("units", "").strip()
        if core.kind_of(variable) == "flux" and units.startswith("kg"):
            per_year = re.search(
                r"(?:/\s*(?:yr|year)|(?:yr|year)\s*(?:\^|\*\*)?\s*-1)$",
                units,
                flags=re.IGNORECASE,
            )
            if per_year:
                per_second = units[: per_year.start()].rstrip() + " s-1"
                da = (da / SPY).assign_attrs({**da.attrs, "units": per_second})
        return core.standardize(da, self.LAT, self.LON, self._time(ds))

    @property
    def area_weight_path(self):
        return _OUTPUT / "1pctCO2" / "output" / "JULES" / "landfrac_n96.nc"

    def _compute_weights(self) -> xr.DataArray:
        """Spherical cell area × land fraction (ocean fill ~1e37 -> 0)."""
        ref = xr.open_dataset(
            self.path(
                "1pctCO2",
                "bgc",
                "ukesm",
                "baseline",
                "cVeg",
            ),
            decode_times=self.DECODE,
        )
        cell = core.spherical_area(ref, self.LAT, self.LON)
        ref.close()
        land = xr.open_dataset(self.area_weight_path)["land"]
        land = land.where(land <= 1.0, 0.0)
        return core.rename_latlon((cell * land).astype("float32"), self.LAT, self.LON)
