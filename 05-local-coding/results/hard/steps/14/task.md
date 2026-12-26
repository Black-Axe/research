Splitting the balance between goals.
- `condo/split.py`: `allocate(total_cents, weights: dict[str, int]) -> dict[str, int]` splits the total in proportion to
  the positive integer weights so the parts add up exactly. Give each name the rounded-down share, then hand the
  leftover cents one at a time to the largest remainders; ties go to the name that sorts first. Empty weights, a weight
  below 1 or a negative total raise ValueError.
- CLI: `split NAME=WEIGHT [NAME=WEIGHT ...]` splits the current total of all entries and prints one line per name,
  sorted by name: `name: $X`. A repeated name or a badly formed part is an error.
