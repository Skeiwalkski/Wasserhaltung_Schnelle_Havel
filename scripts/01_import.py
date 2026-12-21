
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 01. Dateipfade
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

file = RAW / "Ganglinien Malz_Sachsenhausen 2026 Gesamtabfluss.xlsx"

if not file.exists():
    raise FileNotFoundError(f"Datei nicht gefunden: {file}")

# --------------------------------------------------
# 02. Datenimport
# --------------------------------------------------

df = pd.read_excel(
    file,
    sheet_name="Daten",
    engine="openpyxl",
    header=2
)

# --------------------------------------------------
# 03. Variablennamen harmonisieren
# --------------------------------------------------

df.columns = [
    "date",
    "q_sachsenhausen",
    "q330",
    "up_malz",
    "op_sachsenhausen",
    "stau_sommer_max",
    "stau_winter_max",
    "stau_normal_bis_1928"
]

# --------------------------------------------------
# 04. Datenstruktur prüfen
# --------------------------------------------------

print("\nDimensionen des Datensatzes:")
print(df.shape)

print("\nDatentypen:")
print(df.dtypes)

print("\nErste Beobachtungen:")
print(df.head())

print("\nLetzte Beobachtungen:")
print(df.tail())

print("\nFehlende Werte je Variable:")
print(df.isna().sum())

print("\nDeskriptive Statistik:")
print(df.describe().T)

print("\nBeobachtungszeitraum:")
print("Beginn:", df["date"].min())
print("Ende:", df["date"].max())

print("\nDoppelte Datumsangaben:")
print(df["date"].duplicated().sum())


df["date"] = pd.to_datetime(df["date"])

print(
    df.groupby(df["date"].dt.year)
    .agg(
        Zeilen=("date", "size"),
        Einzigartige_Tage=("date", "nunique")
    )
    .to_string()
)

check = df.loc[
    pd.to_datetime(df["date"]) == "2005-01-01"
].copy()

check["excel_row"] = check.index + 4

print(check.to_string())


print("Doppelte Datumsangaben:", df["date"].duplicated().sum())
print("Vollständig identische Zeilen:", df.duplicated().sum())


# --------------------------------------------------
# 05. Identische Beobachtungen entfernen
# --------------------------------------------------

n_before = len(df)

df = df.drop_duplicates().reset_index(drop=True)

print("\nEntfernte Duplikate:", n_before - len(df))
print("Verbleibende Beobachtungen:", len(df))
print("Verbleibende Datumsduplikate:", df["date"].duplicated().sum())

# Sicherstellen, dass jedes Datum eindeutig ist
assert df["date"].is_unique, "Datumsduplikate vorhanden!"


# --------------------------------------------------
# 06. Unterpegel Malz numerisch konvertieren
# --------------------------------------------------

df["up_malz"] = (
    df["up_malz"]
    .astype("string")
    .str.strip()
    .replace("---", pd.NA)
)

df["up_malz"] = pd.to_numeric(
    df["up_malz"],
    errors="raise"
)

print("\nUnterpegel Malz:")
print("Datentyp:", df["up_malz"].dtype)
print("Gültige Messwerte:", df["up_malz"].count())
print("Fehlende Messwerte:", df["up_malz"].isna().sum())

print("\nBeobachtungszeitraum Unterpegel Malz:")
print("Beginn:", df.loc[df["up_malz"].notna(), "date"].min())
print("Ende:", df.loc[df["up_malz"].notna(), "date"].max())

print("\nDeskriptive Statistik Unterpegel Malz:")
print(df["up_malz"].describe())


# --------------------------------------------------
# 07. Vollständigkeit der Zeitachse
# --------------------------------------------------

df = df.sort_values("date").reset_index(drop=True)

expected_dates = pd.date_range(
    df["date"].min(),
    df["date"].max(),
    freq="D"
)

missing_dates = expected_dates.difference(df["date"])

print("\nFehlende Kalendertage:", len(missing_dates))

assert len(missing_dates) == 0, "Zeitliche Lücken vorhanden!"
assert df["date"].is_unique, "Datumsduplikate vorhanden!"

# --------------------------------------------------
# 08. Importierten Datensatz speichern
# --------------------------------------------------

PROCESSED.mkdir(parents=True, exist_ok=True)

output_file = PROCESSED / "wasserhaltung_import.parquet"

df.to_parquet(output_file, index=False)

print("\nDatensatz gespeichert:", output_file)