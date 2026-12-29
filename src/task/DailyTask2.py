from datetime import datetime
import re
import traceback

from ok import Logger, TaskDisabledException
from src.Labels import Labels
from src.task.CultivationTask import CultivationTask
from src.task.EchoBoxMixin import EchoBoxMixin
from src.task.FarmEchoTask import FarmEchoTask
from src.task.FarmEchoTask2 import FarmEchoTask2
from src.task.ForgeryTask2 import ForgeryTask2
from src.task.GardenTask import GardenTask
from src.task.MergeEchoTask import MergeEchoTask
from src.task.NightmareNestTask import NightmareNestTask
from src.task.TacetTask2 import TacetTask2
from src.task.SimulationTask2 import SimulationTask2
from src.task.WWOneTimeTask import WWOneTimeTask
from src.task.BaseCombatTask import BaseCombatTask

logger = Logger.get_logger(__name__)

BATTLE_PASS_TITLE = re.compile(r'^(?:先[约約][电電][台臺]|Pioneer\s*Podcast|先駆ラジオ)$', re.I)
CHECK_WEEKLY_GARDEN = 'Check Weekly Garden'
AUTO_FARM_NIGHTMARE_NEST = 'Auto Farm all Nightmare Nest'
MERGE_ECHO_IF_DISCARDED_OVER_1000 = 'Merge Echo If discarded > 1000'
TELEPORT_AND_FARM_4C_ECHO = 'Teleport and Farm 4C Echo'
ADVANCED_SKILL_MATERIAL = '4C Echo and Advanced Skill Material'
ADDITIONAL_TASKS = 'Additional Tasks to Run After Daily Task'
USE_ECHO_BOX_FOR_DAILY = 'Use Echo Box for Daily Echo'
WHICH_TO_FARM = 'Which to Farm'
FIXED_COUNT = 'Fixed Count'
CULTIVATION_TARGET = 'Cultivation Target'
CULTIVATION_UNAVAILABLE = 'Cultivation Target requires Simplified Chinese. Continuing with Fixed Count.'


class DailyTask2(EchoBoxMixin, WWOneTimeTask, BaseCombatTask):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = '⭐ Daily Task'
        self.support_schedule_task = True
        self.default_config = {
            WHICH_TO_FARM: FIXED_COUNT,
            'Run Tacet or Forgery First': 'Tacet First',
            'Which Tacet Suppression to Farm': 1,  # starts with 1
            'Tacet Suppression Count': 0,
            'Which Forgery Challenge to Farm': 1,  # starts with 1
            'Forgery Challenge Count': 0,
            'Material Selection': 'Shell Credit',
            'Simulation Challenge Count': 0,
            'Farm Nightmare Nest for Daily Echo': True,
            USE_ECHO_BOX_FOR_DAILY: False,
            ADDITIONAL_TASKS: [CHECK_WEEKLY_GARDEN],
            'Task Retry': 5,
            'Exit with Error': True,
        }
        self.config_description = {
            'Which Tacet Suppression to Farm': 'The Tacet Suppression number in the F2 list.',
            'Tacet Suppression Count': 'farm Tacet Suppression N time(s), 60 stamina per time, set a large number to use all stamina',
            'Which Forgery Challenge to Farm': 'The Forgery Challenge number in the F2 list.',
            'Forgery Challenge Count': 'farm Forgery Challenge N time(s), 40 stamina per time, set a large number to use all stamina',
            'Material Selection': 'Resonator EXP / Weapon EXP / Shell Credit',
            'Simulation Challenge Count': 'farm Simulation Challenge N time(s), 40 stamina per time, set a large number to use all stamina',
            'Farm Nightmare Nest for Daily Echo': 'Farm 1 Echo from Nightmare Nest to complete Daily Task when needed.',
            USE_ECHO_BOX_FOR_DAILY: 'When needed, use an Echo box from the Bag to obtain an Echo and complete daily activities.',
            WHICH_TO_FARM: 'Cultivation Target follows the Guidebook cultivation target and the '
                           'Cultivation Resource Farm task settings (Simplified Chinese, 16:9).',
            ADDITIONAL_TASKS: 'Select optional tasks. (1) Nightmare Nest: runs before stamina farming to help complete the daily task (2) 4C Echo and Advanced Skill Material: runs before stamina farming (3) other tasks: run afterward.',
            'Task Retry': 'retry time(s) for each task',
            'Exit with Error': 'exit game and app with exception raised when option [Exit After Task] checked'
        }
        material_option_list = ['Resonator EXP', 'Weapon EXP', 'Shell Credit']
        stamina_farm_config_list = [
            'Which Tacet Suppression to Farm',
            'Tacet Suppression Count',
            'Which Forgery Challenge to Farm',
            'Forgery Challenge Count',
            'Material Selection',
            'Simulation Challenge Count',
        ]
        self.config_type = {
            WHICH_TO_FARM: {
                'type': 'drop_down',
                'options': [FIXED_COUNT, CULTIVATION_TARGET],
                'sub_configs': {
                    FIXED_COUNT: ['Run Tacet or Forgery First'],
                    CULTIVATION_TARGET: [],
                }
            },
            'Run Tacet or Forgery First': {
                'type': 'drop_down',
                'options': ['Tacet First', 'Forgery First'],
                'sub_configs': {
                    'Tacet First': stamina_farm_config_list,
                    'Forgery First': stamina_farm_config_list,
                }
            },
            'Material Selection': {
                'type': 'drop_down',
                'options': material_option_list
            },
            ADDITIONAL_TASKS: {
                'type': 'multi_selection',
                'options': [
                    CHECK_WEEKLY_GARDEN,
                    AUTO_FARM_NIGHTMARE_NEST,
                    MERGE_ECHO_IF_DISCARDED_OVER_1000,
                    TELEPORT_AND_FARM_4C_ECHO,
                    ADVANCED_SKILL_MATERIAL,
                ],
            },
        }
        self.add_exit_after_config()
        self.description = 'open game, login, monthly card, mail, farm, activity, radio'

    def selected_farm_mode(self):
        mode = self.config.get(WHICH_TO_FARM, FIXED_COUNT)
        if mode not in (FIXED_COUNT, CULTIVATION_TARGET):
            return FIXED_COUNT
        return mode

    def run(self):
        try:
            self.validate_additional_tasks()
            additional_tasks = self.config.get(ADDITIONAL_TASKS) or []
            #
            current_task = 'login_with_hot_update'
            self.info_set('current task', current_task)
            WWOneTimeTask.run(self)
            self.logged_in = False
            self.ensure_main(time_out=180)
            #
            current_task = 'leave_realm'
            self.info_set('current task', current_task)
            for i in range(1, self.config.get('Task Retry') + 1):
                try:
                    self.info_set('leave realm attempt', i)
                    self.leave_realm_after_login()
                    break
                except TaskDisabledException:
                    raise
                except Exception as e:
                    self.log_error(f'leave realm: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                    self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_LeaveRealm_Attempt_{i}')
                    self.ensure_main()
                    if (i >= self.config.get('Task Retry')):
                        self.log_error("未能离开登录后的秘境，需要手动登陆游戏处理。", notify=True)
            #
            current_task = 'redeem_codes'
            self.info_set('current task', current_task)
            for i in range(1, self.config.get('Task Retry') + 1):
                try:
                    self.info_set('redeem codes attempt', i)
                    self.ensure_main()
                    self.redeem_codes_once()
                    break
                except TaskDisabledException:
                    raise
                except Exception as e:
                    self.log_error(f'redeem codes: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                    self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_RedeemCodes_Attempt_{i}')
                    self.ensure_main()
                    if (i >= self.config.get('Task Retry')):
                        self.log_error("未能兑换直播兑换码，需要手动登陆游戏处理。", notify=True)
            #
            current_task = 'nightmare'
            nightmare_all = AUTO_FARM_NIGHTMARE_NEST in additional_tasks
            used_stamina, daily_reward_ready = self.open_daily()
            farm_mode = self.selected_farm_mode()
            need_stamina = (not daily_reward_ready) and used_stamina < 180
            cultivation_task = self.get_task_by_class(CultivationTask) if farm_mode == CULTIVATION_TARGET else None
            will_run_cultivation = bool(
                cultivation_task and need_stamina and cultivation_task.nightmare_enabled()
            )
            need_nightmare = nightmare_all or (
                    self.config.get('Farm Nightmare Nest for Daily Echo')
                    and not daily_reward_ready
                    and not will_run_cultivation
            )
            if need_nightmare:
                self.log_info('farming ALL nightmare nests ...') if nightmare_all else self.log_info('farming ONE nightmare nest ...')
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        # 劫持 NightmareNestTask.ensure_main 避免梦魇打完关书
                        self.get_task_by_class(NightmareNestTask).ensure_main = lambda *args, **kwargs: None
                        self.info_set('nightmare nest attempt', i)
                        self.ensure_main()
                        self.run_task_by_class(NightmareNestTask) if nightmare_all else self.get_task_by_class(NightmareNestTask).run_capture_mode()
                        self.log_info('nightmare nest(s) farmed')
                        break
                    except Exception as e:
                        self.log_error(f'nightmare nest attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_NightmareNest_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("梦魇祓除/残像聚落 任务未完成，需要手动登陆游戏处理。", notify=True)
                    finally:
                        # 还原 ensure_main，防范实例状态污染
                        self.get_task_by_class(NightmareNestTask).__dict__.pop('ensure_main', None)
            else:
                self.log_info('NO NEED to farm nightmare nest(s), skipped')
            #
            if ADVANCED_SKILL_MATERIAL in additional_tasks:
                current_task = "advanced_skill_material"
                self.info_set('current task', current_task)
                self.ensure_main()
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.ensure_main()
                        self.run_task_by_class(FarmEchoTask2)
                        self.sleep(1)
                        break
                    except Exception as e:
                        self.log_error(f'advanced skill material: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_AdvancedSkillMaterial_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 4C声骸和高级技能材料，需要手动登陆游戏处理。", notify=True)
            #
            run_fixed_counts = farm_mode != CULTIVATION_TARGET
            if farm_mode == CULTIVATION_TARGET:
                current_task = 'cultivation'
                self.info_set('current task', current_task)
                if cultivation_task is None:
                    self.log_info(self.tr(CULTIVATION_UNAVAILABLE), notify=True)
                    run_fixed_counts = True
                elif need_stamina:
                    for i in range(1, self.config.get('Task Retry') + 1):
                        try:
                            self.info_set('cultivation attempt', i)
                            self.ensure_main()
                            cultivation_task.farm_cultivation(daily=True, used_stamina=used_stamina)
                            self.sleep(1)
                            break
                        except TaskDisabledException:
                            raise
                        except Exception as e:
                            self.log_error(f'cultivation: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                            self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_Cultivation_Attempt_{i}')
                            self.ensure_main()
                            if (i >= self.config.get('Task Retry')):
                                self.log_error("未能完成养成目标，需要手动登陆游戏处理。", notify=True)
            #
            def tacet():
                nonlocal current_task
                current_task = 'farm_tacet'
                self.info_set('current task', current_task)
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.info_set('farm tacet attempt', i)
                        self.get_task_by_class(TacetTask2).farm_tacet(config=self.config)
                        break
                    except Exception as e:
                        self.log_error(f'farm tacet: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_Tacet_Attempt_{i}')
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 无音区，需要手动登陆游戏处理。", notify=True)
            def forgery():
                nonlocal current_task
                current_task = 'farm_forgery'
                self.info_set('current task', current_task)
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.info_set('farm forgery attempt', i)
                        self.get_task_by_class(ForgeryTask2).farm_forgery(config=self.config)
                        break
                    except Exception as e:
                        self.log_error(f'farm forgery: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_Forgery_Attempt_{i}')
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 凝素领域，需要手动登陆游戏处理。", notify=True)
            def simulation():
                nonlocal current_task
                current_task = 'farm_simulation'
                self.info_set('current task', current_task)
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.info_set('farm simulation attempt', i)
                        self.get_task_by_class(SimulationTask2).farm_simulation(config=self.config)
                        break
                    except Exception as e:
                        self.log_error(f'farm simulation: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_Simulation_Attempt_{i}')
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 模拟领域，需要手动登陆游戏处理。", notify=True)
            if run_fixed_counts:
                if self.config.get('Run Tacet or Forgery First') == 'Forgery First':
                    forgery(); tacet()
                else:
                    tacet(); forgery()
                simulation()
            #
            current_task = 'claim_daily'
            self.info_set('current task', current_task)
            for i in range(1, self.config.get('Task Retry') + 1):
                try:
                    self.ensure_main()
                    self.claim_daily()
                    self.sleep(1)
                    break
                except Exception as e:
                    self.log_error(f'claim daily: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                    self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_ClaimDaily_Attempt_{i}')
                    self.ensure_main()
                    if (i >= self.config.get('Task Retry')):
                        self.log_error("未能领取 每日奖励，需要手动登陆游戏处理。", notify=True)
            #
            current_task = 'claim_mail'
            self.info_set('current task', current_task)
            for i in range(1, self.config.get('Task Retry') + 1):
                try:
                    self.ensure_main()
                    self.claim_mail()
                    self.sleep(1)
                    break
                except Exception as e:
                    self.log_error(f'claim mail: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                    self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_ClaimMail_Attempt_{i}')
                    self.ensure_main()
                    if (i >= self.config.get('Task Retry')):
                        self.log_error("未能领取 邮件奖励，需要手动登陆游戏处理。", notify=True)
            #
            current_task = 'claim_millage'
            self.info_set('current task', current_task)
            self.ensure_main()
            for i in range(1, self.config.get('Task Retry') + 1):
                try:
                    self.ensure_main()
                    if not self.claim_battle_pass():
                        raise RuntimeError('Battle Pass page not detected')
                    self.sleep(1)
                    break
                except TaskDisabledException:
                    raise
                except Exception as e:
                    self.log_error(f'claim millage: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                    self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_ClaimBattlePass_Attempt_{i}')
                    self.ensure_main()
                    if (i >= self.config.get('Task Retry')):
                        self.log_error("未能领取 版本奖励，需要手动登陆游戏处理。", notify=True)
            #
            if CHECK_WEEKLY_GARDEN in additional_tasks:
                current_task = 'weekly_garden'
                self.info_set('current task', current_task)
                self.ensure_main()
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.ensure_main()
                        self.check_weekly_garden()
                        self.sleep(1)
                        break
                    except Exception as e:
                        self.log_error(f'weekly garden: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_WeeklyGarden_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 幻梦游园（周度游历），需要手动登陆游戏处理。", notify=True)
            if MERGE_ECHO_IF_DISCARDED_OVER_1000 in additional_tasks:
                current_task = 'discarded_echo'
                self.info_set('current task', current_task)
                self.ensure_main()
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.ensure_main()
                        self.check_discarded_echo()
                        self.sleep(1)
                        break
                    except Exception as e:
                        self.log_error(f'discarded echo: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_WeeklyGarden_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 弃置声骸融合，需要手动登陆游戏处理。", notify=True)
            #
            if TELEPORT_AND_FARM_4C_ECHO in additional_tasks:
                current_task = "teleport_and_farm_4c_echo"
                self.info_set('current task', current_task)
                self.ensure_main()
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.ensure_main()
                        self.run_task_by_class(FarmEchoTask)
                        self.sleep(1)
                        break
                    except Exception as e:
                        self.log_error(f'teleport and farm 4c echo: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_TeleportAndFarm4cEcho_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能完成 传送并刷取4C声骸，需要手动登陆游戏处理。", notify=True)
            #
            if self.config.get(USE_ECHO_BOX_FOR_DAILY, False):
                current_task = 'echo_box'
                self.info_set('current task', current_task)
                for i in range(1, self.config.get('Task Retry') + 1):
                    try:
                        self.info_set('echo box attempt', i)
                        self.ensure_main()
                        self.complete_daily_with_echo_box()
                        self.sleep(1)
                        break
                    except TaskDisabledException:
                        raise
                    except Exception as e:
                        self.log_error(f'echo box: attempt "{i}" failed\n{''.join(traceback.format_exception(e))}')
                        self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_EchoBox_Attempt_{i}')
                        self.ensure_main()
                        if (i >= self.config.get('Task Retry')):
                            self.log_error("未能用声骸箱补足日常，需要手动登陆游戏处理。", notify=True)
            #
        except Exception as e:
            self.log_error(f'每日任务错误 | {current_task} | {str(e)}\n{''.join(traceback.format_exception(e))}')
            self.screenshot(f'{datetime.now().strftime("%Y%m%d")}_DailyTask2_Error')
            #
            if not self.config.get('Exit with Error'):
                raise e

    def complete_daily_with_echo_box(self):
        """原日常领取完成后检查积分，必要时使用一个箱子，成功后复用原领取方法。

        不改变梦魇或体力流程；积分读不清、无箱子或开箱失败时继续后续日常。
        """
        completed = False
        try:
            self._echo_box_step(self.tr('Checking daily activity after claiming rewards'))
            self.open_daily()
            points = self._wait_for_daily_points()
            if points is None:
                self.log_info(self.tr('Could not read daily activity. No Echo box was used.'))
            elif points < 100:
                self.ensure_main()
                if self.use_one_echo_box():
                    self.ensure_main()
                    self.log_info(self.tr('Claiming daily rewards after using one Echo box'))
                    self.claim_daily()
                    completed = True
        except TaskDisabledException:
            raise
        except Exception as error:
            self.log_error(self.tr('Echo box daily completion failed; continuing daily tasks: {error}').format(
                error=error))
            self.screenshot('DailyEcho_box_failed')
            raise

        # 满分、读不清和无箱子时也可能停留在清单或背包，结束时恢复主界面。
        # 不使用 finally 恢复页面，确保手动停止后不再操作游戏。
        try:
            self.ensure_main()
        except TaskDisabledException:
            raise
        except Exception as error:
            self.log_error(self.tr('Could not return to the open world after the Echo box step: {error}').format(
                error=error))
            self.screenshot('DailyEcho_return_failed')
            raise
        return completed

    def validate_additional_tasks(self):
        additional_tasks = self.config.get(ADDITIONAL_TASKS) or []
        if ADVANCED_SKILL_MATERIAL in additional_tasks:
            farm_echo_task = self.get_task_by_class(FarmEchoTask2)
            if farm_echo_task.config.get('Teleport to Boss', 'No') == 'No':
                raise Exception(
                    self.tr(
                        '4C Echo and Advanced Skill Material requires "Teleport to Boss" to be enabled in 4C Echo and Advanced Skill Material Task.'
                    )
                )
        if TELEPORT_AND_FARM_4C_ECHO in additional_tasks:
            farm_echo_task = self.get_task_by_class(FarmEchoTask)
            if farm_echo_task.config.get('Teleport to Boss', 'No') == 'No':
                raise Exception(
                    self.tr(
                        'Teleport and Farm 4C Echo requires "Teleport to Boss" to be enabled in Farm Echo Task.'
                    )
                )
        if AUTO_FARM_NIGHTMARE_NEST in additional_tasks:
            nightmare_task = self.get_task_by_class(NightmareNestTask)
            if not nightmare_task.config.get('Which to Farm'):
                raise Exception(
                    self.tr(
                        'Auto Farm all Nightmare Nest requires at least one "Which to Farm" option.'
                    )
                )
        return True

    def leave_realm_after_login(self, time_out=20):
        """Leave a realm the game logged back into, so the daily starts in the open world.

        ensure_main() sends Esc while the game loads. In a realm that opens the "Leave now?" dialog,
        and right after a login the team HUD is still drawn behind it, so is_main() returns True
        while in_realm() cannot see the realm. The guidebook does not open there (#1802).
        """

        def in_open_world():
            if self.in_world():
                return True
            if self.in_realm():
                self.log_info('Daily Task started inside a realm, leaving it first')
                self.esc_world_confirm()
            elif self.find_one([Labels.confirm_btn_hcenter_vcenter, Labels.confirm_btn_highlight_hcenter_vcenter]):
                self.log_info('a dialog covers the HUD after login, closing it')
                self.back(after_sleep=2)
            return False

        if not self.wait_until(in_open_world, time_out=time_out, raise_if_not_found=False) and not self.in_world():
            self.log_info('world icon not found after login, continuing')

    def check_weekly_garden(self):
        self.info_set('current task', 'check weekly garden')
        self.log_info(self.tr('check weekly garden'))
        try:
            garden_task = self.get_task_by_class(GardenTask)
            garden_task.open_garden_weekly_page()
            if garden_task.is_weekly_garden_completed():
                self.log_info(self.tr('weekly garden already completed'))
                return
            self.log_info(self.tr('weekly garden not completed, run GardenTask'))
            self.run_task_by_class(GardenTask)
        except TaskDisabledException:
            raise
        except Exception as e:
            self.log_error(self.tr('GardenTask Failed'), e)
            self.screenshot('GardenTask')
            self.ensure_main(time_out=180)

    def check_discarded_echo(self):
        self.info_set('current task', 'check discarded echo')
        self.log_info(self.tr('check discarded echo'))
        merge_echo_task = self.get_task_by_class(MergeEchoTask)
        old_notify_if_not_enough = merge_echo_task.notify_if_not_enough
        try:
            merge_echo_task.notify_if_not_enough = False
            self.run_task_by_class(MergeEchoTask)
        except TaskDisabledException:
            raise
        except Exception as e:
            self.log_error(self.tr('MergeEchoTask Failed'), e)
            self.screenshot('MergeEchoTask')
            self.ensure_main(time_out=180)
        finally:
            merge_echo_task.notify_if_not_enough = old_notify_if_not_enough

    def battle_pass_open(self):
        # A number alone can also appear over the world HUD.
        if self.in_team()[0] or self.in_world():
            return False
        if self.is_browser():
            if self.find_one(Labels.esc_setting):
                return False
            if len(self.ocr(0.048, 0.03, 0.23, 0.095, match=BATTLE_PASS_TITLE)) != 1:
                return False
            # The level badge sits to the left of the XP fraction.
            return len(self.ocr(0.12, 0.17, 0.20, 0.26, match=re.compile(r'^(?:Lv\.?\s*)?\d{1,3}$', re.I))) == 1
        return bool(self.ocr(0.2, 0.13, 0.32, 0.22, match=re.compile(r'\d+')))

    def _terminal_battle_pass(self):
        if not self.find_one(Labels.esc_setting):
            return None
        entries = self.ocr(0.40, 0.20, 0.94, 0.36, match=BATTLE_PASS_TITLE)
        return entries[0] if len(entries) == 1 else None

    def _open_battle_pass(self):
        if self.is_browser():
            # Escape opens the Terminal without holding a browser modifier.
            self.send_key('esc')
            entry = self.wait_until(self._terminal_battle_pass, time_out=5, settle_time=0.3)
            if not entry:
                return False
            # The icon is directly above its caption in the first row.
            self.click(entry.center()[0], round(self.height * 0.19))
        else:
            try:
                self.send_key_down('alt')
                self.sleep(0.05)
                self.click_relative(0.86, 0.05)
            finally:
                self.send_key_up('alt')
        return self.wait_until(self.battle_pass_open, time_out=10, settle_time=1)

    def claim_battle_pass(self):
        self.log_info(self.tr('battle pass'))
        opened = self._open_battle_pass()
        if opened:
            self.click_relative(0.04, 0.3, after_sleep=1)
            self.click_relative(0.68, 0.91, hcenter=True, after_sleep=3)
            self.click_relative(0.04, 0.17, after_sleep=2)
            self.click_relative(0.68, 0.91, hcenter=True, after_sleep=2)
            self.wait_until(self.battle_pass_open, time_out=10, settle_time=1)
        else:
            self.log_warning(self.tr('Battle Pass page not detected. Skipping rewards.'), screenshot=True)
        self.ensure_main()
        return bool(opened)

    def open_daily(self):
        self.log_info(self.tr('open_daily'))
        self.openF2Book("gray_book_quest")
        self.click(0.17, 0.12, after_sleep=1)
        progress = self.ocr(0.1, 0.1, 0.5, 0.75, match=re.compile(r'^(\d+)/180$'))
        if not progress:
            self.click(0.974, 0.6, after_sleep=1)
            progress = self.ocr(0.1, 0.1, 0.5, 0.75, match=re.compile(r'^(\d+)/180$'))
        if progress:
            current = int(progress[0].name.split('/')[0])
        else:
            current = 0
        self.info_set('current daily progress', current)
        return current, self.get_total_daily_points() >= 100
        # 请注意：如果任务【累计消耗180点结晶波片】已完成，current 也可能为 0，因为翻页后也有可能识别不到已用体力。

    def get_total_daily_points(self):
        # 保留原有整数接口；开箱判断使用严格接口区分有效的 0 与识别失败。
        points = self._read_daily_points()
        points = points if points is not None else 0
        self.info_set('total daily points', points)
        return points

    def _read_daily_points(self):
        """只读取活跃度数字，不包含下方标题与里程碑；识别失败返回 None。"""
        boxes = self.ocr(0.175, 0.82, 0.285, 0.885,
                         match=re.compile(r'^\s*[0-9]{1,3}\s*$'), threshold=0.8)
        if len(boxes) == 1 and re.fullmatch(r'\s*[0-9]{1,3}\s*', boxes[0].name):
            return int(boxes[0].name.strip())
        return None

    def _wait_for_daily_points(self):
        """等待连续两帧一致，用元组保留有效的 0 点。"""
        previous = None

        def read_stable():
            nonlocal previous
            points = self._read_daily_points()
            result = (points,) if points is not None and points == previous else None
            previous = points
            return result

        result = self.wait_until(read_stable, time_out=5, settle_time=0)
        if result is not None:
            self.info_set('total daily points', result[0])
            return result[0]
        return None

    def claim_daily(self):
        self.info_set('current task', 'claim daily')
        self.openF2Book('gray_book_quest')
        if not self.find_one('boss_proceed', box=self.box_of_screen(0.803, 0.189, 0.960, 0.312)):
            self.log_info(self.tr('no_boss_proceed, click claim'))
            # Click [Guidebook] in [Terminal] interface
            self.click(0.885, 0.250, after_sleep=2)
        self.log_info(self.tr('claim daily reward via  coordinate'))
        self.click(0.930, 0.882, after_sleep=1)
        self.ensure_main(time_out=10)
        #
        _, daily_reward_ready = self.open_daily()
        self.ensure_main()
        if not daily_reward_ready:
            self.log_error("每日活跃度 任务未完成（可能因为体力不足），需要手动登陆游戏处理。", notify=True)


from ok import run_task
from config import config

if __name__ == "__main__":
    run_task(config, task=DailyTask2, debug=True)
