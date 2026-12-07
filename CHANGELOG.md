# WIEMIP registry changelog

Changes to `wiemip_registry` that move numbers, the decisions behind them, and per-model notes.
Newest first. 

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
- Peat (×1.39) is not used by either model's mapping.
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

## Decision log, 2026-10-21 → 2026-12-04

From Tom's messages in past sessions. Newest first. Superseded decisions are marked.

| Date | Model / topic | Decision |
|---|---|---|
| 12-04 | VISIT-UT wetCH4 | Provisional for VL, L, HL: those scenarios' history doesn't match the hist run |
| 12-02 | All | Registry aggregation follows each model's README (`99000cd`): JSBACH full cell area, CLM-FATES 5 pools. READMEs on the bucket audited per model against uploaded validation data |
| 12-01 | JULES | Old fire versions (e.g. Fire0304) deleted from bucket and registry; P0317 is the fire setting in both experiments. Overshoot keeps noFire + P0317; 1pctCO2 keeps all factorials except the old fire version (per Eleanor) |
| 12-01 | JSBACH CH₄ | ch4 includes uptake: wetCH4 = positive(ch4), fch4soil = negative(ch4); variables not cleanly defined |
| 12-01 | Units | Ad-hoc molecular-weight conversions migrated to `periodictable` (`f3eea2d`) |
| 11-30 | VISIT-UT | ch4, wetCH4, wetfrac provisional for every scenario except ml, ml-ctap, ctrl (≈40% step at the hist/scenario seam) |
| 11-22 | BEPS fch4soil | Request defines it as soil uptake (negative); BEPS README calls it the upland part of the CH₄ flux. Asked the group whether to keep only negative values | answer: no. 
| 11-21 | BEPS | README describes every variable per the request; passes QA |
| 11-20 | NEIVA | fN2OFire_neiva / fCH4Fire_neiva added to the variable request ("computed by applying NEIVA emission factors in postprocessing") |
| 11-19 | JSBACH | 1pctCO2 baseline = dynVeg_wetlands_permafrost (group: it has all processes); previous baseline was fixed vegetation |
| 11-19 | LPJ-GUESS | Overshoot hist GPP (held per-PFT fields) and mrsoLayer deleted from the bucket; follow up with GUESS and JULES |
| 11-18 | CARDAMOM-JPL | Land carbon adds cSoilAbove1m |
| 11-18 | DVM-DOS-TEM | Soil layers change thickness in time and space: never average or compare layers by index |
| 11-17 | ScenarioMIP | Stabilization-pathway CO2 must be the MWE profile |
| 11-16 | Drivers | CRU-JRA ends 2023; scenarios start 2024 |
| 11-13 | JSBACH | cSoilFrozen added to land carbon, only for runs that have it (baseline) |
| 11-12 | BiomeE | Fix overshoot hist cVegpft (÷12) and burntArea (×12) in the registry; ask Paul to re-upload |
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
| BEPS | cVeg + cSoil | −4.5% | cSoil includes litter, SOM, DOC (README), so cLitter is left out. fFire CO2-C in 1pctCO2, total C in overshoot. NEIVA by latitude (per-PFT slots vary by cell). Own fire N₂O is N mass. BVOCs provisional. fch4soil sign/definition asked of the group (11-22) |
| BiomeE | cLitter + cVeg + cSoil + cCwd | −1.5% | cCwd added 12-07 (`ac8c4d4`; was −10.0% with three pools). cOther is inside cVeg (cVeg − cLeaf − cWood − cRoot = cOther, 12-07), so not added (`fb965cb`). Fire is annual, spread evenly over months. Litter fluxes provisional. Overshoot futures provisional (`5ba83da`) |
| CARDAMOM-JPL | cVeg + cLitter + cCwd + cSoilAbove1m | −7.5% | |
| CLASSIC | cLitter + cSoil + cVeg | 0.0% | fFire is CO2-C and includes LUC fires. Per-PFT values are per PFT area. Own `fN2O` = nit + denit + fire summed across N and N₂O labels (ignored). QA: some outlier flags (alt, fndep) checked by eye; mrso large in some runs |
| CLM | cVeg + cSoil + cCwd | −0.2% | cCwd (232 Pg) added 12-07 (`ac8c4d4`; was −18.0% without it). cSoil includes litter. `cPoolVr` is kg C m-3. burntAreaTotal provisional (burntArea used). noNitrogen N fluxes removed. QA: fNup magnitudes odd, fFireLitter all zero, DOC flux negative |
| CLM-FATES | cLitter + cVeg + cSoil + cCwd + cOther | +19.4% | Group-confirmed. No landfrac uploaded; weighted by full cell area (~2–4% high), settled. Hist starts 1851 (1850 missing). firemortalityTotal uploaded in % |
| CoLM | cLitter + cVeg + cSoil | −5.6% | Fire module runs yearly: burntArea is the annual burned fraction (now ÷12), fFire all in December (monthly fire and NEIVA timing meaningless; annual is fine). Monthly stamps mid-month, correct |
| DLEM | cLitter + cVeg + cSoil | −0.1% | QA: small submission, all in bounds; some cProduct outputs, possibly a misconfiguration |
| DVM-DOS-TEM | cVeg + cSoil + cCwd | — | No nbp for the closure run; no fFire uploaded (fFireCveg only). Layer thickness varies in time and space: never compare layers by index |
| EDv3 | cVeg + cSoil | −1.1% | 1pctCO2 clipped to 1850–2000 |
| ELM | cLitter + cVeg + cSoil + cCwd | −9.9% | cOther is inside cVeg (cVeg − cLeaf − cWood − cRoot = cOther, 12-07), so not added. nbp sits ~0.7 Pg C/yr below npp − rh − fFire from 1850 (unexplained; fNHarvest all zero). Fire excludes peat |
| JSBACH | cLitter + cVeg + cSoil (+ cSoilFrozen in baseline) | −0.4% | Confirmed with Beiyao Xu (Aug 7). 1pctCO2 baseline = dynVeg_wetlands_permafrost since 11-19. Full cell area weights per README (sftlf NaN on 151 data cells). Per-PFT values per PFT area. Own fire N₂O is all fire N species, provisional. N pools/fluxes of the permafrost/wetland pair provisional. ch4 includes uptake |
| JULES | cVeg + cSoil | +0.8% | Fire setting P0317 is the baseline in both experiments; old fire versions deleted. Some runs report fluxes per year (converted in `read()`). BVOCs kg C (confirmed). fFirepft annual. NEIVA by latitude for every run. Per-PFT values per PFT area |
| LPJ-EOSIM | cLitter + cVeg + cSoil | +0.1% | |
| LPJ-GUESS | cLitter + cSoil + cVeg | — | 1pctCO2 stable/bgc nbp ≈ 0 (group re-uploading). isoprpft/terppft sum to 3–5× the grid-cell totals; group won't fix. isopr ÷1e6 (mislabelled). Overshoot nbp provisional (1e4 too small). ch4/wetCH4 uploaded as CH₄-C (×16/12). Own fire N₂O is N mass. Empty overshoot evapo/mrso/SoilT uploads deleted, re-upload requested (`wiemip-validation/tickets/12-…`). Non-standard file and field names handled in the adapter (`tickets/09-…`) |
| LPJmL6 | cLitter + cVeg + cSoil | −4.4% | High burntArea is real. 1pctCO2 clipped to 1850–2000. Does not upload cCwd |
| LPX-Bern | cLitter + cVeg + cSoil | 0.0% | Own fCH4Fire = 1.14e-3 × fFire everywhere (7.5× below NEIVA), ignored. Runs NEIVA via cVegpft (30 PFTs too large for pft_flux) |
| ORCHIDEE | cVeg + cSoil + cLitter | −3.0% | Baseline = deepsoc runs (soil C from vertically resolved deepC, per group). Fluxes in g C and per day, converted in `read()`. Overshoot covers lat −59.5..89.5; its 2024 GPP differs from 1pctCO2 1850 (different spinup, fine) |
| TEM | cVeg + cSoil | −0.3% | Hist GPP has no interannual correlation with the ensemble at any lag. Group will not run new simulations |
| VISIT-UT | cLitter + cVeg + cSoil | +0.7% | Hist year labels look one year late (GPP matches CLM-FATES at lag +1); axis starts 1851.04 "years since AD 0". Group will not run new simulations. ch4, wetCH4, wetfrac provisional for every scenario except ml, ml-ctap, ctrl (≈40% step vs hist). Overshoot fFire ÷1000. 1pctCO2 clipped to 1850–2000 |

---

## Open

- ELM: cOther settled from data (inside cVeg). Open: what nbp loses beyond npp − rh − fFire (~0.7 Pg C/yr, 91 Pg by 2000 in stable/bgc).
- LPJ-GUESS: 1pctCO2 nbp re-upload; overshoot evapo/mrso/SoilT re-upload.
- `pin-1e19743` driver on Hellgate: confirm it ended `DONE`.
- `tickets/finalized-units.md`: bake writes request units without checking `read()`'s units. BVOCs are latent (registry kg C, bake labels species); none baked yet.
- `tickets/gas-mass-labels.md`: viewer infers CH₄ vs C and N₂O vs N labels from variable names.
- `tickets/annual-means.md`: annual means weight months equally, not by duration.
- `wiemip-validation/tickets/10-float32-weights.md`: global sums in float32, up to 0.02%; land with the next full recompute.

## Evidence

- Land-carbon closure figure and CSV: `~/hg-figures/2026-12-07/out/nbp_vs_land_carbon_1pctCO2_stable_bgc_baseline.{png,csv}`; script and per-model series on Hellgate `/mnt/beegfs/scratch/tc229954e/wiemip_validation/code/nbp_vs_land_carbon_20261207/`.
- Section E checks: `/mnt/beegfs/scratch/tc229954e/wiemip_audit_echecks/{code,out}/`.
- CoLM probes: `/mnt/beegfs/scratch/tc229954e/wiemip_validation/adhoc/colm_audit_probe*.py`.
