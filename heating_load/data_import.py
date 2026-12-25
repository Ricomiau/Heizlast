"""Einlesen der Eingabedaten fuer die Heizlastberechnung.

Portiert aus Init_DataImport.m (nur die fuer die Heizlast relevanten Teile):
- B_00_*_haupt.xlsx  : Geographie (PLZ), Geometrie (Raumhoehe), Ist-Stand (U-Werte), RW (Heiz-Solltemperatur, Luftwechsel)
- B_60_Klimadaten    : Norm-Ausssentemperatur zur PLZ (DIN SPEC 12831)
- B_80_<MFH>_Heizlast: Blattweise Flaechen und Temperaturkorrekturfaktoren je Raum
"""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field

import numpy as np
import openpyxl

# Reihenfolge wie im Matlab-Code: Fenster - Wand - Decke - Boden
ORIENTATIONS = ["N", "E", "S", "W"]


@dataclass
class BuildingInputs:
    """Alle fuer die raumweise Heizlastberechnung noetigen Eingangsgroessen."""

    mfh: str  # GMH | KMH | MMH
    plz: int
    h_room: float  # lichte Raumhoehe [m]
    u_values: list[float]  # [Fenster, Wand, Decke(Dck), Boden(Bdn), ...] aus 'Ist-Stand', Zeile 'Kenngröße'
    t_heat_set: float  # Heiz-Solltemperatur [°C] (RW: TintHset)
    rel_aer: float  # Luftwechselrate [1/h] (RW: nVol)
    t_amb_nom_max: float  # Norm-Aussentemperatur [°C] zur PLZ
    win_raw: np.ndarray  # Fenster-Blatt: Raum-Nr, Flaeche, Orientierung, Faktor
    wall_raw: np.ndarray  # Wand-Blatt: Raum-Nr, Flaeche, Orientierung, Faktor
    floor_raw: np.ndarray  # Boden-Blatt: Raum-Nr, Flaeche, Faktor
    ceiling_raw: np.ndarray  # Decke-Blatt: Raum-Nr, Flaeche, Faktor
    area_raw: np.ndarray  # Flaeche-Blatt: Raum-Nr, Wohnflaeche
    build_total: np.ndarray  # Gesamt-Blatt (nur zur Info)
    source_files: dict = field(default_factory=dict)


def _sheet_values(ws) -> np.ndarray:
    """Alle Zellen eines Blatts als float-Matrix (Text/leer -> NaN), wie xlsread.

    Wie bei xlsread werden fuehrende rein-textliche Zeilen (Kopfzeilen) verworfen.
    """
    rows = []
    for row in ws.iter_rows(values_only=True):
        rows.append([np.nan if not isinstance(v, (int, float)) else float(v) for v in row])
    data = np.array(rows, dtype=float)
    # fuehrende und nachlaufende Zeilen ohne numerischen Inhalt entfernen
    # (Kopfzeilen bzw. leere formatierte Zeilen, wie bei xlsread)
    while data.shape[0] > 0 and np.all(np.isnan(data[0, :])):
        data = data[1:, :]
    while data.shape[0] > 0 and np.all(np.isnan(data[-1, :])):
        data = data[:-1, :]
    return data


def _read_sheet(path: str, name: str):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        ws = wb[name]
        data = _sheet_values(ws)
    finally:
        wb.close()
    return data


def _find_file(input_dir: str, pattern: str) -> str:
    matches = sorted(glob.glob(os.path.join(input_dir, pattern)))
    if not matches:
        raise FileNotFoundError(f"Keine Datei zu Muster '{pattern}' in {input_dir} gefunden")
    return matches[0]


def load_building_inputs(input_dir: str, mfh: str, bak: str = "58_70") -> BuildingInputs:
    """Liest alle Eingangsdaten fuer ein Gebaeude (MFH-Typ) ein.

    mfh: 'GMH', 'KMH' oder 'MMH'
    bak: Baualtersklasse ('58_70' oder '79_90') -> waehlt die B_00-Datei
    """
    mfh = mfh.upper()
    files = {
        "haupt": _find_file(input_dir, f"B_00_BAK{bak}*.xlsx"),
        "klima": _find_file(input_dir, "B_60_*.xlsx"),
        "heizlast": _find_file(input_dir, f"B_80_{mfh}_*.xlsx"),
    }

    # --- B_00: Geographie, Geometrie, Ist-Stand, RW -------------------------
    # Geographie: Spalte B enthaelt die Werte, Zeile 5 = PLZ (wie LOC(5) in Matlab)
    geo = _read_sheet(files["haupt"], "Geographie")
    plz = int(geo[4, 1])

    # Geometrie: Zeile 2 = lichte Raumhoehe (GEO(2))
    geom = _read_sheet(files["haupt"], "Geometrie")
    h_room = geom[1, 1]

    # Ist-Stand: Zeile 4 = 'Kenngröße' -> U-Werte je Bauteil (ACT(4,1:8))
    act = _read_sheet(files["haupt"], "Ist-Stand")
    u_values = list(act[3, 1:9])

    # RW: Zeile 3 = TintHset (SH(2)), Zeile 6 = nVol (SH(6))
    rw = _read_sheet(files["haupt"], "RW")
    t_heat_set = rw[1, 1]
    rel_aer = rw[5, 1]

    # --- B_60: Norm-Aussentemperatur zur PLZ --------------------------------
    # Matlab: TNOM-Spalten (numerisch) = [Idx, PLZ, theta_e,Ref, theta_e,m, h, TRY]
    # -> PLZ in Spalte 2, theta_e,Ref in Spalte 4. In Excel: Spalte C (PLZ), Spalte E (theta_e,Ref).
    klima = _read_sheet(files["klima"], "Klimadaten")
    plz_col = klima[:, 2]
    idx = np.where(plz_col == plz)[0]
    if idx.size == 0:
        raise ValueError(f"PLZ {plz} nicht in B_60_Klimadaten gefunden")
    t_amb_nom_max = klima[idx[0], 4]

    # --- B_80: raumweise Flaechen -------------------------------------------
    win = _read_sheet(files["heizlast"], "Fenster")  # Raum-Nr, Flaeche, Orientierung, Faktor
    wall = _read_sheet(files["heizlast"], "Wand")  # Raum-Nr, Flaeche, Orientierung, Faktor
    floor = _read_sheet(files["heizlast"], "Boden")  # Raum-Nr, Flaeche, Faktor
    ceiling = _read_sheet(files["heizlast"], "Decke")  # Raum-Nr, Flaeche, Faktor
    area = _read_sheet(files["heizlast"], "Flaeche")  # Raum-Nr, Wohnflaeche
    build_total = _read_sheet(files["heizlast"], "Gesamt")

    # Kopfzeilen werden in _sheet_values bereits wie bei xlsread entfernt
    win_raw = win[:, [0, 1, 3]]  # Raum-Nr, Flaeche, Faktor (Orientierung wird nicht benoetigt)
    wall_raw = wall[:, [0, 1, 3]]
    floor_raw = floor[:, [0, 1, 2]]
    ceiling_raw = ceiling[:, [0, 1, 2]]
    area_raw = area[:, [0, 1]]

    return BuildingInputs(
        mfh=mfh,
        plz=plz,
        h_room=h_room,
        u_values=u_values,
        t_heat_set=t_heat_set,
        rel_aer=rel_aer,
        t_amb_nom_max=t_amb_nom_max,
        win_raw=win_raw,
        wall_raw=wall_raw,
        floor_raw=floor_raw,
        ceiling_raw=ceiling_raw,
        area_raw=area_raw,
        build_total=build_total,
        source_files=files,
    )
