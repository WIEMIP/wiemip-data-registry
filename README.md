# WIEMIP variable registry

Docs: <https://wiemip.github.io/docs/> (source: `docs/` in the `wiemip.github.io` repo).

This repository contains scripts to map each model's submission to a standard WIEMIP format.
Each model has its own directory under wiemip_registry/MODEL/, within which is a convert.py script
that implements the class in wiemip_registry/core.py: the `WIEAdapter`. This class has methods
to read a file from `S3` by transforming the standardized WIEMIP variable request into a model-specific one.
In addition, it applies the masking specified by each group's uploaded `README` to compute global sums.

A WIEMIP variable request is structured as follows (the `Enum` objects describing the accepted arguments are in `wiemip_registry/const.py`):

```python
import wiemip_registry as wr
# both methods below return a WIEFile object that exposes some helper methods
# one percent co2; note model, forcing, simulation (bgc, rad, cou, ctrl), and factorial (baseline, noFire, noNitrogen, etc)
classic_cveg = wr.retrieve_one_pct_variable(model="CLASSIC", forcing="ukesm", simulation="cou", factorial="baseline", variable="cVeg")
# and overshoot
overshoot_jules_cveg = wr.retrieve_overshoot_variable(model="JULES", forcing="ukesm", simulation="hl", variable="cVeg")
```
Check for existence with `.exists()`. The `.read()` method returns an `xarray.DataArray` whose `units` attribute describes the returned values.
Land cover and JSBACH wetland cover are expressed in percent, JULES annual mass flux rates in kg per square metre per second,
and CLASSIC fire N₂O in kg N per square metre per second.
If you want the result masked to land and scaled by gridcell area, use `.weighted_dataarray()`. You can
compute weighted latitudinal sums using `latitudinal_sum(start, end)`. No arguments to this function will compute a global
sum. Note: these methods construct a path using the `WIEAdapter` object
in `wiemip_registry` and by design throw errors if you ask for a file that doesn't conform to the naming convention spelled out in the adapter or doesn't exist.

`latitudinal_sum()` will cache a csv in a shared write location on the WIEMIP JupyterHub. 

## Sanity checking

If you see something unexpected in the data, make sure you're reading the
correct file by looking at the result of `.path` on the `WIEFile` returned from
a `retrieve()` request. If you find an error, please raise an issue.

## One percent factorial runs

The `factorial` axis selects a sensitivity run (fire off, nitrogen off, a permafrost
scheme swapped in, ...). Factorials are per model: each adapter declares its own
`FACTORIALS` vocabulary, so the factorial you pass is validated against *that* model's
keys. Two sources of names:

- `const.Factorial` — the common enum shared across models (`baseline`, `noFire`,
  `noNitrogen`, `noPermafrost`, `noFire_noNitrogen`, `noFire_noPermafrost`, `noBVOC`).
- `const.extra_factorials` — model-unique names that don't fit the common enum (e.g.
  JULES's permafrost/fire factorials: `noPermafrostCNNinorg`, `addPermafrostC`, `Fire0249`, ...).
  Pass these as a plain string.

```python
import wiemip_registry as wr
import wiemip_registry.const as const

# CLASSIC, fire-off factorial named from the shared const.Factorial enum.
# you can import const.Factorial to make sure you're asking for the correct factorial
classic_nofire = wr.retrieve_one_pct_variable(
    model="CLASSIC", forcing="ukesm", simulation="cou",
    factorial=const.Factorial.noFire.name, variable="cVeg",
)
classic_nofire_cveg = classic_nofire.latitudinal_sum()  # global Pg C series

# JULES, using its custom noPermafrostCNNinorg factorial (a const.extra_factorials name).
# the factorial string is passed directly to JULES' adapter class and used to construct
# the naming convention.
jules_nopf = wr.retrieve_one_pct_variable(
    model="JULES", forcing="ukesm", simulation="bgc",
    factorial="noPermafrostCNNinorg", variable="cSoil",
)
jules_nopf_csoil = jules_nopf.read()  # xarray.DataArray in native units
```

A name outside `const.Factorial` (like `noPermafrostCNNinorg`) emits a warning but still
resolves as long as the chosen model declares it. For overshoot, omit the factorial or pass `baseline` for the default run.
A sensitivity run must appear in the model's `OVERSHOOT_FACTORIALS`.
Selection raises `MissingFactorialError` for unsupported names. Use `.exists()` to check
whether the model uploaded a particular variable for a supported run.

## Adding a new model
Add a new directory following the template in the current model directories. Implement the WIEAdapter API and test it to 
make sure it works on the new data. Add the adapter to `wiemip_registry/adapters.py` to enable imports and lookup in 
`wiemip_registry.models`.

## Contributing
Please raise a PR with your edits. *Notebooks are encouraged for knowledge and
results sharing!* A push to main will sync the current version of the code with
the deployed jupyterhub.
