import json
from django.db import models


class ApiCase(models.Model):
    """An HTTP API test case with configurable assertions."""
    METHOD_CHOICES = [
        ('GET', 'GET'), ('POST', 'POST'), ('PUT', 'PUT'),
        ('PATCH', 'PATCH'), ('DELETE', 'DELETE'),
    ]
    name = models.CharField('用例名称', max_length=200)
    method = models.CharField('请求方法', max_length=10, choices=METHOD_CHOICES, default='GET')
    url = models.CharField('请求地址', max_length=1000)
    headers = models.TextField('请求头(JSON)', blank=True, default='{}')
    body = models.TextField('请求体', blank=True, default='')
    body_type = models.CharField('请求体类型', max_length=20, default='json',
                                 choices=[('json', 'JSON'), ('text', '文本'), ('form', '表单')])
    expected_status = models.IntegerField('期望状态码', default=200)
    assert_json_path = models.CharField('JSON 断言路径', max_length=200, blank=True,
                                        help_text='如 data.list.0.name，留空则不校验')
    assert_equals = models.CharField('期望值', max_length=500, blank=True)
    timeout = models.IntegerField('超时(秒)', default=10)
    enabled = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return '{} [{} {}]'.format(self.name, self.method, self.url)

    def headers_dict(self):
        try:
            return json.loads(self.headers or '{}')
        except (ValueError, TypeError):
            return {}


class ApiRun(models.Model):
    """Execution result of an API case."""
    RESULT_CHOICES = [('pass', '通过'), ('fail', '失败'), ('error', '错误')]
    case = models.ForeignKey(ApiCase, on_delete=models.CASCADE, verbose_name='用例', related_name='runs')
    result = models.CharField('结果', max_length=10, choices=RESULT_CHOICES)
    status_code = models.IntegerField('实际状态码', null=True, blank=True)
    duration_ms = models.IntegerField('耗时(ms)', default=0)
    response_body = models.TextField('响应内容', blank=True, default='')
    message = models.TextField('断言信息', blank=True, default='')
    run_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return '{} - {}'.format(self.case.name, self.get_result_display())
