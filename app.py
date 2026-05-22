import streamlit as st
import tempfile
import os
import io
from datetime import datetime
from profiler import load_large_file, profile_dataset
from cleaner import parse_prompt, apply_cleaning
from insights import generate_cleaning_insights
from report import generate_pdf_report

st.set_page_config(page_title="AI Data Cleaning Assistant", layout="wide", page_icon="🧹")

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');

/* Base */
html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}

/* Hide default Streamlit header/footer */
#MainMenu, footer, header { visibility: hidden; }

/* Page background */
.stApp {
    background-color: #0e0e12;
    color: #e8e8f0;
}

/* Main container */
.block-container {
    padding: 2rem 3rem 4rem 3rem;
    max-width: 1200px;
}

/* Hero header */
.hero-header {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border: 1px solid #2a2a4a;
    border-radius: 16px;
    padding: 2.5rem 3rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.hero-header::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 400px;
    height: 400px;
    background: radial-gradient(circle, rgba(99,102,241,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.hero-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 2rem;
    font-weight: 600;
    color: #ffffff;
    margin: 0 0 0.4rem 0;
    letter-spacing: -0.5px;
}
.hero-subtitle {
    font-size: 0.95rem;
    color: #8888aa;
    margin: 0;
    font-weight: 300;
}
.hero-badge {
    display: inline-block;
    background: rgba(99,102,241,0.2);
    border: 1px solid rgba(99,102,241,0.4);
    color: #a5a8ff;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    padding: 3px 10px;
    border-radius: 20px;
    margin-bottom: 1rem;
    letter-spacing: 1px;
}

/* Section headers */
.section-header {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    font-weight: 600;
    color: #6366f1;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin: 2rem 0 1rem 0;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-header::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(to right, #2a2a4a, transparent);
}

/* Metric cards */
.metric-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1rem;
    margin: 1rem 0;
}
.metric-card {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    transition: border-color 0.2s;
}
.metric-card:hover { border-color: #6366f1; }
.metric-label {
    font-size: 0.72rem;
    color: #6666aa;
    text-transform: uppercase;
    letter-spacing: 1px;
    font-family: 'IBM Plex Mono', monospace;
    margin-bottom: 0.4rem;
}
.metric-value {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.8rem;
    font-weight: 600;
    color: #ffffff;
    line-height: 1;
}
.metric-value.warn { color: #f59e0b; }
.metric-value.good { color: #10b981; }
.metric-value.bad  { color: #ef4444; }

/* Issue cards */
.issue-card {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-left: 3px solid #f59e0b;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    margin-bottom: 0.5rem;
    font-size: 0.88rem;
}
.issue-card code {
    background: rgba(99,102,241,0.15);
    color: #a5a8ff;
    padding: 1px 6px;
    border-radius: 4px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.82rem;
}

/* Prompt box */
.prompt-container {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
    padding: 1.5rem;
    margin: 1rem 0;
}

/* Quick action buttons */
.stButton > button {
    background: #13131f !important;
    border: 1px solid #2a2a4a !important;
    color: #8888cc !important;
    border-radius: 8px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.75rem !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    border-color: #6366f1 !important;
    color: #a5a8ff !important;
    background: rgba(99,102,241,0.08) !important;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: #6366f1 !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 2rem !important;
    letter-spacing: 0.3px !important;
}
.stButton > button[kind="primary"]:hover {
    background: #4f52d4 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: #13131f;
    border-radius: 10px;
    padding: 4px;
    gap: 2px;
    border: 1px solid #2a2a4a;
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    color: #6666aa;
    border-radius: 7px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.8rem;
    padding: 6px 20px;
}
.stTabs [aria-selected="true"] {
    background: #6366f1 !important;
    color: #ffffff !important;
}

/* Result metric row */
.result-bar {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    display: flex;
    gap: 2rem;
    margin-bottom: 1.5rem;
    align-items: center;
}

/* Download section */
.download-card {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
    transition: border-color 0.2s;
}
.download-card:hover { border-color: #6366f1; }

/* Inputs */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: #13131f !important;
    border: 1px solid #2a2a4a !important;
    color: #e8e8f0 !important;
    border-radius: 8px !important;
    font-family: 'IBM Plex Sans', sans-serif !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.15) !important;
}

/* File uploader */
.stFileUploader > div {
    background: #13131f !important;
    border: 2px dashed #2a2a4a !important;
    border-radius: 12px !important;
    transition: border-color 0.2s !important;
}
.stFileUploader > div:hover {
    border-color: #6366f1 !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: #13131f !important;
    border: 1px solid #2a2a4a !important;
    border-radius: 8px !important;
    color: #8888cc !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.82rem !important;
}

/* Success/info/warning */
.stSuccess { background: rgba(16,185,129,0.08) !important; border-color: #10b981 !important; }
.stInfo    { background: rgba(99,102,241,0.08) !important; border-color: #6366f1 !important; }
.stWarning { background: rgba(245,158,11,0.08) !important; border-color: #f59e0b !important; }
.stError   { background: rgba(239,68,68,0.08)  !important; border-color: #ef4444  !important; }

/* Dataframe */
.stDataFrame { border: 1px solid #2a2a4a !important; border-radius: 8px !important; }

/* Download button */
.stDownloadButton > button {
    background: #13131f !important;
    border: 1px solid #2a2a4a !important;
    color: #a5a8ff !important;
    border-radius: 8px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.8rem !important;
    width: 100% !important;
    transition: all 0.2s !important;
}
.stDownloadButton > button:hover {
    border-color: #6366f1 !important;
    background: rgba(99,102,241,0.1) !important;
}

/* Change log items */
.change-item {
    background: #13131f;
    border: 1px solid #2a2a4a;
    border-radius: 8px;
    padding: 0.75rem 1rem;
    margin-bottom: 0.5rem;
    font-size: 0.88rem;
}
.change-item code {
    background: rgba(99,102,241,0.15);
    color: #a5a8ff;
    padding: 1px 6px;
    border-radius: 4px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.82rem;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
for key, val in {
    "df_clean": None, "change_log": [], "stats": {},
    "ai_insights": "", "df_original": None,
    "profile": None, "filename": "dataset"
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Hero Header ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-header">
    <div class="hero-badge">AI-POWERED · DATA QUALITY</div>
    <div class="hero-title">🧹 Data Cleaning Assistant</div>
    <div class="hero-subtitle">Upload any CSV or Excel — describe what to clean — get production-ready data in seconds</div>
</div>
""", unsafe_allow_html=True)

# ── File Upload ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">01 &nbsp; UPLOAD</div>', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Drop your CSV or Excel file here (up to 2GB)",
    type=["csv", "xlsx", "xls"],
    label_visibility="collapsed"
)

if uploaded_file:
    suffix = ".csv" if uploaded_file.name.endswith(".csv") else ".xlsx"
    st.session_state.filename = (uploaded_file.name
        .replace(".csv", "").replace(".xlsx", "").replace(".xls", ""))

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        tmp_path = tmp.name

    try:
        with st.spinner("Reading file..."):
            df, used_chunks = load_large_file(tmp_path)
            st.session_state.df_original = df
            profile = profile_dataset(df)
            st.session_state.profile = profile

        st.success(f"✅ **{uploaded_file.name}** loaded — {profile['shape'][0]:,} rows × {profile['shape'][1]} columns")
        if profile["is_large"]:
            st.info("Large file detected — chunked processing enabled.")

        # ── Metrics ───────────────────────────────────────────────────────────
        st.markdown('<div class="section-header">02 &nbsp; DATA PROFILE</div>', unsafe_allow_html=True)

        null_total = sum(profile['null_counts'].values())
        quality_color = "good" if profile['total_issues'] == 0 else "warn" if profile['total_issues'] < 5 else "bad"

        st.markdown(f"""
        <div class="metric-grid">
            <div class="metric-card">
                <div class="metric-label">Total Rows</div>
                <div class="metric-value">{profile['shape'][0]:,}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Missing Values</div>
                <div class="metric-value {'warn' if null_total > 0 else 'good'}">{null_total:,}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Duplicate Rows</div>
                <div class="metric-value {'warn' if profile['duplicates'] > 0 else 'good'}">{profile['duplicates']:,}</div>
            </div>
            <div class="metric-card">
                <div class="metric-label">Total Issues</div>
                <div class="metric-value {quality_color}">{profile['total_issues']:,}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Issues ────────────────────────────────────────────────────────────
        if profile["null_counts"] or profile["duplicates"] or profile["dtype_issues"]:
            st.markdown('<div class="section-header">03 &nbsp; ISSUES DETECTED</div>', unsafe_allow_html=True)

            ic1, ic2 = st.columns(2)
            with ic1:
                if profile["null_counts"]:
                    st.markdown("**Missing values by column**")
                    for col, count in list(profile["null_counts"].items())[:10]:
                        pct = profile["null_pct"].get(col, 0)
                        st.markdown(f'<div class="issue-card">⚠️ <code>{col}</code> — {count:,} nulls ({pct}%)</div>', unsafe_allow_html=True)

            with ic2:
                if profile["duplicates"]:
                    st.markdown(f'<div class="issue-card">🔁 <strong>{profile["duplicates"]:,} duplicate rows</strong> detected</div>', unsafe_allow_html=True)
                if profile.get("negative_cols"):
                    for col, count in profile["negative_cols"].items():
                        st.markdown(f'<div class="issue-card">➖ <code>{col}</code> — {count:,} negative values</div>', unsafe_allow_html=True)
                if profile.get("whitespace_cols"):
                    for col, count in list(profile["whitespace_cols"].items())[:5]:
                        st.markdown(f'<div class="issue-card">␣ <code>{col}</code> — {count:,} whitespace issues</div>', unsafe_allow_html=True)

        with st.expander("📋 Preview raw data (first 20 rows)"):
            st.dataframe(df.head(20), use_container_width=True)

    except Exception as e:
        st.error(f"Could not read file: {e}")
    finally:
        os.unlink(tmp_path)

    # ── Cleaning Prompt ───────────────────────────────────────────────────────
    st.markdown('<div class="section-header">04 &nbsp; CLEANING INSTRUCTIONS</div>', unsafe_allow_html=True)

    user_prompt = st.text_area(
        "Describe what to clean",
        placeholder="e.g. Fill all null values with median for numbers and mode for text, remove duplicate rows, strip whitespace, fix date formats",
        height=90,
        label_visibility="collapsed"
    )

    col_a, col_b, col_c, col_d = st.columns(4)
    if col_a.button("⚡ Fill nulls + dedupe"):
        user_prompt = "Fill missing numeric values with median, fill missing text with mode, remove duplicate rows"
    if col_b.button("🔥 Full clean"):
        user_prompt = "Fill all nulls with median or mode, remove duplicates, strip whitespace, fix date formats, remove negative values"
    if col_c.button("✏️ Text standardise"):
        user_prompt = "Strip whitespace from all text columns, standardise to lowercase"
    if col_d.button("📊 Remove outliers"):
        user_prompt = "Remove rows with outlier values beyond 3 standard deviations in numeric columns"

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("🧹 Clean Data Now", type="primary", use_container_width=True):
        if not user_prompt.strip():
            st.warning("Enter cleaning instructions or click a quick action above.")
        else:
            profile = st.session_state.profile
            df = st.session_state.df_original
            progress = st.progress(0)
            status = st.empty()
            try:
                status.info("⚙️ Step 1 — Parsing instructions...")
                operations = parse_prompt(user_prompt, profile)
                progress.progress(20)

                status.info("⚙️ Step 2 — Applying cleaning operations...")
                df_clean, change_log, stats = apply_cleaning(df, operations, profile)
                st.session_state.df_clean = df_clean
                st.session_state.change_log = change_log
                st.session_state.stats = stats
                progress.progress(60)

                status.info("⚙️ Step 3 — Generating AI quality assessment...")
                ai_insights = generate_cleaning_insights(profile, change_log, stats)
                st.session_state.ai_insights = ai_insights
                progress.progress(100)
                status.success("✅ Cleaning complete!")

            except Exception as e:
                status.error(f"Error: {e}")

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.df_clean is not None:
    df_clean    = st.session_state.df_clean
    change_log  = st.session_state.change_log
    stats       = st.session_state.stats
    ai_insights = st.session_state.ai_insights
    df_original = st.session_state.df_original
    profile     = st.session_state.profile

    st.markdown('<div class="section-header">05 &nbsp; RESULTS</div>', unsafe_allow_html=True)

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Rows after clean",  f"{stats['rows_after']:,}")
    r2.metric("Values fixed",      f"{stats['values_fixed']:,}")
    r3.metric("Rows removed",      f"{stats['rows_removed']:,}")
    r4.metric("Data quality",      f"{stats['quality_score']}%")

    tab1, tab2, tab3 = st.tabs(["📄  Before", "✅  After", "📋  Change Log"])

    with tab1:
        st.dataframe(df_original.head(20), use_container_width=True)

    with tab2:
        st.dataframe(df_clean.head(20), use_container_width=True)

    with tab3:
        if change_log:
            for i, change in enumerate(change_log, 1):
                icon = "✅" if change["type"] == "fill" else "🗑️" if change["type"] == "remove" else "🔧"
                st.markdown(
                    f'<div class="change-item">{icon} <strong>{i}. {change["operation"]}</strong> — <code>{change["column"]}</code><br>'
                    f'<span style="color:#6666aa;font-size:0.82rem">{change["detail"]}</span></div>',
                    unsafe_allow_html=True
                )
        else:
            st.info("No changes were applied.")

    # ── AI Insights ───────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">06 &nbsp; AI QUALITY ASSESSMENT</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div style="background:#13131f;border:1px solid #2a2a4a;border-radius:12px;padding:1.5rem;line-height:1.8;color:#c8c8e0">{ai_insights}</div>',
        unsafe_allow_html=True
    )

    # ── Download ──────────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">07 &nbsp; EXPORT</div>', unsafe_allow_html=True)

    with st.expander("📝 Customise PDF Report Details (optional)", expanded=False):
        ri1, ri2, ri3 = st.columns(3)
        with ri1:
            report_date  = st.text_input("Report Date",   placeholder=datetime.now().strftime("%B %d, %Y"))
        with ri2:
            prepared_for = st.text_input("Prepared For",  placeholder="e.g. Data Analytics Team")
        with ri3:
            prepared_by  = st.text_input("Prepared By",   placeholder="e.g. Your Name")

    d1, d2, d3 = st.columns(3)

    with d1:
        csv_data = df_clean.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📄 Download Cleaned CSV",
            data=csv_data,
            file_name=f"{st.session_state.filename}_cleaned_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    with d2:
        excel_buffer = io.BytesIO()
        df_clean.to_excel(excel_buffer, index=False, engine="openpyxl")
        st.download_button(
            "📊 Download Cleaned Excel",
            data=excel_buffer.getvalue(),
            file_name=f"{st.session_state.filename}_cleaned_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    with d3:
        try:
            pdf_bytes = generate_pdf_report(
                profile, change_log, stats, ai_insights,
                filename=st.session_state.filename,
                report_date=report_date if 'report_date' in dir() else "",
                prepared_for=prepared_for if 'prepared_for' in dir() else "",
                prepared_by=prepared_by if 'prepared_by' in dir() else ""
            )
            st.download_button(
                "📑 Download PDF Report",
                data=pdf_bytes,
                file_name=f"{st.session_state.filename}_report_{datetime.now().strftime('%Y%m%d')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"PDF error: {e}")

else:
    if not uploaded_file:
        st.markdown("""
        <div style="background:#13131f;border:2px dashed #2a2a4a;border-radius:16px;
                    padding:3rem;text-align:center;margin-top:1rem">
            <div style="font-size:3rem;margin-bottom:1rem">📂</div>
            <div style="color:#8888aa;font-family:'IBM Plex Mono',monospace;font-size:0.9rem">
                Upload a CSV or Excel file above to get started
            </div>
        </div>
        """, unsafe_allow_html=True)