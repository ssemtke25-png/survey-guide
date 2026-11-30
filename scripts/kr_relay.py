# 한국 중계소 연결 : RELAY_URL 이 있으면 정부 사이트(*.go.kr)·브이월드 요청을 서울의 중계 함수로 돌려 보내요.
#   GitHub(해외 서버)에서는 국토부·소상공인·브이월드가 막혀 있어서 필요해요. RELAY_URL 이 없으면 아무 일도 안 해요.
import os, urllib.parse, urllib.request

RELAY = os.environ.get('RELAY_URL', '').strip().rstrip('/')
SECRET = os.environ.get('RELAY_SECRET', '').strip()

def _need(u):
    h = (urllib.parse.urlsplit(u).hostname or '').lower()
    return h.endswith('.go.kr') or h.endswith('vworld.kr')

if RELAY and SECRET:
    _orig = urllib.request.urlopen
    def _urlopen(url, *a, **k):
        u = url if isinstance(url, str) else url.full_url
        if not _need(u): return _orig(url, *a, **k)
        req = urllib.request.Request(RELAY + '?u=' + urllib.parse.quote(u, safe=''),
                                     headers={'x-relay-secret': SECRET, 'x-region': 'ap-northeast-2'})
        return _orig(req, *a, **k)
    urllib.request.urlopen = _urlopen
    print('한국 중계소(서울)를 거쳐서 받아요', flush=True)
