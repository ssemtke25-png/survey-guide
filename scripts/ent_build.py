# 건물 주출입구 만들기 : 브이월드 공간정보 다운로드 「(도로명주소)출입구」 SHP(zip, 시도별) → data/ent/위도칸_경도칸.json
#   python scripts/ent_build.py 받은파일.zip [더.zip ...]   (zip 안에 zip이 또 있어도 됨)
#   자료(TL_SPBD_ENTRC) : 점 · UTM-K(EPSG:5179) · ENTRC_SE 'RM'(주출입구) · 시군 안 건물번호(BUL_MAN_NO)만 있고 필지번호는 없음
#   → 위치로 칸(0.02° ≈ 2km)에 나눠 담고, 땅을 누르면 화면이 그 필지 경계 안(또는 경계에서 1.5m 안)의 출입구만 골라 찍음
#   칸 파일 : [dx,dy,dx,dy,...] 칸 남서쪽 모서리에서 떨어진 거리(백만분의 1도 단위 정수) · 파일을 작게 하려고
import os, sys, re, json, zipfile, glob, shutil, tempfile, math
import shapefile                      # pip install pyshp
from pyproj import CRS, Transformer   # pip install pyproj

OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'ent')
CS = 0.02

def unzip_all(paths, dst):
    q = list(paths)
    while q:
        p = q.pop()
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                try: nn = n.encode('cp437').decode('cp949')   # 한글 파일 이름이 깨지지 않게
                except Exception: nn = n
                b = os.path.basename(nn)
                if not b: continue
                t = os.path.join(dst, b)
                with z.open(n) as s, open(t, 'wb') as d: shutil.copyfileobj(s, d)
                if t.lower().endswith('.zip'): q.append(t)

def main():
    paths = sys.argv[1:]
    if not paths: print('zip 파일을 주세요'); return
    tmp = tempfile.mkdtemp(); unzip_all(paths, tmp)
    shps = sorted(glob.glob(os.path.join(tmp, '*.shp')))
    print('SHP', len(shps), '개 :', [os.path.basename(x) for x in shps], flush=True)
    C, total, skip = {}, 0, 0
    for shp in shps:
        prj = shp[:-4] + '.prj'
        crs = CRS.from_wkt(open(prj, encoding='utf-8', errors='replace').read()) if os.path.exists(prj) else CRS.from_epsg(5179)
        tf = Transformer.from_crs(crs, 4326, always_xy=True)
        r = shapefile.Reader(shp, encoding='euc-kr', encodingErrors='replace')
        names = [f[0] for f in r.fields[1:]]
        print(os.path.basename(shp), r.shapeTypeName, len(r), '곳 · 항목', names, '· 좌표계', crs.name, flush=True)
        n0 = 0
        for sh in r.iterShapes():
            if not sh.points: skip += 1; continue
            x, y = sh.points[0]; lng, lat = tf.transform(x, y)
            if not (33 < lat < 39 and 124 < lng < 132): skip += 1; continue
            i, j = math.floor(lat / CS), math.floor(lng / CS)
            C.setdefault(f'{i}_{j}', set()).add((round((lng - j * CS) * 1e6), round((lat - i * CS) * 1e6)))
            if n0 < 3: print('  보기', round(lat, 6), round(lng, 6), flush=True)
            n0 += 1; total += 1
    os.makedirs(OUT, exist_ok=True)
    for k, s in C.items():
        a = []
        for dx, dy in sorted(s): a += [dx, dy]
        json.dump(a, open(os.path.join(OUT, k + '.json'), 'w'), separators=(',', ':'))
    size = sum(os.path.getsize(os.path.join(OUT, k + '.json')) for k in C)
    print(f'출입구 {total:,}곳 · 칸 파일 {len(C):,}개 · {size/1e6:.1f}MB · 건너뜀 {skip:,}', flush=True)

main()
