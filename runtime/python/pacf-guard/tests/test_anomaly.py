import unittest

from pacf_guard.anomaly import CUSUM, EWMA, LayeredAnomalyDetector, RollingMedianMAD


class AnomalyTests(unittest.TestCase):
    def test_cusum_detects_persistent_shift(self):
        detector = CUSUM(target_mean=10.0, allowance=0.5, threshold=4.0)
        signals = [detector.update(13.0) for _ in range(4)]
        self.assertTrue(signals[-1].anomalous)

    def test_mad_detects_outlier(self):
        detector = RollingMedianMAD(window=16, threshold=3.5)
        for x in (10, 11, 9, 10, 10, 11):
            detector.update(x)
        signal = detector.update(50)
        self.assertTrue(signal.anomalous)

    def test_ewma_accepts_finite_values(self):
        detector = EWMA(alpha=0.2)
        detector.update(1.0)
        signal = detector.update(1.1)
        self.assertFalse(signal.anomalous)
        with self.assertRaises(ValueError):
            detector.update(float("nan"))

    def test_layered_detector_has_bounded_metric_cardinality(self):
        detector = LayeredAnomalyDetector(max_metrics=1)
        detector.observe("latency", 1.0)
        with self.assertRaises(OverflowError):
            detector.observe("queue", 2.0)

    def test_layered_detector_returns_bounded_score(self):
        detector = LayeredAnomalyDetector()
        report = detector.observe("latency_ms", 10.0, target_mean=10.0)
        self.assertGreaterEqual(report.score, 0.0)
        self.assertLessEqual(report.score, 1.0)
        self.assertGreaterEqual(len(report.signals), 2)
        self.assertFalse(report.anomalous)


if __name__ == "__main__":
    unittest.main()
