"""units.py — unit-conversion helpers.

Used by the API layer to normalize user inputs (which may be
metric or imperial) to the SI units the engine expects internally.

Conversions are exact to the defined foot (0.3048 m).
"""

from __future__ import annotations

M_PER_FT = 0.3048
FT_PER_M = 1.0 / M_PER_FT          # 3.28083989501
FT2_PER_M2 = FT_PER_M ** 2          # 10.7639104167
M2_PER_FT2 = M_PER_FT ** 2


def ft_to_m(x: float) -> float:
    return x * M_PER_FT


def m_to_ft(x: float) -> float:
    return x * FT_PER_M


def ft2_to_m2(x: float) -> float:
    return x * M2_PER_FT2


def m2_to_ft2(x: float) -> float:
    return x * FT2_PER_M2


def ft3_to_m3(x: float) -> float:
    return x * (M_PER_FT ** 3)


def m3_to_ft3(x: float) -> float:
    return x * (FT_PER_M ** 3)
