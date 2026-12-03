#!/usr/bin/env python
"""TestDev Platform - Django 命令行入口（Django 3.2 兼容）。"""
import os
import sys


def main():
    # Python 3.13 移除了 cgi 模块，Django 3.2 仍需它；注册轻量兼容垫片。
    from _compat import install_cgi_shim
    install_cgi_shim()

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'KdDjango.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
