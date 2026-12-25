"""Validierung der Python-Portierung gegen die gespeicherten Matlab-Ergebnisse.

Vergleicht:
1. room_data (Raumaufbereitung) mit room_data.mat aus 20_Speicherdaten
2. Summe der Raumheizlasten / Kesselleistung mit initial.mat (init.input(6))
"""
import numpy as np
import scipy.io as sio

from heating_load import build_room_data, calc_heatload, load_building_inputs

SRC = r"\\files\groups\SES\student\Mustafa\Diss_Raphael\_Code\20_Speicherdaten"

rd_mat = sio.loadmat(SRC + r"\room_data.mat")["room_data"]
init_mat = sio.loadmat(SRC + r"\initial.mat")["init"]
hl_mat = sio.loadmat(SRC + r"\heatload.mat")["heatload"]

# gespeicherte Matlab-Parameter
u_saved = [float(x) for x in init_mat[0, 0]["input"][0][:4]]
t_heat_set = float(hl_mat[0, 0]["T_heat_set"][0, 0])
t_amb = float(hl_mat[0, 0]["T_amb_nom_max"][0, 0])
rel_aer = float(hl_mat[0, 0]["rel_aer"][0, 0])
h_room = float(hl_mat[0, 0]["h_room"][0, 0])
boiler_matlab = float(init_mat[0, 0]["input"][0][5])
print(f"Matlab-Referenz: U={u_saved}, T_set={t_heat_set}, T_amb={t_amb}, n={rel_aer}, h={h_room}")
print(f"Matlab-Kesselleistung: {boiler_matlab} W")

# welcher BAK hat diese U-Werte? -> beide pruefen
inp = None
for bak in ["58_70", "79_90"]:
    cand = load_building_inputs("data", "MMH", bak=bak)
    print(f"BAK {bak}: U={cand.u_values[:4]}")
    if np.allclose(cand.u_values[:4], u_saved):
        inp = cand
        print(f"-> U-Werte stammen aus B_00_BAK{bak}")
if inp is None:
    inp = load_building_inputs("data", "MMH", bak="58_70")
    print("-> keine exakte U-UEbereinstimmung; Vergleich mit BAK 58_70")

# 1) room_data-Vergleich (Matlab-Spalten 1-9 = Python-Spalten 1-9)
rd_py = build_room_data(inp)
print(f"\nroom_data: Python {rd_py.shape}, Matlab {rd_mat.shape}")
if rd_py.shape == rd_mat.shape:
    diff = np.abs(rd_py[:, 1:] - rd_mat)
    print(f"  max. Abweichung room_data: {diff.max():.2e}")

# 2) Heizlast mit den gespeicherten Matlab-Parametern
inp.h_room, inp.rel_aer = h_room, rel_aer
res = calc_heatload(inp, room_data=rd_py, u_values=u_saved)
print(f"\nHeizlastsumme Python: {res.heatload_total:.1f} W  -> Kessel: {res.heatload_boiler:.0f} W")
print(f"Kesselleistung Matlab: {boiler_matlab:.0f} W")
print("MATCH" if res.heatload_boiler == boiler_matlab else "ABWEICHUNG")
