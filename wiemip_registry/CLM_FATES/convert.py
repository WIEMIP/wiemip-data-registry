"""CLM-FATES adapter."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, Factorial

MODEL = "CLM-FATES"
_OUTPUT = DATA_ROOT

_FACTORIALS = {
    Factorial.baseline.name: "",
    Factorial.noFire.name: "nofire",
}
_PREFIX = "FATES"
_GCM_FORCED = ("cou", "rad")

_OVERSHOOT_SIMULATION_TOKENS = {
    "ml_cf": "ml-cf",
    "vl_cf": "vl-cf",
    "hl_cf": "hl-cf",
}

# ch4 is deprecated in favor of wetlandCH4, which wetCH4 reads in every run. fch4soil
# stays the negative part of ch4, so it exists only where a ch4 file was uploaded.
_CH4_SPLIT = ("fch4soil",)


class CLM_FATES(core.WIEAdapter):
    """
    CLM-FATES does not run any factorials.
    CLM-FATES also runs
    """

    model = MODEL
    LAT, LON = "lat", "lon"
    # uploaded as %, but the values are a fraction (global mean 0.26)
    UNITS = {"albedo": "1"}
    DECODE = True
    FACTORIALS = _FACTORIALS
    LAYERED_VARIABLES = {"soilT", "soilIce", "soilRh", "cSoilLayers", "mrsoLayer"}
    SPECIES_TO_CARBON = {"isopr", "acetone", "methanol"}
    PERCENT_TO_FRACTION = {"firemortalityTotal"}

    # overshoot band validation: global sums ~3e6 Pg yr-1 for these, ceiling is 1e6
    PROVISIONAL_DATA = (
        ("1pctCO2", "fRootLitter"),
        ("1pctCO2", "fWoodLitter"),
        ("overshoot", "fRootLitter"),
        ("overshoot", "fWoodLitter"),
        # ~1e5 too small beside fFire; x 86400 it is still 1.3x fFire in the 1pctCO2
        # runs, so the factor alone does not explain it. Open with the group
        ("1pctCO2", "fFireCveg"),
        ("overshoot", "fFireCveg"),
    ) + tuple(
        # ctrl burns ~2x the hist run from 1850 (fFire 2.43 against 1.67 Pg C/yr).
        # Open with the group
        ("overshoot", variable, factorial, "ctrl", "ukesm")
        for variable in (
            "burntArea",
            "fFire",
            "fCH4Fire_neiva",
            "fCO2Fire_neiva",
            "fN2OFire_neiva",
            "fireintsTotal",
            "firemortalityTotal",
            "firenrTotal",
            "firerosTotal",
        )
        for factorial in (None, Factorial.baseline.name)
    )

    # CLM-FATES uploads wetland fraction monthly even though const.ANNUAL lists
    # wetfrac as annual
    MONTHLY = {"wetfrac", "cSoilLayers"}
    # CLM-FATES uploads cOther monthly only. read() averages it to the annual pools'
    # cadence. (The hand-made yr files were stale and were deleted on 2026-12-07.)
    MONTHLY_TO_ANNUAL = {"cOther"}
    ANNUAL: set[str] = set()
    wiemip_to_clm_fates_variable_mapping = {
        "alt": "ALT",
        "burntArea": "burntFractionAll",
        "cVegPft": "cVegpft",
        "nInorgSoil": "nMineral",
        "tair": "tas",
        "tveg": "tran",
        "firerosTotal": "fireosTotal",
        "wetfrac": "wetlandFrac",
        "soilT": "tsl",
        "wetCH4": "wetlandCH4",
    }

    def land_carbon_variables(self) -> list[str]:
        """The five pools of the modelers' README
        (`1pctCO2/output/CLM-FATES/CLM-FATES-soilcwdlitterREADME.md`, 2026-11-25):
        cLitter is fine litter only and all coarse woody debris sits in cCwd, so
        the pools do not overlap and cCwd must be added."""
        return ["cLitter", "cVeg", "cSoil", "cCwd", "cOther"]

    def _get_variable(self, wiemip_variable: str) -> str:
        if wiemip_variable in self.wiemip_to_clm_fates_variable_mapping:
            return self.wiemip_to_clm_fates_variable_mapping[wiemip_variable]
        return wiemip_variable

    def _vegtype(self, variable):
        vegtype = "multi" if "pft" in variable.lower() else "lnd"
        if variable in (
            "fAllocLeaf",
            "fAllocRoot",
            "fAllocWood",
            "cfuelTotal",
            "mfuelTotal",
            "cVegpft",
        ):
            vegtype = "multi"
        elif variable in ("tas", "burntFractionAll", "landCoverFrac", "wetlandFrac"):
            vegtype = "u"
        return vegtype

    def _fname(
        self, token: str, simulation: str, variable: str, factorial_token: str = ""
    ) -> str:
        """`FATES_<token>_<sim>_land.<VAR>.tavg-<level>-hxy-<vegtype>.<cad>.glb[_<fact>]_1.nc`
        — the same grammar in both experiments."""
        cad = (
            "mon"
            if variable in self.MONTHLY | self.MONTHLY_TO_ANNUAL
            else (
                "yr" if variable in self.ANNUAL or core.is_annual(variable) else "mon"
            )
        )
        if variable in ("cSoilAbove1m", "cSoilBelow1m"):
            level = "d100cm"
        elif variable in ("cSoilLayers", "soilIce", "soilRh", "soilT", "mrsoLayer"):
            level = "sl"
        elif variable == "tas":
            level = "h2m"
        else:
            level = "u"

        variable = self._get_variable(wiemip_variable=variable)
        vegtype = self._vegtype(variable)
        fact = f"_{factorial_token}" if factorial_token else ""
        return (
            f"{_PREFIX}_{token}_{simulation}_land.{variable}"
            f".tavg-{level}-hxy-{vegtype}.{cad}.glb{fact}_1.nc"
        )

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        token = forcing.lower() if simulation.split("_")[0] in _GCM_FORCED else "stable"
        return str(
            _OUTPUT
            / "1pctCO2"
            / "output"
            / MODEL
            / self._fname(token, simulation, variable, self.FACTORIALS[factorial])
        )

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        # ukesm only, but spell the requested pattern so ipsl/gfdl raise.
        simulation = _OVERSHOOT_SIMULATION_TOKENS.get(simulation, simulation)
        return str(
            _OUTPUT
            / "overshoot"
            / "output"
            / MODEL
            / self._fname(forcing.lower(), simulation, variable)
        )

    def paths(self, experiment, simulation, forcing, factorial, variable) -> list[str]:
        if variable in _CH4_SPLIT:
            return [self.path(experiment, simulation, forcing, factorial, "ch4")]
        return super().paths(experiment, simulation, forcing, factorial, variable)

    def _time(self, ds: xr.Dataset):
        return ds["time"].values  # already datetime64 (decode_times=True)

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        if variable in _CH4_SPLIT:
            ch4 = self.read(experiment, simulation, forcing, factorial, "ch4")
            split = ch4.where(ch4 < 0, 0)
            # where() zero-fills NaN, so re-mask the ocean
            return (
                split.where(ch4.isel(time=0, drop=True).notnull())
                .rename(variable)
                .assign_attrs(units=ch4.attrs["units"])
            )
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        if variable == "wetfrac":
            name = self._get_variable(variable)
            # labelled % but holds a 0-1 fraction; arithmetic drops attrs on older xarray
            ds[name] = (ds[name] * 100).assign_attrs({**ds[name].attrs, "units": "%"})
        da = core.mask_fill(ds[self._get_variable(variable)])
        da = core.standardize(da, self.LAT, self.LON, self._time(ds))
        if variable in self.MONTHLY_TO_ANNUAL:
            # plain mean of the 12 months, stamped like the yr files (182.5 days into a
            # noleap year = Jul 2 12:00) so it lines up with the other annual pools
            years = da["time"].dt.year
            da = da.groupby(years).mean("time", keep_attrs=True)
            stamps = [f"{y:04d}-07-02T12:00" for y in da["year"].values]
            da = da.rename(year="time").assign_coords(
                time=np.array(stamps, dtype="datetime64[us]")
            )
            da = da.transpose("time", "lat", "lon", ...)
        return da

    @property
    def area_weight_path(self):
        return str(_OUTPUT / "1pctCO2" / "output" / MODEL / "FATES_landfrac.nc")

    def _compute_weights(self) -> xr.DataArray:
        """Land area per cell [m²] from the shipped `area` (km²) and `landfrac`: the
        uploads are means over the land in the cell (`area: mean where land`)."""
        landfrac = xr.open_dataset(self.area_weight_path)["landfrac"]
        area = xr.open_dataset(Path(self.area_weight_path).with_name("FATES_area.nc"))[
            "area"
        ]
        ref = xr.open_dataset(
            self.path("1pctCO2", "bgc", "ukesm", "baseline", "cVeg"),
            decode_times=self.DECODE,
        )
        # both files round lat/lon to float32, which would not align with the float64
        # coordinates of the uploads
        weights = (area * 1e6 * landfrac).assign_coords(
            {self.LAT: ref[self.LAT], self.LON: ref[self.LON]}
        )
        ref.close()
        return core.rename_latlon(weights, self.LAT, self.LON).load()


if __name__ == "__main__":
    obj = CLM_FATES()
    import sys

    var = sys.argv[1]
    print(
        obj.path(
            experiment="1pctCO2",
            simulation="cou",
            forcing="ukesm",
            factorial="baseline",
            variable=var,
        )
    )
