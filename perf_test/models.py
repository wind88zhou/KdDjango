from django.db import models


class PerfTask(models.Model):
    """A load-testing scenario configuration."""
    name = models.CharField('任务名称', max_length=200)
    url = models.CharField('压测地址', max_length=1000)
    method = models.CharField('请求方法', max_length=10, default='GET',
                              choices=[('GET', 'GET'), ('POST', 'POST')])
    body = models.TextField('请求体', blank=True, default='')
    concurrency = models.IntegerField('并发数', default=10)
    duration = models.IntegerField('持续时间(秒)', default=10)
    headers = models.TextField('请求头(JSON)', blank=True, default='{}')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name


class PerfRun(models.Model):
    perf_task = models.ForeignKey(PerfTask, on_delete=models.CASCADE, related_name='runs',
                                  verbose_name='压测任务')
    started_at = models.DateTimeField('开始时间', auto_now_add=True)
    duration = models.IntegerField('持续时间(秒)', default=0)
    total_requests = models.IntegerField('总请求数', default=0)
    success_requests = models.IntegerField('成功请求数', default=0)
    failed_requests = models.IntegerField('失败请求数', default=0)
    avg_ms = models.FloatField('平均响应(ms)', default=0)
    p95_ms = models.FloatField('P95 响应(ms)', default=0)
    tps = models.FloatField('TPS', default=0)
    error = models.TextField('错误信息', blank=True, default='')

    class Meta:
        ordering = ['-id']
