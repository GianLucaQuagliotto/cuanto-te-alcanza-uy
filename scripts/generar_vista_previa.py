"""Genera la imagen para compartir en redes (1200x630) y los íconos de la página.

Salida en web/public/: vista-previa.png, favicon.svg, favicon-32.png, apple-touch-icon.png.
Usa las fuentes del sitio (Source Serif 4 e IBM Plex Sans, licencia SIL OFL) instaladas por npm
en web/node_modules/@fontsource. Correr después de `npm install` en web/:

    python scripts/generar_vista_previa.py

La imagen no lleva cifras: solo el nombre, la pregunta central y los temas, para que no quede
desactualizada ni muestre un número fuera de su contexto.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
PUBLICO = RAIZ / "web" / "public"
FUENTES = RAIZ / "web" / "node_modules" / "@fontsource"

# Paleta de web/src/estilos.css
MARINO = "#0b1f3a"
AZUL = "#1f5fa8"
CELESTE = "#87abdb"
CELESTE_CLARO = "#dce8f6"
BLANCO = "#ffffff"


def fuente(familia: str, peso: int, tam: int) -> ImageFont.FreeTypeFont:
    ruta = FUENTES / familia / "files" / f"{familia}-latin-{peso}-normal.woff"
    return ImageFont.truetype(str(ruta), tam)


def vista_previa() -> None:
    an, al, margen = 1200, 630, 80
    img = Image.new("RGB", (an, al), MARINO)
    d = ImageDraw.Draw(img)

    # Franja lateral y barras ascendentes (motivo gráfico, no son datos).
    d.rectangle([0, 0, 14, al], fill=CELESTE)
    base, ancho_barra, sep = 470, 46, 18
    for i, h in enumerate([90, 140, 115, 190, 250]):
        x = an - margen - (5 - i) * (ancho_barra + sep) + sep
        d.rectangle([x, base - h, x + ancho_barra, base], fill=AZUL if i < 4 else CELESTE)
    d.line([an - margen - 5 * (ancho_barra + sep) + sep, base + 2, an - margen, base + 2], fill=CELESTE_CLARO, width=3)

    sans6, sans4 = fuente("ibm-plex-sans", 600, 24), fuente("ibm-plex-sans", 400, 30)
    d.text((margen, 86), "URUGUAY · SALARIOS Y PRECIOS", font=sans6, fill=CELESTE)
    d.text((margen, 130), "¿Cuánto te", font=fuente("source-serif-4", 600, 96), fill=BLANCO)
    d.text((margen, 236), "alcanza?", font=fuente("source-serif-4", 600, 96), fill=BLANCO)
    d.text((margen, 370), "¿Rendía más la plata antes?", font=fuente("ibm-plex-sans", 500, 38), fill=CELESTE_CLARO)
    d.text((margen, 424), "Salario real, nafta, alquiler y canasta básica", font=sans4, fill=CELESTE_CLARO)

    d.rectangle([margen, 520, an - margen, 522], fill=AZUL)
    d.text((margen, 548), "Solo datos oficiales de Uruguay", font=sans6, fill=BLANCO)
    d.text((an - margen, 548), "INE · ANCAP · IDE", font=sans6, fill=CELESTE, anchor="ra")
    img.save(PUBLICO / "vista-previa.png", optimize=True)


def icono(tam: int, redondeado: bool = True) -> Image.Image:
    """Mismo dibujo que favicon.svg (cuadro marino con tres barras), en PNG.
    El de Apple va cuadrado y sin transparencia: el sistema le redondea las esquinas."""
    esc = tam / 64
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, tam - 1, tam - 1], radius=round(12 * esc) if redondeado else 0, fill=MARINO)
    for x, y, color in [(14, 34, CELESTE), (28, 24, CELESTE), (42, 14, BLANCO)]:
        d.rectangle([round(x * esc), round(y * esc), round((x + 9) * esc) - 1, round(50 * esc) - 1], fill=color)
    return img


FAVICON_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="12" fill="{MARINO}"/>
  <rect x="14" y="34" width="9" height="16" fill="{CELESTE}"/>
  <rect x="28" y="24" width="9" height="26" fill="{CELESTE}"/>
  <rect x="42" y="14" width="9" height="36" fill="{BLANCO}"/>
</svg>
"""


if __name__ == "__main__":
    vista_previa()
    (PUBLICO / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    icono(32).save(PUBLICO / "favicon-32.png", optimize=True)
    icono(180, redondeado=False).convert("RGB").save(PUBLICO / "apple-touch-icon.png", optimize=True)
    for f in ["vista-previa.png", "favicon.svg", "favicon-32.png", "apple-touch-icon.png"]:
        print(f, (PUBLICO / f).stat().st_size, "bytes")
