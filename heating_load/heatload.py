"""Raumweise Heizlastberechnung.

Portiert aus Init_Heatload.m und dem B_80-Teil von Init_DataImport.m:

    Qloss_trans = sum_j( A_j * f_j * U_j ) * dT_nom      j = Fenster, Wand, Decke, Boden
    Qloss_vent  = A_grund * h_room * rel_aer * 0.34 * dT_nom
    Q_room      = Qloss_trans + Qloss_vent

    dT_nom = T_heat_set - T_amb_nom_max
    Kesselleistung = ceil(sum(Q_room) / 2.5 kW) * 2.5 kW
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .data_import import BuildingInputs


@dataclass
class HeatloadResult:
    """Ergebnis der raumweisen Heizlastberechnung."""

    mfh: str
    room_numbers: np.ndarray  # Raum-Nummern (1-basiert, wie im Excel)
    heatload_room: np.ndarray  # Heizlast je Raum [W]
    heatload_total: float  # Summe der Raumheizlasten [W]
    heatload_boiler: float  # auf 2,5 kW gerundete Kesselleistung [W]
    dT_nom: float  # Norm-Temperaturdifferenz [K]
    room_data: np.ndarray  # aufbereitete Raumdaten (Spalten wie im Matlab room_data)


def build_room_data(inp: BuildingInputs) -> np.ndarray:
    """Baut die room_data-Matrix wie Init_DataImport.m (Zeilen = Raeume).

    Spalten (wie Matlab):
      1-2: Fensterflaeche, Temperaturkorrekturfaktor Fenster (flaechengewichtet)
      3-4: Wandflaeche (ohne Fenster), Temperaturkorrekturfaktor Wand
      5-6: Deckenflaeche, Faktor
      7-8: Bodenflaeche, Faktor
      9  : Wohnflaeche
    Raeume ohne aussenliegende Bauteile (Fenster/Wand/Decke) werden entfernt.
    """
    win, wall = inp.win_raw, inp.wall_raw
    floor, ceiling, area = inp.floor_raw, inp.ceiling_raw, inp.area_raw

    n_rooms = int(np.nanmax(win[:, 0]))  # max(win_num(:,1))
    room = {
        "window": np.full((n_rooms, 2), np.nan),
        "wall": np.full((n_rooms, 2), np.nan),
        "ceiling": ceiling[:, 1:3].copy(),  # (:,2)=Flaeche, (:,3)=Faktor
        "floor": floor[:, 1:3].copy(),
        "area": area[:, 1:2].copy(),
    }

    for i in range(1, n_rooms + 1):
        idx = np.where(win[:, 0] == i)[0]
        a_win = np.nansum(win[idx, 1])
        room["window"][i - 1, 0] = a_win
        # flaechengewichteter Temperaturkorrekturfaktor
        room["window"][i - 1, 1] = np.nansum(win[idx, 1] * win[idx, 2]) / a_win if a_win > 0 else np.nan

        idx = np.where(wall[:, 0] == i)[0]
        a_wall = np.nansum(wall[idx, 1])
        room["wall"][i - 1, 0] = a_wall
        room["wall"][i - 1, 1] = np.nansum(wall[idx, 1] * wall[idx, 2]) / a_wall if a_wall > 0 else np.nan
        # Fensterflaeche von der Wandflaeche abziehen (wie im Matlab-Code)
        room["wall"][i - 1, 0] = a_wall - room["window"][i - 1, 0]

    room_data = np.column_stack(
        [
            room["window"],
            room["wall"],
            room["ceiling"],
            room["floor"],
            room["area"],
        ]
    )
    room_data[np.isnan(room_data)] = 0.0

    # nur Raeume mit mindestens einem aussenliegenden Bauteil behalten
    idx_heatload = np.sum(room_data[:, [0, 2, 4]], axis=1) == 0
    room_data = room_data[~idx_heatload, :]

    room_numbers = np.arange(1, n_rooms + 1)[~idx_heatload]
    room_data = np.column_stack([room_numbers, room_data])  # Spalte 0 = Raum-Nr
    return room_data


def calc_heatload(
    inp: BuildingInputs,
    room_data: np.ndarray | None = None,
    u_values: list[float] | None = None,
) -> HeatloadResult:
    """Fuehrt die raumweise Heizlastberechnung durch (Portierung von Init_Heatload.m).

    u_values: [U_Fenster, U_Wand, U_Decke, U_Boden, ...] - Standard: Ist-Stand des Gebaeudes.
    """
    if room_data is None:
        room_data = build_room_data(inp)
    if u_values is None:
        u_values = inp.u_values

    dT_nom = inp.t_heat_set - inp.t_amb_nom_max

    # U-Werte in der Reihenfolge Fenster, Wand, Decke, Boden
    u = [u_values[0], u_values[1], u_values[2], u_values[3]]

    n_rooms = room_data.shape[0]
    heatload_room = np.zeros(n_rooms)
    for i in range(n_rooms):
        qloss_trans = 0.0
        for j in range(4):  # j = Fenster, Wand, Decke, Boden
            k = (j + 1) * 2 - 1  # Spalten (mit Raum-Nr an Stelle 0): Flaeche (k) und Korrekturfaktor (k+1)
            qloss_trans += room_data[i, k] * room_data[i, k + 1] * u[j] * dT_nom
        qloss_vent = room_data[i, 9] * inp.h_room * inp.rel_aer * 0.34 * dT_nom
        heatload_room[i] = qloss_trans + qloss_vent

    heatload_total = float(np.sum(heatload_room))
    # Kesselleistung auf 2,5 kW gerundet (wie im Matlab-Code fuer den Gaskessel)
    heatload_boiler = math.ceil(heatload_total / (2.5e3)) * 2.5e3

    return HeatloadResult(
        mfh=inp.mfh,
        room_numbers=room_data[:, 0].astype(int),
        heatload_room=heatload_room,
        heatload_total=heatload_total,
        heatload_boiler=heatload_boiler,
        dT_nom=dT_nom,
        room_data=room_data,
    )
