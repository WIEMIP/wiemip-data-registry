import importlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import xarray as xr

import wiemip_registry as wr


class ScientificUnits(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for model in ("CLASSIC", "JULES", "JSBACH"):
            module = importlib.import_module(f"wiemip_registry.{model}.convert")
            patched = patch.object(module, "_OUTPUT", self.root)
            patched.start()
            self.addCleanup(patched.stop)

    def field(self, model, variable, value, units, *, pft=False, factorial="baseline"):
        field = wr.retrieve_one_pct_variable(model, "ukesm", "cou", factorial, variable)
        adapter = wr.adapters[model]
        coords = {
            "time": [np.datetime64("1850-07-01", "us")],
            adapter.LAT: [0.0],
            adapter.LON: [0.0],
        }
        if pft:
            coords["pft"] = [1]
        da = xr.DataArray(
            np.full((1,) * len(coords), value),
            coords=coords,
            dims=list(coords),
            attrs={"units": units},
            name={"landCoverFrac": "pftfrac", "fN2OFire": "fN2oFire"}.get(
                variable, variable
            ),
        )
        path = Path(field.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        da.to_netcdf(path)
        return field

    def test_cover_and_pft_total(self):
        cover = self.field("JULES", "landCoverFrac", 0.25, "1", pft=True)
        self.assertEqual(cover.read().item(), 25)
        self.assertEqual(cover.units, "%")
        flux = self.field("JULES", "gpppft", 2.0, "kg C m-2 s-1", pft=True)
        area = xr.DataArray([[100]], coords={"lat": [0.0], "lon": [0.0]})
        with patch.object(wr.adapters["JULES"], "_weights_cache", area):
            self.assertEqual(flux.weighted_dataarray().sum().item(), 50)

    def test_small_percent_and_unknown_cover_units(self):
        cover = self.field("JULES", "landCoverFrac", 0.25, "%", pft=True)
        self.assertEqual(cover.read().item(), 0.25)
        unknown = self.field("JULES", "landCoverFrac", 0.25, "", factorial="noFire")
        with self.assertRaisesRegex(ValueError, "landCoverFrac"):
            unknown.read()

    def test_jules_annual_rate_agrees_with_per_second_run(self):
        annual = self.field("JULES", "npp", 2.0, "kg C m-2 yr-1")
        second = self.field(
            "JULES", "npp", 2.0 / wr.const.SPY, "kg C m-2 s-1", factorial="noFire"
        )
        a, b = annual.read(), second.read()
        xr.testing.assert_identical(a, b)
        self.assertEqual(a.attrs["units"], "kg C m-2 s-1")
        area = xr.DataArray([[wr.const.PG]], coords={"lat": [0.0], "lon": [0.0]})
        with (
            patch.object(wr.adapters["JULES"], "_weights_cache", area),
            patch.object(wr.const, "DATA_ROOT", self.root),
            patch.object(wr.const, "CSV_ROOT", self.root / "csv"),
        ):
            self.assertAlmostEqual(annual.latitudinal_sum().iloc[0], 2)

    def test_jsbach_wetland_percent(self):
        field = self.field("JSBACH", "wetfrac", 0.02064225, "1")
        self.assertEqual(field.units, "%")
        self.assertAlmostEqual(field.read().item(), 2.064225)

    def test_classic_fire_nitrogen_and_gas(self):
        field = self.field("CLASSIC", "fN2OFire", 44.013e-9, "kg N2O m-2 s-1")
        self.assertEqual(field.units, "kg N m-2 s-1")
        self.assertAlmostEqual(field.read().item() * 1e9, 28.014)
        gas = wr.fire_emission(
            "CLASSIC",
            "cou",
            "N2O",
            forcing="ukesm",
            method="model",
            experiment="1pctCO2",
        )
        self.assertEqual(gas.attrs["units"], "kg N2O m-2 s-1")
        self.assertAlmostEqual(gas.item() * 1e9, 44.013)
        elemental = self.field(
            "CLASSIC", "fN2OFire", 28.014e-9, "kg N m-2 s-1", factorial="noFire"
        )
        self.assertAlmostEqual(elemental.read().item() * 1e9, 28.014)

    def test_overshoot_selection(self):
        for model in ("CoLM", "LPJ_EOSIM", "CLM"):
            with self.subTest(model=model):
                args = (model, "ukesm", "hl", "cVeg")
                self.assertEqual(
                    wr.retrieve_overshoot_variable(*args).path,
                    wr.retrieve_overshoot_variable(*args, "baseline").path,
                )
                with self.assertRaises(wr.core.MissingFactorialError):
                    wr.retrieve_overshoot_variable(*args, "noFire")
        for model, factorial in (
            ("JULES", "noFire"),
            ("JSBACH", "noDynVeg_noWetlands_noPermafrost"),
        ):
            baseline = wr.retrieve_overshoot_variable(model, "ukesm", "hl", "cVeg")
            member = wr.retrieve_overshoot_variable(
                model, "ukesm", "hl", "cVeg", factorial
            )
            self.assertNotEqual(member.path, baseline.path)
