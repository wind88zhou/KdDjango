import json
from django.db import models


class LabelTask(models.Model):
    STATUS = [('draft', '草稿'), ('active', '进行中'), ('done', '已完成')]
    name = models.CharField('任务名称', max_length=200)
    description = models.TextField('描述', blank=True, default='')
    label_schema = models.TextField('标签体系(JSON)', default='[]',
                                    help_text='如 ["正面", "负面", "中性"]')
    status = models.CharField('状态', max_length=10, choices=STATUS, default='draft')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name

    def labels(self):
        try:
            value = json.loads(self.label_schema or '[]')
            return value if isinstance(value, list) else []
        except (ValueError, TypeError):
            return []


class LabelItem(models.Model):
    STATUS = [('pending', '待标注'), ('labeled', '已标注'), ('skipped', '跳过')]
    task = models.ForeignKey(LabelTask, on_delete=models.CASCADE, related_name='items',
                             verbose_name='任务')
    content = models.TextField('待标注内容')
    gold_label = models.CharField('标准答案', max_length=200, blank=True, default='')
    status = models.CharField('状态', max_length=10, choices=STATUS, default='pending')


class LabelRecord(models.Model):
    item = models.ForeignKey(LabelItem, on_delete=models.CASCADE, related_name='records',
                             verbose_name='标注项')
    label = models.CharField('标注结果', max_length=200)
    annotator = models.CharField('标注人', max_length=100, blank=True, default='')
    note = models.TextField('备注', blank=True, default='')
    created_at = models.DateTimeField('标注时间', auto_now_add=True)
