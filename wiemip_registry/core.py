"""
Core of `wiemip_registry`: the `WIEAdapter` contract every per-model adapter
fills out, the `WIEFile` wrapper the dotted namespace resolves to, and the small
set of generic helpers the adapters share.

Per-model knowledge (paths, dims, time encoding, area recipe, fills) lives in
each `<MODEL>/convert.py` as a `WIEAdapter` subclass. This module only holds the
*generic* mechanics (spherical area, standardize, fill masking, weighted
aggregation), all seeded from the proven `extract.py`.
"""

from __future__ import annotations

import abc
import dataclasses
import functools
import os
from abc import ABC
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

import wiemip_registry.const as const


class MissingModelError(Exception):
    """Raised when a model is missing."""

    pass


class MissingForcingError(Exception):
    """Raised when a forcing is requested that doesn't exist."""

    pass


class MissingSimulationError(Exception):
    """Raised when a simulation is requested that doesn't exist."""

    pass


class MissingVariableError(Exception):
    """Raised when a variable is requested that doesn't exist."""

    pass


class MissingFactorialError(Exception):
    """Raised when a factorial is requested that doesn't exist."""

    pass


class InvalidSimulationError(Exception):
    """Raised when the combination of experiment, simulation, and factorial do not align with a known WIEMIP run."""

    pass


class InvalidExperimentError(Exception):
    """Raised when neither 1pctCO2 nor overshoot is requested."""

    pass


class ProvisionalDataError(Exception):
    """Raised when a variable the group has flagged as provisional is read.

    Provisional data is on the bucket but not QA'd, so the registry treats it as
    absent: `exists()` returns False and the data methods raise this.
    """

    pass


def ensure_valid(method):
    """
    Hand-deny any strange combination of arguments.
    Each adapter can have pathological combinations and decide whether to
    accept unconventional arguments (e.g., UKESM forcing a ctrl simulation),
    so we short-circuit that here.
    So:
     bgc/ctrl should only return True for stable climate
     cou should only return True for ukesm/gfdl/ipsl
     otherwise we should return false
    """

    @functools.wraps(method)
    def wrapper(self):

        if self.experiment == const.ONE_PERCENT_CO2_KEY:
            # cou and rad both include the radiative effect of CO2, so they are
            # driven with a transient GCM-pattern climate. bgc and ctrl hold the
            # climate constant, so they take the stable pattern.
            if self.simulation in (
                const.OnePctSimulation.cou.name,
                const.OnePctSimulation.cou_ndep.name,
                const.OnePctSimulation.rad.name,
                const.OnePctSimulation.rad_ndep.name,
            ):
                if self.forcing not in (
                    const.GCMPattern.ukesm.name,
                    const.GCMPattern.ipsl.name,
                    const.GCMPattern.gfdl.name,
                ):
                    self.invalid_combination = True
                    return False
            elif self.simulation in (
                const.OnePctSimulation.bgc.name,
                const.OnePctSimulation.bgc_ndep.name,
            ):
                if self.forcing != const.GCMPattern.stable.name:
                    self.invalid_combination = True
                    return False
            elif self.simulation == const.OnePctSimulation.ctrl.name:
                if self.forcing != const.GCMPattern.stable.name:
                    self.invalid_combination = True
                    return False

        return method(self)

    return wrapper


class Model(str):
    """A model name that also carries its adapter. Still a plain string
    (equality, hashing, joins, dict lookup all behave as the bare name), so it is
    a drop-in for the old string entries of `wr.models`; the extra attributes just
    save the `wr.adapters[name]` hop."""

    def __new__(cls, name: str, adapter: WIEAdapter) -> Model:
        obj = str.__new__(cls, name)
        obj._adapter = adapter
        return obj

    @property
    def adapter(self) -> WIEAdapter:
        """Return the `WIEAdapter` this model is part of. Implemented in wiemip_registry/MODEL_DIR."""
        return self._adapter

    @property
    def factorials(self) -> tuple[str, ...]:
        """Factorial names this model accepts (auto-ingested from its adapter)."""
        return self._adapter.factorials


class WIEAdapter(ABC):
    """
    Contract that each model must fill out. This converts whatever naming
    convention was uploaded to the WIE-MIP S3 bucket into something callable in
    Python.

    Subclasses implement the three abstract hooks (`path`, `read`,
    `_compute_weights`). There is no per-model "what exists" schema: the namespace
    lets a user select any (experiment, model, forcing, simulation, factorial,
    variable) by name, and a combination that wasn't uploaded simply fails when
    `read()` tries to open the file.
    """

    model: str

    _weights_cache: xr.DataArray | None = None

    # Per-model factorial vocabulary: canonical bucket -> however THIS model spells
    # the factorial. either overriden or set in the adapter subclass
    FACTORIALS: dict[str, str] = {"baseline": ""}

    OVERSHOOT_FACTORIALS: dict[str, str] = {}

    # data this group still needs to QA or debug: (experiment, variable),
    # (experiment, variable, factorial) to flag one factorial only, or
    # (experiment, variable, factorial, simulation, forcing) to flag one run only
    PROVISIONAL_DATA: tuple[tuple[str, ...], ...] = ()

    # data whose values are not in the units the upload declares or the request asks
    # for, flagged the same three ways as PROVISIONAL_DATA and refused by read() the
    # same way
    WRONG_UNITS: tuple[tuple[str, ...], ...] = ()

    # the upload holds 0, not a fill, in the cells its weights exclude (ocean):
    # read() masks them, bar the adapter's FIXED fields
    MASK_ZERO_WEIGHT_CELLS: bool = False

    LAYERED_VARIABLES: set[str] = set()

    # units of the uploaded values, where the upload declares none or the wrong ones
    UNITS: dict[str, str] = {}

    # uploaded as a 0-1 fraction where the request asks for %
    FRACTION_TO_PERCENT: set[str] = set()

    # uploaded in % where the request asks for a 0-1 fraction
    PERCENT_TO_FRACTION: set[str] = set()

    # Additional units strings used for 0–1 land cover in this model’s uploads.
    LAND_COVER_FRACTION_UNITS: tuple[str, ...] = ()

    # per-PFT variables uploaded per m2 of the PFT's own area, not per m2 of land:
    # they are weighted by this run's landCoverFrac before any sum or mean
    PER_PFT_AREA: set[str] = set()

    # BVOC fluxes uploaded as kg of the species where the other models upload kg C
    SPECIES_TO_CARBON: set[str] = set()

    # fN2OFire mass basis of read(), set by hand from the upload ("kg N m-2 s-1" or
    # "kg N2O m-2 s-1"); None makes fire_emission refuse the model's own fN2OFire
    FIRE_N2O_UNITS: str | None = None

    FACTORIAL_LAND_CARBON: dict[str, list[str]] = {}

    def disk_simulation(self, simulation: str) -> str:
        """The simulation token this model's files were written under. The CTAP runs
        were uploaded as `_cf` counterfactuals before the 2026-10-15 rename, so every
        adapter is handed the old token. Override if a group re-uploads as `_ctap`."""
        return const.CTAP_DISK_TOKENS.get(simulation, simulation)

    def land_carbon_variables(self) -> list[str]:
        """The variables that make up each model's land carbon stock. Usually some combination
        of cVeg, cSoil, cLitter, and cOther.
        """
        raise NotImplementedError()

    @property
    def factorials(self) -> tuple[str, ...]:
        """The factorial names this model accepts (drives namespace validation
        and tab-completion of the factorial axis)."""
        return tuple(self.FACTORIALS)

    @property
    def provisional_data(self) -> tuple[tuple[str, ...], ...]:
        return tuple(self.PROVISIONAL_DATA) + tuple(self.WRONG_UNITS)

    def has_wrong_units(
        self,
        experiment: str,
        variable: str,
        factorial: str | None = None,
        simulation: str | None = None,
        forcing: str | None = None,
    ) -> bool:
        flagged = tuple(self.WRONG_UNITS)
        return (
            (experiment, variable) in flagged
            or (experiment, variable, factorial) in flagged
            or (experiment, variable, factorial, simulation, forcing) in flagged
        )

    def is_provisional(
        self,
        experiment: str,
        variable: str,
        factorial: str | None = None,
        simulation: str | None = None,
        forcing: str | None = None,
    ) -> bool:
        flagged = self.provisional_data
        return (
            (experiment, variable) in flagged
            or (experiment, variable, factorial) in flagged
            or (experiment, variable, factorial, simulation, forcing) in flagged
        )

    @abc.abstractmethod
    def one_pct_path(
        self,
        simulation: str,
        forcing: str,
        factorial: str,
        variable: str,
    ) -> str:
        """Build the .nc path on the mounted S3 bucket by transforming the axis
        tokens into THIS model's upload naming convention."""

        raise NotImplementedError()

    def overshoot_path(
        self,
        simulation: str,
        forcing: str,
        variable: str,
        factorial: str | None = None,
    ) -> str:
        """Overshoot-experiment path. Overridden per model once that model's overshoot
        upload naming is known; until then asking for an overshoot path raises here
        rather than guessing a layout. Like `one_pct_path` it's a pure string transform
        — what exists is decided by `read()`.

        Most groups ran a single overshoot configuration, so `factorial` is None by
        default and those adapters ignore it. However factorials can pass through to overshoots by name.
        """
        raise NotImplementedError(f"overshoot paths not yet mapped for {self.model}")

    def paths(self, experiment, simulation, forcing, factorial, variable) -> list[str]:
        """Every file that makes up one variable's series, in time order. One file per
        variable for everyone except CLM's overshoot upload, which splits each run into
        time chunks, so the default just wraps `path`."""
        return [self.path(experiment, simulation, forcing, factorial, variable)]

    def path(self, experiment, simulation, forcing, factorial, variable):
        """Return the expected path of the file defined by the experiment, simulation, forcing, factorial, and variable.
        This is not guaranteed to exist - it just constructs the path.
        """

        if experiment == const.ONE_PERCENT_CO2_KEY:
            if factorial not in self.FACTORIALS:
                raise MissingFactorialError(
                    f"{self.model} has no '{factorial}' factorial (has: {sorted(self.FACTORIALS)})"
                )
            pth = self.one_pct_path(simulation, forcing, factorial, variable)
        elif experiment == "overshoot":
            pth = self.overshoot_path(simulation, forcing, variable, factorial)
        else:
            raise ValueError("Must specify either overshoot or one_percent_co2!")
        return pth

    @abc.abstractmethod
    def read(
        self,
        experiment: str,
        simulation: str,
        forcing: str,
        factorial: str,
        variable: str,
    ) -> xr.DataArray:
        """
        Open one variable and STANDARDIZE its layout: canonical dims
        ('time', 'lat', 'lon'[, level]), pd.DateTime `time` coord, sentinel fills
        masked to NaN. Units stay NATIVE — unit conversion happens in `WIEFile`,
        not here. Returns an unweighted DataArray.
        """
        raise NotImplementedError()

    @property
    def area_weight_path(self):
        """
        The path to the raster that contains the spatial weights for each model.
        """
        return None

    @abc.abstractmethod
    def _compute_weights(self) -> xr.DataArray:
        """Grid-cell weight [m2] for this model, per its README (provided raster
        OR computed spherical area), standardized to ('lat', 'lon')."""
        raise NotImplementedError()

    def weights(self) -> xr.DataArray:
        """Model weights [m2], materialized once and cached on the instance.
        Fills are zeroed: a land-only / ocean-masked area raster carries NaN over
        the cells it excludes, and `xarray.weighted()` rejects NaN weights — a
        zero weight drops the cell from the integral, which is what we want."""
        if self._weights_cache is None:
            self._weights_cache = self._compute_weights().fillna(0.0)
        return self._weights_cache

    def weight_dataarray(
        self, da: xr.DataArray, variable: str
    ) -> xr.core.weighted.DataArrayWeighted:
        """Wrap `da` in this model's documented weights via xarray `.weighted()`,
        so `.sum()`/`.mean()` over (lat, lon) are one call. Override when a model's
        variables do not all share one area basis."""
        return da.weighted(self.weights())

    def pft_area(self, fraction: xr.DataArray) -> xr.DataArray:
        """Area [m2] each PFT covers, from a run's landCoverFrac. The default takes
        landCoverFrac as a fraction of the land in the cell. Override when a model
        uploads it as a fraction of the whole grid cell."""
        return fraction * self.weights()

    def to_pgc(self, total: xr.DataArray, variable: str) -> pd.Series:
        """Convert a per-timestep weighted (lat, lon) sum to a Pg series,
        PRESERVING the file's native cadence (monthly stays monthly — no annual
        collapse). MODEL-SPECIFIC: override when a model's upload units make the
        default wrong (e.g. its flux is not a per-second rate that SPY applies to).
        Default: stock `/PG`; flux rate `×SPY/PG` (a per-timestep annualized rate).

        Pg C for the carbon variables, Pg N for the nitrogen ones and Gt for the water
        pools — `PG` is a kg->Pg factor and carries no species, so the caller reads the
        species off the variable name."""
        s = total.to_series()
        s = s / const.PG if kind_of(variable) == "stock" else s * const.SPY / const.PG
        s.name = variable
        return s


def kind_of(variable: str) -> str:
    """'stock' or 'flux' — selects the global-integral unit conversion.

    'stock' means a per-m2 AMOUNT (no SPY multiply), 'flux' a per-second RATE. See
    `const.STOCKS`, whose membership comes from the uploads' `units` attributes: the
    carbon, nitrogen and water POOLS are stocks, everything else falls through to the
    rate branch — including the intensive variables, for which an area-weighted sum is
    the wrong reduction either way."""
    return "stock" if variable in const.STOCKS else "flux"


def is_annual(variable: str) -> bool:
    """Whether the variable is written at annual cadence (vs monthly) — selects
    the `yr`/`ann` vs `mon` filename token. Independent of stock/flux units (see
    const.ANNUAL): pools are annual, fluxes/states monthly."""
    return variable in const.ANNUAL


def spherical_area(
    obj: xr.Dataset | xr.DataArray, latn: str, lonn: str
) -> xr.DataArray:
    """
    Grid-cell area [m2] from lat/lon centres, assuming a regular spherical grid.

    Used by the models that do *not* ship an area raster (CLASSIC, JSBACH,
    JULES cell, VISIT-UT). Models with a provided raster (BiomeE `veg_area.nc`,
    LPX-Bern `gridcell_area.nc`, DLEM `LAND_AREA_DLEM.nc`) ignore this. Verbatim
    from extract.py.
    """
    lat, lon = obj[latn].values, obj[lonn].values
    R = 6.371e6
    dlat, dlon = np.abs(np.gradient(lat)), np.abs(np.gradient(lon))
    band = R**2 * (
        np.sin(np.deg2rad(lat + dlat / 2)) - np.sin(np.deg2rad(lat - dlat / 2))
    )
    return xr.DataArray(
        band[:, None] * np.deg2rad(dlon)[None, :],
        dims=(latn, lonn),
        coords={latn: obj[latn], lonn: obj[lonn]},
    ).astype("float32")


def mask_fill(da: xr.DataArray) -> xr.DataArray:
    """Mask sentinel fills not always declared as `_FillValue` (see FILL_FLOOR)."""
    return da.where(da > const.FILL_FLOOR)


def rename_latlon(da: xr.DataArray, latn: str, lonn: str) -> xr.DataArray:
    """Rename a model's native lat/lon dims to the canonical ('lat', 'lon')."""
    ren = {}
    if latn != "lat":
        ren[latn] = "lat"
    if lonn != "lon":
        ren[lonn] = "lon"
    return da.rename(ren) if ren else da


def standardize(
    da: xr.DataArray, latn: str, lonn: str, time: np.ndarray
) -> xr.DataArray:
    """
    Map a model's raw DataArray onto the canonical standardized form: lat/lon
    renamed to ('lat', 'lon'), a pandas-`datetime64` `time` coord attached
    (PRESERVING the file's native cadence — monthly stays monthly), and
    ('time', 'lat', 'lon') moved to the front while keeping any extra dims
    (e.g. PFT / soil levels). `da` is fill-masked already; `time` is the decoded
    datetime axis from the adapter's `_time(ds)` hook.
    """
    da = rename_latlon(da, latn, lonn)
    da = da.assign_coords(time=("time", to_datetime64(time)))
    front = [d for d in ("time", "lat", "lon") if d in da.dims]
    rest = [d for d in da.dims if d not in front]
    return da.transpose(*front, *rest)


def to_datetime64(values) -> np.ndarray:
    """A decoded time axis -> `datetime64[us]`.

    Microseconds, not nanoseconds: the overshoot runs end in 2300 and datetime64[ns]
    stops at 2262, so an ns cast silently wrapped every overshoot series past that year
    (2299 came back as 1714). Files that far out decode to cftime objects rather than
    datetime64, so pull the fields off them directly.
    """
    arr = np.asarray(values)
    if arr.dtype == object:  # cftime.datetime, one per timestep
        arr = np.array(
            [
                f"{t.year:04d}-{t.month:02d}-{t.day:02d}T{t.hour:02d}:{t.minute:02d}"
                for t in arr
            ],
            dtype="datetime64[us]",
        )
    return arr.astype("datetime64[us]")


def cf_reference_month(units: str) -> np.datetime64:
    """The reference date of a CF `"<unit> since <date>"` string, as `datetime64[M]`.

    For the models read with `decode_times=False`, whose `_time` hook decodes the axis
    by hand. Those hooks used to hardcode a 1850 epoch, which is right for every
    1pctCO2 file and for the overshoot hist/ctrl runs but WRONG for the overshoot
    scenarios: DLEM and TEM both wrote those with a `since 2024-01-01` reference, so a
    hardcoded 1850 dated the 2024-2300 runs as 1850-2126 — a silent 174-year shift that
    also made a scenario un-joinable with its own historical run. Read the epoch off the
    file instead.
    """
    _, since, reference = units.partition("since")
    if not since:
        raise ValueError(f"not a CF 'unit since date' units string: {units!r}")
    return np.datetime64(reference.strip()[:7], "M")  # 'YYYY-MM'


def years_to_datetime(values) -> np.ndarray:
    """Numeric (possibly fractional) *calendar* years -> `datetime64[M]`, keeping
    sub-annual resolution: year = floor(v), month = floor(frac * 12 + 0.25) clamped
    0..11. Annual data (frac == 0) maps to January of each year. Used by the models
    whose time axis is a bare numeric year (LPX-Bern, VISIT-UT)."""
    v = np.asarray(values, dtype="float64")
    years = np.floor(v).astype("int64")
    months = np.clip(np.floor((v - years) * 12 + 0.25).astype("int64"), 0, 11)
    total_months = (years - 1970) * 12 + months  # months since the 1970 epoch
    return np.datetime64("1970-01", "M") + total_months.astype("timedelta64[M]")


def calculate_alt(da):
    """
    Calculate annual Active Layer Thickness (ALT) from soil temperatures.

    The function identifies the depth at which soil temperature crosses
    the freezing point (273.15 K), interpolating between adjacent soil
    layers to estimate the zero-degree crossing.

    For each time step, the first transition from above freezing to at
    or below freezing is used to estimate the thaw depth. Two edge cases
    are handled explicitly:
        - If the uppermost soil layer is frozen, ALT is set to zero.
        - If all soil layers are above freezing, ALT is set to the
          maximum soil depth.

    The annual ALT is calculated as the maximum ALT across all time
    steps within each calendar year.

    Parameters
    ----------
    da : xarray.DataArray
        Soil temperature data. Must contain:
            - 'soil': soil depth coordinate/dimension, increasing
              downwards from the surface.
            - 'time': time coordinate. Must be sub-annual.
        Temperatures must be expressed in Kelvin.

    Returns
    -------
    xarray.DataArray
        Annual maximum Active Layer Thickness, named 'alt'.
        The time dimension is replaced by a 'year' dimension.

    Notes
    -----
    The zero-degree crossing is estimated using linear interpolation
    between adjacent soil layers.

    The function assumes that the soil coordinate represents physical
    depth.
    """

    # Freezing point of water in Kelvin
    T_freeze = 273.15

    # Initialize ALT with NaN for each time step and horizontal location
    alt = xr.full_like(da.isel(soil=0), np.nan)

    # Search for the first downward temperature crossing of 0°C
    for k in range(len(da.soil) - 1):
        # Temperatures in two adjacent soil layers
        T1 = da.isel(soil=k)
        T2 = da.isel(soil=k + 1)

        # Identify the first transition from thawed to frozen soil
        mask = (T1 > T_freeze) & (T2 <= T_freeze) & alt.isnull()

        # Depths of the two adjacent soil layers
        z1 = da["soil"][k]
        z2 = da["soil"][k + 1]

        # Temperature difference between adjacent layers
        dT = T2 - T1

        # Avoid division by zero or near-zero temperature differences
        dT = xr.where(np.abs(dT) < 1e-6, np.nan, dT)

        # Linearly interpolate the depth of the freezing-point crossing
        alt_interp = z1 + (T_freeze - T1) * (z2 - z1) / dT

        # Retain the first detected crossing
        alt = xr.where(mask, alt_interp, alt)

    # Edge case 1: the uppermost soil layer is frozen
    first_layer_frozen = da.isel(soil=0) <= T_freeze
    alt = xr.where(first_layer_frozen, 0, alt)

    # Edge case 2: all soil layers are above freezing
    fully_thawed = (da > T_freeze).all(dim="soil")
    alt = xr.where(fully_thawed, da.soil.max(), alt)

    # Calculate annual maximum ALT
    da_alt = alt.groupby("time.year").max(dim="time")
    da_alt = da_alt.rename("alt")

    return da_alt


def _csv_path(src: Path, start: float | None, end: float | None) -> Path:
    """Cache path for a source .nc + latitude band: the source path mirrored under
    `const.CSV_ROOT` (the `csv/` prefix), '.nc' -> '.csv', suffixed with the band
    ('global' for whole-globe, else '<start>_<end>')."""
    band = "global" if start is None or end is None else f"{start}_{end}"
    rel = src.relative_to(const.DATA_ROOT)
    return const.CSV_ROOT / rel.parent / f"{rel.stem}_{band}.csv"


def _pin_time_us(index: pd.Index) -> pd.Index:
    """Re-pin a CSV-read index's time level to `datetime64[us]`.

    read_csv picks a resolution per file, so a series that stops before 2262 comes
    back in ns and one running to 2300 in us; adding the two then overflows. Pin
    both to what standardize() hands out. Only the level actually named 'time' is
    a date — a `pft`/`pool`/`level` level is left alone.
    """
    if isinstance(index, pd.MultiIndex):
        if "time" not in index.names:
            return index
        i = index.names.index("time")
        return index.set_levels(
            pd.to_datetime(index.levels[i]).astype("datetime64[us]"), level=i
        )
    return pd.to_datetime(index).astype("datetime64[us]")


def _read_cached(out: Path) -> pd.Series:
    """Read back what `pd.Series.to_csv` wrote, for a flat OR MultiIndex series.

    `to_csv` writes one column per index level followed by the value column, so the
    values are the LAST column and everything before it is index. Reading a fixed
    `index_col=0` instead silently returned the second index level as the data for
    every variable that keeps a dim beyond (lat, lon) — the per-PFT pools on every
    model, CLM's `pool`-stacked `cSoilPools`/`rhPools`, the `*Layers` variables.
    That surfaced as strings (a PFT code) or, worse, as plausible floats (a year).
    """
    frame = pd.read_csv(out)
    *levels, value = frame.columns
    series = frame.set_index(levels)[value] if levels else frame[value]
    series.index = _pin_time_us(series.index)
    return series


def cache_csv(method):
    """Lazy CSV cache for a `WIEFile` (lat, lon)->time aggregation returning a
    `pd.Series`. Mirrors the result to a CSV under `const.CSV_ROOT` and recomputes
    only when that CSV is missing or older than the source variable file; on a hit
    it reads the CSV straight back.

    Use overwrite to recompute the sum. Useful when cache is invalid or methods change.
    """

    @functools.wraps(method)
    def wrapper(self, start=None, end=None, overwrite=False):
        # Before the cache, not after: a CSV written before the group flagged the
        # variable would otherwise be served without read() ever being called.
        self._check_provisional()
        srcs = [Path(p) for p in self.paths]  # pure transform == what read() opens
        # use self.path because it maps to the variable actually requested.
        out = _csv_path(Path(self.path), start, end)
        if self.variable in getattr(self._adapter, "FIXED", ()):
            # a fixed field can be read from another variable's file (CLM sftlf from
            # cVeg's), so it needs its own CSV or it is served that variable's series
            out = out.with_name(f"{out.stem}_{self.variable}.csv")
        if (
            not overwrite
            and out.exists()
            and all(src.exists() for src in srcs)
            and out.stat().st_mtime >= max(src.stat().st_mtime for src in srcs)
        ):
            return _read_cached(out)
        series = method(self, start, end)
        out.parent.mkdir(parents=True, exist_ok=True)
        series.to_csv(out)
        return series

    return wrapper


@dataclass
class WIEFile:
    """
    Thin, lazy wrapper over one variable's file(s) for one run. Holds identity +
    the model's adapter instance. No s3 access until a data method is called.
    """

    model: str  # canonical model name, e.g. "LPX-Bern"
    experiment: str  # on-disk experiment dir, "1pctCO2" | "overshoot"
    simulation: str  # per-experiment run name, e.g. "bgc", "hl"
    forcing: str  # GCM pattern name, e.g. "ukesm"
    variable: str  # CMIP name, e.g. "cVeg"
    _adapter: WIEAdapter
    factorial: str | None = None  # per-model factorial name, e.g. "baseline", "ndep"
    invalid_combination = False

    @property
    def kind(self) -> str:
        """Is the variable a stock or flux? Stocks don't carry a s-1 unit and as such are not multiplied by seconds."""
        return kind_of(self.variable)

    @property
    def units(self) -> str:
        """Units of the values returned by read(), including adapter conversions."""
        return self.read().attrs.get("units", "")

    @property
    def disk_simulation(self) -> str:
        """The simulation token the files were written under, which is what the adapter
        is handed. Differs from `simulation` only for the renamed CTAP runs."""
        return self._adapter.disk_simulation(self.simulation)

    @property
    def file_variable(self) -> str:
        """The variable whose file(s) back this one: fFire for the NEIVA fire gases."""
        return "fFire" if self.variable in const.NEIVA_VARIABLES else self.variable

    def _as_neiva(self, path) -> str:
        if self.variable not in const.NEIVA_VARIABLES:
            return str(path)
        return str(
            Path(path).with_name(Path(path).name.replace("fFire", self.variable, 1))
        )

    @property
    def path(self) -> str:
        """Resolved bucket path, delegated to the model's adapter."""
        return self._as_neiva(
            self._adapter.path(
                self.experiment,
                self.disk_simulation,
                self.forcing,
                self.factorial,
                self.file_variable,
            )
        )

    @property
    def paths(self) -> list[str]:
        """Every file behind this variable's series (one, unless the model chunked it)."""
        return [
            self._as_neiva(p)
            for p in self._adapter.paths(
                self.experiment,
                self.disk_simulation,
                self.forcing,
                self.factorial,
                self.file_variable,
            )
        ]

    def read(self) -> xr.DataArray:
        """Standardized, *lazy* DataArray for this variable.

        Raises whatever opening the file raises (FileNotFoundError for a combo
        that wasn't uploaded): read() is the single source of truth for what
        exists, so the caller can catch and report it.

        Provisional data raises `ProvisionalDataError` — the file is there, but
        the group has not QA'd it. A variable in the adapter's `LAYERED_VARIABLES`
        comes back with its level dim renamed to `soil` (layer-middle depths in m).
        Land cover and variables in `FRACTION_TO_PERCENT` come back in percent,
        variables in `PERCENT_TO_FRACTION` as a 0-1 fraction.
        A variable in its `SPECIES_TO_CARBON` comes back in kg C, labelled kg C m-2 s-1.
        """

        self._check_provisional()

        if self.variable in const.NEIVA_VARIABLES:
            if all(os.path.isfile(p) for p in self.paths):
                da = xr.concat(
                    [xr.open_dataset(p)[self.variable] for p in self.paths], "time"
                )
                return da.assign_coords(time=to_datetime64(da["time"].values))
            from wiemip_registry import fire_emissions

            return fire_emissions.read_neiva(self)

        if not self.exists():
            if self.invalid_combination:
                raise InvalidSimulationError(
                    f"The combination of {self.experiment}, {self.simulation}, {self.forcing}, "
                    f"{self.factorial}, and {self.variable} does not exist in the WIEMIP protocol."
                )
            else:
                raise FileNotFoundError(
                    f"Missing file for {self.path}. Requested: {self.experiment}, {self.simulation}, {self.forcing}, {self.factorial}, {self.variable}"
                )

        da = self._adapter.read(
            self.experiment,
            self.disk_simulation,
            self.forcing,
            self.factorial,
            self.variable,
        )
        if self.variable in self._adapter.UNITS:
            da = da.assign_attrs(units=self._adapter.UNITS[self.variable])
        if self._adapter.MASK_ZERO_WEIGHT_CELLS and self.variable not in getattr(
            self._adapter, "FIXED", ()
        ):
            # a cell the weights do not name stays as it is
            weighted = (self._adapter.weights() > 0).reindex(
                lat=da["lat"], lon=da["lon"], fill_value=True
            )
            da = da.where(weighted)
        if self.variable in self._adapter.LAYERED_VARIABLES:
            da = self._standardize_layers(da)
        if self.variable == "landCoverFrac" or (
            self.variable == "wetfrac"
            and self.variable in self._adapter.FRACTION_TO_PERCENT
        ):
            units = str(da.attrs.get("units", "")).strip().lower()
            attrs = {**da.attrs, "units": "%"}
            if units in {"%", "percent", "percentage"}:
                da = da.assign_attrs(attrs)
            elif units in (
                "1",
                "fraction",
                "0-1",
                "fraction (0-1)",
                "unitless",
                "dimensionless",
            ) or (
                self.variable == "landCoverFrac"
                and units in self._adapter.LAND_COVER_FRACTION_UNITS
            ):
                da = (da * 100).assign_attrs(attrs)
            else:
                raise ValueError(
                    f"{self.model} {self.variable}: unknown source units {units!r}"
                )
        elif self.variable in self._adapter.FRACTION_TO_PERCENT:
            da = (da * 100).assign_attrs({**da.attrs, "units": "%"})
        elif self.variable in self._adapter.PERCENT_TO_FRACTION:
            da = (da / 100).assign_attrs({**da.attrs, "units": "1"})
        if self.variable in self._adapter.SPECIES_TO_CARBON:
            species = self.variable.removesuffix("pft")
            attrs = dict(da.attrs)
            # the uploads say a bare kg m-2 s-1 (kg of species); the returned values are kg C
            if " ".join(str(attrs.get("units", "")).split()) == "kg m-2 s-1":
                attrs["units"] = "kg C m-2 s-1"
            da = (da * const.CARBON_FRACTION_OF_SPECIES[species]).assign_attrs(attrs)
        return da

    def _standardize_layers(self, da: xr.DataArray) -> xr.DataArray:
        """This function ingests a layered variable and renames whatever the layer dim is called to "soil"."""
        levels = [d for d in da.dims if d not in ("time", "lat", "lon")]
        if len(levels) != 1:
            raise ValueError(
                f"{self!r}: a layered variable needs exactly one level dim besides "
                f"time/lat/lon, found {levels}"
            )
        if levels[0] not in da.coords:
            raise ValueError(
                f"{self!r}: level dim {levels[0]!r} has no depth coordinate"
            )
        da = da.rename({levels[0]: "soil"})
        depth = da["soil"]
        if not np.issubdtype(depth.dtype, np.number):
            raise ValueError(f"{self!r}: soil depths are not numeric ({depth.dtype})")
        if depth.attrs.get("units") != "m":
            raise ValueError(
                f"{self!r}: soil depth units are {depth.attrs.get('units')!r}, need 'm'"
            )
        exact = np.round(depth.values.astype("float64"), 6)
        da = da.assign_coords(soil=("soil", exact, depth.attrs))
        depth = da["soil"]
        if not (np.diff(depth.values) > 0).all():
            raise ValueError(f"{self!r}: soil depths do not increase downward")
        return da

    def weighted_dataarray(
        self, da: xr.DataArray | None = None
    ) -> xr.core.weighted.DataArrayWeighted:
        """Wrap the data in this model's documented area weights, so a sum over
        (lat, lon) integrates the per-m2 quantity. Delegated to the adapter.

        A variable in the adapter's `PER_PFT_AREA` is weighted by the area of each
        PFT instead (cell weights x this run's landCoverFrac): a sum gives each PFT's
        contribution to the total, a mean is taken over the PFT's own area."""
        if da is None:
            da = self.read()
        if self.variable in self._adapter.PER_PFT_AREA:
            return da.weighted(self._pft_area_weights(da))
        return self._adapter.weight_dataarray(da, self.variable)

    def _pft_area_weights(self, da: xr.DataArray) -> xr.DataArray:
        """Area [m2] of each PFT of `da` at each of its timesteps, from the same run's landCoverFrac."""
        cover_percent = dataclasses.replace(self, variable="landCoverFrac").read()
        fraction = cover_percent / 100.0

        # match the PFTs by their number: landCoverFrac can carry extra classes (bare ground, lake, ice)
        data_levels = [d for d in da.dims if d not in ("time", "lat", "lon")]
        fraction_levels = [d for d in fraction.dims if d not in ("time", "lat", "lon")]
        if len(data_levels) != 1 or len(fraction_levels) != 1:
            raise ValueError(
                f"{self!r}: need one PFT dim on the variable and on landCoverFrac, "
                f"found {data_levels} and {fraction_levels}"
            )
        pft_dim, fraction_dim = data_levels[0], fraction_levels[0]
        fraction = fraction.sel({fraction_dim: da[pft_dim].values}).rename(
            {fraction_dim: pft_dim}
        )
        fraction = fraction.sel(lat=da["lat"].values, lon=da["lon"].values)

        # landCoverFrac on the variable's own timesteps is taken step for step; an
        # annual one gives every timestep the fractions of its own year
        fraction_times = (
            pd.Index(fraction["time"].values) if "time" in fraction.dims else None
        )
        if (
            fraction_times is not None
            and pd.Index(da["time"].values).isin(fraction_times).all()
        ):
            fraction = fraction.sel(time=da["time"].values)
        elif fraction_times is not None:
            fraction_years = pd.Index(fraction["time"].dt.year.values)
            if not fraction_years.is_unique:
                raise ValueError(
                    f"{self!r}: landCoverFrac has more than one timestep per year"
                )
            data_years = da["time"].dt.year.values
            positions = fraction_years.get_indexer(data_years)
            if (positions < 0).any():
                missing_years = sorted(set(data_years[positions < 0].tolist()))
                raise ValueError(
                    f"{self!r}: landCoverFrac has no fractions for {missing_years}"
                )
            fraction = fraction.isel(time=positions).assign_coords(time=da["time"])

        return self._adapter.pft_area(fraction).fillna(0.0)

    def _check_provisional(self) -> None:
        """Raise if this model has flagged this variable as provisional.

        The flag is per (experiment, variable) on the adapter's `PROVISIONAL_DATA`,
        per (experiment, variable, factorial), or per run with simulation and forcing
        added, and applies to every request it covers without touching the adapter's
        own code."""
        run = (
            self.experiment,
            self.variable,
            self.factorial,
            self.simulation,
            self.forcing,
        )
        if not self._adapter.is_provisional(*run):
            return
        if self._adapter.has_wrong_units(*run):
            raise ProvisionalDataError(
                f"{self.model} {self.variable} ({self.experiment}, "
                f"{self.factorial or 'baseline'}) has WRONG UNITS: its values are not "
                f"in the units the upload declares or the request asks for, so the "
                f"registry treats it as missing."
            )
        raise ProvisionalDataError(
            f"{self.model} {self.variable} ({self.experiment}, "
            f"{self.factorial or 'baseline'}) is PROVISIONAL: "
            f"the group has flagged it as not yet QA'd, so the registry treats it "
            f"as missing. Ask the group before using it."
        )

    @ensure_valid
    def exists(self):
        """Does the file exist? Also returns false if a model hasn't been implemented
        yet in the registry, or if the variable is flagged provisional — unQA'd data
        counts as absent, and exists() stays the non-raising probe."""
        if self._adapter.is_provisional(
            self.experiment,
            self.variable,
            self.factorial,
            self.simulation,
            self.forcing,
        ):
            return False
        try:
            pths = self.paths
        except (MissingFactorialError, NotImplementedError):
            # No such factorial for this model, or its overshoot naming isn't mapped
            # yet: either way there is nothing on disk to find. exists() is the
            # non-raising probe, so callers can sweep a request set without guarding
            # every combo; read() stays the gate that raises.
            return False
        return all(os.path.isfile(p) for p in pths)

    def zonal_mean(
        self,
        start: float | None = None,
        end: float | None = None,
    ) -> xr.DataArray:
        """Zonal mean of the variable at the file's native cadence and in native units. Land-only.
        The method returns a weighted mean across longitudes.
        Uses self.read() to open the netCDF then .mean("lon") to compute the mean over longitudes.
        NOT wrapped by `@cache_csv` since the result is 2-d.
        """
        da = self.read()

        if start is not None and end is not None:
            band = da.sel(lat=slice(start, end))
            if band.sizes.get("lat", 0) == 0:  # handle descending-lat grids
                band = da.sel(lat=slice(end, start))
            da = band

        total = self.weighted_dataarray(da).mean("lon")

        return total

    @cache_csv
    def latitudinal_sum(
        self,
        start: float | None = None,
        end: float | None = None,
    ) -> pd.Series:
        """Area-weighted total as a Pg C series at the file's native cadence
        (monthly stays monthly). With no band, sums the whole globe; pass
        (start, end) degrees to restrict to a latitude band. The unit conversion is
        delegated to the model's adapter (`to_pgc`).

        Wrapped by `@cache_csv`: the result is mirrored to a CSV under
        `const.CSV_ROOT` and reused until the source .nc is newer or overwrite is True.
        """
        da = self.read()
        if start is not None and end is not None:
            band = da.sel(lat=slice(start, end))
            if band.sizes.get("lat", 0) == 0:  # handle descending-lat grids
                band = da.sel(lat=slice(end, start))
            da = band
        total = self.weighted_dataarray(da).sum(("lat", "lon"))
        return self._adapter.to_pgc(total, self.variable)

    def __repr__(self) -> str:
        if self.factorial is None:
            return (
                f"WIEFile({self.experiment}.{self.simulation}.{self.model}."
                f"{self.forcing}.{self.variable})"
            )
        else:
            return (
                f"WIEFile({self.experiment}.{self.simulation}.{self.model}."
                f"{self.forcing}.{self.factorial}.{self.variable})"
            )
