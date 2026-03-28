#!/usr/bin/env python3
"""
fermentation_model.py — Fit a fermentation curve model and detect deviations.

Usage:
  # Fit a model from a completed log file:
  python tools/fermentation_model.py fit --log logs/fix-001-yeast-series.md --vessel A

  # Predict terminal gravity and completion time from partial fermentation data:
  python tools/fermentation_model.py predict --og 1.068 --readings "0:1.068,24:1.045,48:1.028"

  # Check if a live fermentation is on track (alert mode):
  python tools/fermentation_model.py check \
    --og 1.068 --fg-target 1.012 \
    --readings "0:1.068,24:1.045,48:1.028,72:1.019" \
    --threshold 0.004

Model: exponential decay  SG(t) = FG + (OG - FG) * exp(-k * t)
Fitted parameters: k (rate constant, per hour)
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

INNOVATION_DIR = Path(__file__).resolve().parent.parent  # brewing/innovation/
REPO_ROOT = INNOVATION_DIR                               # resolve log paths relative to innovation/


# ---------------------------------------------------------------------------
# Model functions
# ---------------------------------------------------------------------------

def sg_at_time(t: float, og: float, fg: float, k: float) -> float:
    """Predicted gravity at time t hours."""
    return fg + (og - fg) * math.exp(-k * t)


def fit_model(times: list[float], gravities: list[float]) -> tuple[float, float, float]:
    """
    Fit exponential decay model to (time, gravity) observations.
    Returns (og_fit, fg_fit, k) where og_fit and fg_fit are estimated from
    the data endpoints; k is fitted via least-squares in log space.

    Simple closed-form approximation:
      OG = first reading
      FG = last reading (if fermentation appears terminal) or estimated
      k = mean of -ln((SG(t) - FG) / (OG - FG)) / t for all t > 0
    """
    if len(times) < 2:
        raise ValueError("Need at least 2 readings to fit a model")

    og = gravities[0]
    fg_est = gravities[-1]  # last reading as FG estimate

    # Avoid log of zero or negative
    k_values = []
    for t, sg in zip(times[1:], gravities[1:]):
        if t <= 0:
            continue
        ratio = (sg - fg_est) / (og - fg_est)
        if ratio <= 0:
            continue
        k_values.append(-math.log(ratio) / t)

    if not k_values:
        raise ValueError("Could not estimate k from the provided readings")

    k = sum(k_values) / len(k_values)
    return og, fg_est, k


def predict_completion(og: float, fg_target: float, k: float, threshold: float = 0.001) -> float:
    """
    Predict the time (hours) at which gravity reaches fg_target + threshold.
    Returns hours from pitch.
    """
    target_sg = fg_target + threshold
    if (og - fg_target) <= 0:
        return 0.0
    ratio = (target_sg - fg_target) / (og - fg_target)
    if ratio <= 0:
        return 0.0
    return -math.log(ratio) / k


def rmse(times: list[float], gravities: list[float], og: float, fg: float, k: float) -> float:
    predicted = [sg_at_time(t, og, fg, k) for t in times]
    sq_errors = [(p - a) ** 2 for p, a in zip(predicted, gravities)]
    return math.sqrt(sum(sq_errors) / len(sq_errors))


# ---------------------------------------------------------------------------
# Log parsing
# ---------------------------------------------------------------------------

def parse_fermentation_table(log_text: str, vessel: str | None = None) -> list[tuple[float, float]]:
    """
    Extract (time_hours_from_pitch, gravity) pairs from a derivation log.
    Handles both single-vessel and multi-vessel (fix series) tables.
    """
    # Find the fermentation section
    m = re.search(r"### Fermentation\n(.+?)(?=\n###|\n---|\Z)", log_text, re.DOTALL)
    if not m:
        raise ValueError("No '### Fermentation' section found in log")

    table_text = m.group(1)
    rows = []

    # Find column indices from header
    header_match = re.search(r"\| Date \|(.+)\|", table_text)
    if not header_match:
        raise ValueError("Could not parse fermentation table header")

    header_cols = [c.strip() for c in header_match.group(1).split("|")]

    # Find gravity column index
    if vessel:
        # Multi-vessel: find column matching vessel name (e.g., "A (US-05)")
        grav_col_idx = None
        for i, col in enumerate(header_cols):
            if vessel.upper() in col.upper():
                grav_col_idx = i
                break
        if grav_col_idx is None:
            raise ValueError(f"Vessel '{vessel}' not found in table headers: {header_cols}")
    else:
        # Single-vessel: gravity is the second column (index 0 in header_cols after Date)
        grav_col_idx = 0  # first column after Date

    pitch_date = None
    for line in table_text.splitlines():
        if not line.startswith("|") or re.match(r"^\|[-| ]+\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or cells[0] == "Date":
            continue

        date_str = cells[0]
        if not re.match(r"\d{4}-\d{2}-\d{2}", date_str):
            continue

        from datetime import datetime
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            continue

        # Parse gravity value
        # header_cols has columns after Date; cells[1:] correspond to them
        data_cells = cells[1:]
        if grav_col_idx >= len(data_cells):
            continue

        grav_str = data_cells[grav_col_idx]
        # Extract gravity value (e.g., "1.045" or "1.045 | 1.047")
        grav_match = re.search(r"1\.\d{3}", grav_str)
        if not grav_match:
            continue
        grav = float(grav_match.group())

        if pitch_date is None:
            pitch_date = date
            rows.append((0.0, grav))
        else:
            hours = (date - pitch_date).total_seconds() / 3600
            rows.append((hours, grav))

    return rows


def parse_readings_arg(readings_str: str) -> list[tuple[float, float]]:
    """Parse 'hour:gravity,hour:gravity,...' format."""
    pairs = []
    for item in readings_str.split(","):
        h, _, sg = item.partition(":")
        try:
            pairs.append((float(h.strip()), float(sg.strip())))
        except ValueError:
            pass
    return sorted(pairs)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_fit(args):
    log_path = REPO_ROOT / args.log
    if not log_path.exists():
        print(f"Error: log file not found: {log_path}")
        sys.exit(1)

    log_text = log_path.read_text()
    readings = parse_fermentation_table(log_text, args.vessel)

    if len(readings) < 2:
        print("Error: insufficient readings to fit model (need ≥ 2)")
        sys.exit(1)

    times = [r[0] for r in readings]
    gravities = [r[1] for r in readings]

    og, fg_est, k = fit_model(times, gravities)
    error = rmse(times, gravities, og, fg_est, k)
    t_complete = predict_completion(og, fg_est, k)

    print(f"\nFermentation Model Fit")
    print(f"{'─'*40}")
    print(f"OG (observed):     {og:.4f}")
    print(f"FG (estimated):    {fg_est:.4f}")
    print(f"Rate constant k:   {k:.5f} / hour")
    print(f"Apparent attenuation: {(og - fg_est) / (og - 1.0) * 100:.1f}%")
    print(f"Predicted terminal: {t_complete:.1f} hours ({t_complete/24:.1f} days)")
    print(f"Model RMSE:        {error:.4f} SG")

    print(f"\nPredicted curve:")
    print(f"{'Hours':>8}  {'Predicted SG':>14}  {'Observed SG':>12}")
    print(f"{'─'*38}")
    for t, sg in readings:
        pred = sg_at_time(t, og, fg_est, k)
        print(f"{t:8.0f}  {pred:14.4f}  {sg:12.4f}")


def cmd_predict(args):
    readings = parse_readings_arg(args.readings)
    if not readings:
        print("Error: could not parse --readings argument")
        sys.exit(1)

    times = [r[0] for r in readings]
    gravities = [r[1] for r in readings]

    og, fg_est, k = fit_model(times, gravities)
    t_complete = predict_completion(og, fg_est, k)

    print(f"\nFermentation Prediction")
    print(f"{'─'*40}")
    print(f"OG:                {og:.4f}")
    print(f"Estimated FG:      {fg_est:.4f}")
    print(f"Rate constant k:   {k:.5f} / hour")
    print(f"Predicted terminal: {t_complete:.1f} h ({t_complete/24:.1f} days from pitch)")

    for future_h in [24, 48, 72, 96, 120, 144, 168]:
        if future_h > times[-1]:
            sg = sg_at_time(future_h, og, fg_est, k)
            print(f"  SG at {future_h:3d}h:  {sg:.4f}")


def cmd_check(args):
    """
    Alert mode: compare actual readings against model predictions.
    Exits with code 2 if deviation exceeds threshold (for CI/monitoring hooks).
    """
    readings = parse_readings_arg(args.readings)
    if not readings:
        print("Error: could not parse --readings argument")
        sys.exit(1)

    og = args.og
    fg_target = args.fg_target
    threshold = args.threshold

    # Build model from all available readings
    times = [r[0] for r in readings]
    gravities = [r[1] for r in readings]

    og_fit, fg_est, k = fit_model(times, gravities)

    print(f"\nFermentation Alert Check")
    print(f"{'─'*50}")
    print(f"OG: {og:.4f}  FG target: {fg_target:.4f}  Alert threshold: ±{threshold:.4f} SG")
    print(f"Fitted rate k: {k:.5f} / hour  Estimated FG: {fg_est:.4f}")

    alert_triggered = False
    print(f"\n{'Hours':>8}  {'Actual SG':>10}  {'Predicted':>10}  {'Delta':>8}  Status")
    print("─" * 56)

    for t, sg_actual in readings:
        sg_pred = sg_at_time(t, og, fg_target, k)
        delta = sg_actual - sg_pred
        if abs(delta) > threshold:
            status = "⚠ ALERT"
            alert_triggered = True
        else:
            status = "OK"
        print(f"{t:8.0f}  {sg_actual:10.4f}  {sg_pred:10.4f}  {delta:+8.4f}  {status}")

    t_complete = predict_completion(og, fg_target, k)
    print(f"\nPredicted completion: {t_complete:.1f} h ({t_complete/24:.1f} days)")

    if alert_triggered:
        print("\n⚠ ALERT: fermentation deviating from model beyond threshold.")
        print("  Possible causes: temperature excursion, yeast stress, infection, wrong FG target.")
        print("  Action: take a gravity reading, check fermentation temperature, inspect for off-aromas.")
        sys.exit(2)
    else:
        print("\nFermentation is on track.")


def main():
    parser = argparse.ArgumentParser(description="Brewing Algebra fermentation curve model.")
    sub = parser.add_subparsers(dest="command", required=True)

    # fit
    p_fit = sub.add_parser("fit", help="Fit model from a derivation log file")
    p_fit.add_argument("--log", required=True, help="Path to derivation log (relative to repo root)")
    p_fit.add_argument("--vessel", help="Vessel label for multi-vessel logs (e.g. 'A')")

    # predict
    p_pred = sub.add_parser("predict", help="Predict terminal gravity and timeline from readings")
    p_pred.add_argument(
        "--readings",
        required=True,
        help="Comma-separated hour:gravity pairs, e.g. '0:1.068,24:1.045,48:1.028'",
    )

    # check (alert mode)
    p_check = sub.add_parser("check", help="Alert if fermentation deviates from model")
    p_check.add_argument("--og", type=float, required=True)
    p_check.add_argument("--fg-target", type=float, required=True)
    p_check.add_argument(
        "--readings",
        required=True,
        help="Comma-separated hour:gravity pairs",
    )
    p_check.add_argument(
        "--threshold",
        type=float,
        default=0.004,
        help="Alert threshold in SG units (default: 0.004)",
    )

    args = parser.parse_args()

    if args.command == "fit":
        cmd_fit(args)
    elif args.command == "predict":
        cmd_predict(args)
    elif args.command == "check":
        cmd_check(args)


if __name__ == "__main__":
    main()
