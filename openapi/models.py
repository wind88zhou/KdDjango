import secrets
from django.db import models
from django.utils import timezone


class ApiToken(models.Model):
    """Bearer token used by CI/CD pipelines to call the platform API."""
    name = models.CharField('令牌名称', max_length=100)
    key = models.CharField('令牌值', max_length=64, unique=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    last_used_at = models.DateTimeField('最后使用', null=True, blank=True)
    enabled = models.BooleanField('启用', default=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.name

    @classmethod
    def issue(cls, name):
        return cls.objects.create(name=name, key=secrets.token_hex(24))

    def touch(self):
        self.last_used_at = timezone.now()
        self.save(update_fields=['last_used_at'])
