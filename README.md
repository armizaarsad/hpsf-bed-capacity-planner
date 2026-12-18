# HPSF Bed Capacity Planner

MAXD5163 Modelling & Decision Making | Norarmiza binti Arsad

Extract the ZIP, open the extracted folder in VS Code, then run in the terminal:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Use your existing Streamlit environment if you prefer. No separate CSV import is needed: model.py contains the 2020–2024 historical values already used in the notebook. Keep the exported notebook and project results for the report.

For the presentation, choose Capacity optimization, set 40% growth, 3.66 days, Poisson, 5% tolerance and 560 beds. The original notebook's baseline simulation gives 571 required beds and 11 extra beds. Repeat for 50% growth (610 required beds). These results use the same seed and scenario generation order as the notebook. Custom sensitivity combinations use independent deterministic random streams and can differ slightly from the earlier notebook.

Source: KKM Petunjuk Kesihatan 2021–2025, HPSF hospital-level annual data for 2020–2024. Hypothetical growth, risk levels and variance factors are academic planning assumptions. This is a pooled capacity proof of concept, not an operational or clinical forecast. No deployment or patient-level data are included.
