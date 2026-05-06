#
# QCentroid entrypoint
#
# DO NOT change the name of this file.
# DO NOT edit the signature of the run() function.
#

import logging
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

logger = logging.getLogger("qcentroid-user-log")


def run(input_data: dict, solver_params: dict, extra_arguments: dict) -> dict:

    logger.info("Start of my solver...")

    # -----------------------------
    # Setup
    # -----------------------------
    np.random.seed(42)

    pd.set_option("display.max_columns", 50)
    pd.set_option("display.width", 120)

    N_ASSETS = 120

    assets = pd.DataFrame({
        "asset_id": np.arange(N_ASSETS),
        "asset_type": np.random.choice(
            ["carril", "soldadura", "aguja", "tramo_via"],
            N_ASSETS,
            p=[0.40, 0.25, 0.15, 0.20]
        ),
        "age_years": np.random.randint(1, 35, N_ASSETS),
        "tonnage_mgt": np.random.uniform(5, 350, N_ASSETS),
        "traffic_intensity": np.random.uniform(0.2, 1.0, N_ASSETS),
        "thermal_stress": np.random.uniform(0.0, 1.0, N_ASSETS),
        "historical_defects": np.random.poisson(1.5, N_ASSETS),
        "criticality": np.random.uniform(0.2, 1.0, N_ASSETS),
        "maintenance_cost": np.random.uniform(2000, 20000, N_ASSETS)
    })

    scenarios = pd.DataFrame({
        "scenario": ["base", "alto_trafico", "estres_climatico", "presupuesto_limitado", "criticidad_alta"],
        "traffic_multiplier": [1.0, 1.4, 1.0, 1.0, 1.2],
        "climate_multiplier": [1.0, 1.0, 1.5, 1.0, 1.2],
        "budget_multiplier": [1.0, 1.0, 1.0, 0.6, 0.8],
        "criticality_multiplier": [1.0, 1.1, 1.1, 1.0, 1.4]
    })

    ACTIONS = {0: "no_intervenir", 1: "inspeccionar", 2: "reparar", 3: "sustituir"}

    risk_reduction = {0: 0.00, 1: 0.15, 2: 0.45, 3: 0.75}
    action_cost_multiplier = {0: 0.00, 1: 0.15, 2: 0.65, 3: 1.00}

    TOTAL_BUDGET = 180_000

    # -----------------------------
    # Risk model
    # -----------------------------
    def compute_base_risk(asset_row, scenario_row):
        degradation = (
            0.25 * asset_row["age_years"] / 35 +
            0.25 * asset_row["tonnage_mgt"] / 350 +
            0.20 * asset_row["traffic_intensity"] * scenario_row["traffic_multiplier"] +
            0.15 * asset_row["thermal_stress"] * scenario_row["climate_multiplier"] +
            0.15 * min(asset_row["historical_defects"] / 6, 1.0)
        )
        risk = degradation * asset_row["criticality"] * scenario_row["criticality_multiplier"]
        return float(min(risk, 1.0))

    # -----------------------------
    # Blocks
    # -----------------------------
    BLOCK_SIZE = 8
    blocks = [list(range(i, min(i + BLOCK_SIZE, N_ASSETS))) for i in range(0, N_ASSETS, BLOCK_SIZE)]

    # -----------------------------
    # Utility function
    # -----------------------------
    def block_utility(block_asset_ids, local_actions):
        scenario_reductions = []
        total_cost = 0.0

        for asset_id, action in zip(block_asset_ids, local_actions):
            asset = assets.loc[asset_id]
            total_cost += asset["maintenance_cost"] * action_cost_multiplier[action]

        for _, scenario in scenarios.iterrows():
            reduction = 0.0
            for asset_id, action in zip(block_asset_ids, local_actions):
                asset = assets.loc[asset_id]
                base_risk = compute_base_risk(asset, scenario)
                reduction += base_risk * risk_reduction[action]
            scenario_reductions.append(reduction)

        expected_reduction = float(np.mean(scenario_reductions))
        variance_reduction = float(np.var(scenario_reductions))

        block_budget = TOTAL_BUDGET / len(blocks)
        violation = max(0.0, total_cost - block_budget)

        utility = expected_reduction - 0.25 * variance_reduction - 0.00003 * total_cost - 0.5 * (violation / TOTAL_BUDGET)

        return float(utility), expected_reduction, variance_reduction, float(total_cost), float(violation)

    # -----------------------------
    # Sampling
    # -----------------------------
    def sample_local_configurations(block_size, n_configs=80):
        configs = []
        for _ in range(n_configs):
            config = np.random.choice(list(ACTIONS.keys()), size=block_size, p=[0.50, 0.25, 0.20, 0.05])
            configs.append(tuple(config))
        return list(set(configs))

    # -----------------------------
    # QIBBS
    # -----------------------------
    ETA = 1.5
    N_ITER = 25
    N_CONFIGS = 80

    qibbs_results = []

    for block_id, block_asset_ids in enumerate(blocks):
        configs = sample_local_configurations(len(block_asset_ids), N_CONFIGS)
        probabilities = np.ones(len(configs)) / len(configs)

        history = []

        for iteration in range(N_ITER):
            utilities = []
            for config in configs:
                u, _, _, _, _ = block_utility(block_asset_ids, config)
                utilities.append(u)

            utilities = np.array(utilities)
            centered = utilities - utilities.mean()

            weights = probabilities * np.exp(ETA * centered)
            probabilities = weights / weights.sum()

            best_idx = int(np.argmax(probabilities))
            history.append({
                "iteration": iteration,
                "best_probability": float(probabilities[best_idx]),
                "best_utility": float(utilities[best_idx])
            })

        best_idx = int(np.argmax(probabilities))
        best_config = configs[best_idx]

        best_utility, exp_red, var_red, cost, violation = block_utility(block_asset_ids, best_config)

        qibbs_results.append({
            "block_id": block_id,
            "asset_ids": block_asset_ids,
            "best_config": best_config,
            "best_utility": best_utility,
            "expected_risk_reduction": exp_red,
            "variance": var_red,
            "cost": cost,
            "violation": violation,
            "probability": float(probabilities[best_idx]),
            "history": history
        })

    logger.info("End of solver")

    # -----------------------------
    # RESULTS + PLOTS (DEBUG MODE)
    # -----------------------------
    results_df = pd.DataFrame([
        {
            "block_id": r["block_id"],
            "best_utility": r["best_utility"],
            "expected_risk_reduction": r["expected_risk_reduction"],
            "variance": r["variance"],
            "cost": r["cost"]
        }
        for r in qibbs_results
    ])

    # Ranking
    ranking = results_df.sort_values("best_utility", ascending=False).reset_index(drop=True)
    ranking["priority_rank"] = ranking.index + 1

    # -----------------------------
    # Plot 1: Utility por bloque
    # -----------------------------
    plt.figure(figsize=(10, 5))
    plt.bar(ranking["block_id"], ranking["best_utility"])
    plt.xlabel("Bloque de activos")
    plt.ylabel("Utilidad preventiva QIBBS")
    plt.title("Ranking de bloques por utilidad preventiva")
    plt.tight_layout()
    plt.show()

    # -----------------------------
    # Plot 2: Coste vs reducción de riesgo
    # -----------------------------
    plt.figure(figsize=(10, 5))
    plt.scatter(ranking["cost"], ranking["expected_risk_reduction"])
    plt.xlabel("Coste estimado")
    plt.ylabel("Reducción esperada de riesgo")
    plt.title("Coste vs reducción de riesgo por bloque")
    plt.tight_layout()
    plt.show()

    # -----------------------------
    # Plot 3: Evolución del mejor bloque
    # -----------------------------
    top_block_id = int(ranking.iloc[0]["block_id"])
    top_history = qibbs_results[top_block_id]["history"]
    top_history_df = pd.DataFrame(top_history)

    plt.figure(figsize=(10, 5))
    plt.plot(top_history_df["iteration"], top_history_df["best_probability"], marker="o")
    plt.xlabel("Iteración")
    plt.ylabel("Probabilidad mejor configuración")
    plt.title(f"Evolución QIBBS - Bloque {top_block_id}")
    plt.tight_layout()
    plt.show()

    return {
        "message": "Fin Solver QIBBS",
        "n_blocks": len(qibbs_results),
        "best_block": int(top_block_id)
    }
