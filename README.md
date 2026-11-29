# base32_geohash

Encodes and decodes geographic coordinates as Base32 geohash strings using the
standard alphabet that omits the confusable letters `a`, `i`, `l` and `o`.

```python
from base32_geohash import encode, decode, decode_exact

hash_a = encode(57.64911, 10.40744, 11)   # 'u4pruydqqvj'
lat, lon = decode(hash_a)                 # centre of the cell
lat_min, lat_max, lon_min, lon_max = decode_exact(hash_a)
```

`encode(latitude, longitude, precision=12)` returns a lowercase string of
exactly `precision` characters. `decode(geohash)` returns the `(latitude,
longitude)` centre of the cell. `decode_exact(geohash)` returns the cell bounds
as `(lat_min, lat_max, lon_min, lon_max)`. Decoding ignores case; encoding
rejects coordinates outside the valid ranges and precisions below 1.

## Why this exists

A geohash is a string that sorts spatially: two nearby points share a prefix,
and the prefix length tells you how much uncertainty you have. That property is
useful for sharding, for caching, and for storing approximate locations without
committing to a specific coordinate. The trade-off this library makes is that
`decode` returns the cell centre, not the original point — the original point
is gone the moment you encode it, and pretending otherwise leads to bugs. If
you need the uncertainty region, call `decode_exact` and use the bounds.

## The awkward edge

Precision and accuracy are not the same thing. `encode(lat, lon, 1)` produces a
single character covering a cell thousands of kilometres wide; the decoded
centre can be far from where you started, and that is correct behaviour rather
than a bug. Choose the precision from the uncertainty you can tolerate, not
from the precision of your input. A 12-character hash is about 3.7 cm across,
which is finer than any consumer GPS fix and therefore no more accurate than a
9-character hash in practice.

## API

- `ALPHABET` — the 32-character geohash alphabet.
- `BITS_PER_CHAR` — 5, the number of bits each character encodes.
- `GEOHASH_PRECISION` — 12, the default precision.
- `encode(latitude, longitude, precision=GEOHASH_PRECISION) -> str`
- `decode(geohash) -> (latitude, longitude)`
- `decode_exact(geohash) -> (lat_min, lat_max, lon_min, lon_max)`
- `encode_exact(latitude, longitude, precision=GEOHASH_PRECISION) -> str`

`encode_exact` is an alias for `encode` kept so callers who pair it with
`decode_exact` have a matching name; it performs the same validation and
returns the same string.

## Tests

```
PYTHONPATH=src python -m unittest discover -s tests
```
