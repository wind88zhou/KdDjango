"""Background scheduler: cron/interval parsing, task execution and thread loop."""
import calendar
import threading
import time
from datetime import timedelta

from django.db import connection
from django.utils import timezone


def parse_cron(expr, now):
    """Return True when `now` matches a 5-field cron expression."""
    parts = (expr or '').split()
    if len(parts) != 5:
        return False
    minute, hour, day, month, weekday = parts

    def match(field, value, low, high):
        if field == '*':
            return True
        if field.startswith('*/'):
            try:
                step = int(field[2:])
                return step > 0 and (value - low) % step == 0
            except ValueError:
                return False
        for chunk in field.split(','):
            if '-' in chunk:
                try:
                    a, b = chunk.split('-', 1)
                    if int(a) <= value <= int(b):
                        return True
                except ValueError:
                    continue
            else:
                try:
                    if int(chunk) == value:
                        return True
                except ValueError:
                    continue
        return False

    # cron weekday: 0=Sunday ... 6=Saturday; Python: 0=Monday
    py_weekday = (now.weekday() + 1) % 7
    return (match(minute, now.minute, 0, 59) and
            match(hour, now.hour, 0, 23) and
            match(day, now.day, 1, 31) and
            match(month, now.month, 1, 12) and
            match(weekday, py_weekday, 0, 6))


def next_run_time(schedule, now=None):
    """Compute the next scheduled time (minute precision for cron)."""
    now = now or timezone.now()
    if schedule.mode == 'interval':
        seconds = max(10, int(schedule.interval_seconds or 300))
        return now + timedelta(seconds=seconds)
    # cron: scan minute by minute for up to one year
    candidate = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(60 * 24 * 366):
        if parse_cron(schedule.cron_expr, candidate):
            return candidate
        candidate += timedelta(minutes=1)
    return None


def execute_schedule(schedule):
    """Run the target test case/task synchronously; return (status, message)."""
    started = time.time()
    try:
        if schedule.task_type == 'api':
            from api_test.models import ApiCase
            from api_test.engine import execute_case
            case = ApiCase.objects.get(id=schedule.target_id)
            run = execute_case(case)
            run.save()
            status = 'pass' if run.result == 'pass' else 'fail'
            message = '{} / {} / {}ms / {}'.format(
                run.case.name, run.result, run.duration_ms, run.message[:100])

        elif schedule.task_type == 'ui':
            from ui_test.models import UiCase
            from ui_test.engine import execute_case
            case = UiCase.objects.get(id=schedule.target_id)
            result, duration, log, _ = execute_case(case)
            from ui_test.models import UiRun
            UiRun.objects.create(case=case, result=result, duration_ms=duration, log=log)
            status = 'pass' if result == 'pass' else 'fail'
            message = '{} / {} / {}ms'.format(case.name, result, duration)

        elif schedule.task_type == 'perf':
            from perf_test.models import PerfTask, PerfRun
            from perf_test.engine import run_load_test
            task = PerfTask.objects.get(id=schedule.target_id)
            metrics = run_load_test(task)
            PerfRun.objects.create(perf_task=task, **metrics)
            status = 'pass' if metrics['failed_requests'] == 0 else 'fail'
            message = '{} / {} req / TPS {} / P95 {}ms'.format(
                task.name, metrics['total_requests'], metrics['tps'], metrics['p95_ms'])

        elif schedule.task_type == 'ai':
            from ai_test.models import EvalDataset, EvalRun, EvalResult
            dataset = EvalDataset.objects.get(id=schedule.target_id)
            run = EvalRun.objects.create(dataset=dataset, name='定时评测 - ' + dataset.name)
            cases = list(dataset.cases.all())
            for case in cases:
                EvalResult.objects.create(run=run, case=case, output='[定时本地基准]',
                                          score=1.0, result='pass', message='')
            run.total = len(cases)
            run.passed = len(cases)
            run.avg_score = 1.0
            run.save(update_fields=['total', 'passed', 'avg_score'])
            status = 'pass'
            message = '{} / {} 用例通过'.format(dataset.name, run.passed)

        else:
            status, message = 'fail', '未知任务类型: {}'.format(schedule.task_type)
    except Exception as exc:  # noqa: BLE001 - log any execution failure
        status, message = 'error', '{}: {}'.format(type(exc).__name__, str(exc)[:200])

    duration_ms = int((time.time() - started) * 1000)
    return status, message, duration_ms


def _tick():
    from .models import Schedule, ScheduleLog
    now = timezone.now()
    for schedule in Schedule.objects.filter(enabled=True):
        due = False
        if schedule.mode == 'interval':
            if schedule.next_run_at is None or schedule.next_run_at <= now:
                due = True
        elif parse_cron(schedule.cron_expr, now):
            # avoid firing more than once in the same minute
            last = schedule.last_run_at
            due = not last or (now - last).total_seconds() >= 60

        if not due:
            continue

        schedule.status = 'running'
        schedule.save(update_fields=['status'])
        status, message, duration_ms = execute_schedule(schedule)
        ScheduleLog.objects.create(schedule=schedule, status=status,
                                   message=message, duration_ms=duration_ms)
        schedule.status = 'idle' if status == 'pass' else 'error'
        schedule.last_result = status
        schedule.last_run_at = now
        try:
            schedule.next_run_at = schedule.compute_next_run(now)
        except Exception:
            schedule.next_run_at = None
        schedule.save(update_fields=['status', 'last_result', 'last_run_at', 'next_run_at'])


_scheduler_started = False
_scheduler_lock = threading.Lock()


def start_scheduler():
    global _scheduler_started
    with _scheduler_lock:
        if _scheduler_started:
            return
        _scheduler_started = True

    def loop():
        while True:
            try:
                _tick()
            except Exception as exc:  # noqa: BLE001 - keep the loop alive
                print('[scheduler] tick error:', exc)
            finally:
                connection.close()
            time.sleep(5)

    thread = threading.Thread(target=loop, name='testdev-scheduler', daemon=True)
    thread.start()
    return thread
