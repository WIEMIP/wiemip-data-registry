# WIEMIP data changelog

Breaking changes to the WIEMIP data as `wiemip_registry` returns them: area weights, land carbon
definitions, baseline runs, and units or variable definitions. Newest first. Single-variable fixes,
provisional flags and label changes are in the git history, not here.

<!--
For agents editing this file. It is public: a push to main that changes it publishes
wiemip.github.io/changelog/ and the JupyterHub notice (.github/workflows/publish-changelog.yml).

- Add a row only for a breaking change: one that makes users re-run an analysis because area
  weights, a land carbon definition, a baseline run, or units/definitions changed. Put everything
  else (one-variable fixes, provisional flags, labels, caches, internals) in the commit message.
- Format: MM-DD, Model, Change, Effect; one line per row, newest first, under that month's
  "Month YYYY" heading. The notice is parsed from the first 10 rows.
- The notice shows Model and the Change text up to the first " (" or ";". Make that part stand
  alone in under ~10 words; put before → after numbers in Effect.
- Write for modelling groups: what changed in the data. Leave out commit hashes, job ids, paths
  and names of people.
- A change to the first 10 rows shows the notice again to every hub user, so push related rows
  together.
-->

---

## December 2026

| Date | Model | Change | Effect |
|---|---|---|---|
| 12-22 | BiomeE | Land carbon drops `cCwd` | now cLitter + cVeg + cSoil |
| 12-22 | LPJmL6 | Area weights: new `terr_area.nc` from the group (terrestrial area including lakes), replacing `land_area` | area 132.04 → 134.53 Mkm2 (+1.9%); 1pctCO2 stable bgc 1850: cVeg 800 → 813, cSoil 2,832 → 2,899, cLitter 374 → 383 Pg C |
| 12-17 | ORCHIDEE | Area weights: new global land fraction file `contfrac.nc` from the group, both experiments; excludes lakes | land carbon, first year: 1pctCO2 2,696 → 2,544 Pg C, overshoot hist 2,967 → 2,619 |
| 12-17 | LPX-Bern | Land fraction applied to the variables stored per m2 of land (`pr`, `mrsoLayer`, `tas`, `soilT`, `wtd`, `snowDepth`), both experiments | 1pctCO2 bgc, first year: global pr −6.8%, mrsoLayer −6.4%, mean tas 286.05 → 286.44 K |
| 12-17 | CLM-FATES | Area weights: new `FATES_area.nc` × `FATES_landfrac.nc` from the group, replacing full cell area, both experiments | area 152.0 → 135.0 Mkm2; 1pctCO2 stable ctrl land carbon 2,863 → 2,559 Pg C |
| 12-10 | ELM, CoLM | `lwnet` is now positive upward, as in CLM and CLM-FATES | sign flip |
| 12-08 | BEPS | CH₄ split redefined: `wetCH4` gains the positive part of `fch4soil`; `fch4soil` keeps only the negative part (uptake) | UKESM cou baseline, first decade: wetCH4 13.1 → 69.7, fch4soil 49.5 → −7.1 Tg/yr; the sum is unchanged |
| 12-08 | CoLM | Land carbon adds `cProduct` | now cLitter + cVeg + cSoil + cProduct |
| 12-07 | CLM | Land carbon adds `cCwd` | now cVeg + cSoil + cCwd |
| 12-07 | ELM | Land carbon redefined | now cLitter + cVeg + cSoil + cCwd |
| 12-07 | CLASSIC, ELM, CLM, EDv3, JSBACH, JULES, ORCHIDEE | `sftlf` returned in % | ×100 |
| 12-07 | CLASSIC, BEPS | `fFire` carbon basis set per experiment: CO2-C for CLASSIC and BEPS 1pctCO2, total C for BEPS overshoot | `fFire` unchanged; NEIVA fire gases (`fCH4Fire_neiva`, `fN2OFire_neiva`, `fCO2Fire_neiva`) +15 to +20% for CLASSIC 1pctCO2, −13 to −17% for BEPS overshoot |
| 12-02 | JSBACH | Area weights: full cell area, no `sftlf` | per the group's README |
| 12-02 | CLM-FATES | Land carbon redefined with 5 pools | now cLitter + cVeg + cSoil + cCwd + cOther |
| 12-01 | All | `landCoverFrac` returned in % | ×100 where uploaded as a fraction |
| 12-01 | JSBACH, JULES, CLASSIC | JSBACH `wetfrac` in %; JULES per-year fluxes returned per second; CLASSIC `fN2OFire` in kg N | CLASSIC `fN2OFire` ÷1.571 |
| 12-01 | JULES | Fire setting is P0317 in both experiments; old fire versions (e.g. Fire0304) deleted | baseline run changed |

---

## November 2026

| Date | Model | Change | Effect |
|---|---|---|---|
| 11-23 | LPJ-EOSIM, CLM, CLM-FATES, BEPS | BVOCs (`isopr`, `terp`, `acetone`, `methanol`) returned in kg C | unit basis changed |
| 11-19 | JSBACH | 1pctCO2 baseline is now `dynVeg_wetlands_permafrost`; it was the fixed-vegetation run | baseline run changed |
| 11-18 | CARDAMOM-JPL | Land carbon adds `cSoilAbove1m` | now cVeg + cLitter + cCwd + cSoilAbove1m |
| 11-13 | CLASSIC | Area weights for per-PFT variables | per-PFT values are per m2 of PFT |
| 11-13 | JSBACH | Land carbon adds `cSoilFrozen`, for the runs that have it (baseline) | now cLitter + cVeg + cSoil + cSoilFrozen |
| 11-09 | BiomeE, CLM, CoLM, EDv3, ELM, JSBACH, JULES, LPJ-EOSIM, LPJ-GUESS, LPJmL6, LPX-Bern, VISIT-UT | `burntArea` returned in %; ELM also × 1800 | ×100 |
| 11-02 | ORCHIDEE | Soil carbon comes from the vertically resolved `deepC`; baseline is now the deepsoc runs | baseline run and land carbon changed |
