from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from member_a_api import read_counties

FEATURES = ["diabetes_adj", "obesity_adj", "inactivity_adj"]
SEEDS = [0, 1, 2, 3, 42]


def main():
    counties = read_counties()

    eligible = counties.dropna(subset=FEATURES).copy()

    scaled = StandardScaler().fit_transform(eligible[FEATURES])

    print(f"Counties included: {len(eligible)}")
    print(f"Random seeds: {SEEDS}\n")

    for k in range(2, 6):
        labels_by_seed = []

        for seed in SEEDS:
            model = KMeans(
                n_clusters=k,
                random_state=seed,
                n_init=10,
            )
            labels_by_seed.append(model.fit_predict(scaled))

        reference_labels = labels_by_seed[-1]

        stability_scores = [
            adjusted_rand_score(reference_labels, labels)
            for labels in labels_by_seed[:-1]
        ]

        silhouette = silhouette_score(scaled, reference_labels)

        print(f"k = {k}")
        print(f"  Silhouette score: {silhouette:.3f}")
        print(
            "  Adjusted Rand index compared with seed 42: "
            + ", ".join(f"{score:.3f}" for score in stability_scores)
        )
        print()


if __name__ == "__main__":
    main()
