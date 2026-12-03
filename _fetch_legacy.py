"""Fetch legacy source files from the original KdDjango repo via jsDelivr CDN.

Uses the file-tree snapshot obtained earlier (API calls are rate-limited /
intermittently blocked in this environment), so no API request is needed here.
"""
import os
import subprocess
import urllib.parse

BASE = 'https://cdn.jsdelivr.net/gh/wind88zhou/KdDjango@master/'
TARGET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'legacy_src')

# Source files from the original repository tree (ASCII paths only, Chinese-named
# HTML templates are handled separately by URL-encoding below).
PY_FILES = [
    'KdDjango/kdapp/__init__.py', 'KdDjango/kdapp/admin.py', 'KdDjango/kdapp/apps.py',
    'KdDjango/kdapp/models.py', 'KdDjango/kdapp/tests.py', 'KdDjango/kdapp/urls.py',
    'KdDjango/kdapp/views.py', 'KdDjango/kdapp/My_forms.py',
    'KdDjango/kdapp/migrations/0001_initial.py',
    'KdDjango/kdapp/migrations/0002_bookinfo_heroinfo.py',
    'KdDjango/kdapp/migrations/0003_auto_20201102_1009.py',
    'KdDjango/kdapp/migrations/0004_auto_20211012_1646.py',
    'KdDjango/kdapp/migrations/__init__.py',
    'KdDjango/funLife/__init__.py', 'KdDjango/funLife/admin.py', 'KdDjango/funLife/apps.py',
    'KdDjango/funLife/models.py', 'KdDjango/funLife/tests.py', 'KdDjango/funLife/urls.py',
    'KdDjango/funLife/views.py',
    'KdDjango/funLife/migrations/0001_initial.py',
    'KdDjango/funLife/migrations/__init__.py',
    'KdDjango/KdTestApp/__init__.py', 'KdDjango/KdTestApp/admin.py',
    'KdDjango/KdTestApp/apps.py', 'KdDjango/KdTestApp/models.py',
    'KdDjango/KdTestApp/tests.py', 'KdDjango/KdTestApp/urls.py',
    'KdDjango/KdTestApp/views.py',
    'KdDjango/KdTestApp/migrations/0001_initial.py',
    'KdDjango/KdTestApp/migrations/__init__.py',
    'KdDjango/README.md', 'KdDjango/KDBIJI.MD',
]

HTML_FILES = [
    'KdDjango/templates/kdapptest/404.html', 'KdDjango/templates/kdapptest/500.html',
    'KdDjango/templates/kdapptest/addemp.html', 'KdDjango/templates/kdapptest/child.html',
    'KdDjango/templates/kdapptest/html_escape.html', 'KdDjango/templates/kdapptest/indexa.html',
    'KdDjango/templates/kdapptest/login.html', 'KdDjango/templates/kdapptest/login_ajax.html',
    'KdDjango/templates/kdapptest/muban.html', 'KdDjango/templates/kdapptest/runoob.html',
    'KdDjango/templates/kdapptest/show_book_info.html',
    'KdDjango/templates/kdapptest/static_test.html',
    'KdDjango/templates/kdapptest/temp_tags.html', 'KdDjango/templates/kdapptest/temp_var.html',
    'KdDjango/templates/kdapptest/upload_pic.html',
    'KdDjango/templates/funlife/addapi.html', 'KdDjango/templates/funlife/book_add.html',
    'KdDjango/templates/funlife/book_del.html', 'KdDjango/templates/funlife/book_manage.html',
    'KdDjango/templates/funlife/book_show.html', 'KdDjango/templates/funlife/bootstrap_study.html',
    'KdDjango/templates/funlife/box_model_study.html', 'KdDjango/templates/funlife/css_study.html',
    'KdDjango/templates/funlife/form_study.html', 'KdDjango/templates/funlife/home.html',
    'KdDjango/templates/funlife/homepage.html', 'KdDjango/templates/funlife/htmlstudy.html',
    'KdDjango/templates/funlife/index.html', 'KdDjango/templates/funlife/js_study.html',
    'KdDjango/templates/funlife/mainpage.html', 'KdDjango/templates/funlife/muban.html',
    'KdDjango/templates/funlife/pipeline_test.html', 'KdDjango/templates/funlife/resultShow.html',
    'KdDjango/templates/funlife/vuestudy.html', 'KdDjango/templates/funlife/webide_test.html',
    'KdDjango/templates/apitemplates/index.html',
    'KdDjango/templates/kdtestapp_Front/add_pramas.html',
    'KdDjango/templates/kdtestapp_Front/api_list.html',
    'KdDjango/templates/kdtestapp_Front/mainpage.html',
    'KdDjango/templates/funlife/static/js/jquery-1.12.4.min.js',
]

all_files = PY_FILES + HTML_FILES
ok = 0
fail = []
for p in all_files:
    dst = os.path.join(TARGET, p.replace('/', os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        ok += 1
        continue
    url = BASE + urllib.parse.quote(p, safe='/')
    result = subprocess.run(['curl', '-sS', '-L', '--max-time', '25', '-o', dst,
                             '-w', '%{http_code}', url],
                            capture_output=True, text=True)
    code = result.stdout.strip()
    if code == '200' and os.path.exists(dst) and os.path.getsize(dst) > 0:
        ok += 1
        print('OK', p, flush=True)
    else:
        fail.append(p)
        if os.path.exists(dst):
            os.remove(dst)
        print('FAIL', p, code, flush=True)

print('downloaded:', ok, 'failed:', len(fail), flush=True)
