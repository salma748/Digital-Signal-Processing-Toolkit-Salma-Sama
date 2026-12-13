import unittest
from types import SimpleNamespace
from unittest.mock import patch

from matplotlib.figure import Figure

from gui.plot_panel import PlotPanel
from gui.signal_quantization_window import SignalQuantizationWindow
from models.signal import Signal


class _PlotRecorder:
    def show_message(self, message):
        self.state = ("message", message)

    def show_signals(self, signals, title):
        self.state = ("signals", signals, title)

    def show_quantization_error(self, signal):
        self.state = ("error", dict(signal.samples))


class _ResultsRecorder:
    def __init__(self):
        self.rows = {}

    def get_children(self):
        return list(self.rows)

    def delete(self, item):
        del self.rows[item]

    def insert(self, parent, position, values):
        item = max(self.rows, default=-1) + 1
        self.rows[item] = values


class QuantizationErrorPlotTests(unittest.TestCase):
    def test_plot_shows_indexed_positive_negative_and_zero_errors(self):
        panel = SimpleNamespace(figure=Figure(), _redraw=lambda: None)

        PlotPanel.show_quantization_error(
            panel, Signal({8: 0.0, 1: 0.25, 4: -0.125})
        )

        ax = panel.figure.axes[0]
        error_line, zero_line = ax.lines
        self.assertEqual(list(error_line.get_xdata()), [1, 4, 8])
        self.assertEqual(list(error_line.get_ydata()), [0.25, -0.125, 0.0])
        self.assertEqual(list(zero_line.get_ydata()), [0, 0])
        self.assertEqual(ax.get_title(), "Quantization Error")
        self.assertEqual(ax.get_xlabel(), "Sample Index (n)")
        self.assertEqual(ax.get_ylabel(), "Quantization Error")
        self.assertTrue(all(line.get_visible() for line in ax.get_xgridlines()))
        self.assertTrue(all(line.get_visible() for line in ax.get_ygridlines()))

    def test_repeated_quantization_replaces_error_graph_data(self):
        window = self._make_window(
            Signal({0: -1.0, 1: 0.0, 2: 1.0}),
            signal_name="first.txt",
        )

        SignalQuantizationWindow._quantize(window)
        first_errors = window.error_plot_panel.state[1]
        window.value_entry.value = "1"
        SignalQuantizationWindow._quantize(window)

        self.assertNotEqual(first_errors, window.error_plot_panel.state[1])
        self.assertEqual(window.error_plot_panel.state[0], "error")
        self.assertEqual(window.plot_panel.state[0], "signals")

    def test_loading_another_signal_clears_both_plots(self):
        window = self._make_window(
            Signal({0: -1.0, 1: 0.0, 2: 1.0}),
            signal_name="first.txt",
        )
        window.signal_label = SimpleNamespace(config=lambda **kwargs: None)

        with (
            patch(
                "gui.signal_quantization_window.filedialog.askopenfilename",
                return_value="second.txt",
            ),
            patch(
                "gui.signal_quantization_window.read_signal_from_file",
                return_value=Signal({3: 2.0, 9: 3.0}),
            ),
        ):
            SignalQuantizationWindow._load_signal(window)

        self.assertEqual(window.signal.samples, {3: 2.0, 9: 3.0})
        self.assertEqual(window.plot_panel.state[0], "message")
        self.assertEqual(window.error_plot_panel.state[0], "message")

        SignalQuantizationWindow._quantize(window)

        self.assertEqual(
            window.error_plot_panel.state,
            ("error", {3: 0.125, 9: -0.125}),
        )

    def _make_window(self, signal, signal_name):
        window = SimpleNamespace(
            signal=signal,
            signal_name=signal_name,
            mode_var=SimpleNamespace(get=lambda: "bits"),
            value_entry=SimpleNamespace(value="2", get=lambda: window.value_entry.value),
            results_tree=_ResultsRecorder(),
            plot_panel=_PlotRecorder(),
            error_plot_panel=_PlotRecorder(),
            status_var=SimpleNamespace(set=lambda value: None),
        )
        window._clear_results = lambda: SignalQuantizationWindow._clear_results(window)
        window._show_validation_error = lambda message: self.fail(message)
        return window


if __name__ == "__main__":
    unittest.main()
