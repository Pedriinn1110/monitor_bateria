import unittest
from unittest.mock import Mock, patch

import monitor_bateria_fones as monitor


class BatteryAlerts(unittest.TestCase):
    def setUp(self):
        self.panel = monitor.HeadphoneBatteryPanel.__new__(monitor.HeadphoneBatteryPanel)
        self.panel.last_alert = None
        self.panel.popup = None
        self.panel.banner = Mock()
        self.panel.banner_text = Mock()
        self.panel.hero = Mock()
        self.panel.tray_icon = Mock()
        self.panel._show_popup = Mock()
        self.beep = self.enterContext(patch.object(monitor.winsound, "MessageBeep"))

    def test_thresholds_and_rearming(self):
        for level in (30.1, 30, 29, 0, 31, 25, 99.9, 100, 100, 99.9, 100):
            self.panel._update_alert(level, "Corsair HS80")
        titles = [call.args[0] for call in self.panel._show_popup.call_args_list]
        self.assertEqual(titles, ["Bateria baixa"] * 2 + ["Carga completa"] * 2)
        self.assertEqual(self.beep.call_count, 4)
        self.assertEqual(self.panel.tray_icon.notify.call_count, 4)

    def test_tray_failure_does_not_block_popup(self):
        self.panel.tray_icon.notify.side_effect = OSError()
        self.panel._update_alert(30, "Corsair HS80")
        self.panel.tray_icon = None
        self.panel._update_alert(100, "Corsair HS80")
        self.assertEqual(self.panel._show_popup.call_count, 2)
        self.assertEqual(self.beep.call_count, 2)

    def test_retry_failed_window(self):
        self.panel._show_popup.side_effect = [monitor.tk.TclError(), None]
        for _ in range(3):
            self.panel._update_alert(100, "Corsair HS80")
        self.assertEqual(self.panel._show_popup.call_count, 2)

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
