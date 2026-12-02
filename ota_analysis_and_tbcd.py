"""
Pyro Internship Assignment - Part D: Python (Questions 13 and 14)

- Question 13: Read ota_report_sample.csv, calculate per-TIMSI delivery time slots
  (matching Part C Question 10), print the slot summary table, and save ota_slots.png.
- Question 14: Implement TBCD decoding (decode_tbcd) and encoding (encode_tbcd)
  per 3GPP TS 29.002 nibble-swapped format with 'F' filler.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"

SLOT_DEFINITIONS: List[Tuple[str, float]] = [
    ("0-5 min", 300.0),
    ("5-10 min", 600.0),
    ("10-15 min", 900.0),
    ("15-60 min", 3600.0),
    ("over 60 min", float("inf")),
]


# =============================================================================
# Question 13: OTA Delivery Slot Analysis and Chart Generation
# =============================================================================

def parse_timestamp(value: str) -> datetime | None:
    """Parse a timestamp string safely; return None if empty or invalid."""
    cleaned = (value or "").strip()
    if not cleaned or cleaned.upper() == "NULL":
        return None
    try:
        return datetime.strptime(cleaned, TIMESTAMP_FORMAT)
    except ValueError:
        return None


def assign_time_slot(delivery_seconds: float) -> str:
    """Map delivery duration in seconds to one of the five defined slots."""
    for label, upper_bound in SLOT_DEFINITIONS:
        if delivery_seconds <= upper_bound:
            return label
    return "over 60 min"


def analyze_ota_csv(csv_path: str | Path) -> Tuple[List[Dict[str, object]], List[str]]:
    """
    Read OTA report CSV, compute per-TIMSI delivery durations (first CDT to last MDT),
    classify fully delivered TIMSIs into the five slots, and return:
      (slot_rows, undelivered_timsis)

    Edge cases handled:
      - Leading/trailing whitespace in CSV cells and headers
      - FAILED statuses or NULL/empty MDT values
      - Multi-message TIMSIs (including partial failures)
      - Negative duration from clock skew (MDT < CDT)
      - Datasets where some slots have zero TIMSIs or zero delivered TIMSIs overall
    """
    timsi_records: Dict[str, List[Dict[str, object]]] = defaultdict(list)

    with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")

        for line_num, raw_row in enumerate(reader, start=2):
            row = {k.strip(): (v.strip() if v is not None else "") for k, v in raw_row.items() if k}
            timsi = row.get("TIMSI", "")
            if not timsi:
                continue

            cdt = parse_timestamp(row.get("CDT", ""))
            mdt = parse_timestamp(row.get("MDT", ""))
            status = row.get("DLR_STATUS", "").upper()

            if cdt is None:
                print(f"Warning: skipping line {line_num} for TIMSI {timsi} (invalid/missing CDT).")
                continue

            timsi_records[timsi].append({
                "cdt": cdt,
                "mdt": mdt,
                "status": status,
            })

    slot_counts: Dict[str, int] = {label: 0 for label, _ in SLOT_DEFINITIONS}
    undelivered_timsis: List[str] = []
    total_delivered = 0

    for timsi in sorted(timsi_records.keys()):
        msgs = timsi_records[timsi]
        all_delivered = all(m["status"] == "DELIVERED" and m["mdt"] is not None for m in msgs)

        if not all_delivered:
            if not any(m["status"] == "DELIVERED" and m["mdt"] is not None for m in msgs):
                undelivered_timsis.append(timsi)
            continue

        first_cdt = min(m["cdt"] for m in msgs)
        last_mdt = max(m["mdt"] for m in msgs)
        delivery_seconds = (last_mdt - first_cdt).total_seconds()

        if delivery_seconds < 0:
            print(f"Warning: negative delivery duration ({delivery_seconds}s) for TIMSI {timsi}; skipping.")
            continue

        slot = assign_time_slot(delivery_seconds)
        slot_counts[slot] += 1
        total_delivered += 1

    slot_rows: List[Dict[str, object]] = []
    running_count = 0
    for label, _ in SLOT_DEFINITIONS:
        count = slot_counts[label]
        running_count += count
        pct = round((100.0 * count / total_delivered), 2) if total_delivered > 0 else 0.0
        cum_pct = round((100.0 * running_count / total_delivered), 2) if total_delivered > 0 else 0.0
        slot_rows.append({
            "slot": label,
            "count": count,
            "percentage": pct,
            "cumulative_percentage": cum_pct,
        })

    return slot_rows, undelivered_timsis


def print_slot_table(slot_rows: List[Dict[str, object]], undelivered_timsis: List[str]) -> None:
    """Print the formatted OTA delivery slot table to stdout."""
    header = f"{'Time Slot':<14} | {'TIMSIs':>6} | {'Percentage':>11} | {'Cumulative %':>13}"
    separator = "-" * len(header)
    print("\nOTA Delivery Time Slot Distribution (Delivered TIMSIs)")
    print(separator)
    print(header)
    print(separator)
    for row in slot_rows:
        print(
            f"{row['slot']:<14} | {row['count']:>6} | "
            f"{row['percentage']:>10.2f}% | {row['cumulative_percentage']:>12.2f}%"
        )
    print(separator)
    total_delivered = sum(int(r["count"]) for r in slot_rows)
    print(f"Total delivered TIMSIs : {total_delivered}")
    print(f"Never delivered TIMSIs : {len(undelivered_timsis)} ({', '.join(undelivered_timsis) or 'None'})\n")


def save_slot_chart(slot_rows: List[Dict[str, object]], output_path: str | Path = "ota_slots.png") -> None:
    """Generate and save a bar chart of slot percentages as ota_slots.png."""
    labels = [str(r["slot"]) for r in slot_rows]
    percentages = [float(r["percentage"]) for r in slot_rows]
    counts = [int(r["count"]) for r in slot_rows]

    fig, ax = plt.subplots(figsize=(8.2, 4.6), dpi=200)
    bar_colors = ["#1B365D", "#2E5B88", "#3F7CAC", "#5E96BE", "#8CB3CE"]
    bars = ax.bar(labels, percentages, color=bar_colors, width=0.56, edgecolor="#102542", linewidth=0.7)

    ax.set_title("OTA SMS Delivery Time Distribution (Delivered TIMSIs)", fontsize=12.5, fontweight="bold", color="#1B365D", pad=14)
    ax.set_xlabel("Delivery Time Slot (First CDT to Last MDT)", fontsize=10.5, color="#222222", labelpad=8)
    ax.set_ylabel("Percentage of Delivered TIMSIs (%)", fontsize=10.5, color="#222222", labelpad=8)

    max_pct = max(percentages) if percentages else 0.0
    ax.set_ylim(0, max(55.0, max_pct + 12.0))
    ax.yaxis.grid(True, linestyle="--", alpha=0.45, color="#999999")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, pct, cnt in zip(bars, percentages, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 1.2,
            f"{pct:.2f}%\n(n={cnt})",
            ha="center",
            va="bottom",
            fontsize=9.2,
            fontweight="bold",
            color="#1B365D",
        )

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, facecolor="white")
    plt.close(fig)


# =============================================================================
# Question 14: TBCD Decoding and Encoding (3GPP TS 29.002)
# =============================================================================

def decode_tbcd(hex_string: str) -> str:
    """
    Decode a TBCD-encoded hex string into a digit string.

    Each byte stores two decimal digits with nibbles swapped:
      - low nibble  (bits 0-3) = first digit
      - high nibble (bits 4-7) = second digit, or 'F' as filler in the final byte.

    Example:
      decode_tbcd("00 01 01 21 43 65 87 F9") -> "001010123456789"
    """
    if not isinstance(hex_string, str):
        raise TypeError("hex_string must be a string.")

    cleaned = "".join(hex_string.replace(":", " ").replace("-", " ").split()).upper()
    if not cleaned:
        return ""
    if len(cleaned) % 2 != 0:
        raise ValueError(f"TBCD hex string must contain an even number of hex digits, got {len(cleaned)}.")

    digits: List[str] = []
    num_bytes = len(cleaned) // 2

    for idx in range(num_bytes):
        byte_hex = cleaned[2 * idx : 2 * idx + 2]
        high_nibble, low_nibble = byte_hex[0], byte_hex[1]

        if not low_nibble.isdigit():
            raise ValueError(f"Invalid digit '{low_nibble}' in low nibble of byte '{byte_hex}'.")
        digits.append(low_nibble)

        if high_nibble == "F":
            if idx != num_bytes - 1:
                raise ValueError(f"Filler nibble 'F' appeared before the final byte at index {idx}.")
        elif high_nibble.isdigit():
            digits.append(high_nibble)
        else:
            raise ValueError(f"Invalid digit '{high_nibble}' in high nibble of byte '{byte_hex}'.")

    return "".join(digits)


def encode_tbcd(number_string: str) -> str:
    """
    Encode a decimal digit string (such as an IMSI) into space-separated TBCD hex bytes.

    Pairs of digits are nibble-swapped into each byte. If the input has an odd number
    of digits, 'F' is placed in the high nibble of the final byte as filler.

    Example:
      encode_tbcd("001010123456789") -> "00 01 01 21 43 65 87 F9"
    """
    if not isinstance(number_string, str):
        raise TypeError("number_string must be a string.")

    cleaned = number_string.strip()
    if not cleaned:
        return ""
    if not cleaned.isdigit():
        raise ValueError("number_string must contain only decimal digits (0-9).")

    padded = cleaned + "F" if len(cleaned) % 2 == 1 else cleaned
    tbcd_bytes = [
        f"{padded[i + 1]}{padded[i]}"
        for i in range(0, len(padded), 2)
    ]
    return " ".join(tbcd_bytes)


def verify_tbcd() -> None:
    """Run verification checks on decode_tbcd and encode_tbcd."""
    sample_hex = "00 01 01 21 43 65 87 F9"
    expected_imsi = "001010123456789"

    decoded = decode_tbcd(sample_hex)
    encoded = encode_tbcd(expected_imsi)

    assert decoded == expected_imsi, f"Decode mismatch: {decoded} != {expected_imsi}"
    assert encoded == sample_hex, f"Encode mismatch: {encoded} != {sample_hex}"

    # Additional edge-case checks: even-length string, compact lowercase hex, empty input
    assert decode_tbcd("00010121436587f9") == expected_imsi
    assert encode_tbcd("40445123456789") == "04 44 15 32 54 76 98"
    assert decode_tbcd("04 44 15 32 54 76 98") == "40445123456789"
    assert decode_tbcd("") == ""
    assert encode_tbcd("") == ""

    print("TBCD Verification")
    print("-" * 55)
    print(f'decode_tbcd("{sample_hex}") -> "{decoded}"')
    print(f'encode_tbcd("{expected_imsi}") -> "{encoded}"')
    print("All TBCD assertions passed.\n")


if __name__ == "__main__":
    csv_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("ota_report_sample.csv")
    slots, never_delivered = analyze_ota_csv(csv_file)
    print_slot_table(slots, never_delivered)
    save_slot_chart(slots, "ota_slots.png")
    print("Saved bar chart to ota_slots.png\n")
    verify_tbcd()
