"""Exercise F: describe the clusters of a registered or logged KMeans model.

uv run python explore_clusters.py                 the latest registered version (k=2)
"""

import argparse

import matplotlib.pyplot as plt
import mlflow
import pandas as pd

from energy_pipeline import features
from energy_pipeline.config import PROJECT_ROOT
from energy_pipeline.train import CLUSTERING_NAME, TRACKING_URI, load_hourly

OUTPUT_DIR = PROJECT_ROOT / "rapports"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", help="run identifier copied from the MLflow interface")
    args = parser.parse_args()

    mlflow.set_tracking_uri(TRACKING_URI)
    if args.run_id:
        model = mlflow.sklearn.load_model(f"runs:/{args.run_id}/model")
    else:
        model = mlflow.sklearn.load_model(f"models:/{CLUSTERING_NAME}/latest")

    profiles = features.daily_profiles(load_hourly())
    labels = pd.Series(
        model.predict(profiles), index=pd.to_datetime(profiles.index), name="cluster"
    )
    k = labels.nunique()
    print(f"k = {k}, {len(labels)} days\n")


    print("Days per cluster:")
    print(labels.value_counts().sort_index().to_string(), "\n")

    print("Cluster x month (number of days):")
    print(pd.crosstab(labels, labels.index.month, colnames=["month"]).to_string(), "\n")


    day_type = pd.Series(labels.index.dayofweek >= 5, index=labels.index, name="day_type").map(
        {False: "weekday", True: "weekend"}
    )
    print("Cluster x day type (share of each day type, in %):")
    print((pd.crosstab(labels, day_type, normalize="columns") * 100).round(1).to_string(), "\n")

    mean_profiles = profiles.groupby(labels.values).mean()
    fig, ax = plt.subplots(figsize=(9, 5))
    for cluster, row in mean_profiles.iterrows():
        ax.plot(range(24), row.values, marker="o", label=f"cluster {cluster}")
    ax.axhline(1.0, color="grey", linewidth=0.8, linestyle="--")
    ax.set_xticks(range(24))
    ax.set_xlabel("Local hour")
    ax.set_ylabel("Consumption / daily mean")
    ax.set_title(f"Mean daily profile of each cluster (k = {k})")
    ax.legend()
    fig.tight_layout()
    OUTPUT_DIR.mkdir(exist_ok=True)
    output = OUTPUT_DIR / f"cluster_profiles_k{k}.png"
    fig.savefig(output, dpi=120)
    print(f"Figure saved: {output}")


if __name__ == "__main__":
    main()