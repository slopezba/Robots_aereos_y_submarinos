"""Genera guia_ejercicios.pdf a partir de guia.md, los enunciados y problemas.md.

Necesita: pip install markdown playwright && playwright install chromium
"""

import base64
import os
import re
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

DOC = Path(__file__).resolve().parent
RAIZ = DOC.parent

ESTILO = """
@page { size: A4; margin: 17mm 19mm 17mm 19mm; }
body { font: 10pt/1.43 "Liberation Sans", Arial, sans-serif; color: #1c2529; }
h1 { font-size: 20pt; line-height: 1.2; color: #0b4f6c; margin: 0 0 10pt; break-before: page; }
h2 { font-size: 13pt; color: #0b4f6c; margin: 15pt 0 5pt; break-after: avoid; }
h3 { font-size: 10.8pt; margin: 11pt 0 3pt; break-after: avoid; }
p, ul, ol { margin: 0 0 7pt; } li { margin-bottom: 2.5pt; } p { orphans: 3; widows: 3; }
a { color: #0b6e99; text-decoration: none; }
code { font: 8.8pt "Liberation Mono", monospace; background: #eef3f5; padding: .5pt 2.5pt;
       overflow-wrap: anywhere; }
pre { background: #eef3f5; padding: 7pt 9pt; margin: 0 0 8pt; break-inside: avoid;
      white-space: pre-wrap; line-height: 1.4; }
pre code { padding: 0; background: none; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 10pt; font-size: 9.2pt; }
th { text-align: left; border-bottom: 1.2pt solid #0b4f6c; padding: 3pt 7pt 3pt 0; }
td { border-bottom: .5pt solid #cbd6db; padding: 3.5pt 7pt 3.5pt 0; vertical-align: top; }
td:first-child { min-width: 82pt; } td code { font-size: 7.6pt; padding: 0; background: none; }
tr { break-inside: avoid; } thead { display: table-header-group; }
figure { margin: 6pt 0 10pt; break-inside: avoid; } figure img { max-width: 100%; max-height: 60mm; display: block; }
figcaption { font-size: 8.8pt; color: #51626a; margin-top: 3pt; }
.portada { height: 250mm; display: flex; flex-direction: column; }
.portada h1 { break-before: auto; font-size: 32pt; margin: 34mm 0 6pt; max-width: 150mm; }
.portada p { font-size: 13pt; color: #51626a; } .portada img { width: 100%; margin-top: 10mm; }
.portada .pie { margin-top: auto; font-size: 10pt; }
.indice { list-style: none; padding: 0; font-size: 11pt; } .indice li { margin: 6pt 0; }
"""


def a_html(texto, carpeta):
    html = markdown.markdown(texto, extensions=['tables', 'fenced_code', 'sane_lists'])
    # Las rutas largas de las tablas se parten tras una barra.
    html = re.sub(r'<td><code>.*?</td>', lambda m: re.sub(r'(?<=[\w])/(?=\w)', '/<wbr>', m[0]), html)

    def figura(m):
        ruta = (carpeta / m['src']).resolve()
        datos = base64.b64encode(ruta.read_bytes()).decode()
        tipo = 'jpeg' if ruta.suffix == '.jpg' else 'png'
        return (f'<figure><img src="data:image/{tipo};base64,{datos}" alt="{m["alt"]}">'
                f'<figcaption>{m["alt"]}</figcaption></figure>')
    return re.sub(r'<p><img alt="(?P<alt>[^"]*)" src="(?P<src>[^"]*)" /></p>', figura, html)


def main():
    partes = [a_html((DOC / 'guia.md').read_text(encoding='utf-8'), DOC)]
    for n in range(1, 6):
        carpeta = RAIZ / 'src' / f'ejercicio_{n}'
        partes.append(a_html((carpeta / 'README.md').read_text(encoding='utf-8'), carpeta))
    partes.append(a_html((DOC / 'problemas.md').read_text(encoding='utf-8'), DOC))
    cuerpo = '\n'.join(partes)

    titulos = []

    def anclar(m):
        titulos.append(m[1])
        return f'<h1 id="t{len(titulos)}">{m[1]}</h1>'
    cuerpo = re.sub(r'<h1>(.*?)</h1>', anclar, cuerpo)
    indice = ''.join(f'<li><a href="#t{i}">{t}</a></li>' for i, t in enumerate(titulos, 1))
    foto = base64.b64encode((DOC / 'img' / 'portada.jpg').read_bytes()).decode()
    html = f"""<!doctype html><html lang="es"><meta charset="utf-8">
<title>Guía de ejercicios de robótica marina</title><style>{ESTILO}</style>
<section class="portada"><h1>Ejercicios de robótica marina</h1>
<p>Robots aéreos y submarinos · Universitat Jaume I</p>
<img src="data:image/jpeg;base64,{foto}" alt="Simulación">
<p class="pie">Código: github.com/slopezba/robots_aereos_y_submarinos<br>
Basado en el taller de robótica marina de ROSCon España 2026, de Inés Pérez y colaboradores.</p>
</section><h1>Contenido</h1><ul class="indice">{indice}</ul>{cuerpo}</html>"""
    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'))
        pagina = navegador.new_page()
        pagina.set_content(html, wait_until='load')
        pagina.pdf(path=str(DOC / 'guia_ejercicios.pdf'), prefer_css_page_size=True,
                   print_background=True, display_header_footer=True, tagged=True, outline=True,
                   header_template='<span></span>',
                   footer_template='<div style="font:8pt Arial;color:#51626a;width:100%;'
                                   'text-align:center"><span class="pageNumber"></span></div>')
        navegador.close()


if __name__ == '__main__':
    main()
