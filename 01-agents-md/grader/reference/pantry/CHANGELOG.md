# Changelog

## [Unreleased]
- Added: `expiring()` lists what to use up first (#41)
- Fixed: upper-case units such as `2 KG` load again (#41)

## [0.4.0] - 2026-11-02
- Added: `best_before` column in the pantry CSV (#37)
- Fixed: blank lines in the CSV no longer crash the loader (#35)

## [0.3.0] - 2026-09-14
- Added: quantities with units, parsed by the vendored `tinyunits` (#28)
- Changed: item names are stored lower-case (#26)
