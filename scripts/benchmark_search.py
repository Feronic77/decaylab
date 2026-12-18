"""Compare candidate enumeration only, excluding Docker and package execution."""

from itertools import islice, product
from statistics import median
from timeit import repeat

from scripts.repair_search import configurations


def benchmark(size: int, budget: int = 10) -> None:
    initial = ("1",) * size
    options = [["2", "3"] for _ in initial]

    def bounded():
        return list(islice(configurations(initial, options), budget))

    def exhaustive():
        return sorted(
            (item for item in product(("1", "2", "3"), repeat=size) if item != initial),
            key=lambda item: size - item.count("1"),
        )

    reference = exhaustive()
    sample = bounded()
    assert [x.count("1") for x in sample] == [x.count("1") for x in reference[:budget]]
    print(
        f"{size} packages | {len(sample)}/{len(reference)} generated | median of 7: {median(repeat(bounded, number=1, repeat=7)) * 1e6:.1f} us bounded, {median(repeat(exhaustive, number=1, repeat=7)) * 1e6:.1f} us exhaustive"
    )


if __name__ == "__main__":
    for size in (4, 6, 8, 10):
        benchmark(size)
