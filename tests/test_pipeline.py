import json
import unittest
from pathlib import Path

from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score


class MetricSanityTests(unittest.TestCase):
    def test_perfect_partition_has_perfect_external_scores(self):
        truth = [1, 1, 2, 2]
        prediction = [8, 8, 5, 5]
        self.assertEqual(normalized_mutual_info_score(truth, prediction), 1.0)
        self.assertEqual(adjusted_rand_score(truth, prediction), 1.0)

    def test_processed_datasets_exist(self):
        root = Path(__file__).resolve().parents[1]
        for dataset, expected_nodes in (("karate", 34), ("football", 115)):
            mapping = root / "datasets" / "processed" / dataset / "node_mapping.tsv"
            self.assertTrue(mapping.exists())
            self.assertEqual(len(mapping.read_text(encoding="utf-8").splitlines()) - 1, expected_nodes)

    def test_paper_datasets_match_reported_sizes(self):
        root = Path(__file__).resolve().parents[1]
        expected = {
            "football": (115, 613, True),
            "dblp": (317080, 1049866, False),
            "amazon": (334863, 925872, False),
            "lfr_50000_author_mu_05": (50000, 1011887, True),
        }
        for dataset, (nodes, edges, has_ground_truth) in expected.items():
            directory = root / "datasets" / "processed" / dataset
            metadata = json.loads(
                (directory / "metadata.json").read_text(encoding="utf-8")
            )
            self.assertEqual(metadata["nodes"], nodes)
            self.assertEqual(metadata["edges"], edges)
            self.assertEqual(metadata["has_ground_truth"], has_ground_truth)
            with (directory / "edges.txt").open(encoding="utf-8") as handle:
                self.assertEqual(sum(1 for _ in handle), edges)

    def test_lfr_metadata_and_labels_are_complete(self):
        root = Path(__file__).resolve().parents[1]
        for size in (500, 1000):
            for suffix, mu in (("01", 0.1), ("03", 0.3), ("05", 0.5), ("06", 0.6)):
                directory = root / "datasets" / "processed" / f"lfr_{size}_mu_{suffix}"
                metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
                labels = (directory / "ground_truth.tsv").read_text(encoding="utf-8").splitlines()
                self.assertEqual(metadata["nodes"], size)
                self.assertEqual(metadata["mu"], mu)
                self.assertEqual(metadata["connected_components"], 1)
                self.assertEqual(len(labels), size)

    def test_dynamic_stream_contains_all_update_types(self):
        root = Path(__file__).resolve().parents[1]
        stream = root / "datasets" / "dynamic" / "lfr_1000_mu_03"
        operations = set()
        for batch in range(1, 9):
            metadata = json.loads(
                (stream / f"snapshot_{batch:02d}" / "metadata.json").read_text(
                    encoding="utf-8"
                )
            )
            batch_operations = [update["operation"] for update in metadata["updates"]]
            self.assertEqual(batch_operations.count("insert_edge"), 10)
            self.assertEqual(batch_operations.count("delete_edge"), 10)
            self.assertEqual(batch_operations.count("insert_node"), 2)
            self.assertEqual(batch_operations.count("delete_node"), 1)
            operations.update(batch_operations)
        self.assertEqual(
            operations, {"insert_edge", "delete_edge", "insert_node", "delete_node"}
        )

    def test_all_static_algorithms_have_complete_results(self):
        root = Path(__file__).resolve().parents[1]
        algorithms = {
            "blackhole",
            "louvain",
            "infomap",
            "labelprop",
            "spectral",
            "fr_kmeans",
        }
        datasets = {
            "karate",
            "football",
            "lfr_500_mu_01",
            "lfr_500_mu_03",
            "lfr_500_mu_05",
            "lfr_500_mu_06",
            "lfr_1000_mu_01",
            "lfr_1000_mu_03",
            "lfr_1000_mu_05",
            "lfr_1000_mu_06",
        }
        for dataset in datasets:
            for algorithm in algorithms:
                for seed in (42, 43, 44, 45, 46):
                    evaluation = (
                        root
                        / "results"
                        / dataset
                        / algorithm
                        / f"seed_{seed}"
                        / "evaluation.json"
                    )
                    self.assertTrue(evaluation.exists(), str(evaluation))


if __name__ == "__main__":
    unittest.main()
