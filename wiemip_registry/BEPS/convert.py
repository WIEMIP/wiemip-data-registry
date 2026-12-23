"""BEPS adapter."""

from __future__ import annotations

import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, Factorial, GCMPattern

MODEL = "BEPS"
_OUTPUT = DATA_ROOT / "1pctCO2" / "output" / MODEL
_OVERSHOOT_OUTPUT = DATA_ROOT / "overshoot" / "output" / MODEL

_SOIL_CONFIGURATIONS = {20: "layered", 1: "bucket"}

# BEPS uploaded one overshoot control, as hist_ctrl; ctrl reads the same run
_CRUJRA_RUN_TOKENS = {"hist": "hist", "hist_ctrl": "hist_ctrl", "ctrl": "hist_ctrl"}

# WIEMIP's fch4soil is soil uptake only, but BEPS's fch4soil is the signed upland flux
# (mostly a source). Its positive part moves into wetCH4, as for CLM and CLM-FATES:
# wetCH4 = wetCH4 + pos(fch4soil), fch4soil = neg(fch4soil).
_CH4_SPLIT = ("wetCH4", "fch4soil")

# uploaded positive downward, every run; lwnet is positive upward in every model
_NEGATED = {"lwnet"}

# uploaded as the monthly mean of the daily burnt %, confirmed from the BEPS model code;
# the request asks for the % burnt in the month
_DAILY_MEAN_TO_MONTHLY_TOTAL = {"burntArea", "burntareaTotal"}


class BEPS(core.WIEAdapter):
    model = MODEL
    LAT, LON = "latitude", "longitude"
    DECODE = True
    FACTORIALS = {
        Factorial.baseline.name: "noDynVeg",
        Factorial.noPermafrost.name: "noDynVeg_noPermafrost",
        Factorial.noFire.name: "noDynVeg_noFire",
        Factorial.noNitrogen.name: "noDynVeg_noNitrogen",
        Factorial.noFire_noPermafrost.name: "noDynVeg_noFire_noPermafrost",
        "noNitrogen_noPermafrost": "noDynVeg_noNitrogen_noPermafrost",
    }
    # baseline and noPermafrost sit loose at the top of BEPS/; the 2026-11-27 factorials
    # each have a run dir named after the token
    _LOOSE_FACTORIALS = {Factorial.baseline.name, Factorial.noPermafrost.name}

    LAYERED_VARIABLES = {
        "soilT",
        "soilTemp",
        "soilMoist",
        "mrsoLayer",
        "cSoilLayers",
        "rhLayers",
        "soilRh",
        "nOrgSoilLayer",
        "nInorgSoilLayer",
        "cPoolVr",
        "fch4layer",
    }

    SPECIES_TO_CARBON = {"isopr", "isoprpft", "terp", "terppft"}
    # units attr is a bare kg m-2 s-1; mass_basis attr says N2O-N
    FIRE_N2O_UNITS = "kg N m-2 s-1"

    MONTHLY = {"wetfrac"}
    ANNUAL = {"cOther", "canopyheightTotal", "highcoverTotal"}

    OVERSHOOT_FIXED = {"landCoverFrac"}

    # The control still burns half of hist (fFire 0.54 against 1.11 Pg C/yr, 2004-2023),
    # and its nbp carries that fire. The other runs' files were replaced in December 2026:
    # - fire, 12-21: the group's empirical correction of the fire population map (not a
    #   rerun: hist 1970 and all of 2024-2300)
    # - nbp and nbppft, 12-23: the futures are the old nbp less the change in fire CO2-C;
    #   hist 1970-2023 is from a rerun with corrected population and GDP inputs, whose
    #   other variables were not sent
    # The gridded _neiva files were written from the uncorrected fire
    PROVISIONAL_DATA = tuple(
        ("overshoot", variable)
        for variable in ("fCH4Fire_neiva", "fCO2Fire_neiva", "fN2OFire_neiva")
    ) + tuple(
        ("overshoot", variable, factorial, simulation, GCMPattern.ukesm.name)
        for variable in (
            "nbp",
            "nbppft",
            "burntArea",
            "burntareaTotal",
            "fFire",
            "fFirepft",
            "fFireCH4pft",
            "fFireCOpft",
            "fCH4Fire",
        )
        for simulation in ("hist_ctrl", "ctrl")
        for factorial in (None, Factorial.baseline.name)
    )

    def land_carbon_variables(self) -> list[str]:
        return ["cVeg", "cSoil"]

    def _cadence(self, variable) -> str:
        if variable in self.MONTHLY:
            return "mon"
        if variable in self.ANNUAL or core.is_annual(variable):
            return "yr"
        return "mon"

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        cadence = self._cadence(variable)
        token = self.FACTORIALS[factorial]
        fname = f"BEPS_{forcing}_{simulation}_{variable}_{cadence}_{token}_1.nc"
        if variable == "fN2OFire" and factorial in self._LOOSE_FACTORIALS:
            return str(_OUTPUT / "supplemental" / "fire_n2o" / fname)
        if factorial in self._LOOSE_FACTORIALS:
            return str(_OUTPUT / fname)
        return str(_OUTPUT / f"BEPS_{forcing}_{simulation}_{token}" / fname)

    def disk_simulation(self, simulation: str) -> str:
        return simulation

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        if simulation in _CRUJRA_RUN_TOKENS and forcing == GCMPattern.ukesm.name:
            run = f"BEPS_{_CRUJRA_RUN_TOKENS[simulation]}"
        else:
            run = f"BEPS_{forcing}_{simulation}"
        cadence = "fx" if variable in self.OVERSHOOT_FIXED else self._cadence(variable)
        fname = f"{run}_{variable}_{cadence}_1.nc"
        return str(_OVERSHOOT_OUTPUT / run / fname)

    def _time(self, ds: xr.Dataset):
        return ds["time"].values

    def _layer_depths(self, number_of_layers: int) -> list[float]:
        soil = xr.open_dataset(_OUTPUT / "soil_metadata_1deg.nc")
        configuration = _SOIL_CONFIGURATIONS[number_of_layers]
        top = soil[f"{configuration}_layer_top_depth"].values
        bottom = soil[f"{configuration}_layer_bottom_depth"].values
        soil.close()
        return ((top + bottom) / 2).tolist()

    def paths(self, experiment, simulation, forcing, factorial, variable) -> list[str]:
        if variable == "wetCH4":
            return [
                self.path(experiment, simulation, forcing, factorial, file_variable)
                for file_variable in _CH4_SPLIT
            ]
        return [self.path(experiment, simulation, forcing, factorial, variable)]

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        if variable not in _CH4_SPLIT:
            return self._read_one(experiment, simulation, forcing, factorial, variable)
        soil = self._read_one(experiment, simulation, forcing, factorial, "fch4soil")
        if variable == "fch4soil":
            # where() zero-fills NaN, so re-mask the ocean
            return (
                soil.where(soil < 0, 0).where(soil.notnull()).assign_attrs(soil.attrs)
            )
        wet = self._read_one(experiment, simulation, forcing, factorial, "wetCH4")
        return (wet + soil.where(soil > 0, 0)).rename("wetCH4").assign_attrs(wet.attrs)

    def _read_one(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = core.mask_fill(ds[variable])
        if variable in _NEGATED:
            da = (-da).assign_attrs(da.attrs)
        if variable in _DAILY_MEAN_TO_MONTHLY_TOTAL:
            # the file's own noleap calendar: February is always 28 days
            days_in_month = ds["time"].dt.days_in_month.astype("float32")
            da = (da * days_in_month).assign_attrs(
                {**da.attrs, "cell_methods": "time: sum"}
            )
        if experiment == "overshoot" and variable in self.OVERSHOOT_FIXED:
            da = core.rename_latlon(da.squeeze("time", drop=True), self.LAT, self.LON)
            return da.transpose("lat", "lon", ...)
        if variable in self.LAYERED_VARIABLES:
            layer_dim = "layer" if "layer" in da.dims else "nsoil"
            depths = self._layer_depths(da.sizes[layer_dim])
            da = da.assign_coords({layer_dim: (layer_dim, depths, {"units": "m"})})
        return core.standardize(da, self.LAT, self.LON, self._time(ds))

    @property
    def area_weight_path(self):
        return _OUTPUT / "global_domain_1deg.nc"

    def _compute_weights(self) -> xr.DataArray:
        domain = xr.open_dataset(self.area_weight_path)
        cell_area = domain["cell_area"].load()
        domain.close()
        return cell_area
