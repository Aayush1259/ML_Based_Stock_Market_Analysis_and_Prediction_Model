"""Walk-forward validation: train on the past, test on the next block, repeat."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np


def walk_forward(n: int, initial: int = 750, step: int = 21) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Yield (train, test) index arrays with an expanding training window.

    ``initial`` rows (about three trading years) train the first model, which is
    tested on the next ``step`` rows (about one month). The window then grows by
    ``step`` and the model is refitted. Every test index is later than every
    training index in its fold.
    """
    if initial <= 0 or step <= 0:
        raise ValueError("initial and step must be positive")
    start = initial
    while start < n:
        stop = min(start + step, n)
        yield np.arange(0, start), np.arange(start, stop)
        start = stop
