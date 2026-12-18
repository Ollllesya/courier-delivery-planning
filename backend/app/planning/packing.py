from collections.abc import Sequence


def first_fit(
    loads: list[int], item: int, capacity: int, max_bins: int | None = None
) -> int | None:
    for index, load in enumerate(loads):
        if load + item <= capacity:
            loads[index] += item
            return index
    if max_bins is None or len(loads) < max_bins:
        loads.append(item)
        return len(loads) - 1
    return None


def pack_decreasing(
    durations: Sequence[int],
    capacity: int,
    order: Sequence[int] | None = None,
    max_bins: int | None = None,
) -> tuple[list[list[int]], list[int]]:
    items = (
        order
        if order is not None
        else sorted(range(len(durations)), key=lambda i: (-durations[i], i))
    )
    loads: list[int] = []
    bins: list[list[int]] = []
    leftover: list[int] = []
    for item in items:
        placed = first_fit(loads, durations[item], capacity, max_bins)
        if placed is None:
            leftover.append(item)
        elif placed == len(bins):
            bins.append([item])
        else:
            bins[placed].append(item)
    return bins, leftover
