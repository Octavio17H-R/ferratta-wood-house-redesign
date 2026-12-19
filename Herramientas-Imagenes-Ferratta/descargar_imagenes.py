#!/usr/bin/env python3
# Descargador de fotografías de colecciones Ferratta para el proyecto React/Vite.
# Usa únicamente la biblioteca estándar de Python (sin pip install).

from __future__ import annotations
import html
import json
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = 'https://ferratta.com'

# Slugs alineados con src/data/catalog.js del proyecto Ferratta.
# Algunos slugs apuntan a una página de categoría que contiene varias colecciones.
COLLECTIONS = {
    # Madera · Du Chateau
    'du-chateau': ('Colección Du Chateau', '/Madera/Du-Chateau/Colecci%C3%B3n-Du-Chateau'),
    'vernal': ('Colección Vernal', '/Madera/Du-Chateau/Colecci%C3%B3n-Vernal'),
    'riverstone': ('Colección Riverstone', '/Madera/Du-Chateau/Colecci%C3%B3n-Riverstone'),
    'global-winds': ('Colección Global Winds', '/Madera/Du-Chateau/Coleccion-Global-Winds'),
    'terra-wide': ('Colección Terra Wide', '/Madera/Du-Chateau/Coleccion-Terra-Wide'),
    'terra-herringbone': ('Colección Herringbone Terra', '/Madera/Du-Chateau/Coleccion-Herringbone-Terra'),
    # Madera · Vista Wood
    'vista-basicos': ('Colección Básicos', '/Madera/Vista-Woods/COLECCI%C3%93N-ENCINOS'),
    'vista-seasons': ('Colección Seasons', '/Vista-Woods'),
    'vista-strips': ('Colección Strips', '/Vista-Woods'),
    'vista-naturales': ('Colección Naturales', '/Madera/Vista-Woods/COLECCI%C3%93N-NOGALES'),
    'vista-nogales': ('Colección Nogales', '/Madera/Vista-Woods/COLECCION-NOGAL'),
    'vista-herringbone': ('Colección Herringbone', '/Madera/Vista-Woods/COLECCION-HERRINGBONE'),
    'vista-slim': ('Colección Slim', '/Madera/Vista-Woods/COLECCI%C3%93N-SLIM'),
    # Madera · Dabo
    'dabo': ('Colección Dabo', '/Madera/Dabo/Coleccion-Dabo'),
    'dabo-patterns': ('Dabo Patterns', '/Madera/Dabo/Dabo-Patterns'),
    # Laminados · la página pública presenta el conjunto de colecciones
    'laminado-clasicos': ('Laminados Clásicos', '/Pisos-Laminados'),
    'laminado-select': ('Laminados Select', '/Pisos-Laminados'),
    'laminado-vintage': ('Laminados Vintage', '/Pisos-Laminados'),
    # SPC
    'spc-futura': ('Colección Futura', '/Piso-SPC/Colecci%C3%B3n-Futura'),
    'spc-max': ('Colección Max', '/Piso-SPC/coleccion-max'),
    'spc-forest': ('Colección Forest', '/Piso-SPC/coleccion-forest'),
    'spc-metropia': ('Colección Metropia SPC', '/Piso-SPC/coleccion-metropiaspc'),
    # Vinyl
    'vinyl-metropia': ('Colección Metropia', '/PISOS-DE-VYNIL/COLECCI%C3%93N-AUSTRALIA'),
    'vinyl-woodstock': ('Colección Woodstock', '/PISOS-DE-VYNIL/COLECCI%C3%93N-WOODSTOCK'),
    'vinyl-deluxe-classic': ('Vinyl Deluxe Classic', '/PISOS-DE-VYNIL'),
    'vinyl-luxtech': ('Luxtech 20', '/PISOS-DE-VYNIL'),
    # Cortinas y persianas
    'cortinas-enrollables': ('Cortinas Enrollables', '/Cortinas-enrollables'),
    'cortinas-duo': ('Colección Duo', '/Duo/Colecci%C3%B3n-Duo'),
    'cortinas-celular': ('Colección Celular', '/Celular/Colecci%C3%B3n-Celular'),
    'cortinas-shangri-la': ('Colección Shangri-La', '/Shangri-La/Colecci%C3%B3n-Shangri-La'),
    'cortinas-balet': ('Colección Balet', '/Balet/Colecci%C3%B3n-Balet'),
    'persianas-madera': ('Persianas de madera', '/Maderas/Colecci%C3%B3n-Maderas'),
    'cortinas-romana': ('Cortina Romana', '/Romana/Colecci%C3%B3n-Romana'),
    'persianas-aluminio': ('Persianas de aluminio', '/Horizontales-de-Aluminio/Colecci%C3%B3n-Horizontales-de-Aluminio'),
    'confeccion-tela': ('Confección de tela', '/Confecci%C3%B3n-de-tela'),
}

SKIP_WORDS = (
    'logo', 'icon', 'payment', 'paypal', 'facebook', 'instagram', 'twitter',
    'whatsapp', 'cart', 'loader', 'spinner', 'placeholder', 'no_image',
    'captcha', 'pixel', 'avatar', 'flag', 'badge', 'banner-cookie'
)
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.gif'}

class PageImages(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a':
            self.anchor = a.get('href')
            if self.anchor:
                p = urlparse(self.anchor).path.lower()
                if Path(p).suffix in IMAGE_EXTS:
                    self.items.append({'url': self.anchor, 'alt': a.get('title', ''), 'anchor': self.anchor})
        if tag == 'img':
            alt = a.get('alt') or a.get('title') or ''
            for key in ('src', 'data-src', 'data-original', 'data-lazy', 'data-zoom-image', 'data-large'):
                if a.get(key):
                    self.items.append({'url': a[key], 'alt': alt, 'anchor': self.anchor})
            for key in ('srcset', 'data-srcset'):
                if a.get(key):
                    for candidate in a[key].split(','):
                        u = candidate.strip().split(' ')[0]
                        if u:
                            self.items.append({'url': u, 'alt': alt, 'anchor': self.anchor})
        style = a.get('style', '')
        for found in re.findall(r'url\([\'\"]?(.*?)[\'\"]?\)', style, flags=re.I):
            self.items.append({'url': found, 'alt': a.get('title', ''), 'anchor': self.anchor})

    def handle_endtag(self, tag):
        if tag == 'a':
            self.anchor = None


def fetch(url: str) -> tuple[bytes, str]:
    req = Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'es-MX,es;q=0.9,en;q=0.8',
        'Referer': BASE + '/',
    })
    with urlopen(req, timeout=35) as response:
        return response.read(), response.headers.get('Content-Type', '')


def ext_for(url: str, content_type: str = '') -> str:
    ext = Path(urlparse(url).path).suffix.lower()
    if ext in IMAGE_EXTS and ext != '.gif':
        return ext
    mapping = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp', 'image/avif': '.avif', 'image/gif': '.gif'}
    return mapping.get(content_type.split(';')[0].strip().lower(), '.jpg')


def good_candidate(item, page_url):
    raw = html.unescape(item.get('url', '')).strip()
    if not raw or raw.startswith(('data:', 'javascript:', '#')):
        return None
    full = urljoin(page_url, raw)
    parsed = urlparse(full)
    if parsed.scheme not in ('http', 'https'):
        return None
    if parsed.netloc.lower() not in ('ferratta.com', 'www.ferratta.com'):
        return None
    path = unquote(parsed.path).lower()
    ext = Path(parsed.path).suffix.lower()
    if ext not in IMAGE_EXTS:
        return None
    if any(word in path for word in SKIP_WORDS):
        return None
    if '/image/' not in path and '/images/' not in path:
        return None
    return full


def score_candidate(url, alt, label):
    path = urlparse(url).path.lower()
    s = 0
    if '/image/catalog/' in path:
        s += 30
    elif '/image/cache/catalog/' in path:
        s += 15
    if any(w in (alt or '').lower() for w in re.findall(r'[a-z0-9]+', label.lower()) if len(w) > 3):
        s += 7
    if 'thumb' in path:
        s -= 3
    return s


def safe_download(url: str, out: Path) -> tuple[bool, str]:
    try:
        data, ctype = fetch(url)
        if not ctype.lower().startswith('image/') and not data[:20].startswith((b'\xff\xd8', b'\x89PNG', b'RIFF', b'GIF8', b'\x00\x00\x00')):
            return False, f'El servidor no devolvió una imagen ({ctype or "tipo desconocido"})'
        if len(data) < 3_000:
            return False, 'Archivo demasiado pequeño; posible miniatura o error del servidor'
        out.write_bytes(data)
        return True, f'{len(data)/1024:.0f} KB'
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        return False, str(exc)


def find_project_root() -> Path:
    here = Path.cwd().resolve()
    for candidate in [here, *here.parents]:
        if (candidate / 'src' / 'data' / 'catalog.js').is_file():
            return candidate
    # También busca relativo al propio archivo, por si se ejecuta desde otra carpeta.
    here = Path(__file__).resolve().parent
    for candidate in [here, *here.parents]:
        if (candidate / 'src' / 'data' / 'catalog.js').is_file():
            return candidate
    raise FileNotFoundError('No encuentro src/data/catalog.js. Extrae esta herramienta dentro de la carpeta raíz del proyecto Ferratta.')


def main():
    print('\nFERRATTA WOOD HOUSE · Descargador de fotografías de colecciones')
    print('Este proceso descarga imágenes públicas del sitio y las organiza en el catálogo local.')
    print('')
    try:
        root = find_project_root()
    except FileNotFoundError as exc:
        print('\nERROR:', exc)
        input('\nPresiona Enter para cerrar...')
        return 2

    target_root = root / 'public' / 'catalogo' / 'colecciones'
    target_root.mkdir(parents=True, exist_ok=True)
    manifest = {}
    snippets = []
    total_ok = 0
    total_fail = 0

    for index, (slug, (label, path)) in enumerate(COLLECTIONS.items(), 1):
        page_url = urljoin(BASE, path)
        folder = target_root / slug
        folder.mkdir(parents=True, exist_ok=True)
        print(f'[{index:02}/{len(COLLECTIONS)}] {label} ({slug})')
        try:
            page_bytes, _ = fetch(page_url)
            page_html = page_bytes.decode('utf-8', errors='replace')
            parser = PageImages()
            parser.feed(page_html)
        except Exception as exc:
            print(f'   No se pudo leer la página: {exc}')
            manifest[slug] = {'name': label, 'page': page_url, 'files': [], 'error': str(exc)}
            total_fail += 1
            continue

        candidates = {}
        for item in parser.items:
            candidate = good_candidate(item, page_url)
            if candidate:
                candidates[candidate] = max(candidates.get(candidate, -999), score_candidate(candidate, item.get('alt',''), label))
        ordered = sorted(candidates.items(), key=lambda x: x[1], reverse=True)
        # Evita iconografía y descargas masivas accidentales; una colección normalmente necesita pocas vistas.
        ordered = ordered[:16]
        files = []
        for n, (image_url, _) in enumerate(ordered):
            # Revisa primero el tipo real de archivo; conserva el formato original.
            try:
                ext = Path(urlparse(image_url).path).suffix.lower()
                if ext not in IMAGE_EXTS:
                    ext = '.jpg'
                filename = 'cover' + ext if n == 0 else f'detalle-{n:02d}' + ext
                out = folder / filename
                ok, info = safe_download(image_url, out)
                if ok:
                    rel = out.relative_to(root / 'public').as_posix()
                    files.append({'file': rel, 'url': image_url, 'size': info})
                    total_ok += 1
                    print(f'   OK  {filename} · {info}')
                else:
                    total_fail += 1
                    print(f'   --  {image_url} · {info}')
            except Exception as exc:
                total_fail += 1
                print(f'   --  Error: {exc}')
            time.sleep(0.15)

        if not files:
            print('   No se detectaron imágenes descargables en esta página.')
        manifest[slug] = {'name': label, 'page': page_url, 'files': files}
        if files:
            paths = [f"'/{f['file']} '".strip() for f in files]
            # Limpia formato del fragmento y deja paths listos para catalog.js.
            paths = [p.replace(" '", "'").replace("' ", "'") for p in paths]
            snippets.append(f"// {label} · C('{slug}', ...)\nimage: {paths[0]},\ngallery: [{', '.join(paths)}],")

    manifest_path = target_root / 'manifest-imagenes.json'
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    snippet_path = target_root / 'fragmentos-para-catalog-js.txt'
    snippet_path.write_text('\n\n'.join(snippets) + ('\n' if snippets else ''), encoding='utf-8')

    print('\n' + '-' * 62)
    print(f'Imágenes descargadas: {total_ok}')
    print(f'Errores o páginas no disponibles: {total_fail}')
    print(f'Carpeta de salida: {target_root}')
    print('Se creó manifest-imagenes.json y fragmentos-para-catalog-js.txt.')
    print('\nIMPORTANTE: revisa las fotos antes de publicarlas. Algunas páginas de categoría pueden contener')
    print('fotografías de varias colecciones; confirma que cada imagen corresponda al slug de su carpeta.')
    print('El archivo de fragmentos te indica qué rutas registrar en src/data/catalog.js.')
    input('\nProceso terminado. Presiona Enter para cerrar...')
    return 0

if __name__ == '__main__':
    sys.exit(main())
