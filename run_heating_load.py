"""Raumweise Heizlastberechnung fuer die Gebaeude GMH, KMH und MMH.

Aufruf:
    python run_heating_load.py                    # alle drei Gebaeudetypen
    python run_heating_load.py --mfh GMH KMH      # Auswahl
    python run_heating_load.py --bak 79_90        # andere B_00-Datei (Baualtersklasse)
    python run_heating_load.py --output results   # CSV-Ausgabe in Ordner 'results'
"""

from __future__ import annotations

import argparse
import os

import numpy as np

from heating_load import calc_heatload, load_building_inputs

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INPUT_DIR = os.path.join(HERE, "data")
MFH_TYPES = ["GMH", "KMH", "MMH"]


def run(mfh: str, input_dir: str, bak: str):
    inp = load_building_inputs(input_dir, mfh, bak=bak)
    result = calc_heatload(inp)

    print(f"\n=== Heizlastberechnung {mfh} (BAK {bak}) ===")
    print(f"  Quelldatei          : {os.path.basename(inp.source_files['heizlast'])}")
    print(f"  PLZ / Norm-Temperatur: {inp.plz} / {inp.t_amb_nom_max:.1f} °C")
    print(f"  Heiz-Solltemperatur : {inp.t_heat_set:.1f} °C  ->  dT_nom = {result.dT_nom:.1f} K")
    print(f"  U-Werte (Fns/Wnd/Dck/Bdn): {inp.u_values[:4]}")
    print(f"  Anzahl Raeume       : {len(result.room_numbers)}")
    header = f"  {'Raum':>5} | {'Heizlast [W]':>13}"
    print(header)
    print("  " + "-" * len(header.strip()))
    for rn, q in zip(result.room_numbers, result.heatload_room):
        print(f"  {rn:>5} | {q:>13.1f}")
    print("  " + "-" * len(header.strip()))
    print(f"  {'Summe':>5} | {result.heatload_total:>13.1f} W")
    print(f"  Kesselleistung (gerundet auf 2,5 kW): {result.heatload_boiler/1000:.1f} kW")
    return inp, result


def write_csv(results, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    for inp, res in results:
        path = os.path.join(output_dir, f"heizlast_{inp.mfh}.csv")
        arr = np.column_stack([res.room_numbers, res.heatload_room])
        with open(path, "w", encoding="utf-8") as f:
            f.write("Raum-Nr.;Heizlast [W]\n")
            for rn, q in arr:
                f.write(f"{rn};{q:.1f}\n")
            f.write(f"Summe;{res.heatload_total:.1f}\n")
            f.write(f"Kesselleistung [W];{res.heatload_boiler:.0f}\n")
        print(f"  CSV geschrieben: {path}")


def main():
    parser = argparse.ArgumentParser(description="Raumweise Heizlastberechnung")
    parser.add_argument("--mfh", nargs="+", default=MFH_TYPES, choices=MFH_TYPES,
                        help="Gebaeudetyp(en): GMH, KMH, MMH (Standard: alle)")
    parser.add_argument("--input-dir", default=DEFAULT_INPUT_DIR, help="Ordner mit den Excel-Eingabedaten")
    parser.add_argument("--bak", default="58_70", choices=["58_70", "79_90"],
                        help="Baualtersklasse -> waehlt die B_00-Datei")
    parser.add_argument("--output", default=None, help="Ordner fuer CSV-Ausgabe (optional)")
    args = parser.parse_args()

    results = [run(mfh, args.input_dir, args.bak) for mfh in args.mfh]
    if args.output:
        write_csv(results, args.output)


if __name__ == "__main__":
    main()
