from django.db import models


class EvalDataset(models.Model):
    name = models.CharField('评测集名称', max_length=200)
    description = models.TextField('描述', blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name


class EvalCase(models.Model):
    dataset = models.ForeignKey(EvalDataset, on_delete=models.CASCADE, related_name='cases',
                                verbose_name='评测集')
    prompt = models.TextField('输入提示词')
    expected = models.TextField('期望输出')
    metadata = models.TextField('元数据(JSON)', blank=True, default='{}')

    class Meta:
        ordering = ['id']


class EvalRun(models.Model):
    RESULT = [('pass', '通过'), ('fail', '失败'), ('error', '错误')]
    dataset = models.ForeignKey(EvalDataset, on_delete=models.CASCADE, related_name='runs',
                                verbose_name='评测集')
    name = models.CharField('评测名称', max_length=200)
    endpoint = models.CharField('模型端点', max_length=1000, blank=True, default='')
    model = models.CharField('模型名称', max_length=200, blank=True, default='')
    total = models.IntegerField('用例数', default=0)
    passed = models.IntegerField('通过数', default=0)
    avg_score = models.FloatField('平均得分', default=0)
    created_at = models.DateTimeField('执行时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']


class EvalResult(models.Model):
    RESULT = [('pass', '通过'), ('fail', '失败'), ('error', '错误')]
    run = models.ForeignKey(EvalRun, on_delete=models.CASCADE, related_name='results', verbose_name='评测')
    case = models.ForeignKey(EvalCase, on_delete=models.CASCADE, verbose_name='用例')
    output = models.TextField('模型输出', blank=True, default='')
    score = models.FloatField('相似度得分', default=0)
    result = models.CharField('结果', max_length=10, choices=RESULT)
    message = models.TextField('说明', blank=True, default='')
