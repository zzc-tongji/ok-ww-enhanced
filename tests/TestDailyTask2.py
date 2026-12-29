import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ok import TaskDisabledException, og

from src.task.BaseWWTask import BaseWWTask
from src.task.CultivationTask import CultivationTask
from src.task.DailyTask2 import (
    ADDITIONAL_TASKS,
    AUTO_FARM_NIGHTMARE_NEST,
    CULTIVATION_TARGET,
    CULTIVATION_UNAVAILABLE,
    FIXED_COUNT,
    TELEPORT_AND_FARM_4C_ECHO,
    USE_ECHO_BOX_FOR_DAILY,
    WHICH_TO_FARM,
    DailyTask2,
)
from src.task.FarmEchoTask import FarmEchoTask
from src.task.NightmareNestTask import NightmareNestTask
from src.task.WWOneTimeTask import WWOneTimeTask


class TestDailyTask2CopiedReaders(unittest.TestCase):
    def setUp(self):
        self.task = DailyTask2.__new__(DailyTask2)
        self.task.tr = str
        self.task.log_info = Mock()
        self.task.log_error = Mock()
        self.task.openF2Book = Mock()
        self.task.click = Mock()
        self.task.ensure_main = Mock()
        self.task.info_set = Mock()

    def test_activity_above_100_counts_as_complete(self):
        self.task.ocr = Mock(side_effect=[
            [SimpleNamespace(name='40/180')],
            [SimpleNamespace(name='120')],
        ])

        self.assertEqual(self.task.open_daily(), (40, True))
        self.task.info_set.assert_any_call('total daily points', 120)

    def test_activity_reader_rejects_ambiguous_values(self):
        self.task.ocr = Mock(return_value=[
            SimpleNamespace(name='100'),
            SimpleNamespace(name='120'),
        ])

        self.assertIsNone(self.task._read_daily_points())

    def test_shared_daily_logs_are_translated(self):
        self.task.tr = lambda message: f't:{message}'
        self.task.find_one = Mock(return_value=None)
        self.task.box_of_screen = Mock()
        self.task.open_daily = Mock(return_value=(0, True))

        self.task.claim_daily()

        self.task.log_info.assert_any_call('t:no_boss_proceed, click claim')
        self.task.log_info.assert_any_call('t:claim daily reward via  coordinate')

    def test_claim_mail_uses_the_shared_method(self):
        self.assertIs(DailyTask2.claim_mail, BaseWWTask.claim_mail)


class TestDailyTask2Schedule(unittest.TestCase):
    def make_runner(self, retry=1):
        task = DailyTask2.__new__(DailyTask2)
        task.config = {
            'Task Retry': retry,
            'Exit with Error': True,
            ADDITIONAL_TASKS: [],
            'Farm Nightmare Nest for Daily Echo': True,
            'Run Tacet or Forgery First': 'Tacet First',
            USE_ECHO_BOX_FOR_DAILY: False,
            WHICH_TO_FARM: FIXED_COUNT,
            CULTIVATION_TARGET: False,
        }
        task.tr = str
        task._executor = Mock()
        task._executor.method.width = 1920
        task._executor.method.height = 1080
        for name in (
            'info_set', 'ensure_main', 'leave_realm_after_login', 'redeem_codes_once',
            'log_info', 'log_error', 'screenshot', 'sleep', 'claim_daily', 'claim_mail',
            'claim_battle_pass', 'run_task_by_class', 'validate_additional_tasks',
            'complete_daily_with_echo_box',
        ):
            setattr(task, name, Mock())
        task.open_daily = Mock(return_value=(0, True))
        task.claim_battle_pass.return_value = True
        task.get_task_by_class = Mock(return_value=Mock())
        return task

    def run_task(self, task):
        with patch.object(WWOneTimeTask, 'run'), patch.object(og, 'my_app', Mock()):
            task.run()

    def test_login_leaves_the_realm_before_redeeming_codes(self):
        task = self.make_runner()
        task.open_daily.side_effect = RuntimeError('stop')
        task.config['Exit with Error'] = False

        with self.assertRaisesRegex(RuntimeError, 'stop'):
            self.run_task(task)

        task.leave_realm_after_login.assert_called_once()
        task.redeem_codes_once.assert_called_once()

    def test_manual_stop_is_not_retried(self):
        task = self.make_runner(retry=3)
        task.leave_realm_after_login.side_effect = TaskDisabledException('stop')
        task.config['Exit with Error'] = False

        with self.assertRaises(TaskDisabledException):
            self.run_task(task)

        task.leave_realm_after_login.assert_called_once()
        task.redeem_codes_once.assert_not_called()

    def test_expired_redeem_code_is_not_a_failure(self):
        task = self.make_runner()
        task.redeem_codes_once.return_value = False

        self.run_task(task)

        task.redeem_codes_once.assert_called_once()
        task.claim_daily.assert_called()

    def test_cultivation_skips_only_the_single_daily_echo_nest(self):
        task = self.make_runner()
        task.config[WHICH_TO_FARM] = CULTIVATION_TARGET
        task.open_daily.return_value = (40, False)
        cultivation = Mock(game_lang='zh_CN')
        cultivation.nightmare_enabled.return_value = True
        nests = Mock()
        task.get_task_by_class.side_effect = lambda cls: cultivation if cls is CultivationTask else nests

        self.run_task(task)

        nests.run_capture_mode.assert_not_called()
        task.run_task_by_class.assert_not_called()
        cultivation.farm_cultivation.assert_called_once_with(daily=True, used_stamina=40)

    def test_farm_all_nests_still_runs_when_cultivation_clears_its_nest(self):
        task = self.make_runner()
        task.config[WHICH_TO_FARM] = CULTIVATION_TARGET
        task.config[ADDITIONAL_TASKS] = [AUTO_FARM_NIGHTMARE_NEST]
        task.open_daily.return_value = (40, False)
        cultivation = Mock(game_lang='zh_CN')
        cultivation.nightmare_enabled.return_value = True
        task.get_task_by_class.return_value = cultivation

        self.run_task(task)

        task.run_task_by_class.assert_any_call(NightmareNestTask)
        cultivation.farm_cultivation.assert_called_once()

    def test_missing_cultivation_task_continues_with_count_farms(self):
        task = self.make_runner()
        task.config[WHICH_TO_FARM] = CULTIVATION_TARGET
        farms = Mock()
        task.get_task_by_class.side_effect = lambda cls: None if cls is CultivationTask else farms

        self.run_task(task)

        task.log_info.assert_any_call(CULTIVATION_UNAVAILABLE, notify=True)
        farms.farm_tacet.assert_called_once()
        farms.farm_forgery.assert_called_once()
        farms.farm_simulation.assert_called_once()
        farms.farm_cultivation.assert_not_called()

    def test_cultivation_failure_is_retried(self):
        task = self.make_runner(retry=3)
        task.config[WHICH_TO_FARM] = CULTIVATION_TARGET
        task.open_daily.return_value = (40, False)
        cultivation = Mock()
        cultivation.nightmare_enabled.return_value = False
        cultivation.farm_cultivation.side_effect = RuntimeError('cultivation failed')
        task.get_task_by_class.return_value = cultivation

        self.run_task(task)

        self.assertEqual(cultivation.farm_cultivation.call_count, 3)
        task.log_error.assert_any_call('未能完成养成目标，需要手动登陆游戏处理。', notify=True)
        cultivation.farm_tacet.assert_not_called()

    def test_completed_daily_skips_cultivation(self):
        task = self.make_runner()
        task.config[WHICH_TO_FARM] = CULTIVATION_TARGET
        task.open_daily.return_value = (180, True)
        cultivation = Mock()
        task.get_task_by_class.return_value = cultivation

        self.run_task(task)

        cultivation.farm_cultivation.assert_not_called()
        cultivation.farm_tacet.assert_not_called()

    def test_closed_battle_pass_is_retried_then_reported(self):
        task = self.make_runner(retry=2)
        task.claim_battle_pass.return_value = False

        self.run_task(task)

        self.assertEqual(task.claim_battle_pass.call_count, 2)
        task.log_error.assert_any_call('未能领取 版本奖励，需要手动登陆游戏处理。', notify=True)

    def test_echo_box_runs_after_teleport_and_is_off_by_default(self):
        executor = Mock()
        executor.scene = None
        executor.global_config.get_config.return_value = {}
        created = DailyTask2(executor, Mock())
        self.assertFalse(created.default_config[USE_ECHO_BOX_FOR_DAILY])
        self.assertEqual(created.default_config[WHICH_TO_FARM], FIXED_COUNT)
        self.assertEqual(
            created.config_type[WHICH_TO_FARM]['sub_configs'][FIXED_COUNT],
            ['Run Tacet or Forgery First'],
        )
        self.assertEqual(created.config_type[WHICH_TO_FARM]['sub_configs'][CULTIVATION_TARGET], [])

        task = self.make_runner()
        self.run_task(task)
        task.complete_daily_with_echo_box.assert_not_called()

        order = []
        task.config[USE_ECHO_BOX_FOR_DAILY] = True
        task.config[ADDITIONAL_TASKS] = [TELEPORT_AND_FARM_4C_ECHO]
        task.run_task_by_class.side_effect = lambda cls: order.append(cls)
        task.complete_daily_with_echo_box.side_effect = lambda: order.append('echo_box')

        self.run_task(task)

        self.assertEqual(order, [FarmEchoTask, 'echo_box'])


if __name__ == '__main__':
    unittest.main()

