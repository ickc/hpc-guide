#!/usr/bin/env python3
"""The volume of the unit ball in d dimensions, with Parsl: for each d, a pilot
batch, a plan that reads it, as many batches as the plan says, and a reduce;
then the table, and its plot.

    python ball_parsl.py [DMAX]
"""

import os
import sys

import parsl
from parsl import join_app, python_app
from parsl.config import Config
from parsl.dataflow.memoization import BasicMemoizer
from parsl.executors import HighThroughputExecutor
from parsl.monitoring import MonitoringHub
from parsl.providers import LocalProvider

import ball

DMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 12
WORKERS = int(os.environ.get("SLURM_CPUS_PER_TASK", 1))
HERE = os.path.dirname(os.path.abspath(__file__))


# Batch k of dimension d; batch 0 is the pilot. It runs on a worker.
@python_app(cache=True)
def count(d, k):
    import ball

    return ball.count_hits(d, k)


@python_app(cache=True)
def reduce(d, *hits):
    import ball

    return ball.row(d, len(hits), len(hits) * ball.BATCH, sum(hits))


# How many batches d needs is known only once its pilot has run: Parsl calls
# this with the pilot's hits, and waits for the reduce it returns.
@join_app
def batches(d, pilot):
    n = ball.batches_needed(pilot)
    return reduce(d, *[count(d, k) for k in range(1, n + 1)])


@python_app
def plot(table, svg):
    import ball

    ball.plot(table, svg)


def main():
    config = Config(
        executors=[
            HighThroughputExecutor(
                max_workers_per_node=WORKERS,
                # The workers import ball.py from this directory.
                provider=LocalProvider(worker_init=f"export PYTHONPATH={HERE}"),
            )
        ],
        # Keep each result of an app with cache=True in runinfo/, for next time.
        memoizer=BasicMemoizer(checkpoint_mode="task_exit"),
        # Record every task in runinfo/monitoring.db.
        monitoring=MonitoringHub(),
    )
    with parsl.load(config):
        rows = [batches(d, count(d, 0)) for d in range(2, DMAX + 1)]
        # The table, here in the main program, once every row is ready.
        with open("volumes.tsv", "w") as f:
            print(ball.table([row.result() for row in rows]), file=f)
        table = os.path.abspath("volumes.tsv")
        plot(table, os.path.abspath("volumes.svg")).result()


if __name__ == "__main__":
    main()
