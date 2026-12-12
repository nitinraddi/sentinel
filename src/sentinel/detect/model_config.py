"""Assumptions in relative units. No silicon measurements or cell library."""
# Per gate type: load factor and leakage per input.
POWER = {
    "AND": (1.1, .55), "OR": (1.1, .55), "NAND": (1., .5), "NOR": (1., .5),
    "XOR": (1.5, .8), "XNOR": (1.5, .8), "BUFF": (.8, .7), "NOT": (.7, .6),
}
FANOUT_LOAD = .2
MAX_ACTIVITY = .01
MIN_CONE = 4
MIN_LEAKAGE = 1.
DISAGREEMENT = .025
MAD_SCALE = 1.4826
OUTLIER_Z = 3.
# Evaluation only. Each added bounded term receives the same fixed weight.
TERM_WEIGHT = .05
