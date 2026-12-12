"""Use the bits of a uint64 word for independently simulated vectors."""

from collections.abc import Iterable, Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from sentinel.schemas import Gate, GateType

WORD_BITS = 64
WORD_MASK = np.uint64((1 << WORD_BITS) - 1)
Words = NDArray[np.uint64]

_BINARY_OPERATIONS = {
    GateType.AND: np.bitwise_and, GateType.NAND: np.bitwise_and,
    GateType.OR: np.bitwise_or, GateType.NOR: np.bitwise_or,
    GateType.XOR: np.bitwise_xor, GateType.XNOR: np.bitwise_xor,
}
_INVERTED = {GateType.NAND, GateType.NOR, GateType.XNOR, GateType.NOT}


def pack_vectors(vectors: Sequence[Mapping[str, int]], inputs: Sequence[str]) -> dict[str, Words]:
    """Pack complete input assignments in order, with vector zero in the low bit."""
    for vector in vectors:
        if vector.keys() != set(inputs) or any(bit not in (0, 1) for bit in vector.values()):
            raise ValueError("expected one binary value for every primary input")
    words = {}
    for net in inputs:
        bits = np.asarray([vector[net] for vector in vectors], dtype=np.uint8)
        added_bits = -len(bits) % WORD_BITS
        byte_values = np.packbits(np.pad(bits, (0, added_bits)), bitorder="little")
        words[net] = byte_values.view("<u8").astype(np.uint64, copy=False)
    return words


def evaluate_packed(gates: Iterable[Gate], inputs: Mapping[str, Words]) -> dict[str, Words]:
    """Evaluate topologically ordered gates over vectors of packed input words."""
    values = dict(inputs)
    for gate in gates:
        first, *sources = gate.inputs
        result = values[first]
        if sources:
            operation = _BINARY_OPERATIONS[gate.type]
            for source in sources:
                result = operation(result, values[source])
        if gate.type in _INVERTED:
            result = np.bitwise_not(result)
        values[gate.out] = result
    return values


def count_ones(words: Words, vector_count: int) -> int:
    """Count ones, excluding any padding in the final word."""
    if vector_count % WORD_BITS == 0:
        return int(np.bitwise_count(words).sum())
    mask = np.uint64((1 << (vector_count % WORD_BITS)) - 1)
    return int(np.bitwise_count(words[:-1]).sum()) + int(words[-1] & mask).bit_count()
