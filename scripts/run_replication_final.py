"""Run the final original-paper replication without overwriting Phase 1 results."""

from src.replication_final import run_final_replication


if __name__ == "__main__":
    table, _ = run_final_replication()
    print(table[table.sample_specification == "inferred_April_2015"][
        ["factor", "panel", "published_alpha_annual_percent", "estimated_alpha_annual_percent",
         "estimated_factor_beta", "n", "alpha_p_value"]].to_string(index=False))