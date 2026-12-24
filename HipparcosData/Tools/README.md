# Python Tools - Catalog Management Scripts

This folder contains Python scripts for managing the HYG star catalog conversion and validation.

## Essential Scripts (Keep)

| Script | Purpose | When to Use |
|--------|---------|-------------|
| **convert_hyg.py** | Converts HYG CSV to binary catalogs | When HYG CSV is updated or format changes |
| **build_tycho2_catalogs.py** | Builds expanded HYG + non-Hipparcos Tycho-2 CSV and 250k/400k binaries | After downloading or updating the cached Tycho-2 TSV sources |
| **generate_catalog_jsons.py** | Creates JSON metadata for each .bin | After running convert_hyg.py |
| **validate_catalog.py** | Validates binary catalog integrity | When checking catalog health, debugging issues |

> **Legacy:** `generate_catalog_jsons_v1_legacy.py` is the pre-2026-08-17 JSON
> generator, kept for reference only — **do not run it**. It was superseded after
> the #006 catalog verification found it responsible for the CrA naming bug
> ("Corona Austrina"), a silent HYG-name fallback when the IAU names CSV was
> missing, and suppression of IAU-only named stars. Its defects are documented in
> the file header. The current `generate_catalog_jsons.py` hard-errors if the IAU
> names CSV (`ReferenceNotes/StarNamesFix/iau_proper_stars.csv`, gitignored — keep
> it present) is missing.

## Useful Validation Scripts (Keep)

| Script | Purpose | When to Use |
|--------|---------|-------------|
| **compare_distances.py** | Compares generated vs HYG distances | Validating distance model realism |
| **validate_generated_distances.py** | Statistical distance analysis | Detailed distance distribution comparison |
| **check_json_files.py** | Summary of all JSON files | Quick overview of generated JSONs |
| **check_generated_fields.py** | Check Version 4 fields in catalogs | Verify new fields (ID, Distance, SpectralType) |

## Optional/Debug Scripts (Keep for Reference)

| Script | Purpose | Notes |
|--------|---------|-------|
| **generate_starnames_json.py** | Creates starnames.json database | One-time use, already generated |
| **merge_constellation_lines.py** | Merges Stellarium constellation data | One-time use for starnames.json |
| **verify_names.py** | Verifies star names against reference | Optional validation of name database |
| **show_structure.py** | Displays JSON structure | Documentation/example purposes |

## Scripts to Remove (Redundant/Debug)

The following scripts were created during development/debugging and can be removed:

- ~~check_hyg_cols.py~~ - Simple CSV column lister (debug only)
- ~~check_json.py~~ - Partial JSON check (replaced by check_json_files.py)
- ~~check_my_stars.py~~ - Custom debug for MyStarfield.bin
- ~~check_struct_layout.py~~ - Struct debugging (issue resolved)
- ~~debug_struct.py~~ - Binary debugging (issue resolved)
- ~~decode_like_ksp.py~~ - Marshal debugging (issue resolved)
- ~~verify_mystarfield.py~~ - Specific file validation (use validate_catalog.py instead)

## Typical Workflow

**IMPORTANT:** Run these commands from the `HipparcosData` folder, not from the `Tools` subfolder.

```bash
# 1. Convert HYG CSV to binary catalogs (output to current directory)
python Tools\convert_hyg.py -o .

# 2. Generate JSON metadata files (input from current directory, output to current directory)
python Tools\generate_catalog_jsons.py -i . -o .

# 3. Validate the results
python Tools\validate_catalog.py hyg_v42.bin
python Tools\check_json_files.py
```

## Expanded HYG + Tycho-2 Workflow

The cached CDS VizieR responses in `Tycho2/` contain `VTmag < 9.8` and the
additional `9.8 <= VTmag <= 10.5` rows needed to reach 400k. Only Tycho rows
without a HIP cross-match are candidates. Run from `HipparcosData`:

```bash
python Tools/build_tycho2_catalogs.py -o .
python Tools/validate_catalog.py hyg_v42_tycho2_250k.bin
python Tools/validate_catalog.py hyg_v42_tycho2_400k.bin
```

Outputs:
- `hyg_v42_tycho2_400k.csv` - all valid HYG rows followed by non-Hipparcos
  Tycho-2 rows sorted brightest-first by `VTmag`.
- `hyg_v42_tycho2_250k.bin` and `hyg_v42_tycho2_400k.bin` - nested v6 catalogs;
  every valid HYG row is included in both.

Tycho photometry uses the CDS ReadMe transformations to approximate Johnson V
and B-V. Distances are unknown and stored as zero. Keep
`hyg_v42_tycho2_NOTICE.txt` with generated files: HYG is CC BY-SA 4.0 and
Tycho-2 is CC BY-NC 3.0 IGO. The builder streams binary records and uses only
the Python standard library.

## Validation Workflow (for generated catalogs)

```bash
# Check distances are realistic
python Tools\compare_distances.py

# Validate specific file
python Tools\validate_catalog.py MyStarfield.bin

# Check Version 4 fields
python Tools\check_generated_fields.py MyStarfield.bin
```
