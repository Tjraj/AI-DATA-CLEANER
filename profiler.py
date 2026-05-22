import pandas as pd
import numpy as np

CHUNK_SIZE = 50000
def load_file(filepath):
    if filepath.endswith(".xlsx") or filepath.endswith(".xls"):
        df = pd.read_excel(filepath)
        return df
    else:
        for enc in ["utf-8", "latin1", "cp1252", "utf-8-sig", "iso-8859-1"]:
            try:
                df = pd.read_csv(filepath, encoding=enc)
                return df
            except (UnicodeDecodeError, Exception):
                continue
        df = pd.read_csv(filepath, encoding="latin1", errors="ignore")
        return df

def load_large_file(filepath):
    if filepath.endswith(".xlsx") or filepath.endswith(".xls"):
        return load_file(filepath), False
    df = load_file(filepath)
    return df, len(df) > 100000

def profile_dataset(df):
    is_large = len(df) > 100000
    sample = df.sample(min(5000, len(df)), random_state=42) if is_large else df

    null_counts = df.isnull().sum()
    null_cols = null_counts[null_counts > 0].to_dict()
    null_pct = {k: round(v / len(df) * 100, 1) for k, v in null_cols.items()}

    duplicates = int(df.duplicated().sum())

    dtype_issues = {}
    for col in df.columns:
        if df[col].dtype == object:
            converted = pd.to_numeric(df[col], errors="coerce")
            if converted.notna().sum() > len(df) * 0.5:
                dtype_issues[col] = "looks numeric but stored as text"

    date_cols = []
    for col in df.columns:
        if any(x in col.lower() for x in ["date", "time", "created", "updated"]):
            date_cols.append(col)

    negative_cols = {}
    for col in df.select_dtypes(include="number").columns:
        neg_count = int((df[col] < 0).sum())
        if neg_count > 0:
            negative_cols[col] = neg_count

    whitespace_cols = {}
    for col in df.select_dtypes(include="object").columns:
        ws_count = int(df[col].astype(str).str.contains(r"^\s|\s$", regex=True, na=False).sum())
        if ws_count > 0:
            whitespace_cols[col] = ws_count

    outlier_cols = {}
    for col in df.select_dtypes(include="number").columns:
        mean = df[col].mean()
        std = df[col].std()
        if std > 0:
            outliers = int(((df[col] - mean).abs() > 3 * std).sum())
            if outliers > 0:
                outlier_cols[col] = outliers

    total_issues = (
        sum(null_cols.values()) +
        duplicates +
        sum(1 for _ in dtype_issues) +
        sum(negative_cols.values()) +
        sum(whitespace_cols.values())
    )

    profile = {
        "shape": df.shape,
        "is_large": is_large,
        "columns": list(df.columns),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "null_counts": {k: int(v) for k, v in null_cols.items()},
        "null_pct": null_pct,
        "duplicates": duplicates,
        "dtype_issues": dtype_issues,
        "date_cols": date_cols,
        "negative_cols": {k: int(v) for k, v in negative_cols.items()},
        "whitespace_cols": {k: int(v) for k, v in whitespace_cols.items()},
        "outlier_cols": {k: int(v) for k, v in outlier_cols.items()},
        "total_issues": int(total_issues),
        "numeric_stats": df.describe().round(2).to_dict() if not is_large else sample.describe().round(2).to_dict(),
    }

    return profile