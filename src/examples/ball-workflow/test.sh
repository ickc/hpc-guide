#!/usr/bin/env bash
# The volume of the unit ball with Snakemake, Nextflow and Parsl, each inside
# one job on 8 CPUs: the three tables are the same, byte for byte, and every
# volume is within 0.4% (four times the target error) of the exact one.
source "$(dirname "$0")/../common/testlib.sh"

clean() (
    cd "$EXAMPLE_DIR" &&
        rm -rf counts plans volumes volumes.tsv volumes.svg .snakemake \
            work results .nextflow .nextflow.log* runinfo __pycache__
)
at_exit clean

for engine in snakemake nextflow parsl; do
    conda_env "environment-$engine.yml" "$engine"
    clean
    batch "job-$engine.sh"
    expect_output '^12[[:space:]]+46[[:space:]]+3087007744[[:space:]]'
    table=volumes.tsv
    [[ $engine == nextflow ]] && table=results/volumes.tsv
    cp "$EXAMPLE_DIR/$table" "$WORK/$engine.tsv"
done

cmp "$WORK/snakemake.tsv" "$WORK/nextflow.tsv" || fail "Snakemake and Nextflow made different tables"
cmp "$WORK/snakemake.tsv" "$WORK/parsl.tsv" || fail "Snakemake and Parsl made different tables"
[[ $(wc -l <"$WORK/snakemake.tsv") -eq 12 ]] || fail "the table does not have a row for every d from 2 to 12"
# Columns 5 and 6 are the estimate and the exact volume.
awk -F '\t' 'NR > 1 && ($5 / $6 - 1 > 0.004 || $5 / $6 - 1 < -0.004) { bad = 1; print "d = " $1 ": " $5 " against " $6 }
    END { exit bad }' "$WORK/snakemake.tsv" || fail "a volume is further than 0.4% from the exact value"
