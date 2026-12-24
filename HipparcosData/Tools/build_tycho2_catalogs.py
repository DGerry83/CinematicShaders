#!/usr/bin/env python3
"""Build nested HYG v42 + non-Hipparcos Tycho-2 catalogs.

The expanded CSV retains every HYG row accepted by convert_hyg.py, followed by
Tycho-only stars ordered by VT magnitude. Binary files reuse the existing v6
parser and writer and are streamed from the expanded CSV.

Tycho-2 (I/259/tyc2) is CC BY-NC 3.0 IGO. See Tycho2/ReadMe and
hyg_v42_tycho2_NOTICE.txt. HYG v42 is CC BY-SA 4.0.
"""
import argparse
import csv
import heapq
import math
import os
from typing import NamedTuple, Optional

from convert_hyg import FLAG_IS_HERO, parse_star, write_catalog

CATALOG_SIZES = (250000, 400000)
EXTRA_FIELDS = ('source', 'tyc', 'BTmag', 'VTmag')


class TychoStar(NamedTuple):
    vt: float
    tyc1: int
    tyc2: int
    tyc3: int
    ra_deg: float
    dec_deg: float
    pmra: Optional[float]
    pmdec: Optional[float]
    bt: Optional[float]
    mag: float
    color_index: Optional[float]


def optional_float(value):
    value = value.strip()
    return float(value) if value else None


def tycho_rows(paths):
    seen = set()
    for path in paths:
        with open(path, 'r', encoding='utf-8', newline='') as source:
            lines = (line for line in source if line.strip() and not line.startswith('#'))
            reader = csv.DictReader(lines, delimiter='\t')
            required = {'TYC1', 'TYC2', 'TYC3', 'HIP', 'RAmdeg', 'DEmdeg',
                        'pmRA', 'pmDE', 'BTmag', 'VTmag'}
            missing = required.difference(reader.fieldnames or ())
            if missing:
                raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")

            for row in reader:
                if not row['TYC1'].strip().isdigit():
                    continue
                if row['HIP'].strip():
                    continue

                identifier = (int(row['TYC1']), int(row['TYC2']), int(row['TYC3']))
                if identifier in seen:
                    continue
                seen.add(identifier)

                if not row['RAmdeg'].strip() or not row['DEmdeg'].strip():
                    continue

                vt = float(row['VTmag'])
                bt = optional_float(row['BTmag'])
                color_index = 0.850 * (bt - vt) if bt is not None else None
                mag = vt - 0.090 * (bt - vt) if bt is not None else vt
                yield TychoStar(
                    vt=vt,
                    tyc1=identifier[0],
                    tyc2=identifier[1],
                    tyc3=identifier[2],
                    ra_deg=float(row['RAmdeg']),
                    dec_deg=float(row['DEmdeg']),
                    pmra=optional_float(row['pmRA']),
                    pmdec=optional_float(row['pmDE']),
                    bt=bt,
                    mag=mag,
                    color_index=color_index,
                )


def sort_key(star):
    return star.vt, star.tyc1, star.tyc2, star.tyc3


def inspect_hyg(csv_path):
    with open(csv_path, 'r', encoding='utf-8', newline='') as source:
        reader = csv.DictReader(source)
        fieldnames = list(reader.fieldnames or ())
        count = 0
        max_id = 0
        hero_count = 0
        for row in reader:
            star = parse_star(row)
            if star is None:
                continue
            count += 1
            max_id = max(max_id, int(row['id']))
            if star[3] & FLAG_IS_HERO:
                hero_count += 1
    return fieldnames, count, max_id, hero_count


def format_optional(value, format_spec):
    return format(value, format_spec) if value is not None else ''


def tycho_csv_row(star, row_id, fieldnames):
    ra_rad = math.radians(star.ra_deg)
    dec_rad = math.radians(star.dec_deg)
    cos_dec = math.cos(dec_rad)
    x = math.cos(ra_rad) * cos_dec
    y = math.sin(ra_rad) * cos_dec
    z = math.sin(dec_rad)
    pmra_rad = math.radians(star.pmra / 3600000.0) if star.pmra is not None else None
    pmdec_rad = math.radians(star.pmdec / 3600000.0) if star.pmdec is not None else None

    row = {field: '' for field in fieldnames}
    row.update({
        'id': str(row_id),
        'ra': format(star.ra_deg / 15.0, '.12f'),
        'dec': format(star.dec_deg, '.12f'),
        'dist': '',
        'pmra': format_optional(star.pmra, '.1f'),
        'pmdec': format_optional(star.pmdec, '.1f'),
        'mag': format(star.mag, '.6f'),
        'ci': format_optional(star.color_index, '.6f'),
        'x': format(x, '.12f'),
        'y': format(y, '.12f'),
        'z': format(z, '.12f'),
        'rarad': format(ra_rad, '.17g'),
        'decrad': format(dec_rad, '.17g'),
        'pmrarad': format_optional(pmra_rad, '.17g'),
        'pmdecrad': format_optional(pmdec_rad, '.17g'),
        'source': 'Tycho-2 (I/259/tyc2)',
        'tyc': f'TYC {star.tyc1}-{star.tyc2}-{star.tyc3}',
        'BTmag': format_optional(star.bt, '.3f'),
        'VTmag': format(star.vt, '.3f'),
    })
    return row


def write_expanded_csv(output_path, hyg_path, fieldnames, base_count, max_id, selected):
    output_fields = fieldnames + [field for field in EXTRA_FIELDS if field not in fieldnames]
    with open(output_path, 'w', encoding='utf-8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=output_fields, lineterminator='\n')
        writer.writeheader()
        with open(hyg_path, 'r', encoding='utf-8', newline='') as source:
            for row in csv.DictReader(source):
                if parse_star(row) is None:
                    continue
                row.update({'source': 'HYG v42', 'tyc': '', 'BTmag': '', 'VTmag': ''})
                writer.writerow(row)

        for offset, star in enumerate(selected, start=1):
            writer.writerow(tycho_csv_row(star, max_id + offset, output_fields))

    expected = base_count + len(selected)
    actual = sum(1 for _ in open(output_path, 'r', encoding='utf-8')) - 1
    if actual != expected:
        raise ValueError(f"Expected {expected} CSV rows but wrote {actual}")
    print(f"Wrote {actual} CSV rows to {output_path}")


def binary_stars(csv_path, star_count):
    with open(csv_path, 'r', encoding='utf-8', newline='') as source:
        for index, row in enumerate(csv.DictReader(source)):
            if index >= star_count:
                break
            star = parse_star(row)
            if star is None:
                raise ValueError(f"CSV row {index + 2} cannot be converted: {row.get('id')}")
            yield star


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.abspath(os.path.join(script_dir, '..'))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', '-o', default=data_dir,
                        help='Output directory (default: HipparcosData)')
    parser.add_argument('--hyg', default=os.path.join(data_dir, 'hyg_v42csv', 'hyg_v42.csv'),
                        help='HYG v42 source CSV')
    parser.add_argument('--tycho-dir', default=os.path.join(data_dir, 'Tycho2'),
                        help='Directory containing the cached VizieR TSV responses')
    args = parser.parse_args()

    tycho_paths = [
        os.path.join(args.tycho_dir, 'tycho2_vt_lt_9_8.tsv'),
        os.path.join(args.tycho_dir, 'tycho2_vt_9_8_to_10_5.tsv'),
    ]
    for path in [args.hyg] + tycho_paths:
        if not os.path.isfile(path):
            parser.error(f"Source file not found: {path}")
    os.makedirs(args.output, exist_ok=True)

    fieldnames, base_count, max_id, hero_count = inspect_hyg(args.hyg)
    additions_needed = CATALOG_SIZES[-1] - base_count
    if additions_needed <= 0:
        raise ValueError('HYG base already meets the requested catalog size')

    print(f"Valid HYG base: {base_count} stars ({hero_count} named heroes)")
    print(f"Selecting {additions_needed} brightest non-Hipparcos Tycho-2 stars...")
    selected = heapq.nsmallest(
        additions_needed,
        tycho_rows(tycho_paths),
        key=sort_key,
    )
    if len(selected) != additions_needed:
        raise ValueError(f"Need {additions_needed} Tycho stars but found {len(selected)}")

    cutoff_250k = selected[CATALOG_SIZES[0] - base_count - 1].vt
    print(f"250k final Tycho VTmag: {cutoff_250k:.3f}")
    print(f"400k final Tycho VTmag: {selected[-1].vt:.3f}")

    csv_path = os.path.join(args.output, 'hyg_v42_tycho2_400k.csv')
    write_expanded_csv(csv_path, args.hyg, fieldnames, base_count, max_id, selected)

    for count in CATALOG_SIZES:
        output_path = os.path.join(args.output, f'hyg_v42_tycho2_{count // 1000}k.bin')
        write_catalog(
            output_path,
            binary_stars(csv_path, count),
            f'HYG v42 + Tycho-2 Brightest {count // 1000}k',
            hero_count=hero_count,
            read_only=True,
            star_count=count,
        )

    print('Expanded catalog generation complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
