# Descargador complementario de imágenes Ferratta

Esta versión está pensada para continuar la descarga que ya realizaste (213 imágenes). **No elimina ni sobrescribe las imágenes existentes**. Recorre las páginas de colección y, cuando comparte una página de categoría, busca coincidencias por nombre antes de asignar fotografías.

## Cómo usarlo

1. Extrae/integra este proyecto actualizado en tu computadora conservando `public/catalogo/colecciones/` y las imágenes que ya descargaste.
2. Abre `tools/descarga-imagenes-ferratta/`.
3. Ejecuta `Descargar_imagenes_Ferratta.bat` con internet disponible.
4. El programa intentará completar las colecciones que faltan, actualizará `src/data/catalog.js` automáticamente y creará/actualizará `manifest-imagenes.json` y `fragmentos-para-catalog-js.txt`. Antes de modificar el catálogo crea `src/data/catalog.js.backup` como respaldo.

Requiere Python 3. No requiere `pip install`.

## Descarga de una sola colección

Desde una terminal abierta en la raíz del proyecto:

```powershell
py -3 tools/descarga-imagenes-ferratta/descargar_imagenes.py --only global-winds
```

## Importante

- Las páginas públicas de Ferratta cambian y algunas rutas pueden devolver 404, 403 o no mostrar imágenes.
- Las páginas compartidas (Vista Wood, Laminados y Vinyl) se filtran por palabras asociadas a la colección; si no hay coincidencia, la herramienta no coloca imágenes arbitrarias en esa carpeta.
- La herramienta no confirma derechos de uso. Utiliza las fotografías solo con autorización de Ferratta.
- El archivo `fragmentos-para-catalog-js.txt` es un inventario de rutas. El catálogo que acompaña este paquete ya trae conectadas las 33 carpetas que el descargador anterior reportó como disponibles; `vista-slim` y `cortinas-romana` siguen pendientes de validar. Si nuevas fotos se descargan en una ejecución posterior, el programa también actualiza las rutas principales de `catalog.js` de forma automática.
