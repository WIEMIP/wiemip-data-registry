# WIEMIP registry changelog

Changes to `wiemip_registry` that move numbers, the decisions behind them, and per-model notes.
Newest first. 

---

## 2026-12-22 — LPJmL6 weighted by terrestrial area including lakes

| Commit | Change | Effect |
|---|---|---|
| — | LPJmL6 weights: `land_area` (1850 slice, no lakes) → `terr_area.nc` (static, from the group 12-22), which their README integrates with | area 132.04 → 134.53 Mkm2 (+1.9%), same 67,420 cells; stable bgc 1850: cVeg 800.2 → 812.5, cSoil 2,832.0 → 2,898.9, cLitter 373.8 → 382.8 Pg C, equal to the README; bands not yet recomputed |

---

## 2026-12-18 — fixed-field CSV cache, ELM and BEPS soil layers

| Commit | Change | Effect |
|---|---|---|
| — | `latitudinal_sum()` CSV cache: a fixed field (`sftlf`, `landCoverFrac`) gets its own CSV name. CLM reads both from the cVeg file, so once cVeg was cached, `sftlf` was served the cVeg series | CLM stable bgc `sftlf` no longer returns 606.44 Pg C; it raises as it always did on a cold cache |
| — | ELM `SoilRH` and BEPS `soilTemp` added to `LAYERED_VARIABLES` | returned on the `soil` axis in m (ELM 15 levels to 35.18 m, BEPS 20 to 39.41 m); values unchanged, identical to `soilRh` and `soilT` |

---

## 2026-12-17 — ORCHIDEE weighted by the global land fraction

| Commit | Change | Effect |
|---|---|---|
| — | ORCHIDEE weights: `Areas` × `CONTFRAC` north of 30.5°N and full cell area elsewhere → spherical cell area × `contfrac.nc` everywhere (from the group, uploaded 12-17 to `overshoot/output/ORCHIDEE-MICT-CALIPSO/`), both experiments. `sftlf` reads the same file. It comes from the overshoot forcing and excludes lakes; its cells are exactly the overshoot ones, while 1pctCO2 has 2,786 fewer, mostly coastal, and its old `CONTFRAC` counted lakes as land | land carbon, first year: 1pct 2,696 → 2,544 Pg C, overshoot hist 2,967 → 2,619; 1pct bgc change +1,429 → +1,355; bands recomputed 12-17 (validation pin `3ef9d9c`) |

---

## 2026-12-17 — overshoot fire and wetland runs flagged provisional

| Commit | Change | Effect |
|---|---|---|
| — | VISIT-UT `ch4`, `wetCH4`, `wetfrac` also flagged for ml_ctap and ctrl, all three GCMs. Only ml was re-uploaded (11-30); these two are still the July files on the larger wetland extent (1.86% against 1.33% in hist). The flags on every scenario now also hold under `factorial="baseline"`, which used to read the data (closes A7) | 2004–2023 wetCH4: ml_ctap 210, hist 155, ml 156 Tg/yr. `read()` raises `ProvisionalDataError` |
| — | CLM-FATES fire variables flagged for overshoot ctrl: it burns ~2x hist from 1850. Open with the group | 1850–1869 fFire: ctrl 2.43, hist 1.67 Pg C/yr. `read()` raises `ProvisionalDataError` |
| — | BEPS fire variables, `nbp` and `nbppft` flagged for every overshoot run: hist burns ~2x hist_ctrl and the futures, and nbp carries the difference. Open with the group | 2004–2023 fFire: hist 1.11, hist_ctrl 0.54 Pg C/yr. `read()` raises `ProvisionalDataError` |

---

## 2026-12-17 — LPX-Bern land fraction on its per-land variables

| Commit | Change | Effect |
|---|---|---|
| — | LPX-Bern `pr`, `mrsoLayer`, `tas`, `soilT`, `wtd`, `snowDepth` weighted by `gridcell_area.nc` × `gridcell_land_fraction.nc`, both experiments: the group's README (3.3) stores these per m2 of land. Every other variable is per m2 of grid cell and keeps the full cell area | 1pct bgc, first year: global sum pr −6.8%, mrsoLayer −6.4%; global mean tas 286.05 → 286.44 K, snowDepth 0.092 → 0.030 m; bands recomputed 12-17 (validation pin `3ef9d9c`) |

---

## 2026-12-17 — CLM-FATES weighted by land fraction

| Commit | Change | Effect |
|---|---|---|
| — | CLM-FATES weights: full spherical cell area → `FATES_area.nc` × `FATES_landfrac.nc` (uploaded 12-17 to `1pctCO2/output/CLM-FATES/`), both experiments. The uploads are means over the land in the cell | area under data 152.0 → 135.0 Mkm2; stable ctrl land carbon 2,863 → 2,559 Pg C, bgc change to year 140 +1,388 → +1,219; bands not yet recomputed |
| — | CLM-FATES `fFireCveg` flagged provisional, both experiments: uploaded values are ~1e5 smaller than fFire, and × 86,400 they exceed it in 1pctCO2 (stable bgc 4.5 against 3.5 Pg C/yr). Open with the group | `read()` raises `ProvisionalDataError` |

---

## 2026-12-16 — BEPS lwnet positive upward, burnt area monthly total, CLM soilRh per m3

| Commit | Change | Effect |
|---|---|---|
| — | BEPS lwnet negated: positive upward, as every other model since 12-10 | stable bgc global mean −61 → +61 W m-2; bands not yet recomputed |
| — | BEPS burntArea, burntareaTotal × days in month (noleap), both experiments; the `WRONG_UNITS` flag of `80f59f7` is dropped: the BEPS model code confirms the upload is the monthly mean of the daily burnt %. Drop the scaling if BEPS re-uploads monthly totals | 1pctCO2 bgc baseline 0.08 → 2.53 Mkm2/yr, overshoot hist 0.16 → 4.75; bands not yet recomputed |
| — | CLM noNitrogen `cVeg`, `cSoil`, `cCwd` flagged provisional: the configuration is untuned (stable bgc cSoil 21,202 Pg C in 1850, `flat` 2,980) | `land_carbon_stock()` raises `ProvisionalDataError` for CLM noNitrogen |
| — | CLM `soilRh` units label → kg C m-3 s-1, as `cPoolVr`: layers × thickness sum to 1.000× rh, the bare layer sum to 22× | label only |

---

## 2026-12-15 — units attribute matches the returned values

No value changes. The finalized-file bake will refuse a variable whose label is not the request's.

| Commit | Change | Effect |
|---|---|---|
| — | BVOC of BEPS, LPJ-EOSIM, CLM, CLM-FATES labelled `kg C m-2 s-1`, the basis `read()` already converts to | label only |
| — | LPJ-GUESS ch4, wetCH4 labelled `kg CH4 m-2 s-1` | label only |
| — | New adapter table `UNITS`, for uploads that declare no units or the wrong ones: lai (BiomeE, CARDAMOM-JPL, CLM, DVM-DOS-TEM, EDv3, TEM) and laipft (BiomeE, DVM-DOS-TEM, EDv3, LPJmL6) `1`; VISIT-UT cLeaf, cRoot, cWood `kg C m-2`, uploaded as a flux; CLM-FATES albedo `1`, uploaded as % over values of 0.26 | label only |
| — | JULES wetCH4 labelled `kg CH4 m-2 s-1`: 32 of the 48 1pctCO2 files declare no units, every other run's file declares these | label only |
| — | LPJ-GUESS evapo, evapotranspft flagged `WRONG_UNITS`: kg m-2 s-1 where the request asks for W m-2 | not readable |

---

## 2026-12-14 — BiomeE overshoot futures readable

| Commit | Change | Effect |
|---|---|---|
| — | BiomeE overshoot hist_ctrl time axis: stamped "days since 2024-01-01" like hist, shifted back 174 years | 2024-2203 → 1850-2029 |
| — | BiomeE overshoot l, hl, hl_ctap, m and hist_ctrl no longer provisional (supersedes `5ba83da`): BiomeE re-uploaded all five runs on 2026-12-14 | readable; hist unchanged |

---

## 2026-12-14 — LPJ-GUESS noNitrogen provisional

| Commit | Change | Effect |
|---|---|---|
| — | Provisional: LPJ-GUESS noNitrogen factorial, every variable and run | not readable; baseline, noFire and noDynVeg unchanged |

---

## 2026-12-11 — ELM burnt area confirmed

| Commit | Change | Effect |
|---|---|---|
| — | ELM burntArea and burntareaTotal no longer provisional: the ELM group confirmed the × 1800 (ELM's timestep is 30 min). Values are unchanged, the × 1800 was already applied on read | 1pctCO2 burntArea and burntareaTotal readable again; cells still reach 496% a month |

---

## 2026-12-10 — baked-file audit decisions

Uncommitted on `main`. Decisions are Tom's, from `wiemip-validation/docs/baked-audit-2026-12-10.md`. Nothing recomputed yet.

| Commit | Change | Effect |
|---|---|---|
| — | New adapter flag `WRONG_UNITS`: values not in the units the upload declares; `read()` refuses it like provisional data | DLEM mrso (both experiments) no longer readable |
| — | DLEM evapo × 2.501e6: uploaded in kg m-2 s-1, returned in W m-2 | 1pctCO2 stable bgc 1850 global mean 25.2 W m-2 |
| — | LPJmL6 nVeg ÷ 1000: g N m-2 labelled kg, all six runs | stable bgc 1850: 2,834 → 2.83 Pg N (cVeg 800 Pg C) |
| — | ELM and CoLM lwnet negated: positive upward, as CLM and CLM-FATES | stable bgc 1850 global mean: ELM +75.7, CoLM +71.8 W m-2 (CLM +68.9) |
| — | LPJ-GUESS nbp × 1e4 on read until the group re-uploads; overshoot nbp stays provisional | stable bgc 1850: 4.98 Pg C/yr, against npp − rh − fFire = 4.96 |
| — | LPJ-GUESS lai × seconds in its noleap month, every 1pctCO2 run and overshoot ctrl: the group's converter divided LAI by month length. Overshoot hist already reads their corrected `_new` file; the future runs and every laipft file were right | stable bgc 1850 global mean 6.6e-7 → 1.73 m2 m-2; overshoot ctrl 1850 1.66 (hist 1.67); every value back on `mlai.out`'s 0.001 grid |
| — | ORCHIDEE cSoilpft, rhpft in `PER_PFT_AREA` (per m2 of PFT) | closure against cSoil and rh not yet read (Hellgate job 3965928); per-PFT weights now take a landCoverFrac on the variable's own timesteps (ORCHIDEE's is monthly) |
| — | Provisional: BiomeE fN2O (all gaseous N loss), LPJ-GUESS fNloss (NEE column) and fNup (4–6× the other models), both experiments; ELM and LPJmL6 1pctCO2 burntArea | not readable |
| — | Provisional: CLM fNup, both experiments. The upload is `SMINN_TO_PLANT`, the soil mineral N offered to plants each timestep: nInorgSoil / fNup = 1800.0 s (the timestep) in every cell of hh_ukesm_bgc, about 7,700× net mineralisation. No scale recovers uptake | not readable |
| — | Provisional: LPJmL6 cVegpft, cLeafpft, cRootpft, cWoodpft, nVegpft, npppft (per m2 of PFT on 46 PFTs; landCoverFrac has 14 classes, so `PER_PFT_AREA` cannot weight them); JULES 1pctCO2 qle (all 48 uploads are 458,507 bytes; the three read hold no finite value) | not readable |
| — | New adapter switch `MASK_ZERO_WEIGHT_CELLS`, on for DLEM and CLM: `read()` masks the cells the model's weights exclude, where both upload 0 instead of a fill. Fixed fields (landCoverFrac, sftlf) are left alone | stable bgc cVeg and gpp: global sums and means bit-identical; DLEM first-year NaN cells 0 → 2,308,860, CLM cVeg 0 → 455,892 |

---

## 2026-12-08 — land carbon confirmations, BEPS CH₄ split

On `main`. Validation bands and finalized BEPS methane not yet recomputed.

| Commit | Change | Effect |
|---|---|---|
| `fcedb37` | BEPS CH₄ re-split: wetCH4 = wetCH4 + pos(fch4soil), fch4soil = neg(fch4soil) | UKESM cou baseline, first decade: wetCH4 13.1 → 69.7, fch4soil 49.5 → −7.1 Tg/yr; wetCH4 + fch4soil unchanged |
| `fcedb37` | CLM land carbon: docstring notes why cCwd is included | none (cCwd added in `ac8c4d4`) |
| `9484629` | CoLM land carbon adds cProduct (confirmed with Qian, 12-08) | closure not yet recomputed |
| `9484629` | ELM land carbon (cLitter + cVeg + cSoil + cCwd) confirmed with Qing Zhu (12-06) | none |

- BEPS figures: `figures/beps_ch4_split_2026-12-08/` (`plotting_scripts/plot_beps_ch4_split.py`); Hellgate run dir `wiemip_validation/code/beps_ch4_split_20261208/`.
- A negative BEPS wetCH4 stays in wetCH4 (unlike CLM). The `fch4tempwetEmp` option was not used: only 15 of 27 runs have it.

---

## 2026-12-07 — audit fixes

All on `main`, deployed to the hub (the deploy clears the hub CSV cache).

| Commit | Change | Effect |
|---|---|---|
| `fb965cb` | BiomeE land carbon: cOther dropped (already inside cVeg) | closure +2.5% → −1.5% |
| `0880ea6` | ELM land carbon: cOther dropped again (already inside cVeg) | closure back to −9.9% |
| `ac8c4d4` | Land carbon: CLM adds cCwd; BiomeE adds cCwd and cOther | closure CLM −18.0% → −0.2%; BiomeE −10.0% → +2.5% |
| `5ba83da` | BiomeE overshoot futures (l, hl, hl_ctap, m) flagged provisional | `read()` raises `ProvisionalDataError`; hist still readable |
| `870025f` | CLM `burntareapeatTotal` returned in % | ×100, matches `burntArea` |
| `5b521fb` / `1e19743` | `sftlf` returned in % for CLASSIC, ELM, CLM, EDv3, JSBACH, JULES, ORCHIDEE | ×100 |
| `5b521fb` / `1e19743` | CLM-FATES `firemortalityTotal` returned as 0–1 fraction | ÷100 |
| `5b521fb` / `1e19743` | CLM `cPoolVr` units label → kg C m-3 (values were already volumetric) | label only |
| `ddc7241` | CLM-FATES `cOther` read from the monthly upload, averaged to annual | stale hand-made annual files deleted |
| `4320095` | fFire basis per model and experiment: CLASSIC 1pctCO2 = CO2-C; BEPS 1pctCO2 = CO2-C; BEPS overshoot = total C | NEIVA gases, see below |
| `486dc3d` | ORCHIDEE unit conversion moved into `read()`; unknown flux units raise | no current file affected |
| `956e66a` | ELM land carbon = cVeg + cSoil + cLitter + cCwd | closure vs cumulative nbp −25% → −7.6% (−9.9% on the bands) |
| `f3962f9` | CoLM `burntArea` ÷12 (annual burned fraction → mean monthly fraction) | was 6.0× ensemble median, now 0.5× |
| `68ce6b2` | Fire N₂O mass basis set by hand per adapter (`FIRE_N2O_UNITS`) | LPJ-GUESS and BEPS own fire N₂O ×1.571 (were 36% low) |

### NEIVA fire gases (fCH4Fire_neiva, fN2OFire_neiva, fCO2Fire_neiva)

The basis change scales all three gases by the NEIVA ratio CO2-C basis / total-C basis for each fire type. fFire itself is unchanged.

| Fire type | CH₄, CO₂ factor | N₂O factor | CLASSIC 1pctCO2 (× factor) | BEPS overshoot (÷ factor) |
|---|---|---|---|---|
| savanna | 1.152 | 1.150 | +15% | −13% |
| boreal forest | 1.169 | 1.169 | +17% | −14% |
| tropical forest | 1.158 | 1.199 | +16% (N₂O +20%) | −14% (N₂O −17%) |
| temperate forest | 1.198 | 1.199 | +20% | −17% |
| crop residue (CLASSIC only) | 1.153 | 1.150 | +15% | — |

- BEPS 1pctCO2 is unchanged: it has been CO2-C since `8b7b953` (11-24).
- Peat (×1.39) does not apply to CLASSIC or BEPS: neither mapping has a peat PFT (BEPS uses the latitude method). Peat enters only for LPX-Bern, LPJ-GUESS and LPJmL6, through their peat PFTs; burnt-area peat (`burntareapeatTotal`) is not used.
- Tropical-forest N₂O borrows the temperate value in NEIVA, so its implied CO2-C share differs slightly from CH₄'s.
- CLASSIC 1pctCO2 (33 files) and BEPS overshoot (21 files) `_neiva` files were regenerated and uploaded today.

### Outside the registry

- Deleted from the bucket (mirror copies moved aside): 11 CLASSIC `fN2OFire` finalized files in kg N₂O, and 202 `landCoverFrac` finalized files holding 0–1 under a `%` label.
- Moved aside to `stale_colm_burntarea_sftlf_percent_20261207/`: 2,395 bands/grid artifacts and 407 QA cache entries for CoLM `burntArea` and `sftlf`.
- Hellgate tmux `pin-1e19743`: canary job 3950300, canary commit, then `compute-artifacts` for the moved-aside rows. Log: `/mnt/beegfs/scratch/tc229954e/wiemip_validation/code/pin_1e19743_20261207/driver.log` (ends `DONE` or `STOP:`). **Not confirmed finished** (VPN was down).

---

## Earlier numeric changes (since 2026-10-19)

All recomputed in bands/grid (B1 freshness check, 2026-12-07). Finalized-file gaps were fixed by the deletions above.

| Commit | Date | Change |
|---|---|---|
| `24067e2` | 12-04 | CLASSIC fN2OFire: accept the LaTeX unit string |
| `e787fb7` | 12-01 | landCoverFrac → % (all models); JSBACH wetfrac → %; JULES per-year fluxes → per second in `read()`; CLASSIC fN2OFire returned as kg N (÷1.571) |
| `99000cd` | 12-02 | JSBACH weights = full cell area, no sftlf (README); CLM-FATES land carbon → 5 pools |
| `49a3424` | 11-23 | BVOCs (isopr, terp, acetone, methanol) → kg C for LPJ-EOSIM, CLM, CLM-FATES, BEPS |
| `65aef16` | 11-23 | NEIVA fire gases as `read()` variables for every model with fFire |
| `d241e21` | 11-19 | JSBACH wtd sign |
| `07155e9` | 11-13 | CLASSIC per-PFT area weights |
| `ac2376e` | 11-12 | BiomeE overshoot hist burntArea ÷12, cVegpft ×12 |
| `2e2a54c` | 11-12 | EDv3 overshoot hist/ctrl clipped from 1850 |
| `657e861` | 11-11 | CLM fdepth sign flip |
| `d19def4` | 11-09 | burntArea ×100 for 12 models, ELM ×1800 |
| `07ded22` | 11-09 | LPJ-GUESS ch4/wetCH4 ×16/12 (uploaded as CH₄-C) |
| `69e40d7` | 11-04 | BiomeE hist time axis |
| `e11b853` | 10-29 | 1pctCO2 clipped to 1850–2000 for EDv3, VISIT-UT, LPJmL6 |
| `b0f6b18` | 10-27 | VISIT-UT overshoot fFire ÷1000 |

---

## Decisions 

| Item | Decision |
|---|---|
| A1 ORCHIDEE units only in `to_pgc` | Fixed (`486dc3d`) |
| A2 fire N₂O N vs N₂O parsing | Per-adapter `FIRE_N2O_UNITS`, set by hand, validated by Tom (`68ce6b2`) |
| A3 fFire CO2-C vs total C | Checked every upload; only BEPS 1pctCO2 and CLASSIC are CO2-C (`4320095`). The data-request JSONs (pushed to Airtable) are the source of truth. "Label copy" long_names are not an open question |
| A7 VISIT-UT provisional skipped under `baseline` | Ignore |
| C2 ch4/wetCH4 kg C vs kg CH₄ | JSON (kg CH₄) is ground truth. Each group's basis was checked exhaustively over email, with help from other WIEMIP members |
| C3 fN2O redefinition | Ignore |
| C5 fFirepft frequency | Only JULES uploaded annual; registry finds it, and JULES uses the latitude method anyway |
| D1 ScenarioMIP file versions | Fine; everything downstream is correct, provider versioning only |
| E1 CLM-FATES land fraction | Settled; group definition confirmed |
| E6 ELM land carbon | Add cCwd (`956e66a`); group emailed about cOther |
| ORCHIDEE overshoot GPP 180 Pg C/yr in 2024 vs 103 in 1pctCO2 1850 | Fine; different spinup, and 1850 GPP shouldn't equal 2024 GPP |
| NEIVA files for CLASSIC 1pctCO2 and BEPS overshoot | Regenerate from the latest registry commit (done) |

## Decision log, 2026-10-21 → 2026-12-10

From Tom's messages in past sessions. Newest first. Superseded decisions are marked.

| Date | Model / topic | Decision |
|---|---|---|
| 12-14 | LPJ-GUESS noNitrogen | Provisional, every variable |
| 12-10 | Factorials vs baseline | Every model's factorials accepted as uploaded, drift included: a model run without a process is hard to spin up. BEPS shows drift in some factorial piControls over 150 years (noFire +29, noFire_noPermafrost +75, noNitrogen +323, noNitrogen_noPermafrost +520 Pg C; baseline −2). Also accepted: ELM noFire starts at +66% land C (5,134 vs 3,086 Pg C) with +58 Pg C ctrl drift; LPJmL6 noNitrogen ctrl starts 29 Pg C below its bgc/cou |
| 12-10 | JSBACH factorials | noFire/noNitrogen are fixed-veg runs against the pmf baseline: has to be this way with the new baseline (Becky handling it) |
| 12-10 | CLM factorials | noFire/noNitrogen are `flat` runs against the `hh` baseline: fine, hh only affects wetland variables |
| 12-10 | CLM fNup | Provisional: it is the mineral N pool per timestep, not uptake |
| 12-10 | LPJ-EOSIM noPermafrost wetfrac | Over 100% where the water table is above the surface (no clamp without PERMAFROST); kept in the registry as uploaded |
| 12-10 | LPJmL6 per-PFT | Provisional (per m2 of PFT, PFT axis does not match landCoverFrac) |
| 12-10 | JULES qle | Provisional: 1pctCO2 uploads are empty |
| 12-10 | Ocean zeros | DLEM and CLM zero-weight cells masked in read() |
| 12-10 | DLEM | evapo converted kg m-2 s-1 → W m-2; mrso flagged `WRONG_UNITS` (new flag) |
| 12-10 | LPJmL6 nVeg | ÷ 1000, every run |
| 12-10 | lwnet | Positive upward for every model: ELM and CoLM negated |
| 12-10 | LPJ-GUESS lai | Data are good, the conversion was not: × seconds in month on read (1pctCO2, overshoot ctrl), not provisional |
| 12-10 | LPJ-GUESS | nbp × 1e4 until the re-upload; fNloss and fNup provisional; per-PFT basis and nVegpft/nLitterpft/rhpft units left as uploaded (the group can't regenerate) |
| 12-10 | BiomeE fN2O | Provisional: it is all gaseous N loss |
| 12-10 | LPJ-EOSIM fire | firesizeTotal, firedurationTotal, firerosTotal (undeclared 1e20 fill) deleted from the bucket: 192 uploads, 151 finalized files |
| 12-10 | Burnt area over 100% | ELM burntArea and burntareaTotal (up to 496% a month; ×1800 unconfirmed, asked Qing Zhu) and LPJmL6 burntArea (fraction of natural vegetation, reaches 2.0) provisional. CLASSIC burntareaPft left as uploaded |
| 12-11 | ELM burnt area | × 1800 confirmed by the ELM group (30 min timestep); provisional flag dropped |
| 12-10 | TEM wetCH4 | Scenario files spanning 1850–2300 left as uploaded |
| 12-10 | BVOC | read() returns kg C by design; source bases confirmed with the groups |
| 12-10 | fFire | Means C for every model |
| 12-10 | Ignored | CLASSIC nLitterpft and fNnitri, CLM fdepth sign, firenrTotal, EDv3 tas zeros, CLM-FATES tcan, unlabelled pool/pft levels, CLASSIC fFire CO2-vs-C, fire per-PFT closure, ELM N budget, LPJmL6 nInorgSoil, layer/pool closure, BEPS isopr, LPX-Bern fCH4Fire, JSBACH fN2O (no fertilizer) |
| 12-08 | BEPS CH₄ | wetCH4 = wetCH4 + pos(fch4soil), fch4soil = neg(fch4soil) (`fcedb37`); supersedes 11-22 |
| 12-08 | CoLM land carbon | cLitter + cVeg + cSoil + cProduct, confirmed with Qian (`9484629`) |
| 12-06 | ELM land carbon | cLitter + cVeg + cSoil + cCwd, confirmed with Qing Zhu (`9484629`) |
| 12-04 | VISIT-UT wetCH4 | Provisional for VL, L, HL: those scenarios' history doesn't match the hist run |
| 12-02 | All | Registry aggregation follows each model's README (`99000cd`): JSBACH full cell area, CLM-FATES 5 pools. READMEs on the bucket audited per model against uploaded validation data |
| 12-01 | JULES | Old fire versions (e.g. Fire0304) deleted from bucket and registry; P0317 is the fire setting in both experiments. Overshoot keeps noFire + P0317; 1pctCO2 keeps all factorials except the old fire version (per Eleanor) |
| 12-01 | JSBACH CH₄ | ch4 includes uptake: wetCH4 = positive(ch4), fch4soil = negative(ch4); variables not cleanly defined |
| 12-01 | Units | Ad-hoc molecular-weight conversions migrated to `periodictable` (`f3eea2d`) |
| 11-30 | VISIT-UT | ch4, wetCH4, wetfrac provisional for every scenario except ml, ml-ctap, ctrl (≈40% step at the hist/scenario seam) |
| 11-22 | BEPS fch4soil | Request defines it as soil uptake (negative); BEPS README calls it the upland part of the CH₄ flux. Asked the group whether to keep only negative values | answer: no. (superseded 12-08)
| 11-21 | BEPS | README describes every variable per the request; passes QA |
| 11-20 | NEIVA | fN2OFire_neiva / fCH4Fire_neiva added to the variable request ("computed by applying NEIVA emission factors in postprocessing") |
| 11-19 | JSBACH | 1pctCO2 baseline = dynVeg_wetlands_permafrost (group: it has all processes); previous baseline was fixed vegetation |
| 11-19 | LPJ-GUESS | Overshoot hist GPP (held per-PFT fields) and mrsoLayer deleted from the bucket; follow up with GUESS and JULES |
| 11-18 | CARDAMOM-JPL | Land carbon adds cSoilAbove1m |
| 11-18 | DVM-DOS-TEM | Soil layers change thickness in time and space: never average or compare layers by index |
| 11-17 | ScenarioMIP | Stabilization-pathway CO2 must be the MWE profile |
| 11-16 | Drivers | CRU-JRA ends 2023; scenarios start 2024 |
| 11-13 | JSBACH | cSoilFrozen added to land carbon, only for runs that have it (baseline) |
| 11-12 | BiomeE | Fix overshoot hist cVegpft (×12) and burntArea (÷12) in the registry; ask Paul to re-upload |
| 11-09 | CLASSIC / CLM | CLASSIC burnt-area total mapped to burntArea. CLM burntAreaTotal provisional (CLM reports burntArea) |
| 11-09 | CLM | noNitrogen N fluxes removed (provisional); noNitrogen fNleach deleted from bucket. Emailed CLM about large noFire/noNitrogen wetCH4 |
| 11-04 | BiomeE | Litter fluxes (fWoodLitter, fRootLitter, fVegLitter, fLeafLitter) provisional in both experiments. Time axis fixed in the registry |
| 11-04 | JSBACH | N pools and fluxes provisional for the permafrost/wetland pair (not spun up) |
| 11-04 | ORCHIDEE | Provisional (superseded 11-30) |
| 11-04 | Finalized files | Built from the request's units/metadata, keeping the model's original attributes for provenance. Provisional data are still downloaded and plotted |
| 11-02 | ORCHIDEE | Soil carbon from vertically resolved deepC (group: bulk cSoil is a legacy diagnostic); baseline = the deepsoc runs |
| 11-02 | burntArea | Ignore peat; fraction→% (×100) in the adapters |
| 11-02 | QA | 1pctCO2 start-point check on land carbon stock, first year only |
| 10-30 | Data request | `cf_compliant_units` column added and checked with udunits; species removed from unit strings |
| 10-30 | JULES | Overshoot baseline P0304 (superseded 12-01 by P0317) |
| 10-28 | LPX-Bern | Re-uploaded fN2OFire; provisional flag dropped |
| 10-28 | JSBACH | Low N₂O is fine: no N fertilizer |
| 10-27 | JSBACH, LPX-Bern | fN2OFire provisional: total N species, not N₂O alone (LPX-Bern lifted 10-28) |
| 10-27 | LPJ-GUESS | isopr mislabelled: ÷1e6 to kg, not provisional |
| 10-26 | ELM | noFire factorial added |
| 10-21 | CLM-FATES | cOther monthly vs annual pools: make annual means (superseded 12-07: read monthly, average in `read()`) |
| 10-21 | QA policy | Never reject a run: flag provisional, contact the group, then they re-upload or the registry is fixed. All aggregations go through the registry |

---

## Model notes

Land carbon = the adapter's `land_carbon_variables()`. Closure = (Δstock − cumulative nbp) / cumulative nbp, 1pctCO2 stable/bgc baseline, registry `fb965cb` (bands at `1e19743` plus hub pool changes for the pools added since); a few % is method error (annual-mean stocks vs summed nbp).

| Model | Land carbon | Closure | Notes |
|---|---|---|---|
| BEPS | cVeg + cSoil | −4.5% | cSoil includes litter, SOM, DOC (README), so cLitter is left out. fFire CO2-C in 1pctCO2, total C in overshoot. NEIVA by latitude (per-PFT slots vary by cell). Own fire N₂O is N mass. BVOCs provisional. fch4soil is the signed upland flux: positive part moved into wetCH4 (`fcedb37`) |
| BiomeE | cLitter + cVeg + cSoil + cCwd | −1.5% | cCwd added 12-07 (`ac8c4d4`; was −10.0% with three pools). cOther is inside cVeg (cVeg − cLeaf − cWood − cRoot = cOther, 12-07), so not added (`fb965cb`). Fire is annual, spread evenly over months. Litter fluxes provisional. Overshoot futures provisional (`5ba83da`) |
| CARDAMOM-JPL | cVeg + cLitter + cCwd + cSoilAbove1m | −7.5% | |
| CLASSIC | cLitter + cSoil + cVeg | 0.0% | fFire is CO2-C and includes LUC fires. Per-PFT values are per PFT area. Own `fN2O` = nit + denit + fire summed across N and N₂O labels (ignored). QA: some outlier flags (alt, fndep) checked by eye; mrso large in some runs |
| CLM | cVeg + cSoil + cCwd | −0.2% | cCwd (232 Pg) added 12-07 (`ac8c4d4`; was −18.0% without it). cSoil includes litter. `cPoolVr` is kg C m-3. burntAreaTotal provisional (burntArea used). noNitrogen N fluxes removed. QA: fNup magnitudes odd, fFireLitter all zero, DOC flux negative |
| CLM-FATES | cLitter + cVeg + cSoil + cCwd + cOther | +19.4% | Group-confirmed. No landfrac uploaded; weighted by full cell area (~2–4% high), settled. Hist starts 1851 (1850 missing). firemortalityTotal uploaded in % |
| CoLM | cLitter + cVeg + cSoil + cProduct | −5.6% (before cProduct) | Confirmed with Qian (12-08). Fire module runs yearly: burntArea is the annual burned fraction (now ÷12), fFire all in December (monthly fire and NEIVA timing meaningless; annual is fine). Monthly stamps mid-month, correct |
| DLEM | cLitter + cVeg + cSoil | −0.1% | QA: small submission, all in bounds; some cProduct outputs, possibly a misconfiguration |
| DVM-DOS-TEM | cVeg + cSoil + cCwd | — | No nbp for the closure run; no fFire uploaded (fFireCveg only). Layer thickness varies in time and space: never compare layers by index |
| EDv3 | cVeg + cSoil | −1.1% | 1pctCO2 clipped to 1850–2000 |
| ELM | cLitter + cVeg + cSoil + cCwd | −9.9% | Confirmed with Qing Zhu (12-06). cOther is inside cVeg (cVeg − cLeaf − cWood − cRoot = cOther, 12-07), so not added. nbp sits ~0.7 Pg C/yr below npp − rh − fFire from 1850 (unexplained; fNHarvest all zero). Fire excludes peat |
| JSBACH | cLitter + cVeg + cSoil (+ cSoilFrozen in baseline) | −0.4% | Confirmed with Beiyao Xu (Aug 7). 1pctCO2 baseline = dynVeg_wetlands_permafrost since 11-19. Full cell area weights per README (sftlf NaN on 151 data cells). Per-PFT values per PFT area. Own fire N₂O is all fire N species, provisional. N pools/fluxes of the permafrost/wetland pair provisional. ch4 includes uptake |
| JULES | cVeg + cSoil | +0.8% | Fire setting P0317 is the baseline in both experiments; old fire versions deleted. Some runs report fluxes per year (converted in `read()`). BVOCs kg C (confirmed). fFirepft annual. NEIVA by latitude for every run. Per-PFT values per PFT area |
| LPJ-EOSIM | cLitter + cVeg + cSoil | +0.1% | |
| LPJ-GUESS | cLitter + cSoil + cVeg | — | 1pctCO2 stable/bgc nbp ≈ 0 (group re-uploading). isoprpft/terppft sum to 3–5× the grid-cell totals; group won't fix. isopr ÷1e6 (mislabelled). Overshoot nbp provisional (1e4 too small). ch4/wetCH4 uploaded as CH₄-C (×16/12). Own fire N₂O is N mass. Empty overshoot evapo/mrso/SoilT uploads deleted, re-upload requested (`wiemip-validation/tickets/12-…`). Non-standard file and field names handled in the adapter (`tickets/09-…`) |
| LPJmL6 | cLitter + cVeg + cSoil | −4.4% | High burntArea is real. 1pctCO2 clipped to 1850–2000. Does not upload cCwd |
| LPX-Bern | cLitter + cVeg + cSoil | 0.0% | Own fCH4Fire = 1.14e-3 × fFire everywhere (7.5× below NEIVA), ignored. Runs NEIVA via cVegpft (30 PFTs too large for pft_flux) |
| ORCHIDEE | cVeg + cSoil + cLitter | −3.0% | Baseline = deepsoc runs (soil C from vertically resolved deepC, per group). Fluxes in g C and per day, converted in `read()`. Overshoot covers lat −59.5..89.5; its 2024 GPP differs from 1pctCO2 1850 (different spinup, fine) |
| TEM | cVeg + cSoil | −0.3% | Hist GPP has no interannual correlation with the ensemble at any lag. Group will not run new simulations |
| VISIT-UT | cLitter + cVeg + cSoil | +0.7% | Hist year labels look one year late (GPP matches CLM-FATES at lag +1); axis starts 1851.04 "years since AD 0". Group will not run new simulations. ch4, wetCH4, wetfrac provisional for every scenario except ml, ctrl included (≈40% step vs hist). Overshoot fFire ÷1000. 1pctCO2 clipped to 1850–2000 |

---

## Evidence

- Land-carbon closure figure and CSV: `~/hg-figures/2026-12-07/out/nbp_vs_land_carbon_1pctCO2_stable_bgc_baseline.{png,csv}`; script and per-model series on Hellgate `/mnt/beegfs/scratch/tc229954e/wiemip_validation/code/nbp_vs_land_carbon_20261207/`.
- Section E checks: `/mnt/beegfs/scratch/tc229954e/wiemip_audit_echecks/{code,out}/`.
- CoLM probes: `/mnt/beegfs/scratch/tc229954e/wiemip_validation/adhoc/colm_audit_probe*.py`.
