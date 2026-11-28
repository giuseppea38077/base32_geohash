"""Base32 geohash encoding and decoding.

This module implements the classic geohash algorithm using a Base32 alphabet
that omits the letters ``a``, ``i``, ``l`` and ``o``. Those four letters are
removed because they are the ones most often confused with digits or with each
other when a geohash is read aloud or copied by hand. The resulting alphabet is
the same one used by the widely deployed geohash format, so hashes produced here
can be exchanged with other implementations that follow the same convention.

Interleaving order
------------------

Geohash interleaves longitude and latitude bits, starting with longitude. This
module follows that convention exactly. Getting the order wrong produces a
plausible-looking string that decodes to the wrong place, which is why the
choice is stated here rather than left implicit.

Decoding policy
---------------

:func:`decode` returns the centre of the cell identified by the hash, which is
the same value other geohash libraries return. :func:`decode_exact` returns the
cell as a ``(lat_min, lat_max, lon_min, lon_max)`` tuple so callers who need the
full uncertainty region can get it.
"""

from __future__ import annotations

BITS_PER_CHAR = 5

#: The geohash Base32 alphabet. Lowercase, with the ambiguous letters removed.
ALPHABET = "0123456789bcdefghjkmnpqrstuvwxyz"

#: Number of characters produced by :func:`encode` when no precision is given.
GEOHASH_PRECISION = 12

# Reverse lookup table, built once at import time. A dict is used rather than
# ``str.index`` so that decoding is O(1) per character instead of O(32).
_DECODE_TABLE = {char: index for index, char in enumerate(ALPHABET)}

_LAT_MIN = -90.0
_LAT_MAX = 90.0
_LON_MIN = -180.0
_LON_MAX = 180.0


def _check_coordinates(latitude: float, longitude: float) -> None:
    """Validate a coordinate pair, raising :class:`ValueError` if invalid.

    ``NaN`` fails both comparisons below on purpose: it is not a usable
    coordinate and silently encoding it would produce a hash that decodes to
    nonsense.
    """

    if not (_LAT_MIN <= latitude <= _LAT_MAX):
        raise ValueError(
            "latitude must be between -90 and 90 inclusive, got %r" % (latitude,)
        )
    if not (_LON_MIN <= longitude <= _LON_MAX):
        raise ValueError(
            "longitude must be between -180 and 180 inclusive, got %r" % (longitude,)
        )


def _check_precision(precision: int) -> None:
    """Validate a precision argument.

    ``bool`` is rejected even though it is an ``int`` subclass: passing ``True``
    almost always means the caller made a mistake, and a one-character hash is
    rarely what they wanted.
    """

    if isinstance(precision, bool) or not isinstance(precision, int):
        raise TypeError("precision must be an int, got %r" % (type(precision).__name__,))
    if precision < 1:
        raise ValueError("precision must be at least 1, got %d" % (precision,))


def encode(latitude: float, longitude: float, precision: int = GEOHASH_PRECISION) -> str:
    """Encode a coordinate pair into a geohash string.

    :param latitude: Latitude in degrees, ``-90 <= latitude <= 90``.
    :param longitude: Longitude in degrees, ``-180 <= longitude <= 180``.
    :param precision: Number of characters in the result. Must be at least 1.
    :returns: A lowercase geohash string of exactly ``precision`` characters.
    :raises ValueError: If the coordinates are out of range or ``precision < 1``.
    :raises TypeError: If ``precision`` is not an ``int``.

    The default precision of 12 characters is roughly a 3.7 cm square cell,
    which is finer than any consumer-grade GPS fix. Shorter hashes are produced
    by passing an explicit precision.
    """

    _check_coordinates(latitude, longitude)
    _check_precision(precision)

    lat_min, lat_max = _LAT_MIN, _LAT_MAX
    lon_min, lon_max = _LON_MIN, _LON_MAX

    chars = []
    bit = 0
    value = 0
    # Even bit positions carry longitude, odd positions carry latitude. This is
    # the interleaving order the geohash format specifies.
    longitude_turn = True

    while len(chars) < precision:
        if longitude_turn:
            mid = (lon_min + lon_max) / 2.0
            if longitude >= mid:
                value = (value << 1) | 1
                lon_min = mid
            else:
                value <<= 1
                lon_max = mid
        else:
            mid = (lat_min + lat_max) / 2.0
            if latitude >= mid:
                value = (value << 1) | 1
                lat_min = mid
            else:
                value <<= 1
                lat_max = mid

        longitude_turn = not longitude_turn
        bit += 1

        if bit == BITS_PER_CHAR:
            chars.append(ALPHABET[value])
            bit = 0
            value = 0

    return "".join(chars)


def decode(geohash: str) -> tuple[float, float]:
    """Decode a geohash string to the centre of its cell.

    :param geohash: A geohash string. Case is ignored.
    :returns: ``(latitude, longitude)`` in degrees.
    :raises ValueError: If the string is empty or contains a character outside
        the geohash alphabet.

    The returned point is the centre of the cell the hash identifies, not a
    corner. Two different hashes that share a prefix decode to different
    centres inside the same larger cell, which is the expected behaviour.
    """

    lat_min, lat_max, lon_min, lon_max = decode_exact(geohash)
    return ((lat_min + lat_max) / 2.0, (lon_min + lon_max) / 2.0)


def decode_exact(geohash: str) -> tuple[float, float, float, float]:
    """Decode a geohash string to the bounds of its cell.

    :param geohash: A geohash string. Case is ignored.
    :returns: ``(lat_min, lat_max, lon_min, lon_max)`` in degrees.
    :raises ValueError: If the string is empty or contains a character outside
        the geohash alphabet.

    Returning the bounds rather than the centre lets a caller compute the
    uncertainty of a short hash, which is the whole reason to use a short hash
    in the first place.
    """

    if not isinstance(geohash, str):
        raise TypeError("geohash must be a str, got %r" % (type(geohash).__name__,))
    if not geohash:
        raise ValueError("geohash must not be empty")

    lat_min, lat_max = _LAT_MIN, _LAT_MAX
    lon_min, lon_max = _LON_MIN, _LON_MAX

    longitude_turn = True
    for char in geohash.lower():
        value = _DECODE_TABLE.get(char)
        if value is None:
            raise ValueError("invalid geohash character %r" % (char,))
        # Read the five bits from most significant to least significant so the
        # interleaving order matches the encoder.
        for shift in range(BITS_PER_CHAR - 1, -1, -1):
            bit = (value >> shift) & 1
            if longitude_turn:
                mid = (lon_min + lon_max) / 2.0
                if bit:
                    lon_min = mid
                else:
                    lon_max = mid
            else:
                mid = (lat_min + lat_max) / 2.0
                if bit:
                    lat_min = mid
                else:
                    lat_max = mid
            longitude_turn = not longitude_turn

    return (lat_min, lat_max, lon_min, lon_max)


#: Alias for :func:`encode`, kept so callers who pair it with
#: :func:`decode_exact` have a matching name. Performs the same validation and
#: returns the same string.
encode_exact = encode
