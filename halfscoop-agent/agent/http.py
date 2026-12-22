import time

import requests


def request(method, url, retries=3, backoff=2, **kw):
    """requests wrapper: timeout + retry on network errors and 429/5xx."""
    kw.setdefault("timeout", 30)
    last = None
    for i in range(retries):
        try:
            r = requests.request(method, url, **kw)
            if r.status_code in (429, 500, 502, 503, 504) and i < retries - 1:
                time.sleep(backoff ** (i + 1))
                continue
            return r
        except requests.RequestException as e:
            last = e
            time.sleep(backoff ** (i + 1))
    raise last
