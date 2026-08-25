"""
Ferramenta interativa para selecionar coordenadas de células em um PDF.

Uso:
    python tools/coordinate_picker.py templates/template_teste_grade.pdf --pagina 0 --output config/layout_gerado.json

Abre a primeira página do PDF como imagem. Clique no centro da célula superior esquerda
(linha 0, coluna 0) e, em seguida, no centro da célula inferior direita (linha 5, coluna 6).
A ferramenta interpola automaticamente as 42 posições (grade uniforme) e gera um JSON
compatível com o layout do projeto.
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pymupdf as fitz  # PyMuPDF (novo nome)


def renderizar_pagina(caminho_pdf: Path, num_pagina: int = 0, scale: float = 2.0):
    """Renderiza a página como imagem PNG em memória. Retorna (png_bytes, width_pt, height_pt, scale)."""
    doc = fitz.open(str(caminho_pdf))
    if num_pagina < 0 or num_pagina >= len(doc):
        doc.close()
        raise ValueError(f"Página {num_pagina} inválida. O PDF tem {len(doc)} página(s).")
    page = doc.load_page(num_pagina)
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale))
    png_bytes = pix.tobytes("png")
    width_pt = page.rect.width
    height_pt = page.rect.height
    doc.close()
    return png_bytes, width_pt, height_pt, scale


def capturar_cliques(png_bytes):
    """Exibe a imagem e captura dois cliques. Retorna [(x1,y1),(x2,y2)] em pixels."""
    from matplotlib.image import imread
    img = imread(io.BytesIO(png_bytes))
    fig, ax = plt.subplots()
    ax.imshow(img)
    ax.set_title("Clique no centro da célula superior esquerda e depois no centro da célula inferior direita")
    pts = plt.ginput(2, timeout=0)
    plt.close(fig)
    if len(pts) < 2:
        raise ValueError("Dois pontos não foram selecionados.")
    return pts


def gerar_grid(p1, p2, rows=6, cols=7):
    """Interpola uma grade rows x cols a partir de dois pontos extremos."""
    x1, y1 = p1
    x2, y2 = p2
    col_spacing = (x2 - x1) / (cols - 1)
    row_spacing = (y2 - y1) / (rows - 1)
    grid = []
    for i in range(rows):
        linha = []
        y = y1 + i * row_spacing
        for j in range(cols):
            x = x1 + j * col_spacing
            linha.append((x, y))
        grid.append(linha)
    return grid


def converter_ponto_para_pdf(pixel, page_width_pt, page_height_pt, scale):
    """Converte coordenadas de pixel (origem superior esquerda) para pontos PDF (origem inferior esquerda)."""
    x_pixel, y_pixel = pixel
    x_pt = x_pixel / scale
    y_pt = page_height_pt - (y_pixel / scale)
    return (x_pt, y_pt)


def gerar_json_layout(grid_pt, page_width_pt, page_height_pt, week_start="sunday", months_per_page=1):
    """Gera o dicionário de layout no formato esperado."""
    layout = {
        "week_start": week_start,
        "months_per_page": months_per_page,
        "unidade": "pt",
        "origem": "inferior_esquerda",
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0],
        "grid": [],
    }
    for linha in grid_pt:
        linha_json = []
        for x, y in linha:
            linha_json.append({"x": round(x, 2), "y": round(y, 2)})
        layout["grid"].append(linha_json)
    return layout


def main():
    parser = argparse.ArgumentParser(description="Selecionador de coordenadas de grade em PDF.")
    parser.add_argument("pdf", type=Path, help="Caminho do PDF de referência.")
    parser.add_argument("--pagina", type=int, default=0, help="Número da página (0-based). Padrão: 0.")
    parser.add_argument("--output", type=Path, default=Path("config/layout_gerado.json"),
                        help="Arquivo JSON de saída. Padrão: config/layout_gerado.json")
    parser.add_argument("--scale", type=float, default=2.0, help="Fator de zoom da renderização (padrão: 2.0).")
    parser.add_argument("--week-start", choices=("sunday", "monday"), default="sunday")
    parser.add_argument("--months-per-page", type=int, default=1)
    args = parser.parse_args()

    if not args.pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {args.pdf}")

    try:
        png_bytes, width_pt, height_pt, scale = renderizar_pagina(args.pdf, args.pagina, args.scale)
    except ImportError:
        raise SystemExit("Erro: PyMuPDF não está instalado. Rode: pip install -r requirements.txt")
    except Exception as e:
        raise SystemExit(f"Erro ao renderizar PDF: {e}")

    try:
        pts = capturar_cliques(png_bytes)
    except ImportError:
        raise SystemExit("Erro: matplotlib não está instalado. Rode: pip install -r requirements.txt")
    except Exception as e:
        raise SystemExit(f"Erro na captura de cliques: {e}")

    p1, p2 = pts[0], pts[1]
    grid_pixels = gerar_grid(p1, p2)
    grid_pt = []
    for linha in grid_pixels:
        linha_pt = []
        for pixel in linha:
            x_pt, y_pt = converter_ponto_para_pdf(pixel, width_pt, height_pt, scale)
            linha_pt.append((x_pt, y_pt))
        grid_pt.append(linha_pt)

    layout = gerar_json_layout(grid_pt, width_pt, height_pt,
                               week_start=args.week_start,
                               months_per_page=args.months_per_page)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(layout, indent=2), encoding="utf-8")
    print(f"Layout gerado com sucesso: {args.output}")


if __name__ == "__main__":
    main()