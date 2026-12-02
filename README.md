# Pyro Internship Assignment – SS7 / Telecom Signalling

**Candidate:** Jillala Dinesh  
**Degree:** B.Tech – CSE (Cyber Security)

## Repository Contents

| File | Description |
| :--- | :--- |
| `Pyro_Assignment_Jillala_Dinesh.zip` | Complete submission archive containing all deliverables |
| `Pyro_Internship_Assignment_Answers.pdf` | Answers for Parts A–E (Questions 1–15), sequence diagrams, verified outputs, and references |
| `ota_analysis.sql` | MySQL 8 script for `OTA_REPORT` table creation, sample data insert, and Queries 9–11 |
| `ota_analysis_and_tbcd.py` | Python 3 script for OTA CSV delivery slot analysis, chart generation, and TBCD encode/decode (Questions 13–14) |
| `ota_report_sample.csv` | Sample OTA report dataset used by the Python script |
| `ota_slots.png` | Bar chart of delivered TIMSI percentages by delivery time slot |

## Running the Code

**MySQL 8 (Part C):**
```bash
mysql -u <username> -p <database_name> < ota_analysis.sql
```

**Python 3 (Part D):**
```bash
pip install matplotlib
python ota_analysis_and_tbcd.py ota_report_sample.csv
```
