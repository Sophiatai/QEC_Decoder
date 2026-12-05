import numpy as np
import matplotlib.pyplot as plt

from main import run_method_2_heatmap_scan, write_method_2_seed_failure_report


def test_method_2_report_requires_all_five_total_failure_rates_below_threshold(tmp_path, monkeypatch):
    monkeypatch.setattr('main.METHOD_2_MAX_TOTAL_FAILURE_RATE', 0.4)
    seed_failure_rates = {
        seed: np.full((5, 5), 0.35)
        for seed in range(2026, 2031)
    }
    seed_failure_rates[2027][0, 1] = 0.4
    seed_failure_rates[2028][1, 0] = 0.41

    report_path = write_method_2_seed_failure_report(
        '1', 0.09, 100, 100, seed_failure_rates, out=tmp_path)
    report = report_path.read_text(encoding='utf-8')

    assert '# 方法二：五種 seed 的低總失敗率參數組合' in report
    assert '| 0.60 | 0.60 | 35.00% | 35.00% | 35.00% | 35.00% | 35.00% |' in report
    assert '| 0.60 | 0.70 |' not in report
    assert '| 0.70 | 0.60 |' not in report
    assert '總失敗率門檻：< 40.00%' in report


def test_method_2_image_paths_include_seed_and_return_total_failure_grid(tmp_path, monkeypatch):
    class StubCode:
        H_X = np.zeros((1, 1), dtype=np.uint8)
        H_Z = np.zeros((1, 1), dtype=np.uint8)

    class StubDecoder:
        def __init__(self, ok):
            self.ok = ok

        def decode(self, syndrome):
            return np.zeros(1, dtype=int), self.ok, 1

    image_paths = []
    decoder_count = 0

    monkeypatch.setattr('main.BBCodeStructure', lambda choice: StubCode())
    monkeypatch.setattr('main.make_samples', lambda *args, **kwargs: [
        (np.zeros(1, dtype=int), np.zeros(1, dtype=int),
         np.zeros(1, dtype=int), np.zeros(1, dtype=int))
    ])
    def make_stub_decoder(*args, **kwargs):
        nonlocal decoder_count
        decoder_count += 1
        return StubDecoder(decoder_count % 2 == 0)

    monkeypatch.setattr('main.make_decoder', make_stub_decoder)
    monkeypatch.setattr('main.logical_failure', lambda *args: False)

    def record_plot(fig, path, show):
        image_paths.append(path)
        plt.close(fig)

    monkeypatch.setattr('main.finish_plot', record_plot)

    _, _, total_failure_rates = run_method_2_heatmap_scan(
        '1', num_trials=1, max_iter=1, seed=2030, out=tmp_path,
        show=False, return_failure_rates=True)

    assert [path.name for path in image_paths] == [
        'method_2_heatmap_x_2030.png',
        'method_2_heatmap_z_2030.png',
        'method_2_heatmap_total_2030.png',
    ]
    np.testing.assert_array_equal(total_failure_rates, np.ones((5, 5)))
