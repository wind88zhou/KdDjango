from django.db import models


class TestPlan(models.Model):
    STATUS_CHOICES = [('draft', '草稿'), ('running', '执行中'), ('done', '已完成')]
    name = models.CharField('计划名称', max_length=200)
    description = models.TextField('描述', blank=True, default='')
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='draft')
    owner = models.CharField('负责人', max_length=100, blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name


class TestCase(models.Model):
    PRIORITY = [('high', '高'), ('medium', '中'), ('low', '低')]
    STATUS = [('not_run', '未执行'), ('pass', '通过'), ('fail', '失败'), ('block', '阻塞')]
    plan = models.ForeignKey(TestPlan, null=True, blank=True, on_delete=models.SET_NULL,
                             verbose_name='所属计划', related_name='cases')
    title = models.CharField('用例标题', max_length=300)
    module = models.CharField('所属模块', max_length=100, blank=True, default='')
    precondition = models.TextField('前置条件', blank=True, default='')
    steps = models.TextField('测试步骤', blank=True, default='')
    expected = models.TextField('预期结果', blank=True, default='')
    priority = models.CharField('优先级', max_length=10, choices=PRIORITY, default='medium')
    status = models.CharField('执行状态', max_length=10, choices=STATUS, default='not_run')
    actual = models.TextField('实际结果', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.title


class TestReport(models.Model):
    name = models.CharField('报告名称', max_length=200)
    plan = models.ForeignKey(TestPlan, null=True, blank=True, on_delete=models.SET_NULL,
                             verbose_name='关联计划')
    total = models.IntegerField('用例总数', default=0)
    passed = models.IntegerField('通过数', default=0)
    failed = models.IntegerField('失败数', default=0)
    blocked = models.IntegerField('阻塞数', default=0)
    content = models.TextField('报告内容(JSON)', blank=True, default='')
    generated_at = models.DateTimeField('生成时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']
