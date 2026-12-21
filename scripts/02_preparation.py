from pathlib import Path
import pandas as pd
import yaml

# --------------------------------------------------
# 01. Dateipfade und Konfiguration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

config_file = ROOT / "config.yml"

with open(config_file, encoding="utf-8") as f:
    config = yaml.safe_load(f)

ref = config["reference_values"]

print("\nReferenzwerte:")
print(ref)

input_file = PROCESSED / "wasserhaltung_import.parquet"

# --------------------------------------------------
# 02. Importierten Datensatz einlesen
# --------------------------------------------------

df = pd.read_parquet(input_file)

print("\nDimensionen:", df.shape)
print("\nDatentypen:")
print(df.dtypes)

assert df["date"].is_unique


# --------------------------------------------------
# 03. Zeitliche Variablen
# --------------------------------------------------

df["year"] = df["date"].dt.year
df["month"] = df["date"].dt.month
df["day"] = df["date"].dt.day
df["quarter"] = df["date"].dt.quarter

print("\nZeitliche Variablen:")
print(df[["date", "year", "month", "day", "quarter"]].head())

# --------------------------------------------------
# 04. Wasserhaltungsperioden
# --------------------------------------------------

sommer_start = config["seasons"]["sommer"]["start"]
sommer_end = config["seasons"]["sommer"]["end"]

month_day = df["date"].dt.strftime("%m-%d")

df["season"] = "Winter"

df.loc[
    month_day.between(sommer_start, sommer_end),
    "season"
] = "Sommer"

print("\nBeobachtungen je Wasserhaltungsperiode:")
print(df["season"].value_counts())

# --------------------------------------------------
# 05. Wasserhaltungsjahr
# --------------------------------------------------

water_year_start = config["water_year"]["start"]

df["water_year"] = (
    df["year"] +
    (month_day >= water_year_start).astype(int)
)

print("\nBeobachtungen je Wasserhaltungsjahr:")
print(df.groupby("water_year").size())

# --------------------------------------------------
# 06. QS Wasserhaltungsperioden
# --------------------------------------------------

print("\nAnzahl Tage je Wasserhaltungsjahr und Saison:")

print(
    df.groupby(["water_year", "season"])
    .size()
    .unstack()
    .to_string()
)

# --------------------------------------------------
# 07. Konstante Referenzwerte auslagern
# --------------------------------------------------

for col, value in ref.items():

    observed = df[col].dropna()

    assert not observed.empty, (
        f"Keine Referenzwerte vorhanden: {col}"
    )

    assert observed.eq(value).all(), (
        f"Abweichender Referenzwert: {col}"
    )

df = df.drop(columns=list(ref.keys()))

print("\nReferenzwerte erfolgreich ausgelagert.")
print(df.columns.tolist())

# --------------------------------------------------
# 08. Saisonabhängiger maximaler Stau
# --------------------------------------------------

df["stau_max"] = df["season"].map({
    "Sommer": ref["stau_sommer_max"],
    "Winter": ref["stau_winter_max"]
})

assert df["stau_max"].notna().all()

# --------------------------------------------------
# 09. Aufbereiteten Datensatz speichern
# --------------------------------------------------

output_file = PROCESSED / "wasserhaltung_prepared.parquet"

df.to_parquet(output_file, index=False)

print("\nDatensatz gespeichert:", output_file)