#!/usr/bin/env python3
"""The volume of the unit ball in d dimensions, by Monte Carlo, the example
every page on workflow managers runs.

Draw points uniformly in the unit cube [0, 1]^d, and count the hits, the points
inside the ball of radius 1. The fraction of hits is V_d / 2^d.

    python ball.py count D K         print "hits samples" for batch K of D
    python ball.py plan FILE         print how many batches a pilot asks for
    python ball.py reduce D FILE...  add up D's batches, print its row
    python ball.py table FILE...     print the table, from the rows
    python ball.py plot TABLE SVG    plot the table

NumPy is imported only by count, and matplotlib only by plot, so the other steps
need nothing but the standard library.
"""

import math
import sys

BATCH = 2**26  # points in a batch
ROOT_SEED = 2026  # the same for every batch: (d, k) tells them apart
CHUNK = 2**16  # points drawn at a time, to keep memory small
TARGET = 1e-3  # the relative standard error to aim for
HEADER = "d\tbatches\tsamples\thits\tvolume\texact\terror"


def count_hits(d, k):
    """Count how many of BATCH random points in [0, 1]^d are in the ball."""
    import numpy as np

    rng = np.random.default_rng([d, k, ROOT_SEED])
    hits = 0
    for _ in range(BATCH // CHUNK):
        x = rng.random((CHUNK, d))
        hits += int(np.count_nonzero((x * x).sum(axis=1) <= 1.0))
    return hits


def batches_needed(hits, samples=BATCH, target=TARGET):
    """How many batches give a relative error of `target`, from a pilot."""
    p = max(hits, 1) / samples
    return math.ceil((1 - p) / (p * target**2 * BATCH))


def exact(d):
    return math.pi ** (d / 2) / math.gamma(d / 2 + 1)


def row(d, batches, samples, hits):
    """A row of the table: the estimate of V_d, the exact value, the error."""
    volume = 2**d * hits / samples
    error = volume / exact(d) - 1
    fields = [d, batches, samples, hits, f"{volume:.6f}", f"{exact(d):.6f}"]
    return "\t".join(map(str, fields + [f"{error:+.3%}"]))


def table(rows):
    """The table, sorted by d, whichever order the rows came in."""
    rows = sorted(rows, key=lambda r: int(r.split("\t")[0]))
    return "\n".join([HEADER, *rows])


def plot(table_file, svg_file):
    import matplotlib

    matplotlib.use("svg")
    import matplotlib.pyplot as plt

    # Fix the two things that would otherwise differ from one run to the next.
    plt.rcParams["svg.hashsalt"] = "ball"
    with open(table_file) as f:
        rows = [line.split("\t") for line in f.read().splitlines()[1:]]
    d = [int(r[0]) for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(d, [float(r[5]) for r in rows], color="0.6", label="exact")
    ax.plot(d, [float(r[4]) for r in rows], "o", label="Monte Carlo")
    ax.set_xlabel("dimension d")
    ax.set_ylabel("volume of the unit ball")
    ax.legend()
    fig.savefig(svg_file, metadata={"Date": None})


def first_fields(files):
    """The numbers on the first line of each file."""
    for name in files:
        with open(name) as f:
            yield [int(x) for x in f.readline().split()]


def main():
    command, *args = sys.argv[1:]
    if command == "count":
        d, k = map(int, args)
        print(count_hits(d, k), BATCH)
    elif command == "plan":
        [(hits, samples)] = first_fields(args)
        print(batches_needed(hits, samples))
    elif command == "reduce":
        d, *files = args
        lines = list(first_fields(files))
        samples = sum(s for _, s in lines)
        print(row(int(d), len(lines), samples, sum(h for h, _ in lines)))
    elif command == "table":
        rows = []
        for name in args:
            with open(name) as f:
                rows.append(f.readline().rstrip("\n"))
        print(table(rows))
    elif command == "plot":
        plot(*args)
    else:
        sys.exit(f"unknown command {command!r}: see the top of ball.py")


if __name__ == "__main__":
    main()
