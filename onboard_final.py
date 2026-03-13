"""
ATTENDR — Final Onboarding Script
Correctly extracts embedded images from modern Excel (xlsx) files.

The mapping is:
  Excel row 2 → image1.png → student row 0 (Bowya shree M, 24BAE013)
  Excel row 3 → image2.png → student row 1
  ...sequential, 1:1 match

Usage:
    python onboard_final.py --file stud_data.xlsx
    python onboard_final.py --file stud_data.xlsx --save-photos   # also saves photos to /photos folder
"""

import argparse, os, sys, re, zipfile, io
import xml.etree.ElementTree as ET
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.database import init_db, upsert_student
from core.face_engine import generate_encoding_from_bytes


def extract_dept_code(roll: str) -> str:
    match = re.search(r'\d{2}([A-Z]{2,4})\d+', str(roll).strip().upper())
    return match.group(1) if match else 'UNKNOWN'


def extract_image_map(xlsx_path: str) -> dict:
    """
    Returns dict: { row_index_0based: image_bytes }
    Reads modern Excel rich-value image embedding format.
    """
    with zipfile.ZipFile(xlsx_path) as zf:

        # Step 1: rId → image filename
        rels_xml  = zf.read('xl/richData/_rels/richValueRel.xml.rels').decode()
        rels_root = ET.fromstring(rels_xml)
        r_ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        rid_to_img = {}
        for rel in rels_root:
            rid      = rel.get('Id')
            img_file = rel.get('Target').split('/')[-1]   # image1.png
            rid_to_img[rid] = img_file

        # Step 2: ordered list of rIds (position = metadata index)
        rvrel_xml  = zf.read('xl/richData/richValueRel.xml').decode()
        rvrel_root = ET.fromstring(rvrel_xml)
        ordered_rids = [rel.get(f'{{{r_ns}}}id') for rel in rvrel_root]
        idx_to_img = {i: rid_to_img[rid]
                      for i, rid in enumerate(ordered_rids)
                      if rid in rid_to_img}

        # Step 3: sheet XML → find cells with 'vm' attribute (image cells)
        sheet_xml  = zf.read('xl/worksheets/sheet1.xml').decode()
        sheet_root = ET.fromstring(sheet_xml)
        x_ns = {'x': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        row_to_meta = {}   # excel_row_number → metadata_idx (0-based)
        for row_el in sheet_root.findall('.//x:row', x_ns):
            row_num = int(row_el.get('r'))
            for cell in row_el.findall('x:c', x_ns):
                vm = cell.get('vm')
                if vm is not None:
                    row_to_meta[row_num] = int(vm) - 1   # vm is 1-based
                    break

        # Step 4: build final map: 0-based student index → image bytes
        # Excel row 2 = student index 0 (row 1 is header)
        result = {}
        for excel_row, meta_idx in sorted(row_to_meta.items()):
            student_idx = excel_row - 2   # 0-based
            img_filename = idx_to_img.get(meta_idx)
            if img_filename:
                img_path = f'xl/media/{img_filename}'
                if img_path in zf.namelist():
                    result[student_idx] = zf.read(img_path)

    return result


def run(xlsx_path: str, save_photos: bool = False):
    print("\n" + "═"*55)
    print("  ATTENDR — Excel Onboarding (with embedded photos)")
    print("═"*55)

    # ── Read student data ────────────────────────────────────────
    print("\n[1/4] Reading Excel...")
    df = pd.read_excel(xlsx_path)
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    for col in list(df.columns):
        if 'roll' in col and col != 'roll_number':
            df.rename(columns={col: 'roll_number'}, inplace=True)
    print(f"  ✓ {len(df)} students | Columns: {list(df.columns)}")

    # ── Extract images ───────────────────────────────────────────
    print("\n[2/4] Extracting embedded photos from Excel...")
    image_map = extract_image_map(xlsx_path)
    print(f"  ✓ {len(image_map)} photos extracted")

    if save_photos:
        os.makedirs('photos', exist_ok=True)

    # ── Init DB ──────────────────────────────────────────────────
    print("\n[3/4] Initializing database...")
    init_db()

    # ── Enroll students ──────────────────────────────────────────
    print("\n[4/4] Generating face encodings & enrolling...\n")
    ok = no_photo = no_face = errors = 0

    for idx, row in df.iterrows():
        roll = str(row.get('roll_number', '')).strip().upper()
        name = str(row.get('name', '')).strip()
        sno  = int(row.get('sno', idx + 1)) if 'sno' in row else idx + 1

        if not roll or not name or roll.upper() == 'NAN':
            errors += 1
            continue

        dept      = extract_dept_code(roll)
        img_bytes = image_map.get(idx)

        if img_bytes is None:
            no_photo += 1
            upsert_student(sno, name, roll, dept, None)
            print(f"  ○  [{idx+1:3}] {roll:<12} {name[:28]:<28} → no photo")
            continue

        # Optionally save photo to disk
        if save_photos:
            photo_path = os.path.join('photos', f'{roll}.png')
            with open(photo_path, 'wb') as f:
                f.write(img_bytes)

        # Generate face encoding
        encoding = generate_encoding_from_bytes(img_bytes)

        if encoding is None:
            no_face += 1
            upsert_student(sno, name, roll, dept, None)
            print(f"  ✗  [{idx+1:3}] {roll:<12} {name[:28]:<28} → no face detected")
        else:
            ok += 1
            upsert_student(sno, name, roll, dept, encoding)
            print(f"  ✓  [{idx+1:3}] {roll:<12} {name[:28]:<28} ({dept}) → encoded ✓")

    # ── Summary ──────────────────────────────────────────────────
    print("\n" + "─"*55)
    print(f"  ✅  Enrolled with face encoding : {ok}")
    print(f"  ○   Enrolled, no photo found   : {no_photo}")
    print(f"  ✗   Photo found, no face in it : {no_face}")
    print(f"  ✗   Errors / skipped           : {errors}")
    print(f"  ─────────────────────────────────")
    print(f"  Total students processed       : {len(df)}")
    print("─"*55)

    if ok > 0:
        print(f"\n✅ Done! Run:  python app.py  and open http://localhost:5000\n")
    if no_face > 0:
        print(f"⚠️  {no_face} photos had no detectable face.")
        print("   Check those students' photos — ensure clear frontal face, good lighting.\n")


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--file',        required=True, help='Excel file (stud_data.xlsx)')
    p.add_argument('--save-photos', action='store_true', help='Also save photos to ./photos/ folder')
    a = p.parse_args()
    run(a.file, a.save_photos)
