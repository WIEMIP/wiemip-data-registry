"""CLASSIC adapter.

Naming (verified on the bucket): nested run dirs
`CLASSIC_<FORCING>_1pctCO2-<SIM><factorial>/` holding files
`<dir>_<var>_<cad>_1deg.nc`; ctrl is special-cased to `CLASSIC_stable_piControl…`
with a `CLASSIC_stable…` file prefix. Only UKESM was submitted, so the forcing
token is honored (ipsl/gfdl simply won't resolve at read()). path() is a pure
transform — what exists is decided by read() opening the file.

The bgc family is a third grammar: CLASSIC re-ran it with the *stable*
(constant-climate) driver rather than a GCM pattern, and dropped the forcing token
from the file prefix — see `_STABLE_BGC`.
Here are our 20 layers in CLASSIC. The top 15 layers are permeable soil layer (4 m), the remaining 5 (58 m) are bed rock.

depth_bnds =
  0, 0.1,
  0.1, 0.2,
  0.2, 0.3,
  0.3, 0.4,
  0.4, 0.5,
  0.5, 0.6,
  0.6, 0.7,
  0.7, 0.8,
  0.8, 0.9,
  0.9, 1,
  1, 1.2,
  1.2, 1.6,
  1.6, 2.2,
  2.2, 3,
  3, 4,
  4, 7,
  7, 12,
  12, 22,
  22, 42,
  42, 62 ;
"""

from __future__ import annotations

import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import DATA_ROOT, N2O_PER_N, Factorial

MODEL = "CLASSIC"
_OUTPUT = DATA_ROOT

_SOIL_LAYER_BOUNDS = (
    0,
    0.1,
    0.2,
    0.3,
    0.4,
    0.5,
    0.6,
    0.7,
    0.8,
    0.9,
    1,
    1.2,
    1.6,
    2.2,
    3,
    4,
    7,
    12,
    22,
    42,
    62,
)
_SOIL_LAYER_DEPTHS = tuple(
    (top + bottom) / 2
    for top, bottom in zip(_SOIL_LAYER_BOUNDS[:-1], _SOIL_LAYER_BOUNDS[1:])
)

_SIM = {
    "bgc": "BGC",
    "cou": "COU",
    "rad": "RAD",
    "rad_ndep": "RAD-Ndep",
    "cou_ndep": "COU-Ndep",
    "bgc_ndep": "BGC-Ndep",
    "ctrl_ndep": "CTRL-Ndep",
}

_STABLE_BGC = {"bgc", "bgc_ndep"}

_FACTORIALS = {
    Factorial.baseline.name: ("", ""),
    Factorial.noFire.name: ("", "_noFire"),
    Factorial.noNitrogen.name: ("", "_noNitrogen"),
    Factorial.noFire_noNitrogen.name: ("", "_noFire_noNitrogen"),
}

# The fN2O upload (2026-08-24) is fN2Onit + fN2Odenit + fN2OFire, but WIEMIP's fN2O
# is the soil flux only, so it is rebuilt from the two soil terms and the upload
# itself goes unread because it includes fire emissions. Agreed with Juliette Bernard 2026-09-23.
_FN2O_TERMS = ("fN2Onit", "fN2Odenit")


class CLASSIC(core.WIEAdapter):

    def land_carbon_variables(self) -> list[str]:
        """
        Confirmed with Vivek. cLitter, cVeg, and cSoil.
        """
        return ["cLitter", "cSoil", "cVeg"]

    model = MODEL
    LAT, LON = "latitude", "longitude"
    DECODE = True
    FACTORIALS = _FACTORIALS
    LAYERED_VARIABLES = {"soilT", "mrsoLayer"}
    # uploaded in kg N2O; read() converts it to N
    FIRE_N2O_UNITS = "kg N m-2 s-1"
    LAND_COVER_FRACTION_UNITS = (
        "fraction of grid cell area occupied by different model vegetation/land cover "
        "categories, sum is the fraction of land in gridcell",
    )
    # per m2 of PFT: the PFT sum matches the gridcell total only after x landCoverFrac.
    # fFireCOpft has no gridcell total to check against, listed with its fire siblings.
    PER_PFT_AREA = {
        "burntareaPft",
        "cLitterpft",
        "cSoilpft",
        "cVegpft",
        "fFireCH4pft",
        "fFireCOpft",
        "fFirepft",
        "gpppft",
        "laipft",
        "nLitterpft",
        "nOrgSoilpft",
        "nVegpft",
        "nbppft",
        "npppft",
        "rhpft",
    }

    # Per-PFT carbon that CLASSIC writes monthly even though the bulk-grid pools
    # are annual (model-specific cadence override of const.ANNUAL).
    MONTHLY = {"cVegpft"}
    # fixed fields: no time axis, though the land fraction file is spelled `_ann_`
    FIXED = {"sftlf"}
    FRACTION_TO_PERCENT = {"sftlf"}
    wiemip_to_classic_variable_mapping = {
        "fCH4Fire": "fCh4Fire",
        "fN2OFire": "fN2oFire",
        "soilR": "soilr",
        "wetCH4": "wetch4",
        "fch4soil": "fCh4Soil",
        "sftlf": "land_fraction",
        # "Fraction of grid cell burned due to all fires", the request's burntArea
        "burntArea": "burntareaTotal",
    }

    _FIELD_NAMES = {"nOrgSoil": "nSoil", "sftlf": "sftlf"}

    def _get_variable(self, wiemip_variable: str) -> str:
        if wiemip_variable in self.wiemip_to_classic_variable_mapping:
            return self.wiemip_to_classic_variable_mapping[wiemip_variable]
        return wiemip_variable

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        return "null"

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        ndep, post = self.FACTORIALS[factorial]
        cad = (
            "mon"
            if variable in self.MONTHLY
            else (
                "ann" if variable in self.FIXED or core.is_annual(variable) else "mon"
            )
        )
        if simulation == "ctrl":  # ctrl has no ndep variant
            run = f"CLASSIC_stable_piControl{post}"
            prefix = "CLASSIC_stable"
        elif simulation in _STABLE_BGC:  # stable driver, forcing-free file prefix
            prefix = f"CLASSIC_1pctCO2-{_SIM[simulation]}"
            run = f"CLASSIC_stable_1pctCO2-{_SIM[simulation]}{post}"
        else:
            stem = f"CLASSIC_{forcing.upper()}_1pctCO2-{_SIM[simulation]}{ndep}"
            run = f"{stem}{post}"  # dir carries ndep + post
            prefix = stem  # file prefix carries ndep only
        variable = self._get_variable(wiemip_variable=variable)
        z = str(
            _OUTPUT
            / "1pctCO2"
            / "output"
            / "CLASSIC"
            / run
            / f"{prefix}_{variable}_{cad}{post}_1deg.nc"
        )
        return z

    def paths(self, experiment, simulation, forcing, factorial, variable) -> list[str]:
        if variable == "fN2O":
            return [
                self.path(experiment, simulation, forcing, factorial, term)
                for term in _FN2O_TERMS
            ]
        return super().paths(experiment, simulation, forcing, factorial, variable)

    def _time(self, ds: xr.Dataset):
        return ds["time"].values  # already datetime64 (decode_times=True)

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        if variable == "fN2O":
            nit, denit = (
                self.read(experiment, simulation, forcing, factorial, term)
                for term in _FN2O_TERMS
            )
            return (nit + denit).rename(variable).assign_attrs(units=nit.attrs["units"])
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        name = self._FIELD_NAMES.get(variable, self._get_variable(variable))
        source_units = ds[name].attrs.get("units", "")
        if variable == "fch4soil":
            ds = ds * -1
        da = core.mask_fill(ds[name])
        if variable == "fch4soil":
            # the sign flip above drops attrs on older xarray
            da = da.assign_attrs(units=source_units)
        if variable == "fN2OFire":
            units = "".join(da.attrs.get("units", "").split())
            attrs = {**da.attrs, "units": "kg N m-2 s-1"}
            if units in ("kgN2Om-2s-1", "kgN2O/m2/s", "kgN2Om$^{-2}$s$^{-1}$"):
                da = (da / N2O_PER_N).assign_attrs(attrs)
            elif units in ("kgNm-2s-1", "kgN/m2/s", "kgN2O-Nm-2s-1"):
                da = da.assign_attrs(attrs)
            else:
                raise ValueError(f"CLASSIC fN2OFire: unknown source units {units!r}")
        if variable in self.FIXED:
            return core.rename_latlon(da, self.LAT, self.LON)
        if variable in self.LAYERED_VARIABLES:
            da = da.assign_coords(
                layer=("layer", list(_SOIL_LAYER_DEPTHS), {"units": "m"})
            )
        return core.standardize(da, self.LAT, self.LON, self._time(ds))

    @property
    def area_weight_path(self):
        return (
            _OUTPUT
            / "1pctCO2"
            / "output"
            / "CLASSIC"
            / "CLASSIC_stable_1pctCO2-BGC"
            / "CLASSIC_1pctCO2-BGC_land_fraction_ann_1deg.nc"
        )

    _cell_area_cache: xr.DataArray | None = None

    def _cell_area(self) -> xr.DataArray:
        """Spherical cell area [m2] of every cell, land or not, on ('lat', 'lon')."""
        if self._cell_area_cache is None:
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
            self._cell_area_cache = core.rename_latlon(cell, self.LAT, self.LON)
        return self._cell_area_cache

    def _compute_weights(self) -> xr.DataArray:
        """Spherical cell area × static land fraction (sftlf)."""
        sftlf = xr.open_dataset(self.area_weight_path)["sftlf"]
        return (self._cell_area() * sftlf.values).astype("float32")

    def pft_area(self, fraction: xr.DataArray) -> xr.DataArray:
        """CLASSIC's landCoverFrac is a fraction of the whole grid cell (its classes
        sum to the land fraction), so the land fraction is not applied a second time."""
        return fraction * self._cell_area()
