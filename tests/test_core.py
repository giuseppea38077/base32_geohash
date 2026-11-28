"""Tests for :mod:`base32_geohash.core`.

Run with ``PYTHONPATH=src python -m unittest discover -s tests``.
"""

import math
import unittest

from base32_geohash import (
    ALPHABET,
    BITS_PER_CHAR,
    GEOHASH_PRECISION,
    decode,
    decode_exact,
    encode,
    encode_exact,
)


class AlphabetTests(unittest.TestCase):
    def test_alphabet_is_32_unique_lowercase_chars(self):
        self.assertEqual(len(ALPHABET), 32)
        self.assertEqual(len(set(ALPHABET)), 32)
        self.assertEqual(ALPHABET, ALPHABET.lower())

    def test_alphabet_omits_ambiguous_letters(self):
        for char in "ailo":
            self.assertNotIn(char, ALPHABET)

    def test_bits_per_char(self):
        self.assertEqual(BITS_PER_CHAR, 5)

    def test_default_precision(self):
        self.assertEqual(GEOHASH_PRECISION, 12)


class EncodeTests(unittest.TestCase):
    def test_known_vectors(self):
        # Reference values produced by the standard geohash algorithm.
        self.assertEqual(encode(57.64911, 10.40744, 11), "u4pruydqqvj")
        self.assertEqual(encode(0.0, 0.0, 1), "s")
        self.assertEqual(encode(0.0, 0.0, 2), "s0")
        self.assertEqual(encode(0.0, 0.0, 12), "s00000000000")

    def test_default_precision_length(self):
        self.assertEqual(len(encode(51.5074, -0.1278)), GEOHASH_PRECISION)

    def test_explicit_precision_length(self):
        for precision in (1, 2, 5, 9, 20):
            self.assertEqual(len(encode(12.34, 56.78, precision)), precision)

    def test_longer_hash_has_shorter_hash_as_prefix(self):
        short = encode(51.5074, -0.1278, 5)
        long = encode(51.5074, -0.1278, 9)
        self.assertTrue(long.startswith(short))

    def test_boundary_coordinates_are_accepted(self):
        self.assertEqual(len(encode(90.0, 180.0, 4)), 4)
        self.assertEqual(len(encode(-90.0, -180.0, 4)), 4)

    def test_out_of_range_latitude(self):
        with self.assertRaises(ValueError):
            encode(90.1, 0.0, 4)
        with self.assertRaises(ValueError):
            encode(-90.1, 0.0, 4)

    def test_out_of_range_longitude(self):
        with self.assertRaises(ValueError):
            encode(0.0, 180.1, 4)
        with self.assertRaises(ValueError):
            encode(0.0, -180.1, 4)

    def test_nan_is_rejected(self):
        with self.assertRaises(ValueError):
            encode(float("nan"), 0.0, 4)

    def test_precision_must_be_positive(self):
        with self.assertRaises(ValueError):
            encode(0.0, 0.0, 0)
        with self.assertRaises(ValueError):
            encode(0.0, 0.0, -3)

    def test_precision_must_be_int(self):
        with self.assertRaises(TypeError):
            encode(0.0, 0.0, 4.0)
        with self.assertRaises(TypeError):
            encode(0.0, 0.0, True)


class DecodeTests(unittest.TestCase):
    def test_round_trip_stays_inside_the_cell(self):
        for lat, lon, precision in (
            (57.64911, 10.40744, 11),
            (-33.8688, 151.2093, 8),
            (0.0, 0.0, 6),
            (89.9, -179.9, 7),
        ):
            geohash = encode(lat, lon, precision)
            lat_min, lat_max, lon_min, lon_max = decode_exact(geohash)
            self.assertLessEqual(lat_min, lat)
            self.assertLessEqual(lat, lat_max)
            self.assertLessEqual(lon_min, lon)
            self.assertLessEqual(lon, lon_max)

    def test_decode_returns_cell_centre(self):
        geohash = encode(57.64911, 10.40744, 11)
        lat_min, lat_max, lon_min, lon_max = decode_exact(geohash)
        lat, lon = decode(geohash)
        self.assertAlmostEqual(lat, (lat_min + lat_max) / 2.0, places=12)
        self.assertAlmostEqual(lon, (lon_min + lon_max) / 2.0, places=12)

    def test_known_decode_vector(self):
        lat, lon = decode("u4pruydqqvj")
        self.assertLess(math.fabs(lat - 57.64911), 1e-5)
        self.assertLess(math.fabs(lon - 10.40744), 1e-5)

    def test_case_is_ignored(self):
        self.assertEqual(decode("U4PRUYDQQVJ"), decode("u4pruydqqvj"))
        self.assertEqual(decode_exact("S0"), decode_exact("s0"))

    def test_empty_string_is_rejected(self):
        with self.assertRaises(ValueError):
            decode("")
        with self.assertRaises(ValueError):
            decode_exact("")

    def test_invalid_character_is_rejected(self):
        for bad in ("a", "i", "l", "o", "!", " "):
            with self.assertRaises(ValueError):
                decode("s0" + bad)

    def test_non_string_is_rejected(self):
        with self.assertRaises(TypeError):
            decode(12345)

    def test_shorter_hash_produces_larger_cell(self):
        _, _, _, _ = decode_exact("s")
        short = decode_exact("s")
        long = decode_exact("s0000000")
        short_lat_span = short[1] - short[0]
        long_lat_span = long[1] - long[0]
        self.assertGreater(short_lat_span, long_lat_span)


class ExactRoundTripTests(unittest.TestCase):
    def test_encode_exact_matches_encode(self):
        for lat, lon, precision in (
            (57.64911, 10.40744, 11),
            (-33.8688, 151.2093, 8),
            (0.0, 0.0, 6),
        ):
            self.assertEqual(
                encode_exact(lat, lon, precision),
                encode(lat, lon, precision),
            )

    def test_encode_exact_validates_like_encode(self):
        with self.assertRaises(ValueError):
            encode_exact(91.0, 0.0, 4)
        with self.assertRaises(TypeError):
            encode_exact(0.0, 0.0, "4")


if __name__ == "__main__":
    unittest.main()
