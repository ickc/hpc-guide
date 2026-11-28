// The volume of the unit ball in d dimensions: for each d, a pilot batch, a plan
// that reads it, as many batches as the plan says, and a reduce; then the table,
// and its plot.
params {
    // The largest dimension.
    dmax: Integer = 12
}

process PILOT {
    conda "${moduleDir}/envs/count.yml"

    input:
    val d

    output:
    tuple val(d), path('pilot.txt')

    script:
    """
    ball.py count ${d} 0 > pilot.txt
    """
}

process PLAN {
    input:
    tuple val(d), path(pilot)

    output:
    tuple val(d), stdout

    script:
    """
    ball.py plan ${pilot}
    """
}

process COUNT {
    conda "${moduleDir}/envs/count.yml"

    input:
    tuple val(d), val(k)

    output:
    tuple val(d), path('count.txt')

    script:
    """
    ball.py count ${d} ${k} > count.txt
    """
}

process REDUCE {
    input:
    tuple val(d), path('count*.txt')

    output:
    path 'volume.txt'

    script:
    """
    ball.py reduce ${d} count*.txt > volume.txt
    """
}

process TABLE {
    input:
    path 'volume*.txt'

    output:
    path 'volumes.tsv'

    script:
    """
    ball.py table volume*.txt > volumes.tsv
    """
}

process PLOT {
    conda "${moduleDir}/envs/plot.yml"

    input:
    path table

    output:
    path 'volumes.svg'

    script:
    """
    ball.py plot ${table} volumes.svg
    """
}

workflow {
    main:
    dims = channel.of(2..params.dmax)
    plans = PLAN(PILOT(dims))
    // One item per batch, each with a key that says how many batches its d has.
    batches = plans.flatMap { d, n ->
        def size = n.trim().toInteger()
        (1..size).collect { k -> tuple(groupKey(d, size), k) }
    }
    // Each d's batches, grouped as soon as the last of them is counted.
    volumes = REDUCE(COUNT(batches).groupTuple())
    table = TABLE(volumes.collect())
    plot = PLOT(table)

    publish:
    table = table
    plot = plot
}

output {
    table {
        path '.'
    }
    plot {
        path '.'
    }
}
