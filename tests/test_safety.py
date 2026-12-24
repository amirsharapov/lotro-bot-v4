import unittest
from unittest.mock import patch
from src import window as win
from src import agent


class WindowTests(unittest.TestCase):
    def setUp(self):
        for name, value in dict(foreground=42, identity=(11, 22),
                                executable='lotroclient64.exe', visible=True,
                                enabled=True, iconic=False, bounds=(0, 0, 800, 600),
                                key_state=0, at_point=42, to_client=True,
                                post=True, scan=1).items():
            self.enterContext(patch.object(win, name, return_value=value))

        def rect(hwnd, pointer):
            pointer._obj.right = 800
            pointer._obj.bottom = 600
            return True
        self.enterContext(patch.object(win, 'client_rect', side_effect=rect))
        self.t = win.Target()
        self.enterContext(patch.object(win, '_target', self.t))

    def test_click_and_key_only_address_original_window(self):
        self.t.click(12, 25)
        agent.press('space', False)
        self.assertEqual([c.args[:2] for c in win.post.call_args_list],
                         [(42, msg) for msg in (512, 513, 514, 256, 257)])
        self.assertEqual(win.post.call_args.args[2], 32)

    def test_wrong_executable(self):
        win.executable.return_value = 'other.exe'
        self.assertRaises(win.SafetyStop, win.Target)
        win.post.assert_not_called()

    def test_focus_loss_during_wait_latches(self):
        win.foreground.return_value = 43
        self.assertRaises(win.SafetyStop, agent.sleep, 1)
        win.foreground.return_value = 42
        self.assertRaises(win.SafetyStop, self.t.down, 'u')
        win.post.assert_not_called()

    def test_focus_loss_mid_click(self):
        win.foreground.side_effect = [42, 42, 43]
        self.assertRaises(win.SafetyStop, self.t.click, 20, 20)
        win.post.assert_called_once_with(42, 512, 0, 20 | (20 << 16))

    def test_reused_handle(self):
        win.identity.return_value = (11, 55)
        self.assertRaises(win.SafetyStop, self.t.down, 'ctrl')
        win.post.assert_not_called()

    def test_overlay(self):
        win.at_point.return_value = 77
        self.assertRaises(win.SafetyStop, self.t.click, 20, 20)
        win.post.assert_not_called()

    def test_outside_client(self):
        self.assertRaises(win.SafetyStop, self.t.click, 800, 100)
        win.post.assert_not_called()

    def test_stop_key(self):
        win.key_state.return_value = -32768
        self.assertRaises(win.SafetyStop, self.t.down, 'u')
        win.post.assert_not_called()

    def test_moved(self):
        win.bounds.return_value = (1, 0, 801, 600)
        self.assertRaises(win.SafetyStop, self.t.click, 20, 20)
        win.post.assert_not_called()

    def test_no_fallback_on_failure(self):
        win.post.return_value = False
        self.assertRaises(win.SafetyStop, self.t.down, 'u')
        win.post.assert_called_once()
