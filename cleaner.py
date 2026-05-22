import pandas as pd
import numpy as np
import re

def parse_prompt(prompt, profile):
    prompt_lower = prompt.lower()
    operations = []

    fill_median = any(x in prompt_lower for x in ["median", "fill null", "fill missing", "impute", "fill all"])
    fill_mean = any(x in prompt_lower for x in ["mean", "average"])
    fill_mode = any(x in prompt_lower for x in ["mode", "most common", "most frequent"])
    fill_zero = any(x in prompt_lower for x in ["fill with 0", "replace with 0", "fill with zero"])
    fill_unknown = any(x in prompt_lower for x in ["unknown", "fill text", "placeholder"])

    if fill_median:
        operations.append("fill_numeric_median")
    if fill_mean:
        operations.append("fill_numeric_mean")
    if fill_mode:
        operations.append("fill_categorical_mode")
    if fill_zero:
        operations.append("fill_zero")
    if fill_unknown:
        operations.append("fill_text_unknown")
    if not any([fill_median, fill_mean, fill_mode, fill_zero, fill_unknown]):
        if profile["null_counts"]:
            operations.append("fill_numeric_median")
            operations.append("fill_categorical_mode")

    if any(x in prompt_lower for x in ["duplicate", "duplicates", "remove duplicate", "drop duplicate"]):
        operations.append("remove_duplicates")

    if any(x in prompt_lower for x in ["date", "dates", "fix date", "standardise date", "format date"]):
        operations.append("fix_dates")

    if any(x in prompt_lower for x in ["whitespace", "strip", "trim", "spaces"]):
        operations.append("strip_whitespace")

    if any(x in prompt_lower for x in ["lowercase", "lower case"]):
        operations.append("lowercase_text")

    if any(x in prompt_lower for x in ["negative", "remove negative", "drop negative"]):
        operations.append("remove_negative")

    if any(x in prompt_lower for x in ["outlier", "outliers", "remove outlier"]):
        operations.append("remove_outliers")

    if any(x in prompt_lower for x in ["type", "dtype", "convert", "numeric column"]):
        operations.append("fix_dtypes")

    if not operations:
        operations = [
            "fill_numeric_median",
            "fill_categorical_mode",
            "remove_duplicates",
            "strip_whitespace",
        ]

    return list(dict.fromkeys(operations))

def apply_cleaning(df, operations, profile):
    df_clean = df.copy()
    change_log = []
    rows_before = len(df_clean)

    for op in operations:

        if op == "fill_numeric_median":
            for col in df_clean.select_dtypes(include="number").columns:
                n_nulls = int(df_clean[col].isnull().sum())
                if n_nulls > 0:
                    median_val = round(float(df_clean[col].median()), 2)
                    df_clean[col] = df_clean[col].fillna(median_val)
                    change_log.append({
                        "operation": "Fill nulls with median",
                        "column": col,
                        "detail": f"Filled {n_nulls} missing values with median ({median_val})",
                        "count": n_nulls,
                        "type": "fill"
                    })

        elif op == "fill_numeric_mean":
            for col in df_clean.select_dtypes(include="number").columns:
                n_nulls = int(df_clean[col].isnull().sum())
                if n_nulls > 0:
                    mean_val = round(float(df_clean[col].mean()), 2)
                    df_clean[col] = df_clean[col].fillna(mean_val)
                    change_log.append({
                        "operation": "Fill nulls with mean",
                        "column": col,
                        "detail": f"Filled {n_nulls} missing values with mean ({mean_val})",
                        "count": n_nulls,
                        "type": "fill"
                    })

        elif op == "fill_categorical_mode":
            for col in df_clean.select_dtypes(include="object").columns:
                n_nulls = int(df_clean[col].isnull().sum())
                if n_nulls > 0:
                    mode_val = df_clean[col].mode()
                    if len(mode_val) > 0:
                        df_clean[col] = df_clean[col].fillna(mode_val[0])
                        change_log.append({
                            "operation": "Fill nulls with mode",
                            "column": col,
                            "detail": f"Filled {n_nulls} missing values with most common value ('{mode_val[0]}')",
                            "count": n_nulls,
                            "type": "fill"
                        })

        elif op == "fill_text_unknown":
            for col in df_clean.select_dtypes(include="object").columns:
                n_nulls = int(df_clean[col].isnull().sum())
                if n_nulls > 0:
                    df_clean[col] = df_clean[col].fillna("Unknown")
                    change_log.append({
                        "operation": "Fill text nulls",
                        "column": col,
                        "detail": f"Filled {n_nulls} missing values with 'Unknown'",
                        "count": n_nulls,
                        "type": "fill"
                    })

        elif op == "fill_zero":
            for col in df_clean.select_dtypes(include="number").columns:
                n_nulls = int(df_clean[col].isnull().sum())
                if n_nulls > 0:
                    df_clean[col] = df_clean[col].fillna(0)
                    change_log.append({
                        "operation": "Fill nulls with zero",
                        "column": col,
                        "detail": f"Filled {n_nulls} missing values with 0",
                        "count": n_nulls,
                        "type": "fill"
                    })

        elif op == "remove_duplicates":
            n_dups = int(df_clean.duplicated().sum())
            if n_dups > 0:
                df_clean = df_clean.drop_duplicates(keep="first").reset_index(drop=True)
                change_log.append({
                    "operation": "Remove duplicates",
                    "column": "All columns",
                    "detail": f"Removed {n_dups} duplicate rows, kept first occurrence",
                    "count": n_dups,
                    "type": "remove"
                })

        elif op == "fix_dates":
            for col in df_clean.columns:
                if any(x in col.lower() for x in ["date", "time", "created", "updated"]):
                    try:
                        converted = pd.to_datetime(df_clean[col], errors="coerce", infer_datetime_format=True)
                        n_fixed = int(converted.notna().sum())
                        if n_fixed > 0:
                            df_clean[col] = converted.dt.strftime("%Y-%m-%d")
                            change_log.append({
                                "operation": "Standardise date format",
                                "column": col,
                                "detail": f"Converted {n_fixed} dates to YYYY-MM-DD format",
                                "count": n_fixed,
                                "type": "fix"
                            })
                    except Exception:
                        pass

        elif op == "strip_whitespace":
            for col in df_clean.select_dtypes(include="object").columns:
                n_ws = int(df_clean[col].astype(str).str.contains(r"^\s|\s$", regex=True, na=False).sum())
                if n_ws > 0:
                    df_clean[col] = df_clean[col].astype(str).str.strip()
                    change_log.append({
                        "operation": "Strip whitespace",
                        "column": col,
                        "detail": f"Removed leading/trailing spaces from {n_ws} cells",
                        "count": n_ws,
                        "type": "fix"
                    })

        elif op == "lowercase_text":
            for col in df_clean.select_dtypes(include="object").columns:
                df_clean[col] = df_clean[col].str.lower()
                change_log.append({
                    "operation": "Lowercase text",
                    "column": col,
                    "detail": f"Converted all text in '{col}' to lowercase",
                    "count": len(df_clean),
                    "type": "fix"
                })

        elif op == "remove_negative":
            for col in df_clean.select_dtypes(include="number").columns:
                n_neg = int((df_clean[col] < 0).sum())
                if n_neg > 0:
                    df_clean = df_clean[df_clean[col] >= 0].reset_index(drop=True)
                    change_log.append({
                        "operation": "Remove negative values",
                        "column": col,
                        "detail": f"Removed {n_neg} rows with negative {col} values",
                        "count": n_neg,
                        "type": "remove"
                    })

        elif op == "remove_outliers":
            for col in df_clean.select_dtypes(include="number").columns:
                mean = df_clean[col].mean()
                std = df_clean[col].std()
                if std > 0:
                    mask = ((df_clean[col] - mean).abs() <= 3 * std)
                    n_out = int((~mask).sum())
                    if n_out > 0:
                        df_clean = df_clean[mask].reset_index(drop=True)
                        change_log.append({
                            "operation": "Remove outliers",
                            "column": col,
                            "detail": f"Removed {n_out} rows where {col} exceeded 3 standard deviations",
                            "count": n_out,
                            "type": "remove"
                        })

        elif op == "fix_dtypes":
            for col, issue in profile.get("dtype_issues", {}).items():
                if col in df_clean.columns:
                    converted = pd.to_numeric(df_clean[col], errors="coerce")
                    n_converted = int(converted.notna().sum())
                    df_clean[col] = converted
                    change_log.append({
                        "operation": "Fix data type",
                        "column": col,
                        "detail": f"Converted '{col}' from text to numeric — {n_converted} values converted",
                        "count": n_converted,
                        "type": "fix"
                    })

    rows_after = len(df_clean)
    rows_removed = rows_before - rows_after
    values_fixed = sum(c["count"] for c in change_log if c["type"] in ["fill", "fix"])
    null_remaining = int(df_clean.isnull().sum().sum())
    total_cells = df_clean.shape[0] * df_clean.shape[1]
    quality_score = round((1 - null_remaining / max(total_cells, 1)) * 100, 1)

    stats = {
        "rows_before": rows_before,
        "rows_after": rows_after,
        "rows_removed": rows_removed,
        "values_fixed": values_fixed,
        "null_remaining": null_remaining,
        "quality_score": quality_score,
        "operations_applied": len(change_log),
    }

    return df_clean, change_log, stats