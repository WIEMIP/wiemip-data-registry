"""LPJ-GUESS adapter."""

from __future__ import annotations

import numpy as np
import xarray as xr

from wiemip_registry import core
from wiemip_registry.const import CH4_PER_CARBON, DATA_ROOT, Factorial

MODEL = "LPJ_GUESS"
_DIR = "LPJ-GUESS"
_OUTPUT = DATA_ROOT


_DIR_SIM_TOKENS = {"ctrl": "CRTL"}
_FILE_SIM_TOKENS = {"ctrl": "control"}

_GCM_FORCED = {"cou", "rad"}

_NDEP_EXPERIMENT_TOKENS = {"bgc": "1pctCo2"}

_NO_NITROGEN_SIM_TOKENS = {
    "bgc": ("No_N_Cycle_BGC", "No_N_Cycle_BGC"),
    "ctrl": ("No_N_Cycle_Control", "No_N_Cycle_Control"),
    "cou": ("No_N_Cycle_COU", "NO_N_Cycle_COU"),
}

# Overshoot (uploaded 2026-10-05): sim -> (run-dir token, file-prefix token), each
# after `LPJ_GUESS_<forcing>_` / `LPJ-GUESS_<forcing>_`. No two runs share a grammar.
# Sims not listed here had not landed yet; they fall back to a guess.
_OVERSHOOT_RUN_TOKENS = {
    "hist": ("Overshoot_historical", "Overshoot_Historical"),
    "ctrl": ("Overshoot_control", "Control"),
    "l": ("Overshoot_low", "Overshoot_L"),
    "m": ("Overshoot_med", "Overshoot_M"),
    "hl": ("Overshoot_HL", "Overshoot_HL"),
    "hl_cf": ("Overshoot_HL_CF", "Overshoot_HL_CF"),
    # uploaded 2026-12-01
    "ml": ("Overshoot_ML", "Overshoot_ML"),
    "ml_cf": ("Overshoot_ML_CF", "Overshoot_ML_CF"),
}
_CRUJRA_FORCED_SIMULATIONS = {"hist", "hist_ctrl", "ctrl"}
_CRUJRA_TOKEN = "CRUJRA3"

# Overshoot filename slips: (run dir, variable) -> the file's full basename.
_OVERSHOOT_FILENAME_OVERRIDES = {
    # 2026-11-25 re-upload fixing the ~2.6e6-too-small hist lai; the old file is still there
    ("LPJ_GUESS_CRUJRA3_Overshoot_historical", "lai"): (
        "LPJ-GUESS_CRUJRA3_Overshoot_Historical_lai_mon_05deg_new.nc"
    ),
    ("LPJ_GUESS_CRUJRA3_Overshoot_control", "terp"): (
        "LPJ-GUESS_CRUJRA3_Control_tero_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_low", "cLitter"): (
        "LPJ-GUESS_UKESM_Overshoot_L_cLitter_yr-05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_low", "isopr"): (
        "LPJ-GUESS_UKESM_Overshoot_L_ispor_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_low", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_L_landCOverFrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "burntArea"): (
        "LPJ-GUESS_UKESM_Overshoot_M_burnetArea_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "cLitter"): (
        "LPJ-GUESS_UKESM_Overshoot_M_cLitter+yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "gpppft"): (
        "LPJ-GUESS_UKESM_Overshoot_M_gpppft_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_M_landCOverFrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_landCOverFrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL", "nLitter"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_nLitter_yr_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL", "nLitterpft"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_nLitterpft_yr_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL_CF", "cSoil"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_CF_cSoil_yr_05dg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL_CF", "isopr"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_CF_isopr_mon_05eg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL_CF", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_CF_landCverFrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL_CF", "nVegpft"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_CF_nvegpft_yr_05deg.nc"
    ),
    ("LPJ_GUESS_CRUJRA3_Overshoot_control", "fN2O"): (
        "LPJ-GUESS_CRUJRA3_Control_fn2O_yr_05deg.nc"
    ),
    ("LPJ_GUESS_CRUJRA3_Overshoot_control", "fNnetmin"): (
        "LPJ-GUESS_CRUJRA3_Control_fNNetmin_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL", "fNnetmin"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_fnNetmin_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_HL", "nbp"): (
        "LPJ-GUESS_UKESM_Overshoot_HL_fBNP_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "evapo"): (
        "LPJ-GUESS_UKESM_Overshoot_M_evap_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "fN2O"): (
        "LPJ-GUESS_UKESM_Overshoot_M_fN2O_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "fNloss"): (
        "LPJ-GUESS_UKESM_Overshoot_M_Nloss_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_med", "fNnetmin"): (
        "LPJ-GUESS_UKESM_Overshoot_M_fnNetmin_yr_05deg.nc"
    ),
    # 2026-12-01 ML / ML_CF upload
    ("LPJ_GUESS_UKESM_Overshoot_ML", "fN2O"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_fN2o_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "fNnetmin"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_fnNetmin_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "fNloss"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_fnloss_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "fNleach"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_nleach_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_landCoverfrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "npp"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_npp_mpon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML", "nVeg"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_nveg_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "evapotranspft"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_evapotranspft_mon_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "fN2OFire"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_fN20Fire_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "fNnetmin"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_fnNetmin_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "fNloss"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_fnloss_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "fNleach"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_nleach_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "landCoverFrac"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_landCoverfrac_yr_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_Overshoot_ML_CF", "nSoil"): (
        "LPJ-GUESS_UKESM_Overshoot_ML_CF_nSOil_yr_05deg.nc"
    ),
}

_OVERSHOOT_VARIABLE_TOKENS = {
    "fNleach": "Nleach",
    "fN2OFire": "fN2Ofire",
    "nbp": "fNBP",
    "nInorgSoil": "nInorg",
    "soilT": "SoilT",
}

_ONE_PCT_FILENAME_OVERRIDES = {
    ("LPJ_GUESS_Stable_BGC-NoDynVeg", "gpp"): (
        "LPJ-GUESS_Stable_1pctCO2_BGC_NoDynVeg_gpp_mon_05deg.nc"
    ),
    ("LPJ_GUESS_UKESM_1pctCO2-COU", "laipft"): "mlai_pft.nc",
}

# Hotfix, an exception to returning data unmodified (Tom, 2026-10-27): the BVOC fluxes
# are labelled kg m-2 s-1 but hold mg m-2 s-1 (overshoot hist isoprene ~6e5 Pg yr-1 as
# labelled, ~0.64 scaled; terp ~0.05). Scaled on read until LPJ-GUESS re-uploads.
_SCALE = {"isopr": 1e-6, "terp": 1e-6}
_UPLOADED_IN_KG = {"hl", "hl_cf", "ml", "ml_cf"}
_FACTORIAL_UPLOADED_IN_KG = {("noNitrogen", "terp")}
# (experiment, simulation, factorial, variable): the 2026-11-01 baseline bgc terp
_RUN_UPLOADED_IN_KG = {("1pctCO2", "bgc", "baseline", "terp")}
_CH4_SCALE = 1e-3
# nbp carries a per-hectare factor on a per-m2 number: (npp - rh - fFire) / nbp is
# 9970-10000 in all 11 runs. Scaled on read until LPJ-GUESS re-uploads.
_NBP_SCALE = 1e4
# lai was divided by the seconds in its noleap month on conversion, in every 1pctCO2
# run and in overshoot ctrl (hist reads the group's corrected _new re-upload, which is
# exactly old x seconds-in-month). Multiplying back puts every value on mlai.out's
# 0.001 grid. The other overshoot runs and every laipft file were converted correctly.
_NOLEAP_DAYS_IN_MONTH = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
# LPJ-GUESS writes CH4 as carbon, g CH4-C m-2 summed per month; x CH4_PER_CARBON is CH4 mass.


def _sim_tokens(simulation: str) -> tuple[str, str]:
    """Return the (run-dir, file-prefix) sim tokens for a simulation."""
    base, _, ndep = simulation.partition("_")
    suffix = "-ndep" if ndep else ""
    run = _DIR_SIM_TOKENS.get(base, base.upper()) + suffix
    fil = _FILE_SIM_TOKENS.get(base, base.upper()) + suffix
    return run, fil


class LPJ_GUESS(core.WIEAdapter):
    model = MODEL
    LAT, LON = "lat", "lon"
    DECODE = False
    FRACTION_TO_PERCENT = {"burntArea"}
    # a water flux in kg m-2 s-1 where the request asks for W m-2
    WRONG_UNITS = tuple(
        (experiment, variable)
        for experiment in ("1pctCO2", "overshoot")
        for variable in ("evapo", "evapotranspft")
    )
    # fNloss is the NEE column of nflux.out (negative in every run), fNup is 4-6x the
    # other models'.
    PROVISIONAL_DATA = (("overshoot", "nbp"),) + tuple(
        (experiment, variable)
        for experiment in ("1pctCO2", "overshoot")
        for variable in ("fNloss", "fNup")
    )
    # units attr is a bare kg m-2 s-1; standard_name says expressed_as_nitrogen
    FIRE_N2O_UNITS = "kg N m-2 s-1"

    def is_provisional(
        self, experiment, variable, factorial=None, simulation=None, forcing=None
    ) -> bool:
        # every variable of the noNitrogen factorial runs is provisional
        if factorial == Factorial.noNitrogen.name:
            return True
        return super().is_provisional(
            experiment, variable, factorial, simulation, forcing
        )

    # Only the bgc run uses the dir-style prefix, and only on these variables (the
    # last six arrived 2026-11-01, the block after them 2026-11-16); the ctrl
    # equivalents are spelled like every other file in their run.
    _DIR_STYLE_PREFIX = {
        "cLitter",
        "cLitterpft",
        "landCoverFrac",
        "ch4",
        "gpppft",
        "isopr",
        "laipft",
        "nLitter",
        "terp",
        "evapo",
        "fBNF",
        "fFire",
        "fN2",
        "fN2O",
        "fNleach",
        "fNloss",
        "fNnetmin",
        "fNup",
        "isoprpft",
        "mrso",
        "nbp",
        "nInorgSoil",
        "rhpft",
        "soilT",
        "terppft",
    }
    _DIR_STYLE_SIMULATIONS = {"bgc"}

    # Uploaded yearly, though the data request has them monthly.
    _ANNUAL = {
        "fBNF",
        "fFire",
        "fN2",
        "fN2O",
        "fN2OFire",
        "fNleach",
        "fNloss",
        "fNnetmin",
        "fNup",
        "isoprpft",
        "nbp",
        "terppft",
    }

    FACTORIALS = {
        Factorial.baseline.name: ("", ""),
        Factorial.noFire.name: ("-NoFire", "-Nofire"),
        Factorial.noNitrogen.name: ("No_N_Cycle", "No_N_Cycle"),
        "noDynVeg": ("-NoDynVeg", "-NoDynVeg"),
    }

    _FILENAME_OVERRIDES = {
        ("bgc", "baseline", "landCoverFrac"): "fpc_pft_ann_05deg",
        ("ctrl", "baseline", "landCoverFrac"): "landCOverFrac_yr_05deg",
        ("ctrl", "baseline", "nLitter"): "nLiter_yr_05deg",
        ("bgc_ndep", "baseline", "gpp"): "gpp_mon_05eg",
        ("bgc_ndep", "baseline", "cLitterpft"): "cLitterpft-yr_05deg",
        ("bgc_ndep", "baseline", "nLitterpft"): "nLitterpft_mon_05deg",
        ("bgc_ndep", "baseline", "nVegpft"): "nVegpgt_yr_05deg",
        ("bgc_ndep", "baseline", "rh"): "rh_05deg",
        ("cou_ndep", "baseline", "gpppft"): "gpppfr_mon_05deg",
        ("cou_ndep", "baseline", "nVegpft"): "nVegpft_05deg",
        ("bgc", "noFire", "mrro"): "mrro_mon_yr_05deg",
        ("cou", "noFire", "cLitterpft"): "clitterpft_yr_05deg",
        ("cou", "noFire", "laipft"): "laipft_yr_05deg",
        ("ctrl", "noFire", "evapotranspft"): "evapotranspft_mon_yr_05deg",
        ("ctrl", "noNitrogen", "landCoverFrac"): "LandCoverFrac_yr_05deg",
        ("ctrl", "noNitrogen", "nLitter"): "nLiitter_yr_05deg",
        ("cou", "noNitrogen", "npp"): "npp_mom_05deg",
        ("bgc", "noDynVeg", "landCoverFrac"): "landCOverFrac_yr_05deg",
        ("cou", "noDynVeg", "landCoverFrac"): "landCOverFrac_yr_05deg",
        ("ctrl", "noDynVeg", "landCoverFrac"): "landCOverFrac_yr_05deg",
        ("bgc", "baseline", "fN2O"): "fN20_yr_05deg",
        ("cou", "baseline", "fN2O"): "fN20_yr_05deg",
        ("cou", "baseline", "fN2OFire"): "fN20Fire_yr_05deg",
        ("bgc", "baseline", "fNnetmin"): "fNetmin_yr_05deg",
        ("cou", "baseline", "fNnetmin"): "fNetmin_yr_05deg",
        ("bgc", "baseline", "soilT"): "SoilT_mon_05deg",
        ("cou", "baseline", "soilT"): "SoilT_mon_05deg",
        ("ctrl", "baseline", "fN2O"): "fN20_yr_05deg",
        ("ctrl", "baseline", "fNnetmin"): "fNetmin_yr_05deg",
        ("ctrl", "baseline", "soilT"): "SoilT_yr_05deg",
    }

    _RUN_OVERRIDES = {
        ("ctrl", "baseline"): (
            "LPJ_GUESS_stable_1pctCO2-CTRL",
            "LPJ-GUESS_stable_1pctco2_control",
        ),
        ("ctrl", "noFire"): (
            "LPJ_GUESS_Stable_1pctCO2_Control-Nofire",
            "LPJ-GUESS_Stable_1pctCO2_Control_Nofire",
        ),
        ("ctrl", "noDynVeg"): (
            "LPJ_GUESS_Stable_1pctCO2_Control-NoDynVeg",
            "LPJ-GUESS_Stable_1pctCO2_Control_NoDynVeg",
        ),
    }

    _FIELD_NAMES = {
        "ch4": "mch4",
        "wetCH4": "mch4",
        "nInorgSoil": "nInorganicSoil",
        "fNleach": "fNloss",
        "fNup": "nuptake",
        "soilT": "SoilT",
    }

    _PFT_STEMS = {
        "cVegpft": "cmass",
        "cLitterpft": "clitter",
        "nVegpft": "nmass",
        "nLitterpft": "nlitter",
        "landCoverFrac": "fpc",
        "gpppft": "mgpp",
        "laipft": "mlai",
        "evapotranspft": "maet",
        "rhpft": "mrh",
        "isoprpft": "isopr",
        "terppft": "terp",
    }

    def land_carbon_variables(self) -> list[str]:
        return ["cLitter", "cSoil", "cVeg"]

    def one_pct_path(self, simulation, forcing, factorial, variable) -> str:
        if variable == "wetCH4":
            variable = "ch4"
        elif variable == "ch4":
            raise core.MissingVariableError("no ch4 file for 1pctCO2")
        base, _, ndep = simulation.partition("_")
        run_sim, file_sim = _sim_tokens(simulation)
        run_factorial, file_factorial = self.FACTORIALS[factorial]
        gcm = forcing.upper() if base in _GCM_FORCED else forcing
        if (simulation, factorial) in self._RUN_OVERRIDES:
            run, prefix = self._RUN_OVERRIDES[(simulation, factorial)]
        elif factorial == Factorial.noNitrogen.name:
            unlisted = f"{run_factorial}_{simulation.upper()}"
            run_token, file_token = _NO_NITROGEN_SIM_TOKENS.get(
                simulation, (unlisted, unlisted)
            )
            run_gcm = "Stable" if gcm == "stable" else gcm
            run = f"{MODEL}_{run_gcm}_1pctCO2-{run_token}"
            prefix = f"{_DIR}_{gcm}_1pctco2_{file_token}"
        elif factorial != Factorial.baseline.name:
            gcm = "Stable" if gcm == "stable" else gcm
            run = f"{MODEL}_{gcm}_{run_sim}{run_factorial}"
            prefix = f"{_DIR}_{gcm}_1pctCO2_{file_sim}{file_factorial}"
        elif ndep:
            run = f"{MODEL}_{gcm}_{run_sim}"
            experiment = _NDEP_EXPERIMENT_TOKENS.get(base, "1pctCO2")
            prefix = f"{_DIR}_{gcm}_{experiment}_{file_sim}"
        elif base in _GCM_FORCED:
            run = f"{MODEL}_{gcm}_1pctCO2-{run_sim}"
            prefix = f"{_DIR}_{gcm}_1pctCO2_{file_sim}"
        else:
            run = f"{_DIR}_{forcing}_1pctCO2-{run_sim}"
            dir_style = (
                base in self._DIR_STYLE_SIMULATIONS
                and variable in self._DIR_STYLE_PREFIX
            )
            prefix = run if dir_style else f"{_DIR}_{forcing}_1pctco2_{file_sim}"
        annual = core.is_annual(variable) or variable in self._ANNUAL
        cadence = "yr" if annual else "mon"
        name = self._FILENAME_OVERRIDES.get(
            (simulation, factorial, variable), f"{variable}_{cadence}_05deg"
        )
        fname = _ONE_PCT_FILENAME_OVERRIDES.get((run, variable), f"{prefix}_{name}.nc")
        return str(_OUTPUT / "1pctCO2" / "output" / _DIR / run / fname)

    def overshoot_path(self, simulation, forcing, variable, factorial=None) -> str:
        if simulation in _CRUJRA_FORCED_SIMULATIONS:
            gcm = _CRUJRA_TOKEN
        else:
            gcm = forcing.upper()
        run_token, file_token = _OVERSHOOT_RUN_TOKENS.get(
            simulation, (f"Overshoot_{simulation}", f"Overshoot_{simulation.upper()}")
        )
        run = f"{MODEL}_{gcm}_{run_token}"
        annual = core.is_annual(variable) or variable in self._ANNUAL
        cadence = "yr" if annual else "mon"
        if variable == "wetCH4":
            variable = "ch4"
        elif variable == "ch4":
            raise core.MissingVariableError("no ch4 file for overshoot")
        token = _OVERSHOOT_VARIABLE_TOKENS.get(variable, variable)
        fname = _OVERSHOOT_FILENAME_OVERRIDES.get(
            (run, variable), f"{_DIR}_{gcm}_{file_token}_{token}_{cadence}_05deg.nc"
        )
        return str(_OUTPUT / "overshoot" / "output" / _DIR / run / fname)

    def _time(self, ds: xr.Dataset):
        tu = ds["time"].attrs.get("units", "")
        tv = np.asarray(ds["time"].values).astype("int64")
        base = core.cf_reference_month(tu)
        if "months since" in tu:
            return base + tv.astype("timedelta64[M]")
        return base + (tv * 12).astype("timedelta64[M]")

    def _stack_pfts(self, ds: xr.Dataset, variable: str) -> xr.DataArray:
        stem = self._PFT_STEMS[variable]
        names = [n for n in ds.data_vars if n.startswith(f"{stem}_")]
        if not names:
            raise core.MissingVariableError(
                f"{variable}: no '{stem}_*' fields in {ds.encoding.get('source', '?')}"
            )
        da = xr.concat([ds[n] for n in names], dim="pft")
        da = da.assign_coords(pft=[n[len(stem) + 1 :] for n in names])
        da.name = variable
        da.attrs = {"units": ds[names[0]].attrs.get("units", "")}
        return da

    def read(
        self, experiment, simulation, forcing, factorial, variable
    ) -> xr.DataArray:
        ds = xr.open_dataset(
            self.path(experiment, simulation, forcing, factorial, variable),
            decode_times=self.DECODE,
        )
        da = (
            self._stack_pfts(ds, variable)
            if variable in self._PFT_STEMS
            else ds[self._FIELD_NAMES.get(variable, variable)]
        )
        file_units = da.attrs.get("units", "")
        da = core.mask_fill(da)
        uploaded_in_kg = (
            simulation in _UPLOADED_IN_KG
            or (factorial, variable) in _FACTORIAL_UPLOADED_IN_KG
            or (experiment, simulation, factorial, variable) in _RUN_UPLOADED_IN_KG
        )
        if variable in _SCALE and not uploaded_in_kg:
            da = da * _SCALE[variable]
        if variable in ("ch4", "wetCH4"):
            da = da * _CH4_SCALE * CH4_PER_CARBON
            # the files say a bare kg m-2 s-1; the returned values are kg of CH4
            if file_units == "kg m-2 s-1":
                file_units = "kg CH4 m-2 s-1"
        if variable == "nbp":
            da = da * _NBP_SCALE
        lai_divided_by_seconds = experiment == "1pctCO2" or (
            experiment == "overshoot" and simulation == "ctrl"
        )
        if variable == "lai" and lai_divided_by_seconds:
            # noleap month of each step; datetime64 [M] counts months from 1970-01
            month_of_year = self._time(ds).astype("datetime64[M]").astype(int) % 12
            seconds_in_month = _NOLEAP_DAYS_IN_MONTH[month_of_year] * 86400.0
            da = da * xr.DataArray(
                seconds_in_month, dims="time", coords={"time": da["time"]}
            )
        da.attrs["units"] = file_units
        return core.standardize(da, self.LAT, self.LON, self._time(ds))

    def _compute_weights(self) -> xr.DataArray:
        ref = xr.open_dataset(
            self.path("1pctCO2", "bgc", "stable", "baseline", "cVeg"),
            decode_times=self.DECODE,
        )
        cell = core.spherical_area(ref, self.LAT, self.LON)
        ref.close()
        return cell
