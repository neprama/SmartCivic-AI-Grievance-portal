import requests

key = 'AIzaSyBdTXAqWkgVHWu8wvpl0M1eTjftTkUFeZk'
urls = {
    'cartodb_voyager': 'https://a.basemaps.cartocdn.com/rastertiles/voyager/12/2887/1774.png',
    'cartodb_positron': 'https://a.basemaps.cartocdn.com/light_all/12/2887/1774.png',
    'osm': 'https://tile.openstreetmap.org/12/2887/1774.png',
    'google_no_key': 'https://mt1.google.com/vt/lyrs=m&x=2887&y=1774&z=12',
    'google_with_key': f'https://mt1.google.com/vt/lyrs=m&x=2887&y=1774&z=12&key={key}',
    'google_sat_key': f'https://mt1.google.com/vt/lyrs=s&x=2887&y=1774&z=12&key={key}',
}

for name, url in urls.items():
    try:
        r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}, timeout=5)
        print(f'{name}: status={r.status_code}, len={len(r.content)}, type={r.headers.get("content-type")}')
        if r.status_code != 200 or 'text' in r.headers.get('content-type', ''):
            print(f'  body: {r.text[:200]}')
    except Exception as e:
        print(f'{name}: error={e}')
