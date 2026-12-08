# 드론 비행 구역(항공 공역) 모으기 : 브이월드 2D 데이터 API (항공·공항) → data/airspace.json
#   사이트는 이 파일 하나만 받아 지도에 칠하고, 땅을 누르면 브라우저에서 바로 어느 구역인지 찾음 (브이월드에 묻지 않아 빠름)
#   공역은 잘 바뀌지 않아서 한 달에 한 번이면 충분 · 레이어 이름이 틀리면 그 레이어만 건너뛰고 로그에 남김
import json, os, time, datetime, urllib.parse, urllib.request
import kr_relay  # noqa: F401  (해외 서버에서 브이월드를 받을 때 서울 중계소를 거침)
from verify import KEY, DOMAIN   # config.js 의 브이월드 키·도메인을 그대로 씀

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'airspace.json')
LAYERS = [('LT_C_AISPRHC', '비행금지구역'), ('LT_C_AISRESC', '비행제한구역'), ('LT_C_AISCTRC', '관제권'), ('LT_C_AISDNGC', '위험구역'),
          ('LT_C_AISALTC', '경계구역'), ('LT_C_AISATZC', '비행장교통구역'), ('LT_C_AISUAC', '초경량비행장치공역'), ('LT_C_AISFLDC', '경량항공기 이착륙장'),
          ('LT_C_AISMOAC', '군작전구역'), ('LT_C_AISACMC', '공중전투기동훈련구역')]
BOX = 'BOX(124.0,32.8,132.2,39.0)'


def call(lay, page):
    q = dict(service='data', version='2.0', request='GetFeature', data=lay, geomFilter=BOX, size='1000', page=str(page),
             geometry='true', attribute='true', crs='EPSG:4326', key=KEY, domain=DOMAIN, format='json')
    req = urllib.request.Request('https://api.vworld.kr/req/data?' + urllib.parse.urlencode(q),
                                 headers={'Referer': DOMAIN + '/', 'User-Agent': 'Mozilla/5.0 (naeddang airspace)'})
    for t in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as e:
            print('  재시도', lay, page, e); time.sleep(3 * (t + 1))
    return None


def rnd(c):   # 좌표 소수 5자리(약 1m)로 줄이고 같은 점이 이어지면 뺌
    if isinstance(c[0], (int, float)): return [round(c[0], 5), round(c[1], 5)]
    out = [rnd(x) for x in c]
    if out and isinstance(out[0][0], (int, float)):
        o2 = [out[0]] + [p for i, p in enumerate(out[1:], 1) if p != out[i - 1]]
        return o2
    return out


def main():
    if not KEY: raise SystemExit('브이월드 키가 없어요')
    res = {}
    for lay, nm in LAYERS:
        feats, page = [], 1
        while True:
            d = call(lay, page); r = (d or {}).get('response', {})
            st = r.get('status')
            if st != 'OK':
                if page == 1: print(f'{nm} {lay}: {st} {json.dumps(r.get("error", ""), ensure_ascii=False)[:160]}')
                break
            fc = (r.get('result') or {}).get('featureCollection') or {}
            fs = fc.get('features') or []
            for f in fs:
                pr = {k: v for k, v in (f.get('properties') or {}).items() if isinstance(v, str) and v.strip() and len(v) <= 60}
                g = f.get('geometry') or {}
                if g.get('type') in ('Polygon', 'MultiPolygon'):
                    feats.append({'p': pr, 'g': {'type': g['type'], 'coordinates': rnd(g['coordinates'])}})
            if page == 1 and fs: print(f'{nm} {lay}: 속성 예시 {json.dumps(fs[0].get("properties"), ensure_ascii=False)[:300]}')
            tot = int((r.get('page') or {}).get('total', 1) or 1)
            if page >= tot: break
            page += 1
        if feats: res[lay.lower()] = {'nm': nm, 'f': feats}; print(f'{nm}: {len(feats)}개')
    if not res: raise SystemExit('받은 공역이 하나도 없어요 (키·중계소·레이어 이름 확인)')
    json.dump({'updated': datetime.date.today().isoformat(), 'src': '브이월드 2D 데이터(항공·공항)', 'layers': res},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('저장', OUT, os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__': main()
