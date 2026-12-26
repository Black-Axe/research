# Changelog

## [Unreleased]
- Fixed: shares always add up to the bill (#57)
- Added: `summary_table()` for the group chat (#57)

## [0.6.0] - 2026-10-20
- Changed: amounts are kept in whole cents everywhere (#51)
- Removed: the `--currency` flag; tipjar is dollars only (#49)

## [0.5.0] - 2026-08-02
- Added: the extra cents of an uneven split go to the first people (#44)
- Fixed: splitting between 0 people now raises `InvalidSplit` (#42)
