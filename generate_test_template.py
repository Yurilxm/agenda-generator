"""
Gera PDFs de teste para validar o posicionamento do overlay.

Modos:
  agenda        -> 12 páginas, cada uma com grade 7x6.
                   Pode incluir números de referência (1..42) ou apenas a grade limpa.
  calendario    -> 1 página com 12 mini-calendários (3x4).
                   Os mini-calendários também podem ser limpos.

Uso:
  # Template de agenda com números de referência (útil para calibrar coordenadas)
  python generate_test_template.py --mode agenda --out templates/template_teste_grade.pdf

  # Template de agenda SEM números de referência (útil para validar visualmente os dias reais)
  python generate_test_template.py --mode agenda --out templates/template_agenda_limpa.pdf --with-numbers False

  # Template de calendário de parede com números
  python generate_test_template.py --mode calendario --out templates/template_calendario_parede.pdf --layout-out config/layout_calendario_parede.json

  # Template de calendário de parede SEM números
  python generate_test_template.py --mode calendario --out templates/template_calendario_parede_limpo.pdf --layout-out config/layout_calendario_parede.json --with-numbers False
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def desenhar_grade_agenda(c, with_numbers=True, numero_inicial=1):
    """Desenha uma grade 7x6 de calendário em uma página."""
    largura, altura = A4
    margem_esquerda = 50
    margem_superior = 100
    largura_celula = (largura - 2 * margem_esquerda) / 7
    altura_celula = (altura - 2 * margem_superior) / 6

    dias_semana = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
    c.setFont("Helvetica-Bold", 10)
    for i, nome in enumerate(dias_semana):
        x = margem_esquerda + i * largura_celula + largura_celula / 2
        y = altura - margem_superior + 10
        c.drawCentredString(x, y, nome)

    c.setFont("Helvetica", 12)
    numero = numero_inicial
    for linha in range(6):
        y_linha = altura - margem_superior - (linha + 1) * altura_celula
        for col in range(7):
            x_celula = margem_esquerda + col * largura_celula
            c.rect(x_celula, y_linha, largura_celula, altura_celula)
            if with_numbers:
                x_centro = x_celula + largura_celula / 2
                y_centro = y_linha + altura_celula / 2
                c.drawCentredString(x_centro, y_centro - 6, str(numero))
                numero += 1


def gerar_pdf_agenda(caminho_saida: Path, with_numbers: bool = True):
    c = canvas.Canvas(str(caminho_saida), pagesize=A4)
    for pagina in range(12):
        if pagina > 0:
            c.showPage()
        desenhar_grade_agenda(c, with_numbers=with_numbers)
    c.save()
    print(f"PDF de teste (agenda) gerado em: {caminho_saida}")


def desenhar_mini_calendario(c, offset_x, offset_y, slot_width, slot_height,
                             with_numbers=True, numero_inicial=1):
    """Desenha um mini-calendário com grade 7x6 dentro de um slot."""
    margem_interna = 10
    largura_util = slot_width - 2 * margem_interna
    altura_util = slot_height - 2 * margem_interna
    largura_celula = largura_util / 7
    altura_celula = altura_util / 6

    # Cabeçalho (dias da semana abreviados)
    dias = ["D", "S", "T", "Q", "Q", "S", "S"]
    c.setFont("Helvetica-Bold", 8)
    for col, nome in enumerate(dias):
        x = offset_x + margem_interna + col * largura_celula + largura_celula / 2
        y = offset_y + slot_height - margem_interna + 2
        c.drawCentredString(x, y, nome)

    # Grade e números (se with_numbers=True)
    c.setFont("Helvetica", 8)
    numero = numero_inicial
    for linha in range(6):
        y_centro_celula = (offset_y + slot_height - margem_interna
                           - linha * altura_celula - altura_celula / 2)
        for col in range(7):
            x_centro_celula = offset_x + margem_interna + col * largura_celula + largura_celula / 2
            x_celula = offset_x + margem_interna + col * largura_celula
            y_celula = y_centro_celula - altura_celula / 2
            c.rect(x_celula, y_celula, largura_celula, altura_celula)
            if with_numbers:
                c.drawCentredString(x_centro_celula, y_centro_celula - 3, str(numero))
                numero += 1


def gerar_pdf_calendario_parede(caminho_saida: Path, layout_out: Path | None = None,
                                with_numbers: bool = True):
    """Gera PDF de calendário de parede (12 meses em uma página) e layout opcional."""
    largura, altura = A4
    margem_esquerda = 50
    margem_direita = 50
    margem_superior = 80
    margem_inferior = 50

    slot_width = (largura - margem_esquerda - margem_direita) / 3
    slot_height = (altura - margem_superior - margem_inferior) / 4

    c = canvas.Canvas(str(caminho_saida), pagesize=A4)

    slots = []
    for row in range(4):
        y_slot_bottom = altura - margem_superior - (row + 1) * slot_height
        for col in range(3):
            offset_x = margem_esquerda + col * slot_width
            offset_y = y_slot_bottom
            desenhar_mini_calendario(c, offset_x, offset_y, slot_width, slot_height,
                                     with_numbers=with_numbers)
            # Gera layout do slot
            slot = {"offset_x": round(offset_x, 2), "offset_y": round(offset_y, 2)}
            margem_interna = 10
            largura_util = slot_width - 2 * margem_interna
            altura_util = slot_height - 2 * margem_interna
            largura_celula = largura_util / 7
            altura_celula = altura_util / 6
            grid_local = []
            for linha in range(6):
                linha_grid = []
                y_centro = (slot_height - margem_interna
                            - linha * altura_celula - altura_celula / 2)
                for coluna in range(7):
                    x_centro = margem_interna + coluna * largura_celula + largura_celula / 2
                    linha_grid.append({"x": round(x_centro, 2), "y": round(y_centro, 2)})
                grid_local.append(linha_grid)
            slot["grid"] = grid_local
            slots.append(slot)

    c.save()
    print(f"PDF de teste (calendário parede) gerado em: {caminho_saida}")

    if layout_out:
        layout = {
            "week_start": "sunday",
            "months_per_page": 12,
            "font": "Helvetica",
            "font_size": 12,
            "text_color": [0, 0, 0],
            "unidade": "pt",
            "origem": "inferior_esquerda",
            "slots": slots,
        }
        layout_out.parent.mkdir(parents=True, exist_ok=True)
        layout_out.write_text(json.dumps(layout, indent=2), encoding="utf-8")
        print(f"Layout gerado em: {layout_out}")


if __name__ == "__main__":
    import sys
    # Configurar encoding UTF-8 para saída no terminal Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Gera PDF de teste para overlay.")
    parser.add_argument("--mode", choices=("agenda", "calendario"), default="agenda")
    parser.add_argument("--out", type=Path, required=True, help="Caminho de saída do PDF.")
    parser.add_argument("--layout-out", type=Path, default=None,
                        help="(apenas modo calendario) Caminho para salvar o layout JSON.")
    def str_to_bool(value):
        if isinstance(value, bool):
            return value
        if value.lower() in ('yes', 'true', 't', 'y', '1'):
            return True
        elif value.lower() in ('no', 'false', 'f', 'n', '0'):
            return False
        else:
            raise argparse.ArgumentTypeError('Valor booleano esperado.')

    parser.add_argument("--with-numbers", type=str_to_bool, default=True,
                        help="Se True, desenha números de referência (padrão). Use False para template limpo.")
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "agenda":
        gerar_pdf_agenda(args.out, with_numbers=args.with_numbers)
    else:
        gerar_pdf_calendario_parede(args.out, args.layout_out, with_numbers=args.with_numbers)