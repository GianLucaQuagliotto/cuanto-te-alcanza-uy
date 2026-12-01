# ¿Cuánto te alcanza? — Uruguay en datos de poder adquisitivo

Página web interactiva que compara la evolución de salarios y precios en Uruguay (nafta, alquiler, canasta) usando únicamente datos oficiales (INE, ANCAP, URSEA, entre otros).

**Estado:** en desarrollo. Fuentes verificadas (1/12/2026); siguiente paso: limpieza de datos. *[Este README se actualiza al cerrar cada fase.]*

## Cómo reproducir
0. Instalar dependencias (Python 3.11): `pip install -r requirements.txt`.
1. Descargar las bases: doble clic en `1_DESCARGAR_TODO.bat` (o `python scripts/descargar_datos.py`).
2. Limpiar: `python scripts/limpiar_datos.py` → genera `10_datos_limpios/`. *[pendiente]*
3. Chequear: `python scripts/chequeos.py`. *[pendiente]*
4. Exportar a la web: `python scripts/exportar_web.py` → `web/public/data/`. *[pendiente]*
5. Web: `cd web && npm install && npm run dev`. *[pendiente]*

## Contenido
`01_…09_` bases originales (no se modifican) · `10_datos_limpios/` tablas limpias y diccionario · `scripts/` · `web/` · `METODOLOGIA.md` (cómo se hizo, base de la página) · `00_LEEME.md` (descripción de cada base y sus advertencias).

## Código abierto
El código es público en GitHub. Los datos originales no se incluyen: se descargan de las fuentes oficiales con `scripts/descargar_datos.py`. Repo: `cuanto-te-alcanza-uy` (privado hasta la revisión final).

## Fuentes
Detalle, períodos y fecha de consulta en `METODOLOGIA.md` y `00_LOG_descargas.csv`.

## Autor y licencia
Autor y licencia: *[pendiente de definir; sugerencia: código con licencia MIT; datos según condiciones de cada fuente]*
