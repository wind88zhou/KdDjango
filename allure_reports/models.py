from django.db import models
from django.utils import timezone


class AllureReport(models.Model):
    """A generated Allure2-compatible result set with a self-contained HTML report."""
    name = models.CharField('报告名称', max_length=200)
    created_at = models.DateTimeField('生成时间', default=timezone.now)
    total = models.IntegerField('结果总数', default=0)
    passed = models.IntegerField('通过', default=0)
    failed = models.IntegerField('失败', default=0)
    broken = models.IntegerField('异常', default=0)
    skipped = models.IntegerField('跳过', default=0)
    results_dir = models.CharField('结果目录', max_length=500, blank=True, default='')
    html_file = models.CharField('HTML 报告', max_length=500, blank=True, default='')
    native_generated = models.BooleanField('已生成原生 Allure 报告', default=False)
    note = models.TextField('备注', blank=True, default='')

    class Meta:
        ordering = ['-id']

    @property
    def pass_rate(self):
        return round(self.passed * 100.0 / self.total, 1) if self.total else 0.0
