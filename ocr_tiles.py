import requests
import io
from PIL import Image
import easyocr

reader = easyocr.Reader(['en'], gpu=False)

key = 'AIzaSyBdTXAqWkgVHWu8wvpl0M1eTjftTkUFeZk'
urls = {
    'cartodb_voyager': 'https://a.basemaps.cartocdn.com/rastertiles/voyager/12/2887/1774.png',
    'cartodb_positron': 'https://a.basemaps.cartocdn.com/light_all/12/2887/1774.png',
    'osm': 'https://tile.openstreetmap.org/12/2887/1774.png',
    'google_no_key': 'https://mt1.google.com/vt/lyrs=m&x=2887&y=1774&z=12',
    'google_with_key': f'https://mt1.google.com/vt/lyrs=m&x=2887&y=1774&z=12&key={key}',
}

for name, url in urls.items():
    r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=5)
    img = Image.open(io.BytesIO(r.content))
    img.save(f'{name}.png')
    results = reader.readtext(f'{name}.png', detail=0)
    print(f'{name} text: {results}')
