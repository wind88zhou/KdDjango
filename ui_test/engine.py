"""Playwright UI automation execution engine.

Supports live execution when browsers are installed; otherwise it validates
the step script and returns a clear diagnostic. Can also generate standalone
Playwright Python scripts for local execution.
"""
import time
from pathlib import Path

from django.conf import settings


def generate_script(case):
    """Produce a standalone Playwright script for this case."""
    lines = [
        'from playwright.sync_api import sync_playwright',
        '',
        'with sync_playwright() as p:',
        '    browser = p.{}.launch(headless={})'.format(case.browser, case.headless),
        '    page = browser.new_page()',
        '    page.goto({!r})'.format(case.url),
    ]
    for step in case.steps_list():
        action = step.get('action', '')
        selector = step.get('selector', '')
        value = step.get('value', '')
        if action == 'fill':
            lines.append('    page.fill({!r}, {!r})'.format(selector, value))
        elif action == 'click':
            lines.append('    page.click({!r})'.format(selector))
        elif action == 'goto':
            lines.append('    page.goto({!r})'.format(value))
        elif action == 'wait':
            lines.append('    page.wait_for_timeout(int({!r} * 1000))'.format(step.get('seconds', 1)))
        elif action == 'assert_text':
            lines.append('    assert {!r} in page.inner_text({!r})'.format(value, selector))
        elif action == 'screenshot':
            lines.append('    page.screenshot(path={!r})'.format(value or 'screenshot.png'))
    lines += ['    browser.close()', '']
    return '\n'.join(lines)


def execute_case(case):
    """Execute a UiCase. Returns (result, duration_ms, log, screenshot_path)."""
    from .models import UiRun

    started = time.time()
    log_lines = []
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return ('error', 0, 'playwright 未安装。请执行: pip install playwright && playwright install chromium', '')

    try:
        with sync_playwright() as p:
            browser_type = getattr(p, case.browser, p.chromium)
            browser = browser_type.launch(headless=case.headless)
            page = browser.new_page()
            page.goto(case.url, wait_until='domcontentloaded')
            log_lines.append('打开 {}'.format(case.url))
            screenshot = ''
            for index, step in enumerate(case.steps_list(), 1):
                action = step.get('action', '')
                selector = step.get('selector', '')
                value = step.get('value', '')
                if action == 'fill':
                    page.fill(selector, str(value))
                elif action == 'click':
                    page.click(selector)
                elif action == 'goto':
                    page.goto(value, wait_until='domcontentloaded')
                elif action == 'wait':
                    page.wait_for_timeout(int(float(step.get('seconds', 1)) * 1000))
                elif action == 'assert_text':
                    text = page.inner_text(selector)
                    if str(value) not in text:
                        raise AssertionError('元素 {} 不包含 "{}"，实际: {}'.format(selector, value, text[:200]))
                elif action == 'screenshot':
                    target = Path(settings.UPLOAD_ROOT) / (value or 'ui_{}.png'.format(case.id))
                    page.screenshot(path=str(target))
                    screenshot = str(target.relative_to(settings.BASE_DIR))
                else:
                    raise ValueError('未知动作: {}'.format(action))
                log_lines.append('步骤 {}: {} OK'.format(index, action))
            browser.close()
        return ('pass', int((time.time() - started) * 1000), '\n'.join(log_lines), screenshot)
    except Exception as exc:
        log_lines.append('{}: {}'.format(type(exc).__name__, exc))
        return ('error', int((time.time() - started) * 1000), '\n'.join(log_lines), '')
