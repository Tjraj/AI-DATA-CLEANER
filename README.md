# AI Data Cleaning Assistant

[Live App](https://ai-data-cleaner-qjdojwybejcjl9mk2ibx4z.streamlit.app)

 Business Problem
Dirty data is the #1 reason analytics projects fail. Data cleaning typically takes 60–80% of an analyst's time. This tool automates the most common cleaning tasks with AI-suggested transformations.

 What It Does
- Upload any messy CSV file
- Data Quality Audit — Detects nulls, duplicates, inconsistent formats, outliers, data type mismatches
- AI Suggestions — OpenRouter AI recommends the best cleaning approach for each issue found
- One-Click Cleaning — Apply suggested transformations with a single click
- Clean Download — Export the cleaned dataset ready for analysis

 Tech Stack
| Tool | Purpose |

| Python | Core logic |
| Streamlit | Web application |
| pandas | Data manipulation |
| OpenRouter AI | Cleaning recommendation engine |

 Key Features
- Detects 6 types of data quality issues automatically
- AI explains WHY each cleaning step is recommended
- Preview changes before applying
- Download cleaned CSV instantly

 How to Run Locally
bash
git clone https://github.com/Tjraj/AI-DATA-CLEANER
cd AI-DATA-CLEANER
pip install -r requirements.txt
streamlit run app.py



