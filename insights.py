import json
import os
import time
import requests
import numpy as np
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")


class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        if isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def get_api_key():
    try:
        import streamlit as st
        key = st.secrets.get("OPENROUTER_API_KEY")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("OPENROUTER_API_KEY")


def generate_cleaning_insights(profile, change_log, stats):
    API_KEY = get_api_key()

    if not API_KEY:
        return "API Error: No API key found. Add OPENROUTER_API_KEY to .env file."

    summary = {
        "dataset_shape": profile["shape"],
        "total_issues_found": profile["total_issues"],
        "null_columns": profile["null_counts"],
        "duplicates_found": profile["duplicates"],
        "operations_applied": len(change_log),
        "rows_removed": stats["rows_removed"],
        "values_fixed": stats["values_fixed"],
        "final_quality_score": stats["quality_score"],
        "null_remaining": stats["null_remaining"],
        "changes": [
            {"operation": c["operation"], "column": c["column"], "count": c["count"]}
            for c in change_log
        ]
    }

    prompt = f"""You are a senior data quality engineer.
Analyse this data cleaning report and provide:
1. Overall data quality assessment before and after cleaning
2. Key issues that were found and fixed
3. Any remaining concerns or recommendations
4. 3 actionable next steps for the analyst

STRICT RULES — follow exactly:
- Do NOT include Date, Prepared For, Prepared By, or any metadata fields
- Do NOT write a cover page or report header
- Do NOT use placeholder text like [Analyst Name] or [Your Name]
- Do NOT add a title or document heading
- Write in plain paragraphs and numbered points only
- Start directly with the assessment content

Cleaning Summary:
{json.dumps(summary, indent=2, cls=NumpyEncoder)}

Be specific with numbers. Keep it concise and professional."""

    headers = {
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json",
        "HTTP-Referer": "https://ai-data-cleaner.streamlit.app",
        "X-Title": "AI Data Cleaning Assistant"
    }

    models = [
        "deepseek/deepseek-chat:free",
        "meta-llama/llama-4-maverick:free",
        "qwen/qwen3-235b-a22b:free",
        "deepseek/deepseek-r1:free",
        "mistralai/mistral-small-3.1:free",
        "openrouter/auto"
    ]

    for model in models:
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1024
        }
        for attempt in range(2):
            try:
                r = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=body,
                    timeout=60
                )
                data = r.json()
                if "choices" in data:
                    return data["choices"][0]["message"]["content"]
                if "error" in data:
                    msg = data["error"].get("message", str(data["error"]))
                    if "No endpoints" in msg or "unavailable" in msg.lower():
                        break
                    if "rate" in msg.lower():
                        time.sleep(5)
                        continue
                    break
            except Exception as e:
                if attempt < 1:
                    time.sleep(3)
                    continue
                break

    return "All free models currently unavailable. Try again in a few minutes."