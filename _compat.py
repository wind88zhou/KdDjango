"""Compatibility shims for running Django 3.2 on Python 3.13+.

Python 3.13 removed the stdlib ``cgi`` module which Django 3.2 still imports.
We register a minimal in-memory module so Django can import ``django.http``.
Only the helpers Django actually uses are provided.
"""
import sys


def install_cgi_shim():
    if 'cgi' in sys.modules:
        return
    try:
        import cgi  # noqa: F401
        return
    except ImportError:
        pass

    import email
    from email.message import Message
    from urllib.parse import parse_qs as _parse_qs, parse_qsl as _parse_qsl, quote_plus

    class _CgiModule(type(sys)):
        pass

    module = _CgiModule('cgi')

    def parse_header(line):
        msg = Message()
        msg['content-type'] = line
        ctype = msg.get_content_type()
        params = {}
        for key, value in msg.get_params()[1:]:
            params[key.lower()] = value
        return ctype, params

    def parse_qs(qs, keep_blank_values=False, strict_parsing=False,
                 max_num_fields=None, separator='&', encoding='utf-8', errors='replace'):
        return _parse_qs(qs, keep_blank_values, strict_parsing, max_num_fields,
                         separator, encoding, errors)

    def parse_qsl(qs, keep_blank_values=False, strict_parsing=False,
                  max_num_fields=None, separator='&', encoding='utf-8', errors='replace'):
        return _parse_qsl(qs, keep_blank_values, strict_parsing, max_num_fields,
                          separator, encoding, errors)

    def escape(s, quote=False):
        return quote_plus(s, safe='' if quote else '/')

    def valid_boundary(s):
        """Django's MultiPartParser validates the multipart boundary with this."""
        if not s:
            return False
        if isinstance(s, bytes):
            value = s
        else:
            try:
                value = s.encode('ascii')
            except (UnicodeEncodeError, AttributeError):
                return False
        return 1 <= len(value) <= 200 and all(0x20 <= b < 0x7f for b in value)

    module.valid_boundary = valid_boundary
    module.parse_header = parse_header
    module.parse_qs = parse_qs
    module.parse_qsl = parse_qsl
    module.escape = escape
    module.__doc__ = 'Minimal cgi shim for Django 3.2 on Python 3.13+'
    sys.modules['cgi'] = module
