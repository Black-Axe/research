Add the command `report [--today DATE]`, printing exactly these five lines:
    Saved: $X
    Target: $T by DATE
    Status: STATE ($D)            (D is saved minus expected, e.g. -$45.00)
    Needed per month: $N
    Projected: DATE               (or "Projected: unknown" when there is no projection)
Also add `import FILE`, which imports a CSV file into the data file and prints `Imported A, skipped S`. A missing or
bad CSV file is an error like the others.
