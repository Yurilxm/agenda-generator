"""
Ferramenta interativa para selecionar coordenadas de layout em PDF.

Modos:
- grade      : gera layout com uma grade 7x6 por página (agenda mensal).
- multi-grade: gera layout com vários slots, cada um com grade 7x6
               (calendário de parede/mesa). Captura dois cliques por slot.
- campos     : gera layout para agendas diárias/semanais, capturando um clique
               por campo de texto (dia, dia_semana, mes, ano, feriado).

Uso:
    python tools/coordinate_picker.py templates/template.pdf --modo grade
    python tools/coordinate_picker.py templates/template.pdf --modo multi-grade --slots 12
    python tools/coordinate_picker.py templates/template.pdf --modo campos
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pymupdf as fitz  # PyMuPDF


# ---------------------------------------------------------------
# Renderização e captura de cliques
# ---------------------------------------------------------------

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


def capturar_cliques(png_bytes, n: int = 2, titulo: str = ""):
    """Exibe a imagem e captura n cliques. Retorna lista de (x, y) em pixels."""
    from matplotlib.image import imread
    img = imread(io.BytesIO(png_bytes))
    fig, ax = plt.subplots()
    ax.imshow(img)
    ax.set_title(titulo or f"Clique {n} vezes")
    pts = plt.ginput(n, timeout=0)
    plt.close(fig)
    if len(pts) < n:
        raise ValueError(f"Eram necessários {n} cliques, mas apenas {len(pts)} foram fornecidos.")
    return pts


# ---------------------------------------------------------------
# Conversão e geração de grade
# ---------------------------------------------------------------

def converter_ponto_para_pdf(pixel, page_width_pt, page_height_pt, scale):
    """Converte coordenadas de pixel (origem superior esquerda) para pontos PDF (origem inferior esquerda)."""
    x_pixel, y_pixel = pixel
    x_pt = x_pixel / scale
    y_pt = page_height_pt - (y_pixel / scale)
    return (x_pt, y_pt)


def gerar_grid(p1, p2, rows=6, cols=7):
    """Interpola uma grade rows x cols a partir de dois pontos extremos (centros das células)."""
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


def gerar_grid_local_e_offset(p1, p2, rows=6, cols=7, scale=2.0, page_height_pt=842):
    """
    A partir dos dois cliques (centros extremos), calcula:
    - offset_x, offset_y: posição do slot na página (em pontos PDF).
    - grid local: células com coordenadas relativas ao slot (origem inferior esquerda).
    """
    x1, y1 = p1  # topo esquerda
    x2, y2 = p2  # baixo direita

    cell_w = (x2 - x1) / (cols - 1)
    cell_h = (y2 - y1) / (rows - 1)

    # Retângulo do slot em pixels (topo esquerda e baixo direita)
    x_min = x1 - cell_w / 2
    y_min = y1 - cell_h / 2
    x_max = x2 + cell_w / 2
    y_max = y2 + cell_h / 2

    # Offset em pontos PDF (canto inferior esquerdo do slot)
    offset_x = x_min / scale
    offset_y = page_height_pt - (y_max / scale)

    # Grade local (cada célula central, relativa ao slot)
    grid_local = []
    for i in range(rows):
        linha = []
        for j in range(cols):
            # coordenadas do centro em pixels (tela)
            x_center_pixel = x_min + (j + 0.5) * cell_w
            y_center_pixel = y_min + (i + 0.5) * cell_h
            # relativo ao slot em pontos
            x_local = (x_center_pixel - x_min) / scale
            y_local = ((y_max - y_min) - (y_center_pixel - y_min)) / scale  # inverte
            linha.append({"x": round(x_local, 2), "y": round(y_local, 2)})
        grid_local.append(linha)

    return offset_x, offset_y, grid_local


# ---------------------------------------------------------------
# Geração de JSON
# ---------------------------------------------------------------

def gerar_json_layout_grade(grid_pt, week_start="sunday", months_per_page=1):
    """Gera dicionário de layout para uma única grade global."""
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
        linha_json = [{"x": round(x, 2), "y": round(y, 2)} for x, y in linha]
        layout["grid"].append(linha_json)
    return layout


def gerar_json_layout_multi_grade(slots, week_start="sunday", months_per_page=1):
    """Gera dicionário de layout para múltiplos slots com grade."""
    layout = {
        "week_start": week_start,
        "months_per_page": months_per_page,
        "page_pattern": [months_per_page],
        "unidade": "pt",
        "origem": "inferior_esquerda",
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0],
        "slots": slots,
    }
    return layout


def gerar_json_layout_campos(slots, unidade_iteracao="dia", page_pattern=None):
    """Gera dicionário de layout para slots com campos."""
    if page_pattern is None:
        page_pattern = [1]
    layout = {
        "unidade_iteracao": unidade_iteracao,
        "page_pattern": page_pattern,
        "unidade": "pt",
        "origem": "inferior_esquerda",
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0],
        "slots": slots,
    }
    return layout


# ---------------------------------------------------------------
# Funções auxiliares para os modos
# ---------------------------------------------------------------

def modo_grade(png_bytes, width_pt, height_pt, scale, week_start, output, months_per_page):
    pts = capturar_cliques(png_bytes, 2, "Clique no centro da célula superior esquerda e no centro da célula inferior direita")
    p1, p2 = pts[0], pts[1]
    grid_pixels = gerar_grid(p1, p2)
    grid_pt = []
    for linha in grid_pixels:
        linha_pt = []
        for pixel in linha:
            x_pt, y_pt = converter_ponto_para_pdf(pixel, width_pt, height_pt, scale)
            linha_pt.append((x_pt, y_pt))
        grid_pt.append(linha_pt)
    layout = gerar_json_layout_grade(grid_pt, week_start, months_per_page)
    salvar_json(layout, output)
    print(f"Layout (grade) salvo em {output}")


def modo_multi_grade(png_bytes, width_pt, height_pt, scale, week_start, output, qtd_slots):
    slots = []
    for i in range(qtd_slots):
        pts = capturar_cliques(
            png_bytes, 2,
            f"Slot {i+1}/{qtd_slots}: clique no centro da célula superior esquerda e no centro da célula inferior direita"
        )
        p1, p2 = pts[0], pts[1]
        offset_x, offset_y, grid_local = gerar_grid_local_e_offset(
            p1, p2, rows=6, cols=7, scale=scale, page_height_pt=height_pt
        )
        slots.append({
            "offset_x": round(offset_x, 2),
            "offset_y": round(offset_y, 2),
            "grid": grid_local,
        })
    layout = gerar_json_layout_multi_grade(slots, week_start, qtd_slots)
    salvar_json(layout, output)
    print(f"Layout (multi-grade) salvo em {output}")


def modo_campos(png_bytes, width_pt, height_pt, scale, output, qtd_campos, page_pattern):
    """Modo interativo para capturar posições de campos (dia, dia_semana, mes, ano, feriado).
    Usa dialogs tkinter para seleção do tipo de campo."""
    import tkinter as tk
    from tkinter import simpledialog, messagebox

    tipos_possiveis = ["dia", "dia_semana", "mes", "ano", "feriado"]
    tipos = []

    # Criar janela raiz oculta
    root = tk.Tk()
    root.withdraw()

    try:
        for i in range(qtd_campos):
            # Dialog para selecionar tipo de campo
            tipo = None
            while tipo not in tipos_possiveis:
                tipo = simpledialog.askstring(
                    "Tipo de Campo",
                    f"Campo {i+1}/{qtd_campos}\nTipos disponíveis: {', '.join(tipos_possiveis)}\n\nDigite o tipo:",
                    parent=root
                )
                if tipo is None:  # Usuário cancelou
                    messagebox.showinfo("Cancelado", "Operação cancelada pelo usuário.")
                    return
                tipo = tipo.strip().lower()
                if tipo not in tipos_possiveis:
                    messagebox.showerror("Tipo Inválido", f"'{tipo}' não é um tipo válido.\nEscolha entre: {', '.join(tipos_possiveis)}")
            tipos.append(tipo)

        campos = []
        for i, tipo in enumerate(tipos):
            pts = capturar_cliques(png_bytes, 1, f"Clique na posição do campo '{tipo}' ({i+1}/{qtd_campos})")
            pixel = pts[0]
            x_pt, y_pt = converter_ponto_para_pdf(pixel, width_pt, height_pt, scale)
            campos.append({
                "tipo": tipo,
                "x": round(x_pt, 2),
                "y": round(y_pt, 2),
            })

        slots = [{
            "offset_x": 0,
            "offset_y": 0,
            "campos": campos,
        }]
        layout = gerar_json_layout_campos(slots, unidade_iteracao="dia", page_pattern=page_pattern)
        salvar_json(layout, output)
        print(f"Layout (campos) salvo em {output}")
        messagebox.showinfo("Sucesso", f"Layout salvo em:\n{output}")
    finally:
        root.destroy()


def salvar_json(layout, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(layout, indent=2), encoding="utf-8")


# ---------------------------------------------------------------
# CLI
# ---------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Selecionador de coordenadas de layout em PDF.")
    parser.add_argument("pdf", type=Path, help="Caminho do PDF de referência.")
    parser.add_argument("--modo", choices=("grade", "multi-grade", "campos"),
                        default="grade", help="Modo de captura (padrão: grade).")
    parser.add_argument("--pagina", type=int, default=0, help="Número da página (0-based). Padrão: 0.")
    parser.add_argument("--output", type=Path, default=Path("config/layout_gerado.json"),
                        help="Arquivo JSON de saída. Padrão: config/layout_gerado.json")
    parser.add_argument("--scale", type=float, default=2.0, help="Fator de zoom da renderização (padrão: 2.0).")
    parser.add_argument("--week-start", choices=("sunday", "monday"), default="sunday")
    parser.add_argument("--months-per-page", type=int, default=1,
                        help="Para modo grade, define months_per_page (padrão: 1).")
    parser.add_argument("--slots", type=int, default=12,
                        help="Para modo multi-grade, quantidade de slots (padrão: 12).")
    parser.add_argument("--campos", type=int, default=4,
                        help="Para modo campos, quantidade de campos (padrão: 4).")
    parser.add_argument("--page-pattern", type=str, default=None,
                        help="Para modo campos, page_pattern como lista de inteiros separados por vírgula (ex.: '1' ou '2,2,1,2'). Se omitido, usa [1].")
    args = parser.parse_args()

    if not args.pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {args.pdf}")

    png_bytes, width_pt, height_pt, scale = renderizar_pagina(args.pdf, args.pagina, args.scale)

    if args.modo == "grade":
        modo_grade(png_bytes, width_pt, height_pt, scale,
                   week_start=args.week_start,
                   output=args.output,
                   months_per_page=args.months_per_page)
    elif args.modo == "multi-grade":
        modo_multi_grade(png_bytes, width_pt, height_pt, scale,
                         week_start=args.week_start,
                         output=args.output,
                         qtd_slots=args.slots)
    elif args.modo == "campos":
        page_pattern = None
        if args.page_pattern:
            try:
                page_pattern = [int(x.strip()) for x in args.page_pattern.split(',') if x.strip()]
            except ValueError:
                raise ValueError("page_pattern deve ser uma lista de inteiros separados por vírgula.")
        else:
            page_pattern = [1]
        modo_campos(png_bytes, width_pt, height_pt, scale,
                    output=args.output,
                    qtd_campos=args.campos,
                    page_pattern=page_pattern)


if __name__ == "__main__":
    main()