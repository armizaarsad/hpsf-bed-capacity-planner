import numpy as np
import pandas as pd
import streamlit as st
import model as m

st.set_page_config(page_title="HPSF Bed Capacity Planner", page_icon="🏥", layout="wide")
st.sidebar.title("HPSF Capacity Planner")
st.sidebar.caption("MAXD5163 • Modelling & Decision Making")
page = st.sidebar.radio("Navigation", ["Overview", "Monte Carlo simulator", "Capacity optimization", "Comparative analysis"])
st.sidebar.divider()
st.sidebar.caption("Academic decision-support prototype • 2024 baseline • Hospital-level aggregate data")

@st.cache_data
def get_samples(growth, alos, factor):
    return m.samples_for(growth, alos, factor)

@st.cache_data
def get_comparisons():
    return m.scenario_comparison(), m.capacity_comparison(), m.method_comparison()

def risk_display(risk):
    return f"{risk:.3f}%" if risk else "0 observed"

def download(df, filename):
    st.download_button("Download results (CSV)", df.to_csv(index=False).encode(), filename, "text/csv")

if page == "Overview":
    st.title("Hospital bed capacity planning")
    st.write("Hospital Pakar Sultanah Fatimah, Muar | Risk-based optimization using Monte Carlo simulation")
    df = m.historical_data()
    a, b, c, d = st.columns(4)
    a.metric("Operational beds", "560")
    b.metric("Official beds", "575")
    c.metric("Reported BOR", "67.75%")
    d.metric("Average length of stay", "3.66 days")
    st.subheader("Historical trends (2020–2024)")
    left, right = st.columns(2)
    with left:
        st.markdown("**Bed capacity**")
        st.line_chart(df.set_index("Year")[["Official_Beds", "Operational_Beds"]])
        st.markdown("**Average daily admissions**")
        st.line_chart(df.set_index("Year")["Daily_Average_Admissions"])
    with right:
        st.markdown("**Bed occupancy rate (%)**")
        st.line_chart(df.set_index("Year")["BOR_Percent"])
        st.markdown("**Average length of stay (days)**")
        st.line_chart(df.set_index("Year")["ALOS_Days"])
    st.subheader("Historical dataset")
    st.dataframe(df, hide_index=True, use_container_width=True)
    download(df, "hpsf_historical_data.csv")
    st.caption("Source: HPSF hospital-level statistics extracted for the coursework from KKM Petunjuk Kesihatan 2021–2025 (reporting years 2020–2024).")
    st.info("Purpose: estimate minimum bed capacity that meets a selected shortage-risk tolerance under hypothetical admission growth, length of stay and demand variability.")

elif page in ["Monte Carlo simulator", "Capacity optimization"]:
    st.title(page)
    st.caption("Change the planning assumptions and assess their effect on bed demand. All simulated trials represent independent snapshots.")
    with st.sidebar:
        st.subheader("Scenario parameters")
        growth = st.slider("Admission growth (%)", 0, 50, 40, 5)
        alos = st.selectbox("Average length of stay (days)", m.ALOS_VALUES, index=2)
        factor = st.selectbox("Demand variance factor", [1, 2, 4], format_func=lambda f: "1× — Poisson" if f == 1 else f"{f}× — Negative Binomial")
        tolerance = st.selectbox("Shortage risk tolerance (%)", [1, 5, 10], index=1)
        capacity = st.number_input("Capacity to evaluate (beds)", min_value=1, max_value=1500, value=560, step=1)
    samples = get_samples(growth, alos, factor)
    required = m.minimum_capacity(samples, tolerance)
    risk = m.shortage_risk(samples, capacity)
    optimized = m.shortage_risk(samples, required)
    distribution = m.theoretical_distribution(growth, alos, factor)
    a, b, c, d = st.columns(4)
    a.metric("Expected demand", f"{m.mean_demand(growth, alos):.2f} beds")
    b.metric("Risk at selected capacity", risk_display(risk))
    c.metric("Minimum required beds", str(required))
    d.metric("Additional beds vs 560", str(max(0, required - m.OPERATIONAL)))
    if page == "Monte Carlo simulator":
        st.subheader("Simulated demand distribution")
        counts = pd.Series(samples).value_counts().sort_index()
        hist = counts.reindex(range(int(samples.min()), int(samples.max())+1), fill_value=0)
        st.bar_chart(hist.rename("Trial frequency"))
        st.caption(f"Selected capacity: {capacity} beds • observed demand range: {samples.min()}–{samples.max()} beds")
        summary = pd.DataFrame({
            "Metric": ["Simulation trials", "Simulated mean", "Simulated standard deviation", "Shortage events", "Estimated shortage risk (%)", "Theoretical shortage risk (%)"],
            "Value": [len(samples), samples.mean(), samples.std(), int((samples > capacity).sum()), risk, 100*distribution.sf(capacity)]
        })
        st.dataframe(summary, hide_index=True, use_container_width=True)
    else:
        st.subheader(m.planning_decision(required))
        st.write(f"The simulated minimum of **{required} beds** satisfies the **{tolerance}%** risk constraint, with observed shortage risk of **{optimized:.3f}%**.")
        st.caption(f"Analytical benchmark: {int(distribution.ppf(1-tolerance/100))} beds. One fewer simulated bed produces risk of {m.shortage_risk(samples, required-1):.3f}%.")
        alternatives = sorted(set([m.OPERATIONAL, m.OFFICIAL, 600, 650, capacity, required]))
        summary = pd.DataFrame({"Capacity (beds)": alternatives,
                                "Shortage risk (%)": [m.shortage_risk(samples, c) for c in alternatives]})
        summary["Meets threshold"] = summary["Shortage risk (%)"] <= tolerance
        st.bar_chart(summary.set_index("Capacity (beds)")["Shortage risk (%)"])
        st.dataframe(summary, hide_index=True, use_container_width=True)
        st.caption("Activation or expansion requires assessment of staffing, equipment, infrastructure and service requirements. Do not interpret the modeled minimum as a recommendation to remove existing beds.")
    download(summary, "scenario_results.csv")
    st.warning("Hypothetical scenarios, not operational forecasts. A risk estimate of zero indicates no observed shortages in the simulation. Annual aggregate data cannot establish daily variability or validate ward-level requirements.")

else:
    st.title("Comparative analysis")
    st.caption("Reproduces the notebook's baseline Poisson scenarios using 3.66-day ALOS and 100,000 trials per scenario.")
    scenario, capacity, methods = get_comparisons()
    tabs = st.tabs(["Growth scenarios", "Capacity alternatives", "Planning methods", "Sensitivity"])
    with tabs[0]:
        st.subheader("Minimum capacity at 5% risk tolerance")
        plot = scenario.set_index("Admission growth (%)")["Minimum beds"].to_frame()
        plot["Operational capacity"] = m.OPERATIONAL
        plot["Official capacity"] = m.OFFICIAL
        st.line_chart(plot)
        st.dataframe(scenario.round(4), hide_index=True, use_container_width=True)
        download(scenario, "growth_scenarios.csv")
    with tabs[1]:
        st.subheader("Shortage risk (%) by capacity")
        st.dataframe(capacity.style.format("{:.3f}").apply(lambda col: ["background-color: #fbd5d5; color: #722" if v>5 else "background-color: #d7f4e4; color: #163" for v in col]), use_container_width=True)
        st.caption("Green: meets illustrative 5% risk tolerance. Red: exceeds it.")
    with tabs[2]:
        st.subheader("Deterministic target BOR versus Monte Carlo")
        st.line_chart(methods.pivot(index="Growth (%)", columns="Method", values="Required beds"))
        st.line_chart(methods.pivot(index="Growth (%)", columns="Method", values="Shortage risk (%)"))
        st.dataframe(methods.round(4), hide_index=True, use_container_width=True)
        st.caption("Lower risk may require more beds. The methods use different planning constraints; no claim of universal superiority is made.")
    with tabs[3]:
        st.subheader("Risk tolerance")
        risk_rows = []
        for g, s in m.canonical_samples().items():
            for t in [1, 5, 10]:
                risk_rows.append([g, f"{t}% risk tolerance", m.minimum_capacity(s,t)])
        risk_df = pd.DataFrame(risk_rows, columns=["Growth (%)","Threshold","Capacity"])
        st.line_chart(risk_df.pivot(index="Growth (%)", columns="Threshold", values="Capacity"))
        st.subheader("ALOS and demand variability")
        chosen_growth = st.selectbox("Growth scenario (%)", m.GROWTHS, index=4)
        rows = []
        for a in m.ALOS_VALUES:
            for f in [1,2,4]:
                rows.append([a, f"{f}× variance", m.minimum_capacity(get_samples(chosen_growth,a,f),5)])
        sensitivity = pd.DataFrame(rows, columns=["ALOS (days)", "Variance", "Minimum beds"])
        st.dataframe(sensitivity.pivot(index="ALOS (days)", columns="Variance", values="Minimum beds"), use_container_width=True)
        st.caption("Combined sensitivity scenarios use reproducible custom random streams. Small differences from notebook sensitivity tables are possible because the streams differ.")

st.divider()
#st.caption("Academic proof of concept • Hypothetical planning thresholds • Not a clinical or operational decision system")
st.markdown(
    """
     <div style='text-align: center; font-size: 13px; color: grey;'>
        <b>Risk-Based Hospital Bed Capacity Optimization Using Monte Carlo Simulation</b><br>
        A Case Study of Hospital Pakar Sultanah Fatimah, Muar<br><br>
        <b>Developed by Norarmiza binti Arsad | M152520006</b><br>
        MAXD5163 - Modelling and Decision Making<br>
        Master of Technology (Data Science and Analytics) | UTeM<br><br>
        <small>Academic Proof of Concept | For Educational and Research Purposes</small>
    </div>
    """,
    unsafe_allow_html=True
)