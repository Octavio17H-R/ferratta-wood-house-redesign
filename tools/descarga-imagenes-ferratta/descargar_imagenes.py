#!/usr/bin/env python3
"""Descargador reanudable de imágenes del catálogo público de Ferratta.

- Descubre imágenes desde páginas de colección y páginas de categoría.
- Filtra páginas compartidas por nombre de colección para evitar mezclar galerías.
- Omite archivos existentes y duplicados por SHA-256.
- Conserva extensión y crea manifest + fragmentos de rutas React.
- Solo usa la biblioteca estándar de Python.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import re
import sys
import time
import unicodedata
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, unquote
from urllib.request import Request, urlopen

BASE = 'https://ferratta.com'

# Inventario basado en las rutas del catálogo actual de Ferratta.
# Las páginas compartidas se filtran por aliases para no replicar la misma galería.
COLLECTIONS = {
    'du-chateau': {'name':'Colección Du Chateau','path':'/Madera/Du-Chateau/Colecci%C3%B3n-Du-Chateau'},
    'vernal': {'name':'Colección Vernal','path':'/Madera/Du-Chateau/Colecci%C3%B3n-Vernal'},
    'riverstone': {'name':'Colección Riverstone','path':'/Madera/Du-Chateau/Colecci%C3%B3n-Riverstone'},
    'global-winds': {'name':'Colección Global Winds','path':'/Madera/Du-Chateau/Coleccion-Global-Winds'},
    'terra-wide': {'name':'Colección Terra Wide','path':'/Madera/Du-Chateau/Coleccion-Terra-Wide'},
    'terra-herringbone': {'name':'Colección Herringbone Terra','path':'/Madera/Du-Chateau/Coleccion-Herringbone-Terra'},
    'vista-basicos': {'name':'Colección Básicos','path':'/Madera/Vista-Woods/COLECCI%C3%93N-ENCINOS'},
    'vista-seasons': {'name':'Colección Seasons','path':'/Vista-Woods','aliases':['seasons','season'],'shared':True},
    'vista-strips': {'name':'Colección Strips','path':'/Vista-Woods','aliases':['strips','strip'],'shared':True},
    'vista-naturales': {'name':'Colección Naturales','path':'/Madera/Vista-Woods/COLECCI%C3%93N-NOGALES'},
    'vista-nogales': {'name':'Colección Nogales','path':'/Madera/Vista-Woods/COLECCION-NOGAL'},
    'vista-herringbone': {'name':'Colección Herringbone','path':'/Madera/Vista-Woods/COLECCION-HERRINGBONE'},
    'vista-slim': {'name':'Colección Slim','path':'/Madera/Vista-Woods/COLECCI%C3%93N-SLIM','fallback':'/Vista-Woods','aliases':['vista slim','coleccion slim','colección slim',' slim'],'shared':True},
    'dabo': {'name':'Colección Dabo','path':'/Madera/Dabo/Coleccion-Dabo'},
    'dabo-patterns': {'name':'Dabo Patterns','path':'/Madera/Dabo/Dabo-Patterns'},
    'laminado-clasicos': {'name':'Laminados Clásicos','path':'/Pisos-Laminados','aliases':['clasicos','clásicos','classic'],'shared':True},
    'laminado-select': {'name':'Laminados Select','path':'/Pisos-Laminados','aliases':['select'],'shared':True},
    'laminado-vintage': {'name':'Laminados Vintage','path':'/Pisos-Laminados','aliases':['vintage'],'shared':True},
    'spc-futura': {'name':'Colección Futura','path':'/Piso-SPC/Colecci%C3%B3n-Futura'},
    'spc-max': {'name':'Colección Max','path':'/Piso-SPC/coleccion-max'},
    'spc-forest': {'name':'Colección Forest','path':'/Piso-SPC/coleccion-forest'},
    'spc-metropia': {'name':'Colección Metropia SPC','path':'/Piso-SPC/coleccion-metropiaspc'},
    'vinyl-metropia': {'name':'Colección Metropia','path':'/PISOS-DE-VYNIL/COLECCI%C3%93N-AUSTRALIA'},
    'vinyl-woodstock': {'name':'Colección Woodstock','path':'/PISOS-DE-VYNIL/COLECCI%C3%93N-WOODSTOCK'},
    'vinyl-deluxe-classic': {'name':'Vinyl Deluxe Classic','path':'/PISOS-DE-VYNIL','aliases':['deluxe classic','vinyl deluxe','deluxe'],'shared':True},
    'vinyl-luxtech': {'name':'Luxtech 20','path':'/PISOS-DE-VYNIL','aliases':['luxtech','lux tech'],'shared':True},
    'cortinas-enrollables': {'name':'Cortinas Enrollables','path':'/Cortinas-enrollables'},
    'cortinas-duo': {'name':'Colección Duo','path':'/Duo/Colecci%C3%B3n-Duo'},
    'cortinas-celular': {'name':'Colección Celular','path':'/Celular/Colecci%C3%B3n-Celular'},
    'cortinas-shangri-la': {'name':'Colección Shangri-La','path':'/Shangri-La/Colecci%C3%B3n-Shangri-La'},
    'cortinas-balet': {'name':'Colección Balet','path':'/Balet/Colecci%C3%B3n-Balet'},
    'persianas-madera': {'name':'Persianas de madera','path':'/Maderas/Colecci%C3%B3n-Maderas'},
    'cortinas-romana': {'name':'Cortina Romana','path':'/Romana/Colecci%C3%B3n-Romana','fallback':'/Cortinas-enrollables','aliases':['romana'],'shared':True},
    'persianas-aluminio': {'name':'Persianas de aluminio','path':'/Horizontales-de-Aluminio/Colecci%C3%B3n-Horizontales-de-Aluminio'},
    'confeccion-tela': {'name':'Confección de tela','path':'/Confecci%C3%B3n-de-tela'},
}

IMAGE_EXTS = {'.jpg','.jpeg','.png','.webp','.avif'}
SKIP_WORDS = ('logo','icon','payment','paypal','facebook','instagram','twitter','whatsapp','cart','loader','spinner','placeholder','no_image','captcha','pixel','avatar','flag','badge','cookie')
MAX_IMAGES_PER_COLLECTION = 28


def norm(value: str) -> str:
    value = unicodedata.normalize('NFKD', value or '')
    value = ''.join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r'[^a-z0-9]+',' ',value.lower()).strip()


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a':
            self.anchor = {'href': a.get('href',''), 'text':'', 'title':a.get('title','')}
        if tag == 'meta' and a.get('property','').lower() in ('og:image','twitter:image') and a.get('content'):
            self.images.append({'url':a['content'],'alt':a.get('alt',''),'title':a.get('content',''),'anchor':None})
        if tag == 'img':
            alt = a.get('alt','') or a.get('title','')
            for key in ('src','data-src','data-original','data-lazy','data-zoom-image','data-large','data-image'):
                if a.get(key):
                    self.images.append({'url':a[key],'alt':alt,'title':a.get('title',''),'anchor':self.anchor})
            for key in ('srcset','data-srcset'):
                if a.get(key):
                    for candidate in a[key].split(','):
                        u = candidate.strip().split(' ')[0]
                        if u:
                            self.images.append({'url':u,'alt':alt,'title':a.get('title',''),'anchor':self.anchor})
        style = a.get('style','')
        for found in re.findall(r'url\([\'"]?(.*?)[\'"]?\)',style,flags=re.I):
            self.images.append({'url':found,'alt':a.get('alt',''),'title':a.get('title',''),'anchor':self.anchor})
        # OpenCart sometimes places image files in links without an img child.
        if tag == 'a' and a.get('href') and Path(urlparse(a['href']).path).suffix.lower() in IMAGE_EXTS:
            self.images.append({'url':a['href'],'alt':a.get('title',''),'title':a.get('title',''),'anchor':self.anchor})

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor['text'] += ' ' + data

    def handle_endtag(self, tag):
        if tag == 'a':
            self.anchor = None


def request_bytes(url: str, referer: str = BASE, attempts: int = 3):
    last = None
    for attempt in range(attempts):
        req = Request(url, headers={
            'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
            'Accept':'text/html,application/xhtml+xml,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language':'es-MX,es;q=0.9,en;q=0.8',
            'Referer':referer,
            'Cache-Control':'no-cache',
        })
        try:
            with urlopen(req,timeout=30) as response:
                return response.read(), response.headers.get('Content-Type','')
        except (HTTPError,URLError,TimeoutError,OSError) as exc:
            last = exc
            if attempt < attempts - 1:
                time.sleep(1.2 * (attempt+1))
    raise last


def candidate_url(item, page_url):
    raw = html.unescape(str(item.get('url',''))).strip().replace('\\/','/')
    if not raw or raw.startswith(('data:','javascript:','#')):
        return None
    full = urljoin(page_url,raw)
    parsed = urlparse(full)
    if parsed.scheme not in ('http','https') or parsed.netloc.lower() not in ('ferratta.com','www.ferratta.com'):
        return None
    path = unquote(parsed.path).lower()
    if Path(parsed.path).suffix.lower() not in IMAGE_EXTS:
        return None
    if any(word in path for word in SKIP_WORDS):
        return None
    if '/image/' not in path and '/images/' not in path:
        return None
    return full


def label_for(item, url):
    anchor = item.get('anchor') or {}
    return ' '.join([item.get('alt',''),item.get('title',''),anchor.get('text',''),anchor.get('href',''),unquote(urlparse(url).path)])


def score(url, label, collection_name):
    path = urlparse(url).path.lower()
    txt = norm(label)
    s = 0
    if '/image/catalog/' in path: s += 45
    elif '/image/cache/catalog/' in path: s += 20
    if any(w in path for w in ('catalog/','products/','collection/')): s += 5
    if any(w in txt for w in norm(collection_name).split() if len(w)>3): s += 8
    if 'thumb' in path: s -= 5
    # Discourage tiny OpenCart cache variants when original-size counterpart is present.
    if re.search(r'-\d{2,4}x\d{2,4}(?=\.)',path): s -= 3
    return s


def is_relevant_shared(item, url, aliases):
    label = norm(label_for(item,url))
    alias_norms = [norm(x) for x in aliases]
    return any(alias and (alias in label or all(part in label.split() for part in alias.split())) for alias in alias_norms)


def ext_for(url, content_type=''):
    ext = Path(urlparse(url).path).suffix.lower()
    if ext in IMAGE_EXTS:
        return ext
    kind = content_type.split(';')[0].strip().lower()
    return {'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp','image/avif':'.avif'}.get(kind,'.jpg')


def image_digest(path: Path):
    try:
        h=hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def next_filename(folder: Path, ext: str):
    files = list(folder.glob('cover.*'))
    if not files:
        return 'cover' + ext
    used=[]
    for p in folder.iterdir():
        m=re.match(r'detalle-(\d+)',p.stem,re.I)
        if m: used.append(int(m.group(1)))
    return f'detalle-{max(used,default=0)+1:02d}{ext}'


def read_old_manifest(path: Path):
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data,dict) else {}
    except Exception:
        return {}


def find_project_root():
    here=Path(__file__).resolve().parent
    for candidate in [here,*here.parents,Path.cwd(),*Path.cwd().parents]:
        if (candidate/'src'/'data'/'catalog.js').is_file() and (candidate/'package.json').is_file():
            return candidate
    raise FileNotFoundError('No encuentro package.json y src/data/catalog.js. Ejecuta el .bat desde la herramienta colocada dentro del proyecto Ferratta.')



def call_end(source: str, start: int) -> int:
    """Return the end index of one C(...) call, respecting JS strings/comments."""
    depth=0; quote=None; escaped=False; line_comment=False; block_comment=False
    i=start
    while i<len(source):
        ch=source[i]; nxt=source[i+1] if i+1<len(source) else ''
        if line_comment:
            if ch=='\n': line_comment=False
            i+=1; continue
        if block_comment:
            if ch=='*' and nxt=='/': block_comment=False; i+=2; continue
            i+=1; continue
        if quote:
            if escaped: escaped=False
            elif ch=='\\': escaped=True
            elif ch==quote: quote=None
            i+=1; continue
        if ch=='/' and nxt=='/': line_comment=True; i+=2; continue
        if ch=='/' and nxt=='*': block_comment=True; i+=2; continue
        if ch in ("'",'"','`'): quote=ch; i+=1; continue
        if ch=='(': depth+=1
        elif ch==')':
            depth-=1
            if depth==0: return i+1
        i+=1
    return -1


def patch_catalog_routes(root: Path):
    """Update only top-level image/gallery fields in each C('slug',...) record."""
    catalog=root/'src'/'data'/'catalog.js'
    if not catalog.is_file():
        print('   No se encontró src/data/catalog.js para actualizar las rutas.')
        return 0
    source=catalog.read_text(encoding='utf-8')
    updated=0
    for slug in COLLECTIONS:
        folder=root/'public'/'catalogo'/'colecciones'/slug
        paths=[]
        if folder.exists():
            files=sorted([f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS],key=lambda p:(0 if p.stem.lower()=='cover' else 1,int(re.search(r'(\d+)$',p.stem).group(1)) if re.search(r'(\d+)$',p.stem) else 9999,p.name.lower()))
            paths=['/catalogo/colecciones/'+slug+'/'+f.name for f in files]
        if not paths: continue
        marker=f"C('{slug}'"
        start=source.find(marker)
        if start<0: continue
        end=call_end(source,start)
        if end<0: continue
        block=source[start:end]
        image_line="    image: "+json.dumps(paths[0],ensure_ascii=False)+"," 
        gallery_line="    gallery: ["+', '.join(json.dumps(x,ensure_ascii=False) for x in paths)+"],"
        image_pattern=re.compile(r"(?m)^    image:\s*[^\n]+,?\s*$")
        gallery_pattern=re.compile(r"(?m)^    gallery:\s*\[[^\]]*\],?\s*$")
        new_block=block
        if image_pattern.search(new_block):
            new_block=image_pattern.sub(image_line,new_block,count=1)
        if gallery_pattern.search(new_block):
            new_block=gallery_pattern.sub(gallery_line,new_block,count=1)
        # If the current collection has no image properties yet, add them at the end
        # of the details object. Model-level image properties are indented more deeply
        # and are deliberately left untouched.
        if not re.search(r"(?m)^    image:\s*",new_block) or not re.search(r"(?m)^    gallery:\s*",new_block):
            close=new_block.rfind('})')
            if close!=-1:
                before=new_block[:close]
                last=before.rstrip()
                if last and last[-1] not in ',{':
                    last_end=len(last)
                    new_block=last[:last_end]+','+before[len(last):]+new_block[close:]
                    close=new_block.rfind('})')
                lines=[]
                if not re.search(r"(?m)^    image:\s*",new_block): lines.append(image_line)
                if not re.search(r"(?m)^    gallery:\s*",new_block): lines.append(gallery_line)
                addition='\n'+'\n'.join(lines)+'\n  '
                new_block=new_block[:close]+addition+new_block[close:]
        if new_block!=block:
            source=source[:start]+new_block+source[end:]
            updated+=1
    if updated:
        backup=catalog.with_suffix('.js.backup')
        if not backup.exists():
            backup.write_text(catalog.read_text(encoding='utf-8'),encoding='utf-8')
        catalog.write_text(source,encoding='utf-8')
        print(f'   catalog.js actualizado automáticamente: {updated} colecciones.')
        print(f'   Respaldo guardado en: {backup.name}')
    else:
        print('   No hubo cambios en catalog.js; las rutas existentes se conservaron.')
    return updated

def main():
    parser=argparse.ArgumentParser(description='Descarga y organiza imágenes de colecciones Ferratta')
    parser.add_argument('--only',help='Procesa solo un slug, por ejemplo global-winds')
    parser.add_argument('--max-images',type=int,default=MAX_IMAGES_PER_COLLECTION,help='Máximo de imágenes nuevas por colección')
    args=parser.parse_args()
    root=find_project_root()
    target=root/'public'/'catalogo'/'colecciones'
    target.mkdir(parents=True,exist_ok=True)
    manifest_path=target/'manifest-imagenes.json'
    manifest=read_old_manifest(manifest_path)
    selected={args.only:COLLECTIONS[args.only]} if args.only in COLLECTIONS else COLLECTIONS
    if args.only and args.only not in COLLECTIONS:
        print('Slug no reconocido:',args.only)
        print('Slugs:',', '.join(COLLECTIONS))
        return 2

    total_new=0; pages_failed=0; unmatched=0
    print('\nFERRATTA WOOD HOUSE · DESCARGA COMPLEMENTARIA Y REANUDABLE')
    print('Se conservarán las imágenes que ya existan; no se sobrescriben.')
    print('Proyecto:',root)

    # Reuse the same category listing fetch only once, but apply a separate keyword filter per collection.
    page_cache={}
    for index,(slug,info) in enumerate(selected.items(),1):
        folder=target/slug
        folder.mkdir(parents=True,exist_ok=True)
        paths=([info['path']] + ([info['fallback']] if info.get('fallback') else []))
        files=manifest.get(slug,{}).get('files',[]) if isinstance(manifest.get(slug),dict) else []
        existing_urls={item.get('url') for item in files if isinstance(item,dict) and item.get('url') and (root/'public'/item.get('file','')).is_file()}
        existing_hashes={image_digest(p) for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS}
        existing_hashes.discard(None)
        downloaded_for_slug=0
        seen_urls=set()
        chosen=[]; used_page=None; last_error=''

        for path in paths:
            page_url=urljoin(BASE,path)
            if page_url not in page_cache:
                try:
                    raw,_=request_bytes(page_url)
                    page_html=raw.decode('utf-8',errors='replace')
                    p=ImageParser(); p.feed(page_html)
                    # Catch additional OpenCart URLs embedded in JSON, scripts, or lazy attributes.
                    raw_pattern=r"(?:https?:)?//[^\"'\s<>]+\.(?:jpe?g|png|webp|avif)(?:\?[^\"'\s<>]*)?|/[^\"'\s<>]+\.(?:jpe?g|png|webp|avif)(?:\?[^\"'\s<>]*)?"
                    for raw_url in re.findall(raw_pattern,page_html,flags=re.I):
                        p.images.append({'url':raw_url.replace('\\/','/'),'alt':'','title':'','anchor':None})
                    page_cache[page_url]=p.images
                except Exception as exc:
                    page_cache[page_url]=None
                    last_error=str(exc)
            records=page_cache[page_url]
            if records is None:
                continue
            candidates={}
            for item in records:
                url=candidate_url(item,page_url)
                if not url or url in seen_urls:
                    continue
                if info.get('shared') and not is_relevant_shared(item,url,info.get('aliases',[])):
                    continue
                seen_urls.add(url)
                candidates[url]=item
            if candidates:
                chosen=[(url,item) for url,item in candidates.items()]
                chosen.sort(key=lambda pair:score(pair[0],label_for(pair[1],pair[0]),info['name']),reverse=True)
                used_page=page_url
                # A direct collection page is authoritative. A fallback category page is keyword-filtered.
                if len(chosen)>=1:
                    break
            if last_error:
                continue

        print(f'[{index:02}/{len(selected)}] {info["name"]} · {slug}')
        if not chosen:
            pages_failed+=1
            manifest[slug]={'name':info['name'],'page':urljoin(BASE,info['path']),'files':files,'status':'sin-imagenes-en-pagina-o-no-disponible','error':last_error}
            print('   Sin imágenes coincidentes. No se asignaron imágenes de otra colección.')
            continue

        for url,item in chosen[:max(args.max_images,1)]:
            if url in existing_urls:
                continue
            try:
                data,ctype=request_bytes(url,referer=used_page or BASE)
                if not (ctype.lower().startswith('image/') or data[:4] in (b'RIFF',b'\x89PNG',b'GIF8') or data[:2]==b'\xff\xd8'):
                    continue
                if len(data)<1800:
                    continue
                digest=hashlib.sha256(data).hexdigest()
                if digest in existing_hashes:
                    existing_urls.add(url)
                    continue
                ext=ext_for(url,ctype)
                name=next_filename(folder,ext)
                out=folder/name
                out.write_bytes(data)
                existing_hashes.add(digest); existing_urls.add(url)
                rel=out.relative_to(root/'public').as_posix()
                files.append({'file':rel,'url':url,'alt':item.get('alt',''),'title':item.get('title',''),'size_bytes':len(data),'sha256':digest})
                downloaded_for_slug+=1; total_new+=1
                print(f'   OK {name} · {len(data)//1024} KB')
                time.sleep(.25)
            except Exception as exc:
                print('   --',url,'·',exc)
        status='actualizado' if downloaded_for_slug else ('ya-existian-o-duplicadas' if files else 'sin-descargas')
        manifest[slug]={'name':info['name'],'page':used_page or urljoin(BASE,info['path']),'files':files,'status':status}
        if info.get('shared') and not chosen:
            unmatched+=1

    # Build route snippets from all images already in each folder, not just files downloaded now.
    snippets=[]
    for slug,info in COLLECTIONS.items():
        folder=target/slug
        if not folder.exists():
            continue
        paths=[]
        for file in sorted(folder.iterdir(),key=lambda p:(0 if p.stem.lower()=='cover' else 1,int(re.search(r'(\d+)$',p.stem).group(1)) if re.search(r'(\d+)$',p.stem) else 9999,p.name.lower())):
            if file.is_file() and file.suffix.lower() in IMAGE_EXTS:
                paths.append('/catalogo/colecciones/'+slug+'/'+file.name)
        if paths:
            quoted=', '.join(json.dumps(x,ensure_ascii=False) for x in paths)
            snippets.append(f"// {info['name']} · C('{slug}', ...)\nimage: {json.dumps(paths[0],ensure_ascii=False)},\ngallery: [{quoted}],")
    (target/'fragmentos-para-catalog-js.txt').write_text('\n\n'.join(snippets)+'\n',encoding='utf-8')
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    patch_catalog_routes(root)

    print('\n'+'-'*64)
    print('Imágenes nuevas descargadas:',total_new)
    print('Colecciones sin imágenes nuevas:',pages_failed)
    print('Carpeta:',target)
    print('Archivos generados: manifest-imagenes.json y fragmentos-para-catalog-js.txt')
    print('\nImportante: el programa evita asignar imágenes de categorías compartidas si no encuentra coincidencia por nombre.')
    print('Revisa las carpetas y el manifest antes de publicar. Usa las fotos solo con autorización de Ferratta.')
    input('\nPresiona Enter para cerrar...')
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print('\nERROR:',error)
        input('Presiona Enter para cerrar...')
        sys.exit(1)
