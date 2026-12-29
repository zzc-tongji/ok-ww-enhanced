---
name: merge-into-daily-task-2
description: Port changes made to the original Daily Task after the enhanced Daily Task file's last commit. First compare both files at that commit to record the enhanced task's own forks, then bring over only what the original added or changed afterward. Send the summary and execution plan back in the conversation, and edit code only after the user confirms. Add the enhanced retry and error logging to new steps, and place copied code to minimize the diff. Use for "merge DailyTask into DailyTask2", "merge DailyTask2", "update DailyTask2", "sync the original daily task into the enhanced daily task", "port DailyTask updates", "把 DailyTask 合进 DailyTask2", "合并DailyTask2", "更新DailyTask2", "同步原版日常到增强日常", or "DailyTask 有更新要移植". Whole-repository merges stay with merge-upstream.
---

# Merge Into Daily Task 2

Run this from the repository root. The original task is `src/task/DailyTask.py`. The enhanced task is `src/task/DailyTask2.py`. Do not import the original task class.

This skill defines how to judge and port a change. An order, switch, or schedule left unported in one run is the result of that comparison, not a permanent rule. Judge again the next time the original task changes.

## 1. Compare twice before editing

1. Find the last commit that modified the enhanced task file. That commit is the boundary.
2. At that commit, compare the original task with the enhanced task. Those differences are the enhanced task's own forks, such as scheduling, counts, and extra steps. Record them. Do not later treat them as missing original features and overwrite them.
3. List what the original task changed after that commit. That list is the porting queue. The work is to bring over additions and changes the enhanced task does not yet have.

If the original task has no substantive change after the boundary, stop and say so. Do not edit the enhanced task merely to make the files match.

## 2. Report and wait

The result of the comparison is a summary and an execution plan sent back in the conversation. Do not edit code, catalogs, or tests in that turn.

The summary must include:

- The boundary commit and what the enhanced task already differed on at that point.
- What the original task added or changed afterward, and which of those items will be ported, reused, adapted to a fork, or left alone, with the reason.
- The proposed call order, retry and error logging, copy placement, and any new user-visible strings.

Stop after sending the plan. Continue with the edits only after the user explicitly confirms that plan. A request to port or update is not confirmation of the plan. If the user changes the plan, send the revised plan and wait again.

## 3. How to port

For each item in the porting queue, check it against the forks from step 1:

- If the original task moved the function into a class the enhanced task can inherit or import, delete the enhanced copy and call the shared method.
- If the function still exists only on the original task and is not part of an enhanced fork, copy it verbatim. When the insertion point is a choice, place it in the same relative position as in the original so the diff between the two files stays small.
- If the change lands on an existing fork, do not replace the enhanced structure with the original one. Port only the part that still holds inside the fork, and state why the rest stays.
- Leave steps that exist only on the enhanced task unchanged.

Adapt only the call site to the enhanced task's retry, notification, and config. If a copied function swallows an exception and that would keep the outer retry from running, add `raise` at the end of that `except` only. A manual stop must keep propagating. Do not treat it as an ordinary failure and retry it.

A step or task added to the original after the boundary needs the same retry and error logging as the enhanced task's existing steps: a failure screenshot, a final notification, and a re-raised manual stop. Do not skip that wrapper because the new work is only a function call.

## 4. Logs and translations

If the original wraps a log in `self.tr` and the enhanced task logs the same sentence, wrap it in `self.tr` too. Do not rewrite the enhanced task's own retry records or notifications. Do not add `self.tr` to a sentence the original itself does not translate.

For new user-visible strings, including config labels, options, and notified copy, follow `ok-script-i18n`: add them to the existing locale catalogs and compile them. Keep config keys as stable English. Do not store a translated label as the persisted key. Do not catalog log-only sentences.

## 5. Validation

Run game-free tests with the repository `.venv` Python, plus the related existing tests. A copied method must match the original line for line, except for the `raise` allowed above. Tests must cover the new step's call order, that an existing fork was not overwritten, and that a manual stop is not retried.

Do not commit unless the user asks.
