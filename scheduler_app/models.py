from django.db import models
from django.utils import timezone


class Schedule(models.Model):
    """A scheduled test run: interval or 5-field cron expression."""
    TYPE_CHOICES = [
        ('api', '接口测试'), ('ui', 'UI 自动化'), ('perf', '性能测试'), ('ai', 'AI 评测'),
    ]
    MODE_CHOICES = [('interval', '固定间隔'), ('cron', 'Cron 表达式')]
    STATUS_CHOICES = [('idle', '空闲'), ('running', '执行中'), ('error', '异常')]

    name = models.CharField('任务名称', max_length=200)
    task_type = models.CharField('任务类型', max_length=10, choices=TYPE_CHOICES, default='api')
    target_id = models.IntegerField('目标用例/任务 ID')
    mode = models.CharField('调度方式', max_length=10, choices=MODE_CHOICES, default='interval')
    interval_seconds = models.IntegerField('间隔(秒)', default=300)
    cron_expr = models.CharField('Cron 表达式', max_length=100, blank=True, default='',
                                 help_text='分 时 日 月 周，例如: */5 * * * *')
    enabled = models.BooleanField('启用', default=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='idle')
    next_run_at = models.DateTimeField('下次执行', null=True, blank=True)
    last_run_at = models.DateTimeField('上次执行', null=True, blank=True)
    last_result = models.CharField('上次结果', max_length=20, blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name

    def compute_next_run(self, now=None):
        from .engine import next_run_time
        now = now or timezone.now()
        return next_run_time(self, now)


class ScheduleLog(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='logs',
                                 verbose_name='调度任务')
    started_at = models.DateTimeField('开始时间', auto_now_add=True)
    duration_ms = models.IntegerField('耗时(ms)', default=0)
    status = models.CharField('结果', max_length=20, default='pass')
    message = models.TextField('摘要', blank=True, default='')

    class Meta:
        ordering = ['-id']
