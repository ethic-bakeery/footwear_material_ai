"""
scripts/apply_reference_urls.py

Reads material_reference_urls.xlsx and updates every Material record
in the database with the correct per-property reference URLs.

Usage:
    python scripts/apply_reference_urls.py

    # Dry-run (shows what would change, touches nothing):
    python scripts/apply_reference_urls.py --dry-run

    # Custom Excel path:
    python scripts/apply_reference_urls.py --file path/to/material_reference_urls.xlsx
"""

import os
import sys
import argparse
from pathlib import Path

# ── Django bootstrap ────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from apps.materials.models import Material
import openpyxl

# ── All URL fields this script manages ──────────────────────────────────────
REF_URL_FIELDS = [
    'tensile_strength_ref_url',
    'force_ref_url',
    'elongation_ref_url',
    'flex_cycles_ref_url',
    'tear_strength_ref_url',
    'hand_feel_ref_url',
    'durability_ref_url',
    'finish_quality_ref_url',
    'overall_rating_ref_url',
    'surface_ref_url',
    'density_ref_url',
    'thickness_ref_url',
    'cost_ref_url',
    'breathability_ref_url',
    'water_resistance_ref_url',
    'flexibility_ref_url',
    'sustainability_ref_url',
]


def safe_str(value):
    """Return stripped string or None for empty / null cells."""
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


def load_reference_urls(file_path):
    """
    Read material_reference_urls.xlsx → dict keyed by material_id.
    Returns: { 'MAT-001': { 'tensile_strength_ref_url': 'https://...', ... }, ... }
    """
    wb = openpyxl.load_workbook(file_path)
    ws = wb['Material_Reference_URLs']
    rows = list(ws.values)

    if not rows:
        raise ValueError("Excel sheet is empty.")

    # Row 0 = headers
    headers = [str(h).strip() if h else '' for h in rows[0]]

    # Build column-index map
    col_index = {name: idx for idx, name in enumerate(headers)}

    missing = [f for f in ['material_id'] + REF_URL_FIELDS if f not in col_index]
    if missing:
        raise ValueError(f"Missing columns in Excel: {missing}")

    data = {}
    for row in rows[1:]:
        mat_id = safe_str(row[col_index['material_id']])
        if not mat_id:
            continue
        data[mat_id] = {
            field: safe_str(row[col_index[field]])
            for field in REF_URL_FIELDS
        }

    wb.close()
    return data


def apply_urls(ref_data, dry_run=False):
    """
    For every material_id in ref_data, find the DB record and update
    only the URL fields that have a value in the Excel file.
    Fields that are blank in Excel are left untouched (not cleared).
    """
    updated_count = 0
    skipped_count = 0
    error_count   = 0
    total_fields_set = 0

    print(f"\n{'[DRY RUN] ' if dry_run else ''}Processing {len(ref_data)} materials...\n")

    for mat_id, urls in sorted(ref_data.items()):
        try:
            material = Material.objects.get(material_id=mat_id)
        except Material.DoesNotExist:
            print(f"  ✗ SKIP  {mat_id} — not found in database")
            skipped_count += 1
            continue

        fields_to_update = []
        changed_fields   = []

        for field, url in urls.items():
            if url:  # only set non-empty URLs
                current = getattr(material, field, None)
                if current != url:
                    changed_fields.append((field, current, url))
                    if not dry_run:
                        setattr(material, field, url)
                    fields_to_update.append(field)

        if fields_to_update:
            if not dry_run:
                material.save(update_fields=fields_to_update)
            total_fields_set += len(fields_to_update)
            updated_count += 1

            print(f"  ✓ {'(would update)' if dry_run else 'Updated'}  {mat_id} — {material.material_name}")
            for field, old_val, new_url in changed_fields:
                label = field.replace('_ref_url', '').replace('_', ' ').title()
                if dry_run:
                    old_display = f'"{old_val}"' if old_val else 'None'
                    print(f"       {label}: {old_display} → {new_url}")
                else:
                    print(f"       {label}: {new_url}")
        else:
            print(f"  — No change  {mat_id} — {material.material_name} (URLs already up to date)")

    print(f"\n{'─'*70}")
    print(f"  Materials updated : {updated_count}")
    print(f"  Materials skipped : {skipped_count}")
    print(f"  Errors            : {error_count}")
    print(f"  Total URL fields  : {total_fields_set}")
    if dry_run:
        print("\n  ⚠️  DRY RUN — no changes were saved to the database.")
    else:
        print("\n  ✅  All reference URLs saved to database.")
    print(f"{'─'*70}\n")


def main():
    parser = argparse.ArgumentParser(
        description='Apply per-property reference URLs to the materials database.'
    )
    parser.add_argument(
        '--file',
        type=str,
        default=None,
        help='Path to material_reference_urls.xlsx (default: looks in project root and scripts/)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview changes without saving anything to the database'
    )
    args = parser.parse_args()

    # Resolve Excel file path
    if args.file:
        file_path = Path(args.file)
    else:
        # Search common locations
        candidates = [
            BASE_DIR / 'material_reference_urls.xlsx',
            BASE_DIR / 'scripts' / 'material_reference_urls.xlsx',
            BASE_DIR / 'data' / 'material_reference_urls.xlsx',
            Path('material_reference_urls.xlsx'),
        ]
        file_path = next((p for p in candidates if p.exists()), None)
        if file_path is None:
            print(
                "❌  Could not find material_reference_urls.xlsx.\n"
                "    Place it in the project root or pass --file <path>"
            )
            sys.exit(1)

    print(f"Reading reference URLs from: {file_path}")

    try:
        ref_data = load_reference_urls(file_path)
        print(f"Loaded {len(ref_data)} materials from Excel.")
    except Exception as e:
        print(f"❌  Failed to read Excel file: {e}")
        sys.exit(1)

    apply_urls(ref_data, dry_run=args.dry_run)


if __name__ == '__main__':
    main()