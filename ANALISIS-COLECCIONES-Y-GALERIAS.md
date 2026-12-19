# Revisión del catálogo Ferratta y muestrario visual

## Qué se contrastó

Se revisó la navegación pública de Ferratta y las fichas/ categorías enlazadas desde ella. El menú actual incluye seis líneas Du Chateau, seis líneas Vista Wood, Dabo y Dabo Patterns, tres colecciones de laminados, cuatro referencias SPC, referencias de Vinyl y las familias de cortinas/persianas Enrollables, Duo, Celular, Shangri-La, Balet, Maderas, Aluminio y Confección de tela. Algunas páginas son páginas de categoría compartida y no una ficha individual por colección.

La navegación de madera presenta Du Chateau, Vista Wood y Dabo como subfamilias; las categorías de laminados, SPC, vinílicos y cortinas enlazan páginas propias o listados compartidos. Las rutas se recogen en `tools/descarga-imagenes-ferratta/descargar_imagenes.py`.

## Conteo técnico del código

- 35 registros de colección en `src/data/catalog.js`.
- El inventario inicial que compartió el usuario generó rutas para 33 carpetas.
- Vista Slim y Cortina Romana siguen sin una ficha pública independiente que el descargador pueda confirmar; se mantienen sin rutas de imagen en el catálogo.
- El usuario reportó 213 imágenes descargadas y 29 errores/páginas no disponibles en la ejecución anterior. Esos archivos permanecen en su equipo; no se incluyen en este ZIP porque no fueron adjuntados a esta sesión.

## Comportamiento nuevo de la ficha

`src/pages/CatalogPages.jsx` presenta un bloque de muestrario después del hero de la colección:

- Si hay modelos con imágenes asignadas, utiliza los nombres registrados.
- Si solo hay galería, muestra cada archivo como Muestra 01, Muestra 02, etc. No atribuye nombres comerciales que no estén verificados.
- Las imágenes se pueden ampliar en una vista superpuesta y se puede solicitar cotización por una muestra.
- Las fichas de otras secciones y sus rutas se conservan.

Global Winds incorpora seis muestras visibles en la referencia de Ferratta: Buran Herringbone, Chinook, Levante, Sirocco, Mistral y Harmattan. Los nombres de colores Global Winds (Sirocco, Levante, Chinook, Mistral, Harmattan y Buran) también coinciden con el catálogo oficial de DUCHATEAU. La identificación por archivo se basa en el orden de los rótulos visibles en la captura de Ferratta; conviene hacer una última revisión visual en el navegador con las imágenes descargadas.

## Descargador actualizado

La herramienta:

- Revisa páginas individuales y de categoría.
- Filtra páginas compartidas mediante palabras clave de cada colección.
- No guarda fotos de una página compartida en una colección si no detecta una coincidencia textual.
- Reanuda la descarga, omite URLs ya registradas y evita duplicados por SHA-256.
- Regenera el manifest y los fragmentos con las rutas actuales de cada carpeta.

Las fotografías descargadas desde Ferratta deben usarse solo con la autorización correspondiente. El descargador no concede derechos de uso.

## Fuentes públicas contrastadas

- Navegación de colecciones Ferratta: https://ferratta.com/Madera/Du-Chateau/Coleccion-Global-Winds
- Categoría Du Chateau: https://ferratta.com/Du-Chateau
- Vista Wood: https://ferratta.com/Vista-Woods
- Laminados: https://ferratta.com/Pisos-Laminados
- Vinyl: https://ferratta.com/PISOS-DE-VYNIL
- Catálogo de Global Winds DUCHATEAU: https://duchateau.com/global-winds-series/
- Global Woods México, catálogo 2026: https://globalwoods.com.mx/wp-content/uploads/2026/02/GW_CATALOGO-2026.pdf
