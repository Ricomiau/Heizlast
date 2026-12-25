# Heizlastberechnung (Python-Portierung)

Portierung der raumweisen Heizlastberechnung aus dem Matlab-Code der
Dissertation "Sanierungspfade MFH" (R. Vollmer) nach Python.

## Herkunft

| Matlab (Original) | Python (Portierung) |
|---|---|
| `Init_DataImport.m` (Abschnitte B_00/B_60/B_80) | `heating_load/data_import.py` |
| `Init_Heatload.m` (raumweise Heizlast) | `heating_load/heatload.py` |
| — | `run_heating_load.py` (Kommandozeile) |

Die Original-Matlab-Dateien liegen unter `depr/`, die Eingabe-Excel-Dateien
unter `data/`.

## Methodik (wie im Matlab-Code)

Raumweise Heizlast je Raum:

```
Q_trans = (A_Fenster·f_Fenster·U_Fenster + A_Wand·f_Wand·U_Wand
         + A_Decke·f_Decke·U_Decke + A_Boden·f_Boden·U_Boden) · ΔT_nom
Q_vent  = A_Grundfläche · h_Raum · n_Luftwechsel · 0.34 · ΔT_nom
Q_Raum  = Q_trans + Q_vent        [W]
```

- `ΔT_nom = T_HeizSoll − θ_e,Ref` (Norm-Außentemperatur zur PLZ aus
  `B_60_Klimadaten_DIN_SPEC_12831.xlsx`, DIN SPEC 12831)
- Temperaturkorrekturfaktoren `f` je Bauteil aus `B_80_*_Heizlast.xlsx`
  (bei Fenster/Wand flächengewichtet)
- Fensterfläche wird von der Wandfläche abgezogen
- Räume ohne aussenliegendes Bauteil (Fenster/Wand/Decke) werden nicht
  berücksichtigt
- Kesselleistung: Summe der Raumheizlasten, auf 2,5 kW aufgerundet

## Verwendung

```bash
python run_heating_load.py                 # GMH, KMH und MMH
python run_heating_load.py --mfh GMH       # nur ein Gebäudetyp
python run_heating_load.py --bak 79_90     # andere Baualtersklasse (B_00-Datei)
python run_heating_load.py --output results  # CSV je Gebäude schreiben
```

## Validierung

`validate_matlab.py` vergleicht die Python-Ergebnisse mit den gespeicherten
Matlab-Zwischenergebnissen (`20_Speicherdaten/room_data.mat`, `initial.mat`,
`heatload.mat`):

- `room_data` (Raumaufbereitung): identisch mit Matlab (max. Abweichung 0)
- Kesselleistung MMH (BAK 79_90, U-Werte 3.2/0.66/0.43/0.64):
  Python 52.500 W = Matlab 52.500 W ✓

## Ergebnisse (BAK 58_70, Ist-Stand-U-Werte)

| Gebäude | Räume | Summe Raumheizlasten | Kesselleistung |
|---|---|---|---|
| GMH | 161 | 126.139,5 W | 127,5 kW |
| KMH | 26 | 24.919,4 W | 25,0 kW |
| MMH | 70 | 59.157,5 W | 60,0 kW |

## Abhängigkeiten

- Python >= 3.10
- numpy, openpyxl (Eingabedaten), scipy (nur für `validate_matlab.py`)
