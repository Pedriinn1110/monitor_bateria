import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import monitor_bateria_fones as monitor


class BatteryAlerts(unittest.TestCase):
    def setUp(self):
        self.panel = monitor.HeadphoneBatteryPanel.__new__(monitor.HeadphoneBatteryPanel)
        self.panel.last_alert = None
        self.panel.root = Mock()
        self.panel.banner = Mock()
        self.panel.banner_text = Mock()
        self.panel.hero = Mock()
        self.panel.tray_icon = Mock()
        self.worker = self.enterContext(patch.object(monitor.threading, "Thread"))
        self.popup = self.enterContext(patch.object(monitor.tk, "Toplevel"))
        self.beep = self.enterContext(patch.object(monitor.winsound, "MessageBeep"))

    def test_thresholds_and_rearming(self):
        levels = (30.1, 30, 29, 0, 31, 25, 99.9, 100, 100, 99.9, 100)
        counts = (0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 4)
        for level, count in zip(levels, counts):
            self.panel._update_alert(level, "Corsair HS80")
            self.assertEqual(self.worker.return_value.start.call_count, count)
        self.worker.assert_called_with(target=monitor._play_alert_sound, daemon=True)
        self.popup.assert_not_called()
        self.panel.root.assert_not_called()
        self.assertEqual(self.panel.root.method_calls, [])
        self.beep.assert_not_called()
        self.panel.tray_icon.notify.assert_not_called()

    def test_alerts_with_hidden_panel_and_no_tray(self):
        self.panel.tray_icon = None
        self.panel._update_alert(30, "Corsair HS80")
        self.assertIn("30%", self.panel.banner_text.configure.call_args.kwargs["text"])
        self.panel._update_alert(100, "Corsair HS80")
        self.assertIn("100%", self.panel.banner_text.configure.call_args.kwargs["text"])
        self.assertEqual(self.worker.return_value.start.call_count, 2)
        self.panel._update_alert(80, "Corsair HS80")
        self.panel.banner.pack_forget.assert_called_once()

    def test_audio_unavailable_stays_silent(self):
        with patch.object(monitor.winsound, "PlaySound", side_effect=RuntimeError) as play:
            monitor._play_alert_sound()
        play.assert_called_once()
        data, flags = play.call_args.args
        self.assertEqual(data, Path(__file__).with_name("alerta_bateria.wav").read_bytes())
        self.assertEqual(flags, monitor.winsound.SND_MEMORY | monitor.winsound.SND_NODEFAULT)
        self.beep.assert_not_called()

    def test_missing_sound_does_not_trigger_system_warning(self):
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError), \
                patch.object(monitor.winsound, "PlaySound") as play:
            monitor._play_alert_sound()
        play.assert_not_called()
        self.beep.assert_not_called()

    def test_hs80_reports(self):
        for pid, channel in ((monitor.HEADSET_PID, 0), (monitor.RECEIVER_PID, 1)):
            with self.subTest(pid=pid), patch.object(monitor.hid, "device") as factory:
                device = factory.return_value
                device.write.return_value = 64
                device.read.side_effect = [
                    [1, channel, 6, 0, 4, 0],
                    [1, 1 - channel, 2, 0, 0, 0],
                    [1, channel, 2, 0, 233, 3],
                    [1, channel, 2, 0, 44, 1],
                    bytes([1, channel, 2, 0, 232, 3]),
                ]
                item = {"product_id": pid, "path": b"test"}
                self.assertEqual(monitor.read_battery(item), 30)
                self.assertEqual(monitor.read_battery(item), 100)
                self.assertEqual(device.close.call_count, 2)
