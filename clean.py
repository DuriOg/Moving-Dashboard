import pandas as pd
from pathlib import Path

DATA_DIR = Path("data")
RAW_PATH = DATA_DIR / "sales_raw.csv"
CLEAN_PATH = DATA_DIR / "sales_clean.csv"

def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing file: {RAW_PATH.resolve()}")

    df = pd.read_csv(RAW_PATH)

    # Standardize column names
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    required = {"date", "job_id", "client_name", "area", "lead_source", "job_value"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in sales_raw.csv: {sorted(missing)}")

    # Clean text fields (prevents filter mismatches)
    for col in ["client_name", "area", "lead_source"]:
        df[col] = df[col].astype(str).str.strip()

    # Normalize lead source (consistent labels)
    df["lead_source"] = df["lead_source"].str.replace(r"\s+", " ", regex=True).str.title()

    # Parse dates & numbers
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["job_value"] = pd.to_numeric(df["job_value"], errors="coerce")

    # Drop bad rows
    df = df.dropna(subset=["date", "job_value", "job_id", "area", "lead_source"])

    # Derived labels for charts
    df["week_label"] = df["date"].dt.strftime("%Y-W%V")
    df["month_label"] = df["date"].dt.strftime("%Y-%m")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)

    print("✅ Clean data saved:", CLEAN_PATH.resolve())
    print("Rows:", len(df))
    print("Date range:", df["date"].min(), "->", df["date"].max())
    print("Areas:", sorted(df["area"].unique()))
    print("Lead sources:", sorted(df["lead_source"].unique()))

if __name__ == "__main__":
    main()