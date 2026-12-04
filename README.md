# ¿Cuánto te alcanza?

**¿Rendía más la plata antes?** Página web interactiva que compara lo que subieron los salarios en Uruguay con lo que subieron los precios, la nafta, el alquiler y la canasta básica de alimentos, usando **solo datos oficiales de Uruguay**.

Sitio: https://cuanto-te-alcanza-uy.vercel.app

[![Vista de la página «¿Cuánto te alcanza?»](web/public/vista-previa.png)](https://cuanto-te-alcanza-uy.vercel.app)

Un proyecto de datos de punta a punta: descarga reproducible desde fuentes oficiales, limpieza documentada, cada cifra verificada por dos caminos y una página interactiva que muestra de dónde sale cada número.

## Qué tiene
- **01 Salario real:** índice de salario real del INE y salario mínimo nacional en pesos de hoy.
- **02 Nafta:** litros de Super 95 que compra un salario mínimo, con calculadora.
- **03 Alquiler y vivienda:** alquiler frente al salario, alquileres con garantía registrada por departamento y mapa con datos del Censo 2023 (tenencia y viviendas desocupadas).
- **04 Canasta básica de alimentos (INE):** horas de trabajo con salario mínimo para cubrirla, con calculadora.
- **05 Conclusión:** seis datos clave y todos los indicadores frente al año que se elija.
- **Metodología y límites:** de dónde sale cada número, cómo se calcula, cómo se verificó y qué no dice.

Cada cifra de la página sale de los archivos JSON de `web/public/data/`, generados por script desde los archivos oficiales. Los controles automáticos (`scripts/chequeos.py`) comparan los resultados con valores publicados por los organismos y con un recálculo por un camino independiente. El detalle está en [METODOLOGIA.md](METODOLOGIA.md).

## Cómo reproducir
Requisitos: Python 3.11 y Node 24.

1. Dependencias de Python: `pip install -r requirements.txt`.
2. Descargar las bases oficiales: `python scripts/descargar_datos.py` (o doble clic en `1_DESCARGAR_TODO.bat`). Guarda en `00_LOG_descargas.csv` la URL, la fecha y la huella SHA-256 de cada archivo.
3. Limpiar: `python scripts/limpiar_datos.py` → tablas de `10_datos_limpios/` (descritas en `10_datos_limpios/DICCIONARIO.md`).
4. Censo 2023 por departamento (opcional): requiere bajar a mano los microdatos del INE desde su catálogo ANDA y aceptar sus términos (ver `06_Censo_2023/LEEME_manual.md`). Después: `python scripts/censo_microdatos.py` (escribe solo tablas agregadas por departamento) y `python scripts/verificar_censo_microdatos.py` (recálculo independiente). Los microdatos no están ni se suben a este repositorio.
5. Exportar a la web: `python scripts/exportar_web.py` → JSON de `web/public/data/`.
6. Chequear: `python scripts/chequeos.py` (termina con error si algo no cierra).
7. Web: `cd web && npm install && npm run dev` y abrir http://localhost:5173. Versión final: `npm run build` (genera `web/dist/`).
8. Imagen para compartir y favicon (opcional): `python scripts/generar_vista_previa.py` (después de `npm install`, usa las fuentes de la página).

El sitio se publica en Vercel con *Root Directory* = `web`. Los JSON de `web/public/data/` están en el repositorio porque Vercel no corre Python.

## Estructura
`scripts/` (descarga, limpieza, chequeos, exportación) · `web/` (Vite + TypeScript + D3) · `10_datos_limpios/DICCIONARIO.md` · `METODOLOGIA.md` (cómo se hizo, cada base y sus advertencias) · `00_LOG_descargas.csv` (origen y huella de cada archivo). Las carpetas `01_…06_` guardan los originales descargados y no se suben al repositorio.

## Fuentes y licencias
Los archivos originales no se redistribuyen: se bajan de cada organismo con el script de descarga. Lo que sí está en el repositorio son los **datos derivados** que usa la página (`web/public/data/`), con la siguiente atribución:

| Fuente | Qué se usa | Atribución y condiciones |
|---|---|---|
| Instituto Nacional de Estadística (INE) | IPC, índice medio de salarios y salario real, salario mínimo nacional, canasta básica alimentaria, alquileres con garantía | Fuente: INE, www.gub.uy/instituto-nacional-estadistica. Datos procesados por el autor (índices llevados a pesos de hoy, promedios y cocientes, ver METODOLOGIA.md). |
| INE, Censo 2023 (microdatos, catálogo ANDA) | Tenencia de la vivienda y viviendas particulares desocupadas por departamento | Fuente: INE, «Censo 2023, 9º censo de población, 5º censo de hogares, 7º censo de viviendas. Versión noviembre de 2026» (URY-INE-CVPH-2023-Nov2026), microdatos. Solo se publican tablas agregadas por departamento, según los términos de uso del catálogo ANDA del INE. Las estimaciones son del autor y no son estadísticas oficiales del INE. |
| ANCAP | Histórico de precios de venta al público de combustibles | Fuente: ANCAP, www.ancap.com.uy. Precios llevados a pesos de hoy con el IPC del INE. Rigen las condiciones de uso del portal de ANCAP. |
| IDE Uruguay (Catálogo Nacional de Datos Abiertos) | Límites departamentales para el mapa | Fuente: IDE Uruguay, «Límites departamentales» (escala 1:50.000, datos del 21/06/2019), catalogodatos.gub.uy, consultado el 2/12/2026. Contornos cerrados y simplificados por el autor. Según los términos de uso de la IDE, la información de su portal es pública salvo indicación en contrario. |
| IMPO | Texto de decretos y leyes (valores del salario mínimo y cambios de moneda) | Solo se citan las normas por número; no se reproduce contenido del banco de datos de IMPO. |

Para datos del Catálogo Nacional de Datos Abiertos rige la *Licencia de Datos Abiertos – Uruguay* (AGESIC) cuando el conjunto no indica otra: permite reutilizar, transformar y publicar, citando el proveedor, la licencia y el conjunto, y mencionando los cambios hechos.

## Cómo se hizo
Gian Luca Quagliotto definió la pregunta, el alcance, las fuentes oficiales y las decisiones de método, y revisó y verificó los resultados. El código se desarrolló con asistencia de Claude (Anthropic) como herramienta de desarrollo. Las cifras se auditaron con un recálculo independiente desde los archivos originales y con 181 controles automáticos (`scripts/chequeos.py`).

## Licencia
- **Código** (scripts, página web y configuración): licencia MIT, ver [LICENSE](LICENSE).
- **Datos derivados** (`web/public/data/`, `10_datos_limpios/`): no están bajo la licencia MIT; siguen las condiciones de cada fuente de la tabla anterior y hay que citarlas al reutilizarlos.

## Autor
Gian Luca Quagliotto, estudiante de Ciencia de Datos para Negocios y Finanzas, Universidad de Montevideo.
Contacto: gianlucaquagliotto@gmail.com · [LinkedIn](https://www.linkedin.com/in/gianlucaquagliotto) · [GitHub](https://github.com/GianLucaQuagliotto)
