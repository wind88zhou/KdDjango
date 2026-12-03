import json
from django.db import models


class UiCase(models.Model):
    """A Playwright-based UI automation case, stored as ordered steps."""
    name = models.CharField('用例名称', max_length=200)
    url = models.CharField('起始 URL', max_length=1000)
    steps = models.TextField(
        '操作步骤(JSON)', default='[]',
        help_text='步骤格式: [{"action":"fill|click|wait|assert_text|screenshot|goto",'
                  '"selector":"#id","value":"内容","seconds":1}]',
    )
    browser = models.CharField('浏览器', max_length=20, default='chromium',
                               choices=[('chromium', 'Chromium'), ('firefox', 'Firefox'),
                                        ('webkit', 'WebKit')])
    headless = models.BooleanField('无头模式', default=True)
    enabled = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name

    def steps_list(self):
        try:
            value = json.loads(self.steps or '[]')
            return value if isinstance(value, list) else []
        except (ValueError, TypeError):
            return []


class UiRun(models.Model):
    RESULT_CHOICES = [('pass', '通过'), ('fail', '失败'), ('error', '错误')]
    case = models.ForeignKey(UiCase, on_delete=models.CASCADE, related_name='runs', verbose_name='用例')
    result = models.CharField('结果', max_length=10, choices=RESULT_CHOICES)
    duration_ms = models.IntegerField('耗时(ms)', default=0)
    log = models.TextField('执行日志', blank=True, default='')
    screenshot = models.CharField('截图路径', max_length=500, blank=True, default='')
    run_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']
