# Final Project – Supplier Quality Analytics  
**EM Lyon Business School – Business Analytics**  
**Professor:** Imen Ben Mohamed  
**Group 14:** Vincent Claes & Danielle Gromball  
**Date:** October 2025  

---

## Project Overview
This project analyzes supplier quality performance using real manufacturing defect data. The goal is to identify high-risk suppliers, material vulnerabilities, and plant-specific quality patterns while providing actionable business recommendations backed by data. The study includes defect analysis, supplier risk scoring, forecasting, and dashboard development.

---

## Business Objectives
 Identify top defect-causing suppliers  
 Detect high-risk vendor–material and vendor–plant combinations  
 Measure supplier performance consistency across plants  
 Prioritize suppliers for quality improvement actions  
 Forecast future defect risk using time series analysis  
 Deliver interactive dashboards for decision support  

---

## Dashboard Access (Hosted Online)
**Streamlit Dashboard (Interactive):**  
https://emlyon-final-project-usdqtyuvvkvndtdp5et43i.streamlit.app/

The dashboard provides:
- Supplier defect trends
- Plant performance
- Material risk interactions
- Supplier consistency analysis (CV)
- Priority ranking model
- 6-month defect forecast

---

## Dataset
The dataset contains real supplier quality records with:
| Column | Description |
|--------|-------------|
| Date | Defect record date |
| Vendor | Supplier name |
| Plant Location | Manufacturing plant |
| Material Type | Type of material |
| Defect Type | Defect category |
| Total Defect Qty | Defect quantity |
| Total Downtime Minutes | Downtime impact |

**Source:** Manufacturing supplier performance dataset (provided for academic use).

---

## Tools & Methods
| Category | Description |
|----------|-------------|
| Language | Python |
| Libraries | pandas, numpy, plotly, streamlit, statsmodels |
| Analysis | Groupby, aggregation, statistical ranking |
| Model | ARIMA/SARIMA (forecasting) |
| Dashboard | Streamlit |
| Visualization | Plotly |

---

## Project Structure
```
📁 emlyon-final-project
│── app.py                     # Streamlit dashboard
│── Final_Project_Group14.ipynb  # Notebook analysis
│── Supplier data.xlsx         # Dataset
│── README.md                  # Project documentation
│── requirements.txt           # Dependencies
```

---

## Run Locally (Optional)
To run the dashboard locally instead of online:
```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Requirements
Python 3.9 or above  
Install dependencies using:
```bash
pip install -r requirements.txt
```

---

## Academic Integrity
This project is original work submitted as part of the **Business Analytics** course at **EM Lyon Business School**. It reflects independent analysis and application of course concepts including descriptive analytics, time series modeling, and dashboarding.
 
