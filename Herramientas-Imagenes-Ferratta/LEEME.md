# Herramienta de descarga de imágenes — FERRATTA WOOD HOUSE

Este paquete prepara la descarga de fotografías públicas del sitio `ferratta.com` y las organiza con la estructura que espera el proyecto React/Vite.

## Instalación

1. Descomprime la carpeta `Herramientas-Imagenes-Ferratta` directamente dentro de la carpeta raíz del proyecto. La raíz es donde se encuentra `package.json` y la carpeta `src`.
2. Verifica que exista `src/data/catalog.js` en esa misma raíz.
3. En Windows, haz doble clic en `Descargar_imagenes_Ferratta.bat`.
4. El proceso creará las carpetas dentro de `public/catalogo/colecciones/` y descargará las imágenes que encuentre en cada página pública.

No se requiere instalar paquetes de Python. Se necesita Python 3 y conexión a internet.

## Estructura de salida

```text
public/catalogo/colecciones/
├── du-chateau/
│   ├── cover.jpg (o el formato original)
│   └── detalle-01.jpg
├── vernal/
├── riverstone/
├── global-winds/
├── terra-wide/
├── terra-herringbone/
├── vista-basicos/
├── vista-seasons/
├── vista-strips/
├── vista-naturales/
├── vista-nogales/
├── vista-herringbone/
├── vista-slim/
├── dabo/
├── dabo-patterns/
├── laminado-clasicos/
├── laminado-select/
├── laminado-vintage/
├── spc-futura/
├── spc-max/
├── spc-forest/
├── spc-metropia/
├── vinyl-metropia/
├── vinyl-woodstock/
├── vinyl-deluxe-classic/
├── vinyl-luxtech/
├── cortinas-enrollables/
├── cortinas-duo/
├── cortinas-celular/
├── cortinas-shangri-la/
├── cortinas-balet/
├── persianas-madera/
├── cortinas-romana/
├── persianas-aluminio/
└── confeccion-tela/
```

El número y nombre de archivos depende de las imágenes que el sitio permita consultar en cada página. Se conserva el formato original (JPG, PNG, WebP, etc.).

## Después de descargar

El programa genera:

- `manifest-imagenes.json`: inventario con la URL de origen y la ruta local de cada imagen.
- `fragmentos-para-catalog-js.txt`: fragmentos `image` y `gallery` para registrar las rutas en `src/data/catalog.js`.

Abre las carpetas y verifica que las fotografías correspondan a la colección. Algunas páginas públicas (por ejemplo, laminados o Vista Wood) muestran varias colecciones en una misma página, por lo que el programa puede encontrar imágenes compartidas o repetidas. También puede haber colecciones que ya no tengan una página pública independiente o que el servidor no permita descargar; esos casos aparecerán en pantalla.

## Nota de uso

Utiliza las fotografías solo con autorización de Ferratta y conserva la referencia al sitio de origen. La descarga no confirma que las imágenes estén libres de derechos ni que las referencias comerciales sigan vigentes.
