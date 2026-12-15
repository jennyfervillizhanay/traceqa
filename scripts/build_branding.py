"""Reconstruct TraceQA as real vector geometry and outlined, locally licensed Inter glyphs."""

import json
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parents[1]
output = root / "frontend/public/branding"
output.mkdir(exist_ok=True)
fonts = root / "frontend/node_modules/@fontsource/inter/files"


def outlines(
    text: str, weight: int, size: float, x: float, baseline: float, fill: str
) -> tuple[str, float]:
    font = TTFont(fonts / f"inter-latin-{weight}-normal.woff2")
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    paths = []
    cursor = 0
    for character in text:
        name = cmap[ord(character)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        commands = pen.getCommands()
        if commands:
            paths.append(
                f'<path transform="translate({cursor:.3f} 0)" d="{commands}"/>'
            )
        cursor += font["hmtx"][name][0]
    return (
        f'<g fill="{fill}" transform="translate({x:.3f} {baseline:.3f}) scale({scale:.7f} {-scale:.7f})">'
        + "".join(paths)
        + "</g>",
        cursor * scale,
    )


def symbol(mono=False, color="#0B1935"):
    check = "M37 62 L40 59 Q43 56 46 59 L61 74 L94 39 Q97 36 100 39 L104 43 Q107 46 104 49 L66 91 Q62 95 58 91 L37 70 Q33 66 37 62 Z"
    corners = (
        '<path d="M25 51V35Q25 24 36 24H56"/><path d="M108 78V96Q108 105 99 105H78"/>'
    )
    if mono:
        return f'<defs><mask id="cut"><rect width="128" height="128" fill="white"/><path d="{check}" fill="black"/><g fill="none" stroke="black" stroke-width="6" stroke-linecap="round">{corners}</g></mask></defs><rect width="128" height="128" rx="30" fill="{color}" mask="url(#cut)"/>'
    return f'<defs><linearGradient id="brand-blue" x1="0" y1="0" x2=".4" y2="1"><stop stop-color="#075FB7"/><stop offset="1" stop-color="#043869"/></linearGradient></defs><rect width="128" height="128" rx="30" fill="url(#brand-blue)"/><path d="{check}" fill="#FFFFFF"/><g fill="none" stroke-width="6" stroke-linecap="round"><path d="M25 51V35Q25 24 36 24H56" stroke="#B6E5FF"/><path d="M108 78V96Q108 105 99 105H78" stroke="#79CFFF"/></g>'


def svg(content: str, width: float, height: float, label: str):
    label = escape(label, quote=True)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.3f} {height:.3f}" role="img" aria-label="{label}"><title>{label}</title>{content}</svg>\n'


for variant, ink, secondary in [
    ("light", "#0B1935", "#636B75"),
    ("dark", "#F5F7FA", "#B5C4DA"),
    ("monochrome", "#0B1935", "#0B1935"),
    ("monochrome-dark", "#FFFFFF", "#FFFFFF"),
]:
    mono = variant.startswith("monochrome")
    trace, trace_width = outlines("Trace", 800, 86, 188, 72, ink)
    qa, qa_width = outlines(
        "QA", 800, 86, 188 + trace_width - 1.6, 72, ink if mono else "#075BE7"
    )
    tag, tag_width = outlines(
        "Quality & Traceability Platform", 400, 25, 188, 108, secondary
    )
    width = max(188 + trace_width + qa_width, 188 + tag_width)
    separator = f'<path d="M162 14V110" fill="none" stroke="{secondary if mono else "#AAB3BD"}" stroke-width="2.5" stroke-linecap="round"/>'
    content = symbol(mono, ink) + separator + trace + qa + tag
    (output / f"traceqa-{variant}.svg").write_text(
        svg(content, width, 128, "TraceQA — Quality & Traceability Platform")
    )
    if variant in ("light", "dark", "monochrome"):
        (output / f"isotype-{variant}.svg").write_text(
            svg(symbol(mono, ink), 128, 128, "TraceQA")
        )
# Compact identity used only by the authentication screen; existing module logos stay intact.
trace, trace_width = outlines("Trace", 800, 86, 160, 95, "#0B1935")
qa, qa_width = outlines("QA", 800, 86, 160 + trace_width - 1.6, 95, "#075BE7")
(output / "traceqa-signin.svg").write_text(
    svg(symbol() + trace + qa, 160 + trace_width + qa_width - 1.6, 128, "TraceQA")
)
(output / "favicon.svg").write_text(svg(symbol(), 128, 128, "TraceQA"))
manifest = {
    "source": "Geometrías SVG reconstruidas a partir de la referencia aprobada. Ninguna imagen raster incrustada.",
    "typography": "Inter ExtraBold 800 y Regular 400 convertidas a contornos SVG.",
    "license": "Inter SIL Open Font License 1.1; licencia incluida en fonts/inter-LICENSE.txt.",
    "palette": {"navy": "#0B1935", "blue": "#075BE7", "white": "#FFFFFF"},
    "variants": ["light", "dark", "monochrome", "monochrome-dark"],
    "raster_embedded": False,
    "external_resources": False,
}
(output / "manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
)
(output / "README.md").write_text(
    "# Branding de TraceQA\n\nFuente canónica de la marca. SVG de geometrías y contornos tipográficos, sin `<image>`, Base64, fuentes externas ni fondo blanco. `traceqa-light.svg` se usa en fondos claros y `traceqa-dark.svg` en oscuros. Las variantes monocromáticas conservan los vaciados transparentes del símbolo.\n\nLos PNG transparentes de 3200 px se generan con `node scripts/rasterize-brand.mjs`. `traceqa-signin.svg` conserva isotipo y nombre sin subtítulo para el acceso. La copia en backend/assets/branding es un recurso de empaquetado generado desde esta carpeta. No editarla de forma independiente.\n"
)
print(
    "SVG vectoriales reconstruidos. Ancho de la marca:",
    round(width, 2),
    "px; alto: 128 px.",
)
