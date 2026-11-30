from wiemip_registry.JSBACH.convert import JSBACH

__all__ = ["JSBACH"]

"""
WIEMIP JSBACH OUTPUT README
===========================

GROUPS AND SIMULATIONS
----------------------

Fixed vegetation
    1pctCO2     ctrl, bgc, cou, rad (cou and rad: UKESM, IPSL, GFDL)
                factorials: _noFire, _noNitrogen
                bgc, cou and rad also: _ndep, _ndep_noFire
    Overshoot   ctrl, hist, vl, vl_cf, vl_cf_polmip, vl_1p5_ctap, l, ml, ml_cf,
                m, hl, hl_cf
    Contact     Beiyao Xu (group leader), beiyao.xu@lmu.de
                Julia Pongratz, julia.pongratz@geographie.uni-muenchen.de

Dynamic vegetation, without nitrogen (_dynveg)
    1pctCO2     ctrl, bgc, cou (UKESM, IPSL, GFDL)
                factorial: _noFire
    Overshoot   ctrl, hist, vl, vl_cf, l, ml, ml_cf, m, hl, hl_cf
    Contact     Uyen Bui, buyen@bgc-jena.mpg.de
                Alex Winkler, awinkler@bgc-jena.mpg.de

Dynamic vegetation, with nitrogen (pmf/)
    1pctCO2     ctrl, bgc, cou (UKESM)
                _pmf:   with permafrost and wetlands
                _nowet: without permafrost and wetlands
    Contact     Goran Georgievski, goran.georgievski@mpimet.mpg.de


GRID AND REGRIDDING
-------------------

Output is on the native T63 Gaussian grid (192 x 96, ~1.875 deg) and has been
regridded to a regular 1 x 1 deg grid using conservative remapping for
fraction/mask fields, and distance-weighted remapping for all other land
variables.


DIMENSIONS
----------

PFT (1-based, 11 classes):

    pft  Description
    ---  ------------------------------
      1  Tropical_Evergreen_Trees
      2  Tropical_Deciduous_Trees
      3  ExtraTropical_Evergreen_Trees
      4  ExtraTropical_Deciduous_Trees
      5  Raingreen_Shrubs
      6  Deciduous_Shrubs
      7  C3_Grass
      8  C4_Grass
      9  C3_Pasture
     10  C4_Pasture
     11  C3_Crop

Soil layer (JSBACH 5-layer scheme):

    layer  depth (m)  thickness (m)
    -----  ---------  -------------
        1      0.065          0.065
        2      0.319          0.254
        3      1.232          0.913
        4      4.134          2.902
        5      9.834          5.700

YASSO soil pool (cSoilPools, 10 pools):

Pools 1-5 are the green-litter set (below-ground decomposition of
leaf/fine-root inputs); pools 6-10 are the woody-litter set (below-ground
decomposition of structural/coarse-root inputs). Within each set the chemical
fractions follow the standard YASSO AWEN+H order: Acid-soluble, Water-soluble,
Ethanol-soluble, Non-soluble, Humus.

    pool  JSBACH variable        Description
    ----  ---------------------  ------------------------------
       1  boxYC_acid_bg1         AcidSoluble_BG_GreenLitter
       2  boxYC_water_bg1        WaterSoluble_BG_GreenLitter
       3  boxYC_ethanol_bg1      EthanolSoluble_BG_GreenLitter
       4  boxYC_nonsoluble_bg1   NonSoluble_BG_GreenLitter
       5  boxYC_humus_1          Humus_GreenLitter
       6  boxYC_acid_bg2         AcidSoluble_BG_WoodyLitter
       7  boxYC_water_bg2        WaterSoluble_BG_WoodyLitter
       8  boxYC_ethanol_bg2      EthanolSoluble_BG_WoodyLitter
       9  boxYC_nonsoluble_bg2   NonSoluble_BG_WoodyLitter
      10  boxYC_humus_2          Humus_WoodyLitter

Note: cSoil (grid-level) and cSoilpft (PFT-level) are the sum of all 10 pools.
Above-ground YASSO pools (boxYC_*_ag*) are reported separately as
cLitter/cLitterpft.

Frozen soil carbon (cSoilFrozen, sum of 4 NCSCD depth layers, _pmf runs only):

    layer  JSBACH variable   depth interval (m)  mid-depth (m)  thickness (m)
    -----  ----------------  ------------------  -------------  -------------
        1  boxYC_frozen_030             0.0-0.3           0.15           0.30
        2  boxYC_frozen_100             0.3-1.0           0.65           0.70
        3  boxYC_frozen_200             1.0-2.0           1.50           1.00
        4  boxYC_frozen_300             2.0-3.0           2.50           1.00


COMPUTING GLOBAL VALUES
-----------------------

All files are land-only (ocean = missing). fldmean gives the area-weighted mean
over land. For a global total, multiply by the grid-cell area (m2) before
summing:

    global_total = fldsum( VAR x gridarea )

PFT flux vs. PFT stock: asymmetric handling

    PFT flux variables are stored as values per m2 of PFT area (not per m2 of
    grid cell). To recover the grid-cell total, multiply each PFT slice by its
    landCoverFrac before summing over the pft dimension:

        global_total = fldsum( sum_pft( VAR_pft x landCoverFrac ) x gridarea )

    Affected flux variables: gpppft, npppft, rhpft, nbppft, fN2Opft.

    PFT stock variables are stored as grid-cell contributions (i.e. already
    weighted by PFT area internally). Sum over the pft dimension directly. Do
    NOT multiply by landCoverFrac again, as that would double-count the area
    weighting:

        global_total = fldsum( sum_pft( VAR_pft ) x gridarea )

    Affected stock variables: cVegpft, cLitterpft, cSoilpft, nVegpft,
    nLitterpft, nSoilpft.

landCoverFrac definition

    landCoverFrac = box_veg_ratio = veg_ratio_max x cover_fract, i.e. the actual
    fraction of the grid cell covered by each PFT (including bare-soil
    reduction). It is NOT the fractional cover within the vegetated part of the
    grid cell only.

Annual stock variables

    Stock variables output at annual frequency (yr) are annual means computed
    from monthly snapshots (yearmonmean), not end-of-year values.

Total land carbon (cLand) in permafrost simulations

    cLand is not written out as a standalone variable. In noPermafrost
    configurations, cSoilFrozen is absent/zero and total land carbon is simply
    cVeg + cLitter + cSoil. In Permafrost configurations, cSoil contains only
    the 10 unfrozen below-ground YASSO pools, so cSoilFrozen must be added to
    close the land carbon budget:

        cLand = cVeg + cLitter + cSoil + cSoilFrozen


VARIABLE-SPECIFIC NOTES
-----------------------

Carbon pools and permafrost diagnostics

    cSoilFrozen (annual, kg C m-2)
        Total perennially frozen soil organic carbon (0-3 m), summed across the
        four NCSCD-initialized depth pools (boxYC_frozen_030 + boxYC_frozen_100
        + boxYC_frozen_200 + boxYC_frozen_300) in the yasso stream. Excluded
        from cSoil; must be added to cVeg + cLitter + cSoil when computing cLand
        in permafrost-enabled simulations.

Carbon fluxes

    gpp
        Sourced from box_GPP_yDayMean, which is the potential GPP (calculated
        before actual plant water/nutrient demand is applied). It may differ
        slightly from the "actual" carbon assimilation.

    ra
        Derived as gpp - npp; no direct autotrophic-respiration diagnostic
        exists in the JSBACH output stream.

    soilR vs rh
        Both exclude the crop-harvest pool respiration flux (which is counted in
        nbp as a harvest loss instead). They differ by the herbivory term:
        rh = soilR + herbivory. Use soilR for soil-only budgets and rh for full
        heterotrophic respiration.

    nbppft
        The fire, LUC, and wood-harvest components are only available as
        grid-level totals in the raw JSBACH output; they are broadcast uniformly
        across all active PFTs (proportional to cover fraction) to form the
        PFT-level terms. Per-PFT attribution for these terms is therefore an
        approximation.

Nitrogen fluxes

    fN2O
        Low. Likely contributors: no nitrogen fertiliser input, and direct
        grazing-related N2O emission is disabled in the model.

Methane and wetland variables (_pmf runs only)

    ch4 (monthly, kg CH4 m-2 s-1)
        Net land-atmosphere CH4 flux (SIGN_CH4 * box_CH4_out_net_acc * 16.04e-3
        from the methane stream), combining wetland/peatland emissions and
        upland soil oxidation/uptake.

    wetCH4 (monthly, kg CH4 m-2 s-1)
        Wetland CH4 emissions from level 1 of box_CH4_out_wet_acc in the methane
        stream.

    wetfrac (monthly, dimensionless 0-1)
        Grid-cell wetland/inundated fraction.

    wtd (monthly, m)
        Water table depth, output at monthly (mon) frequency matching the JSBACH
        output stream.

Albedo

    albedo (grid-level)
        Computed as reflected / incoming shortwave. Set to missing where
        downwelling SW <= 0.1 W m-2 (nighttime / polar-night suppression).

    albedopft
        Approximated as a 50/50 average of VIS (0.4-0.7 um) and NIR (0.7-4 um)
        albedo bands. A spectrally weighted average would be more accurate but
        requires band-fraction data not available in the standard output.

Burned area

    burntArea
        Fraction per month (dimensionless, 0-1).

    burntareaTotal
        Same quantity expressed as a percentage (x 100), as requested by WIEMIP.

    burntareaPft
        Per-PFT burned-area fraction (%), per m2 of PFT area. Note: the WIEMIP
        data-request JSON incorrectly lists the unit as kg C m-2 s-1; the
        correct unit is % month-1.


KNOWN GAPS AND APPROXIMATIONS
-----------------------------

Not reported (no equivalent JSBACH diagnostic)

    acetone, acetonepft, cCwd, cProduct, cRoot, cSoilAbove1m, cSoilBelow1m,
    cSoilLayers, evapo, evapotranspft, fAllocLeaf, fAllocRoot, fAllocWood,
    fFireCsoil, fFireCveg, fFireLitter, fFirepft, fLeafLitter,
    fLitterSoil, fN2, fRootLitter, fWoodLitter, isopr, isoprpft, methanol,
    methanolpft, nInorgSoilLayer, nOrgSoilLayer, oceanCoverFrac, pch4, pco2,
    rhLayers, rhPools, rnpft, shflxpft, terp, terppft, transpft

Approximated variables

    cLeaf
        Mapped to JSBACH boxC_green (the "green" C pool). JSBACH does not
        separate leaf C from fine-root C; both reside in the same pool. cLeaf
        therefore includes fine-root carbon and overestimates true leaf C.

    fN2OFire
        Mapped to JSBACH dist_nitrogen_2_atmos (total fire N emission, in
        mol N m-2 d-1, summed over all N species: NOx, N2O, N2, etc.). WIEMIP
        requests only the N2O-N fraction, which JSBACH does not speciate. The
        full fire-N flux is used as a proxy; it will overestimate true fire
        N2O-N emissions.

    fNLitterSoil
        Approximated as the sum of N mineralisation fluxes from the green-litter
        and woody-litter pools only (box_minNflux_litter_green +
        box_minNflux_litter_wood). The slow/humus pool mineralisation is
        excluded because it is conceptually a soil-soil transfer rather than a
        litter-to-soil flux.
"""
