"""Reproducible hospital-level capacity planning for the MAXD5163 coursework."""
import numpy as np
import pandas as pd
from scipy.stats import poisson, nbinom

SEED = 42
N_TRIALS = 100_000
BASE_ADMISSIONS = 103.96
BASE_ALOS = 3.66
OPERATIONAL = 560
OFFICIAL = 575
GROWTHS = [0, 10, 20, 30, 40, 50]
ALOS_VALUES = [3.49, 3.58, 3.66, 4.25]

def historical_data():
    return pd.DataFrame({
        "Year": [2020, 2021, 2022, 2023, 2024],
        "Official_Beds": [550, 550, 575, 575, 575],
        "Operational_Beds": [550, 550, 560, 560, 560],
        "Total_Admissions": [34899, 29519, 35108, 38842, 38049],
        "Daily_Average_Admissions": [95.35, 80.87, 96.19, 106.42, 103.96],
        "BOR_Percent": [60.87, 62.66, 62.62, 68.14, 67.75],
        "ALOS_Days": [3.49, 4.25, 3.66, 3.58, 3.66],
        "Total_Deaths": [1086, 1568, 1261, 1116, 1178],
        "Turnover_Interval_Days": [2.24, 2.54, 2.18, 1.67, 1.74],
    })

def mean_demand(growth, alos):
    return BASE_ADMISSIONS * (1 + growth / 100) * alos

def canonical_samples():
    rng = np.random.default_rng(SEED + 1)
    return {g: (np.random.default_rng(SEED).poisson(mean_demand(g, BASE_ALOS), N_TRIALS)
                if g == 0 else rng.poisson(mean_demand(g, BASE_ALOS), N_TRIALS))
            for g in GROWTHS}

def samples_for(growth, alos, factor):
    mu = mean_demand(growth, alos)
    if factor == 1 and np.isclose(alos, BASE_ALOS) and growth in GROWTHS:
        return canonical_samples()[growth]
    # Independent reproducible stream for custom scenarios.
    rng = np.random.default_rng(np.random.SeedSequence(
        [SEED, 10, int(round(growth * 100)), int(round(alos * 100)), factor]))
    if factor == 1:
        return rng.poisson(mu, N_TRIALS)
    return rng.negative_binomial(mu / (factor - 1), 1 / factor, N_TRIALS)

def shortage_risk(samples, capacity):
    return float(np.mean(samples > capacity) * 100)

def minimum_capacity(samples, tolerance):
    rank = len(samples) - len(samples) * int(tolerance) // 100
    return int(np.partition(samples, rank - 1)[rank - 1])

def theoretical_distribution(growth, alos, factor):
    mu = mean_demand(growth, alos)
    return poisson(mu) if factor == 1 else nbinom(mu / (factor - 1), 1 / factor)

def planning_decision(required):
    if required <= OPERATIONAL:
        return "Retain existing operational capacity"
    if required <= OFFICIAL:
        return "Assess activation of additional official beds"
    return "Assess capacity expansion"

def scenario_comparison():
    rows = []
    for growth, samples in canonical_samples().items():
        minimum = minimum_capacity(samples, 5)
        rows.append({
            "Admission growth (%)": growth,
            "Mean demand": mean_demand(growth, BASE_ALOS),
            "Existing risk (%)": shortage_risk(samples, OPERATIONAL),
            "Minimum beds": minimum,
            "Optimized risk (%)": shortage_risk(samples, minimum),
            "Additional beds": max(0, minimum - OPERATIONAL),
            "Decision": planning_decision(minimum),
        })
    return pd.DataFrame(rows)

def capacity_comparison():
    return pd.DataFrame(
        {c: {g: shortage_risk(s, c) for g, s in canonical_samples().items()}
         for c in [560, 575, 600, 650]}).rename_axis("Admission growth (%)")

def method_comparison():
    rows = []
    for g, s in canonical_samples().items():
        for bor in [75, 80, 85, 90]:
            c = int(np.ceil(mean_demand(g, BASE_ALOS) / (bor / 100)))
            rows.append([g, f"BOR {bor}%", c, shortage_risk(s, c)])
        c = minimum_capacity(s, 5)
        rows.append([g, "Monte Carlo 5%", c, shortage_risk(s, c)])
    return pd.DataFrame(rows, columns=["Growth (%)", "Method", "Required beds", "Shortage risk (%)"])
