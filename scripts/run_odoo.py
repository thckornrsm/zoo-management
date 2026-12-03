import os
from pathlib import Path
import posixpath
import sys


os.environ['TZ'] = 'UTC'
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'odoo'))

import odoo
from odoo import http
from werkzeug.exceptions import NotFound


class ZooApplication(http.Application):
    def __call__(self, environ, start_response):
        path = posixpath.normpath('/' + environ.get('PATH_INFO', '').lstrip('/'))
        # Legacy RPC selects its own database independently of the web dbfilter.
        if any(path == prefix or path.startswith(prefix + '/')
               for prefix in ('/web/database', '/jsonrpc', '/xmlrpc')):
            return NotFound()(environ, start_response)

        # Odoo 17 applies ProxyFix only when X-Forwarded-Host is present.
        if (environ.get('HTTP_CF_CONNECTING_IP')
                and environ.get('HTTP_X_FORWARDED_PROTO') == 'https'
                and environ.get('HTTP_HOST', '').endswith('.trycloudflare.com')):
            environ['HTTP_X_FORWARDED_HOST'] = environ['HTTP_HOST']
            environ['HTTP_X_FORWARDED_FOR'] = environ['HTTP_CF_CONNECTING_IP']
        return super().__call__(environ, start_response)


if __name__ == '__main__':
    http.root = ZooApplication()
    odoo.cli.main()
