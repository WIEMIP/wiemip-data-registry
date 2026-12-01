# VISIT-UT soil layer depths

`read()` returns `soilT` on a `soil` axis of layer-middle depths in m. Overshoot only:
the files are uploaded as `tsoil` (2026-12-01, ukesm runs first).

## Source

The files carry `layer` = 0, 1 with `units = "soil layer: 0=0-10cm, 1=10-200cm"`. The
registry uses the middles of those two layers.

## Snippet

`convert.py:29-31`:

```python
# Layer middles [m] from the file's `layer` units: "soil layer: 0=0-10cm, 1=10-200cm".
# The files carry bare indices 0, 1.
_SOIL_LAYER_DEPTHS = (0.05, 1.05)
```

`convert.py:101-104`, in `read()`:

```python
if variable in self.LAYERED_VARIABLES:
    da = da.assign_coords(
        layer=("layer", list(_SOIL_LAYER_DEPTHS), {"units": "m"})
    )
```

`WIEFile._standardize_layers` (`core.py`) then renames `layer` to `soil`, requires
`units == "m"`, pins the values to float64 at 1 µm and checks that they increase.

## Result

Read off the bucket 2026-12-01 (`VISIT-UT_ukesm_l`):

| variable | file level dim | `soil` [m] |
|---|---|---|
| soilT | `layer` (0-1) | 0.05, 1.05 |
