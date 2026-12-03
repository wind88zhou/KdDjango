import os
import threading

from django.apps import AppConfig


class SchedulerAppConfig(AppConfig):
    name = 'scheduler_app'
    verbose_name = '测试计划定时调度'

    def ready(self):
        # Auto-start the scheduler thread in the web process. Avoid the
        # runserver reloader parent and one-off management commands.
        import sys
        is_runserver = 'runserver' in sys.argv
        reload_parent = (is_runserver and os.environ.get('RUN_MAIN') != 'true'
                         and '--noreload' not in sys.argv)
        if reload_parent:
            return
        if any(cmd in sys.argv for cmd in ('migrate', 'makemigrations', 'check', 'collectstatic')):
            return
        if os.environ.get('TESTDEV_NO_SCHEDULER') == '1':
            return
        from .engine import start_scheduler
        start_scheduler()
