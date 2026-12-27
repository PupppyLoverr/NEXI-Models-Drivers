from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import psutil

from benchmark import main, windows_memory


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_forwards_custom_voice(self):
        with patch("benchmark.sys.argv", ["benchmark.py", "--llm", "llm.gguf",
                                           "--out", "replies", "--voice", "custom.onnx", "input.wav"]), \
                patch("benchmark.subprocess.Popen") as popen, \
                patch("benchmark.psutil.Process"), patch("benchmark.Thread"), patch("builtins.print"):
            child = popen.return_value
            child.stdout = ['{"endpoint_s": 0, "stt_s": 0, "llm_s": 0, "tts_s": 0, "first_audio_s": 0}']
            child.wait.return_value = 0
            main()

        self.assertEqual(popen.call_args.args[0][-4:], ["--voice", "custom.onnx", "--wav", "input.wav"])

    def test_windows_memory_includes_descendants_and_skips_exited_processes(self):
        launcher = Mock()
        launcher.memory_info.return_value = SimpleNamespace(peak_wset=10, peak_pagefile=20)
        inference = Mock()
        inference.memory_info.return_value = SimpleNamespace(peak_wset=926, peak_pagefile=1432)
        exited = Mock()
        exited.memory_info.side_effect = psutil.NoSuchProcess(123)
        launcher.children.return_value = [exited, inference]

        self.assertEqual(windows_memory(launcher), (926, 1432))
        launcher.children.assert_called_once_with(recursive=True)

    def test_windows_memory_without_launcher_child(self):
        inference = Mock()
        inference.children.return_value = []
        inference.memory_info.return_value = SimpleNamespace(peak_wset=926, peak_pagefile=1432)

        self.assertEqual(windows_memory(inference), (926, 1432))
