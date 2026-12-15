# 내 땅 키우기 : 맨땅 높이(지형)와 강·저수지 자료를 받아 data/game 에 저장
#   python scripts/game_dem.py            (지금은 도청 신도시 한 곳)
#   높이 : Mapzen Terrain Tiles (Terrarium, SRTM 등 공개 자료) · 하천 : OpenStreetMap (Overpass)
#   개인정보 없음 · 인증키 없음
import io, json, math, os, time, urllib.parse, urllib.request
from PIL import Image

OUT = 'data/game'
PLACES = {'docheong': {'name': '도청 신도시', 'lat': 36.5760, 'lon': 128.5052, 'z': 13, 'n': 3}}
UA = {'User-Agent': 'Mozilla/5.0 (naeddang-boiso game data bot)'}

def get(url, data=None, tries=4):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=90) as r: return r.read()
        except Exception as e:
            last = e; time.sleep(3 + 5 * t)
    raise RuntimeError(f'받기 실패 {url[:80]} : {last}')

def tile_xy(lat, lon, z):
    n = 2 ** z; r = math.radians(lat)
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n

def tile_lon(x, z): return x / 2 ** z * 360 - 180
def tile_lat(y, z): return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))

os.makedirs(OUT, exist_ok=True)
for key, p in PLACES.items():
    z, n = p['z'], p['n']
    fx, fy = tile_xy(p['lat'], p['lon'], z)
    tx0, ty0 = int(fx) - n // 2, int(fy) - n // 2
    big = Image.new('RGB', (256 * n, 256 * n))
    for j in range(n):
        for i in range(n):
            b = get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{tx0 + i}/{ty0 + j}.png')
            big.paste(Image.open(io.BytesIO(b)).convert('RGB'), (256 * i, 256 * j))
    big.save(f'{OUT}/{key}_dem.png')
    W, E_, N, S = tile_lon(tx0, z), tile_lon(tx0 + n, z), tile_lat(ty0, z), tile_lat(ty0 + n, z)
    px = big.load(); hs = [px[x, y][0] * 256 + px[x, y][1] + px[x, y][2] / 256 - 32768 for x in range(0, 256 * n, 8) for y in range(0, 256 * n, 8)]
    print(f'{p["name"]} : 높이 {min(hs):.0f}~{max(hs):.0f}m · 범위 {S:.4f}~{N:.4f}, {W:.4f}~{E_:.4f}')
    bb = f'{S},{W},{N},{E_}'
    q = (f'[out:json][timeout:60];(way["waterway"~"river|stream|canal"]({bb});way["natural"="water"]({bb});'
         f'relation["natural"="water"]({bb});way["waterway"="riverbank"]({bb}););out geom;')
    water = {'lines': [], 'polys': []}
    try:
        j, why = None, ''
        for host in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                     'https://overpass.private.coffee/api/interpreter'):
            try:
                txt = get(host, data=('data=' + urllib.parse.quote(q)).encode(), tries=2)
                j = json.loads(txt); print('  하천 자료 :', host.split('/')[2], '·', len(j.get('elements', [])), '개'); break
            except Exception as e: why = str(e)[:120]; print('  하천 자료 실패 :', host.split('/')[2], why)
        if j is None: raise RuntimeError(why)
        for el in j.get('elements', []):
            t = el.get('tags') or {}
            geoms = [el['geometry']] if el.get('geometry') else [m['geometry'] for m in el.get('members', []) if m.get('role') == 'outer' and m.get('geometry')]
            for g in geoms:
                pts = [[round(a['lat'], 6), round(a['lon'], 6)] for a in g]
                if t.get('natural') == 'water' or t.get('waterway') == 'riverbank': water['polys'].append(pts)
                else: water['lines'].append({'w': 7 if '낙동' in t.get('name', '') else 4 if t.get('waterway') == 'river' else 1.3, 'pts': pts})
    except Exception as e: print('  하천 자료 못 받음 :', str(e)[:120])
    print(f'  강·하천 {len(water["lines"])}줄 · 저수지·강 면 {len(water["polys"])}개')
    json.dump({'name': p['name'], 'center': [p['lat'], p['lon']], 'z': z, 'n': n, 'tx0': tx0, 'ty0': ty0,
               'made': time.strftime('%Y-%m-%d'), 'water': water}, open(f'{OUT}/{key}.json', 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
