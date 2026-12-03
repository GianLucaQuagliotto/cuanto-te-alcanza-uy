# ¿Cuánto te alcanza? — Uruguay en datos de poder adquisitivo

Página web interactiva que compara la evolución de salarios y precios en Uruguay (nafta, alquiler, canasta) usando únicamente datos oficiales (INE, ANCAP, URSEA, entre otros).

**Estado:** en desarrollo. Fuentes verificadas, datos limpios y auditados, y página con cuatro capítulos: salario real, nafta (con calculadora), alquiler y vivienda (con mapa por departamento, incluida la tenencia y las viviendas desocupadas del Censo 2023) y canasta básica de alimentos del INE (con calculadora), más una conclusión que compara hoy con 2010 y 2020. Auditoría independiente de las cifras hecha (2/12/2026; 181 chequeos automáticos pasan). Siguiente paso: publicación. *[Este README se actualiza al cerrar cada fase.]*

## Cómo reproducir
0. Instalar dependencias (Python 3.11): `pip install -r requirements.txt`.
1. Descargar las bases: doble clic en `1_DESCARGAR_TODO.bat` (o `python scripts/descargar_datos.py`).
2. Limpiar: `python scripts/limpiar_datos.py` → genera las 14 tablas y el mapa de departamentos de `10_datos_limpios/` (descritas en `10_datos_limpios/DICCIONARIO.md`).
3. Chequear: `python scripts/chequeos.py` (valores oficiales publicados, relectura independiente de los originales y coherencia entre fuentes; termina con error si algo no cierra).
3 bis. Censo 2023 por departamento (opcional; requiere bajar a mano los microdatos del INE y aceptar sus términos, ver `06_Censo_2023/LEEME_manual.md`): `python scripts/censo_microdatos.py` (solo escribe tablas agregadas por departamento) y `python scripts/verificar_censo_microdatos.py` (recálculo independiente y comparación con lo publicado por el INE). Los microdatos no se suben al repositorio.
4. Exportar a la web: `python scripts/exportar_web.py` → `web/public/data/salario_real.json`, `nafta.json`, `alquiler.json`, `canasta.json` y `departamentos.geojson` (después volver a correr `chequeos.py`: también controla estos datos).
5. Web (Node 24): `cd web && npm install && npm run dev` y abrir http://localhost:5173. Versión final: `npm run build` (genera `web/dist/`).

Publicación (Vercel): importar el repo, *Root Directory* = `web`; Vercel detecta Vite y usa `npm run build` / `dist`. Los JSON de `web/public/data/` van en el repo porque Vercel no corre Python. El nombre de la página y la firma se cambian en `web/src/config.ts`.

## Contenido
`01_…09_` y `11_Mapas_IDE` bases originales (no se modifican) · `10_datos_limpios/` tablas limpias y diccionario · `scripts/` · `web/` · `METODOLOGIA.md` (cómo se hizo, base de la página) · `00_LEEME.md` (descripción de cada base y sus advertencias).

## Código abierto
El código es público en GitHub. Los datos originales no se incluyen: se descargan de las fuentes oficiales con `scripts/descargar_datos.py`. Las tablas limpias tampoco (se regeneran con un comando) hasta confirmar las condiciones de uso de cada fuente. Repo: `cuanto-te-alcanza-uy` (privado hasta la revisión final).

## Fuentes
Detalle, períodos y fecha de consulta en `METODOLOGIA.md` y `00_LOG_descargas.csv`.

## Autor y licencia
Autor: Gian Luca Quagliotto (estudiante de Ciencia de Datos para Negocios y Finanzas, Universidad de Montevideo). Licencia: *[pendiente de definir; sugerencia: código con licencia MIT; datos según condiciones de cada fuente]*
