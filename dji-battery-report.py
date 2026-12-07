#!/usr/bin/env python3.12
# Copyright (c) 2026 Sean
# SPDX-License-Identifier: MIT

import os
import re
import sys
import json
import csv
import subprocess
from pathlib import Path
from collections import defaultdict
from datetime import datetime

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
except ImportError:
    canvas = None
    mm = None


API_KEY = os.environ.get("DJI_API_KEY")

CONFIG_FILE = Path.home() / ".dji-battery-names.json"
REPORT_DIR = Path.home() / "DJI-Battery-Reports"


def load_names():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            pass
    return {}


def save_names(names):
    CONFIG_FILE.write_text(json.dumps(names, indent=2))


def flight_datetime(filename):
    """
    Extract date/time from names such as:
    FlightRecord_2026-09-11_[14-21-31].txt
    """
    m = re.search(
        r"(\d{4})-(\d{2})-(\d{2}).*?\[(\d{2})-(\d{2})-(\d{2})\]",
        filename,
    )

    if m:
        try:
            return datetime(
                int(m.group(1)),
                int(m.group(2)),
                int(m.group(3)),
                int(m.group(4)),
                int(m.group(5)),
                int(m.group(6)),
            )
        except ValueError:
            pass

    # Fallback to date only.
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", filename)
    if m:
        try:
            return datetime(
                int(m.group(1)),
                int(m.group(2)),
                int(m.group(3)),
            )
        except ValueError:
            pass

    return None


def assign_names(batteries, names):
    """
    Assign unlimited sequential friendly names independently per drone model.

    Existing mappings are retained only when they match the CURRENT parsed
    drone model and end in "Battery N".  This also repairs mappings created by
    older buggy versions that accidentally embedded the whole hardware report
    into the model name.
    """
    models = defaultdict(list)

    for serial, data in batteries.items():
        models[data["model"]].append(serial)

    changed = False

    for model, serials in models.items():
        prefix = f"{model} Battery "
        used_numbers = set()

        # Validate mappings for batteries actually present in this model.
        # Any stale/malformed mapping is removed and will be reassigned below.
        for serial in serials:
            friendly = names.get(serial)
            valid = False

            if isinstance(friendly, str) and friendly.startswith(prefix):
                suffix = friendly[len(prefix):]
                if suffix.isdigit() and int(suffix) >= 1:
                    used_numbers.add(int(suffix))
                    valid = True

            if friendly is not None and not valid:
                del names[serial]
                changed = True

        # New/repaired batteries are numbered by first appearance in the logs.
        serials.sort(
            key=lambda s: (
                batteries[s]["first_date"] or datetime.max,
                s,
            )
        )

        for serial in serials:
            if serial in names:
                continue

            number = 1
            while number in used_numbers:
                number += 1

            names[serial] = f"{model} Battery {number}"
            used_numbers.add(number)
            changed = True

    if changed:
        save_names(names)

    return names


def parse_hardware(file_path):
    result = subprocess.run(
        [
            "djirecord",
            "--hardware",
            "--api-key",
            API_KEY,
            str(file_path),
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )

    if result.returncode != 0:
        return None, result.stderr.strip()

    return result.stdout, None


def first_match(pattern, text, flags=0):
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None


def make_pdf(pdf_path, models, names, generated):
    if canvas is None:
        print("PDF skipped: reportlab is not installed.")
        print("Install with:")
        print("  python3 -m pip install --user reportlab")
        return False

    # iPhone 17 Pro-like physical proportions: 71.9 mm x 150 mm.
    PAGE_W = 71.9 * mm
    PAGE_H = 150.0 * mm

    margin = 5 * mm
    usable_w = PAGE_W - 2 * margin

    c = canvas.Canvas(str(pdf_path), pagesize=(PAGE_W, PAGE_H))

    def new_page():
        c.showPage()

    for model_index, model in enumerate(sorted(models)):
        rows = models[model]

        rows = sorted(
            rows,
            key=lambda item: (
                item[1]["cycles"] if item[1]["cycles"] is not None else 999999,
                item[1]["last_date"] or datetime.min,
                names.get(item[0], item[0]),
            ),
        )

        valid_cycles = [
            data["cycles"]
            for _, data in rows
            if data["cycles"] is not None
        ]

        lowest = min(valid_cycles) if valid_cycles else None

        use_next = [
            names.get(serial, serial)
            for serial, data in rows
            if lowest is not None and data["cycles"] == lowest
        ]

        if model_index > 0:
            new_page()

        y = PAGE_H - 7 * mm

        c.setFont("Helvetica-Bold", 14)
        c.drawString(margin, y, "DJI Battery Report")
        y -= 6 * mm

        c.setFont("Helvetica", 7)
        c.drawString(margin, y, model)
        c.drawRightString(PAGE_W - margin, y, generated.strftime("%d %b %Y"))
        y -= 7 * mm

        # USE NEXT panel
        panel_h = 18 * mm
        c.roundRect(
            margin,
            y - panel_h,
            usable_w,
            panel_h,
            2.5 * mm,
            stroke=1,
            fill=0,
        )

        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin + 3 * mm, y - 5 * mm, "USE NEXT")

        c.setFont("Helvetica-Bold", 7.5)

        if use_next:
            display = ", ".join(
                n.replace(model + " ", "")
                for n in use_next
            )
        else:
            display = "No cycle data"

        # Wrap use-next text if needed.
        max_chars = 32
        lines = []
        while len(display) > max_chars:
            cut = display.rfind(", ", 0, max_chars)
            if cut == -1:
                cut = max_chars
            lines.append(display[:cut].strip(" ,"))
            display = display[cut:].strip(" ,")
        if display:
            lines.append(display)

        yy = y - 10 * mm
        for line in lines[:2]:
            c.drawString(margin + 3 * mm, yy, line)
            yy -= 3.8 * mm

        if lowest is not None:
            c.setFont("Helvetica", 6.2)
            c.drawString(
                margin + 3 * mm,
                y - 15 * mm,
                f"Lowest cycle count: {lowest}",
            )

        y -= panel_h + 6 * mm

        def draw_header():
            nonlocal y
            c.setFont("Helvetica-Bold", 7)
            c.drawString(margin, y, "Battery")
            c.drawRightString(PAGE_W - margin, y, "Cycles")
            y -= 3.5 * mm
            c.line(margin, y, PAGE_W - margin, y)
            y -= 4 * mm

        draw_header()

        for serial, data in rows:
            # Start another phone-sized page if necessary.
            if y < 22 * mm:
                new_page()
                y = PAGE_H - 9 * mm

                c.setFont("Helvetica-Bold", 10)
                c.drawString(margin, y, f"{model} - continued")
                y -= 7 * mm

                draw_header()

            friendly = names.get(serial, serial)
            short_name = friendly.replace(model + " ", "")

            cycles = "?" if data["cycles"] is None else str(data["cycles"])

            c.setFont("Helvetica-Bold", 8)
            c.drawString(margin, y, short_name)
            c.drawRightString(PAGE_W - margin, y, cycles)
            y -= 4 * mm

            c.setFont("Helvetica", 6.2)

            last_used = (
                data["last_date"].strftime("%d %b %Y")
                if data["last_date"]
                else "Unknown"
            )

            c.drawString(
                margin,
                y,
                f"{data['flights']} flights   Last {last_used}",
            )
            y -= 3.4 * mm

            c.setFont("Helvetica", 5.8)
            c.drawString(margin, y, serial)
            y -= 4.3 * mm

            if (
                lowest is not None
                and data["cycles"] == lowest
            ):
                c.setFont("Helvetica-Bold", 5.8)
                c.drawRightString(PAGE_W - margin, y + 4.3 * mm, "USE NEXT")

            c.line(margin, y, PAGE_W - margin, y)
            y -= 4 * mm

        if valid_cycles and y > 20 * mm:
            highest = max(valid_cycles)

            c.setFont("Helvetica-Bold", 7)
            c.drawString(
                margin,
                y,
                f"Cycle spread: {highest - lowest}",
            )
            y -= 4 * mm

            c.setFont("Helvetica", 5.8)
            c.drawString(
                margin,
                y,
                "Prefer the lowest-cycle battery until the pack catches up.",
            )

    c.save()
    return True


def main():
    if not API_KEY:
        print("DJI_API_KEY is not set.")
        print()
        print("Set it with:")
        print("  export DJI_API_KEY='your-key'")
        sys.exit(1)

    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")

    files = sorted(folder.glob("*.txt"))

    if not files:
        print(f"No DJI .txt flight records found in: {folder}")
        sys.exit(1)

    batteries = defaultdict(
        lambda: {
            "flights": 0,
            "cycles": None,
            "model": "Unknown",
            "design": "",
            "first_date": None,
            "last_date": None,
            "last_charge": "",
            "temperature": "",
            "cell_deviation": "",
        }
    )

    failures = 0

    for i, file in enumerate(files, 1):
        print(
            f"\rProcessing {i}/{len(files)}: {file.name[:52]:52}",
            end="",
            flush=True,
        )

        try:
            text, error = parse_hardware(file)
        except Exception as e:
            print(f"\nError processing {file.name}: {e}")
            failures += 1
            continue

        if error:
            print(f"\nFailed: {file.name}")
            print(error)
            failures += 1
            continue

        # Match only the single Model line.  Do NOT use DOTALL here: an
        # earlier version allowed this capture to swallow the rest of the
        # hardware report, which made every battery look like a different
        # drone model and forced one PDF page per battery.
        model = first_match(
            r"(?m)^\s*Model:\s*([^\r\n]+)",
            text,
        ) or "Unknown"

        serial = first_match(
            r"BATTERY.*?Serial:\s+(\S+)",
            text,
            re.S,
        )

        if not serial:
            continue

        cycles_text = first_match(
            r"BATTERY.*?Charge cycles:\s+(\d+)",
            text,
            re.S,
        )

        design = first_match(
            r"BATTERY.*?Design cap:\s+([^\n\r]+)",
            text,
            re.S,
        )

        charge = first_match(
            r"BATTERY.*?Charge:\s+([^\n\r]+)",
            text,
            re.S,
        )

        temperature = first_match(
            r"BATTERY.*?Temperature:\s+([^\n\r]+)",
            text,
            re.S,
        )

        deviation = first_match(
            r"BATTERY.*?Cells:\s+\d+,\s+deviation\s+([^\n\r]+)",
            text,
            re.S,
        )

        when = flight_datetime(file.name)

        b = batteries[serial]

        b["model"] = model
        b["flights"] += 1

        if when:
            if b["first_date"] is None or when < b["first_date"]:
                b["first_date"] = when

            if b["last_date"] is None or when > b["last_date"]:
                b["last_date"] = when

                if charge:
                    b["last_charge"] = charge

                if temperature:
                    b["temperature"] = temperature

                if deviation:
                    b["cell_deviation"] = deviation

        if design:
            b["design"] = design

        if cycles_text is not None:
            count = int(cycles_text)
            if b["cycles"] is None or count > b["cycles"]:
                b["cycles"] = count

    print()

    names = load_names()
    names = assign_names(batteries, names)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    generated = datetime.now()
    date_string = generated.strftime("%Y-%m-%d")

    txt_file = REPORT_DIR / f"DJI-Battery-Report-{date_string}.txt"
    csv_file = REPORT_DIR / f"DJI-Battery-Report-{date_string}.csv"
    pdf_file = REPORT_DIR / f"DJI-Battery-Report-{date_string}.pdf"

    models = defaultdict(list)

    for serial, data in batteries.items():
        models[data["model"]].append((serial, data))

    report = []

    report.append("")
    report.append("DJI BATTERY ROTATION REPORT")
    report.append("=" * 96)
    report.append(
        f"Generated: {generated.strftime('%A %d %B %Y at %H:%M')}"
    )
    report.append("")

    csv_rows = []

    for model in sorted(models):
        rows = sorted(
            models[model],
            key=lambda item: (
                item[1]["cycles"]
                if item[1]["cycles"] is not None
                else 999999,
                names.get(item[0], item[0]),
            ),
        )

        valid_cycles = [
            data["cycles"]
            for _, data in rows
            if data["cycles"] is not None
        ]

        lowest = min(valid_cycles) if valid_cycles else None
        highest = max(valid_cycles) if valid_cycles else None

        report.append(model.upper())
        report.append("=" * 96)

        report.append(
            f"{'Battery':28} "
            f"{'Cycles':>6} "
            f"{'Flights':>8} "
            f"{'First used':>12} "
            f"{'Last used':>12} "
            f"{'Serial':>16}"
        )

        report.append("-" * 96)

        next_batteries = []

        for serial, data in rows:
            friendly = names.get(serial, serial)

            cycles = (
                str(data["cycles"])
                if data["cycles"] is not None
                else "?"
            )

            first_used = (
                data["first_date"].strftime("%d %b %Y")
                if data["first_date"]
                else "Unknown"
            )

            last_used = (
                data["last_date"].strftime("%d %b %Y")
                if data["last_date"]
                else "Unknown"
            )

            marker = ""

            if (
                lowest is not None
                and data["cycles"] == lowest
            ):
                marker = "  <-- USE NEXT"
                next_batteries.append(friendly)

            report.append(
                f"{friendly:28} "
                f"{cycles:>6} "
                f"{data['flights']:>8} "
                f"{first_used:>12} "
                f"{last_used:>12} "
                f"{serial:>16}"
                f"{marker}"
            )

            csv_rows.append(
                {
                    "Drone": model,
                    "Battery": friendly,
                    "Serial": serial,
                    "Cycles": cycles,
                    "Flights": data["flights"],
                    "First Used": (
                        data["first_date"].strftime("%Y-%m-%d %H:%M:%S")
                        if data["first_date"]
                        else ""
                    ),
                    "Last Used": (
                        data["last_date"].strftime("%Y-%m-%d %H:%M:%S")
                        if data["last_date"]
                        else ""
                    ),
                    "Design Capacity": data["design"],
                    "Last Charge": data["last_charge"],
                    "Temperature": data["temperature"],
                    "Cell Deviation": data["cell_deviation"],
                }
            )

        report.append("")

        if next_batteries:
            report.append("RECOMMENDED NEXT BATTERY / BATTERIES")
            for battery in next_batteries:
                report.append(f"  {battery}")
            report.append(f"  Lowest cycle count: {lowest}")

        report.append("")

        if lowest is not None and highest is not None:
            report.append(f"Cycle range: {lowest} - {highest}")
            report.append(
                f"Difference between lowest and highest: "
                f"{highest - lowest} cycles"
            )

        report.append("")
        report.append("")

    report.append("=" * 96)
    report.append(
        "Rotation rule: preferentially use batteries with the "
        "lowest DJI charge-cycle count."
    )
    report.append("=" * 96)
    report.append("")

    report_text = "\n".join(report)

    print(report_text)

    txt_file.write_text(report_text)

    with csv_file.open("w", newline="") as f:
        fieldnames = [
            "Drone",
            "Battery",
            "Serial",
            "Cycles",
            "Flights",
            "First Used",
            "Last Used",
            "Design Capacity",
            "Last Charge",
            "Temperature",
            "Cell Deviation",
        ]

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    pdf_created = make_pdf(
        pdf_file,
        models,
        names,
        generated,
    )

    print()
    print(f"TXT report: {txt_file}")
    print(f"CSV report: {csv_file}")

    if pdf_created:
        print(f"PDF report: {pdf_file}")

    if failures:
        print()
        print(f"Warning: {failures} flight log(s) could not be processed.")


if __name__ == "__main__":
    main()
