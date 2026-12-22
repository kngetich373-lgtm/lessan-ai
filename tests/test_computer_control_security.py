"""Security regression tests for AI-driven desktop input actions."""

import unittest
from unittest.mock import patch

from actions import computer_control as module


class FakePlayer:
    def __init__(self, approved):
        self.approved = approved
        self.prompts = []

    def confirm_action(self, title, message):
        self.prompts.append((title, message))
        return self.approved

    def write_log(self, message):
        pass


class ComputerControlApprovalTests(unittest.TestCase):
    def test_mutating_action_is_blocked_without_ui_approval_channel(self):
        result = module.computer_control({"action": "type", "text": "hello"})

        self.assertIn("explicit user approval is unavailable", result)

    def test_mutating_action_is_blocked_when_user_denies(self):
        player = FakePlayer(False)
        with patch.object(module, "_type") as type_action:
            result = module.computer_control(
                {"action": "type", "text": "send this"}, player=player
            )

        self.assertIn("User did not approve", result)
        self.assertEqual(len(player.prompts), 1)
        type_action.assert_not_called()

    def test_mutating_action_runs_only_after_user_approval(self):
        player = FakePlayer(True)
        with patch.object(module, "_type", return_value="typed") as type_action:
            result = module.computer_control(
                {"action": "type", "text": "approved text"}, player=player
            )

        self.assertEqual(result, "typed")
        type_action.assert_called_once_with("approved text")
        self.assertEqual(len(player.prompts), 1)

    def test_read_only_screenshot_does_not_require_confirmation(self):
        with patch.object(module, "_screenshot", return_value="captured") as screenshot:
            result = module.computer_control({"action": "screenshot"})

        self.assertEqual(result, "captured")
        screenshot.assert_called_once_with(None)


if __name__ == "__main__":
    unittest.main()
