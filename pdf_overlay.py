"""
Módulo de overlay de calendário em PDF.

Suporta:
- Unidade de iteração: "mes" (padrão) ou "dia".
- Padrão de paginação: `page_pattern` (lista de inteiros cíclicos).
- Slots com `grid` (modo compatível) ou `campos` (modo generalizado).
- Fonte customizada.
- Conversão de unidades e origem das coordenadas.
- Alinhamento semanal para formatos diários (align_to_monday).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Union
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from dates_engine import gerar_calendario, ano_seguinte

CAMINHO_LAYOUT_PADRAO = (
    Path(__file__).resolve().parent / "config" / "layout_agenda_diaria.json"
)


# ---------------------------------------------------------------
# Funções de cálculo de grade (necessárias para testes antigos)
# ---------------------------------------------------------------

def _week_start_index(week_start: str) -> int:
    return 0 if week_start == "monday" else 6


def calcular_coluna(dia_semana_indice: int, week_start: str) -> int:
    start = _week_start_index(week_start)
    return (dia_semana_indice - start) % 7


def calcular_linha(dia_do_mes: int, primeira_coluna: int) -> int:
    return (dia_do_mes + primeira_coluna - 1) // 7


# ---------------------------------------------------------------
# Validação e conversão
# ---------------------------------------------------------------

def _validar_grid(grid: list, contexto: str = "grid") -> None:
    if not isinstance(grid, list) or len(grid) < 6:
        raise ValueError(f"{contexto} deve ter ao menos 6 linhas.")
    for i, linha in enumerate(grid):
        if not isinstance(linha, list) or len(linha) < 7:
            raise ValueError(f"{contexto} linha {i} deve ter 7 colunas.")
        for j, celula in enumerate(linha):
            if not isinstance(celula, dict) or "x" not in celula or "y" not in celula:
                raise ValueError(f"{contexto} célula ({i},{j}) deve conter 'x' e 'y'.")


def _converter_ponto(ponto: dict, unidade: str, fator_mm_para_pt: float,
                     origem: str, altura_pagina_pt: float) -> dict:
    x = float(ponto["x"])
    y = float(ponto["y"])
    if unidade == "mm":
        x *= fator_mm_para_pt
        y *= fator_mm_para_pt
    if origem == "superior_esquerda":
        y = altura_pagina_pt - y
    return {"x": x, "y": y}


def carregar_layout(caminho: Path = CAMINHO_LAYOUT_PADRAO) -> dict:
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    # unidade de iteração
    unidade_iteracao = dados.get("unidade_iteracao", "mes")
    if "unidade" in dados and dados["unidade"] == "dia":
        unidade_iteracao = "dia"
        dados.pop("unidade")
    if unidade_iteracao not in ("mes", "dia"):
        raise ValueError("'unidade_iteracao' deve ser 'mes' ou 'dia'.")
    dados["unidade_iteracao"] = unidade_iteracao

    # page_pattern
    months_per_page = dados.get("months_per_page", 1)
    page_pattern = dados.get("page_pattern")
    if page_pattern is None:
        page_pattern = [months_per_page]
    else:
        if not isinstance(page_pattern, list) or len(page_pattern) == 0:
            raise ValueError("'page_pattern' deve ser lista não vazia.")
        for v in page_pattern:
            if not isinstance(v, int) or v <= 0:
                raise ValueError("'page_pattern' deve conter inteiros positivos.")
    dados["page_pattern"] = page_pattern

    if len(page_pattern) == 1:
        dados["months_per_page"] = page_pattern[0]
    else:
        dados["months_per_page"] = months_per_page

    # alinhamento semanal
    align_to_monday = dados.get("align_to_monday", False)
    if not isinstance(align_to_monday, bool):
        raise ValueError("'align_to_monday' deve ser booleano.")
    dados["align_to_monday"] = align_to_monday

    # slots
    if "slots" not in dados:
        if "grid" not in dados:
            raise ValueError("É necessário 'grid' ou 'slots'.")
        _validar_grid(dados["grid"])
        dados["slots"] = [{
            "offset_x": 0,
            "offset_y": 0,
            "grid": dados.pop("grid"),
            "grid_global": True,
        }]
    else:
        total_slots_necessarios = sum(page_pattern)
        if len(dados["slots"]) != total_slots_necessarios:
            raise ValueError(f"'slots' deve ter {total_slots_necessarios} itens.")
        for i, slot in enumerate(dados["slots"]):
            if not isinstance(slot, dict):
                raise ValueError(f"Slot {i} inválido.")
            if "offset_x" not in slot or "offset_y" not in slot:
                raise ValueError(f"Slot {i} deve ter offset_x/offset_y.")
            if "grid" not in slot and "campos" not in slot:
                raise ValueError(f"Slot {i} deve ter 'grid' ou 'campos'.")
            if "grid" in slot:
                _validar_grid(slot["grid"], f"slot {i} grid")
                if unidade_iteracao == "dia":
                    raise ValueError(
                        "Slots com 'grid' não são suportados quando 'unidade_iteracao' é 'dia'. "
                        "Use 'campos' para formatos diários ou 'align_to_monday' para visualização semanal."
                    )

    # conversão de coordenadas
    unidade_coord = dados.get("unidade_coordenadas", dados.get("unidade", "pt"))
    origem = dados.get("origem", "inferior_esquerda")
    if unidade_coord not in ("pt", "mm"):
        raise ValueError("'unidade_coordenadas' deve ser 'pt' ou 'mm'.")
    if origem not in ("inferior_esquerda", "superior_esquerda"):
        raise ValueError("'origem' deve ser 'inferior_esquerda' ou 'superior_esquerda'.")

    altura_pagina_pt = None
    if origem == "superior_esquerda":
        if "altura_pagina_pt" in dados:
            altura_pagina_pt = float(dados["altura_pagina_pt"])
        elif "altura_pagina_mm" in dados:
            altura_pagina_pt = float(dados["altura_pagina_mm"]) * 2.83465
        else:
            altura_pagina_pt = 297 * 2.83465

    fator_mm = 2.83465

    for i, slot in enumerate(dados["slots"]):
        offset = _converter_ponto({"x": slot["offset_x"], "y": slot["offset_y"]},
                                  unidade_coord, fator_mm, origem, altura_pagina_pt)
        slot["offset_x"] = offset["x"]
        slot["offset_y"] = offset["y"]

        if "grid" in slot:
            if slot.get("grid_global", False):
                _converter_grid(slot["grid"], unidade_coord, fator_mm, origem, altura_pagina_pt)
            else:
                _converter_grid(slot["grid"], unidade_coord, fator_mm, "inferior_esquerda", 0)

        if "campos" in slot:
            for campo in slot["campos"]:
                if "x" in campo and "y" in campo:
                    campo["x"] = float(campo["x"])
                    campo["y"] = float(campo["y"])
                    if unidade_coord == "mm":
                        campo["x"] *= fator_mm
                        campo["y"] *= fator_mm

    dados["altura_pagina_pt"] = altura_pagina_pt
    dados["fator_mm"] = fator_mm
    return dados


def _converter_grid(grid, unidade, fator, origem, altura):
    for linha in grid:
        for celula in linha:
            x = float(celula["x"])
            y = float(celula["y"])
            if unidade == "mm":
                x *= fator
                y *= fator
            if origem == "superior_esquerda":
                y = altura - y
            celula["x"] = x
            celula["y"] = y


# ---------------------------------------------------------------
# Cálculo de página/slot
# ---------------------------------------------------------------

def calcular_pagina_slot(unidade_idx_or_mes: int,
                         page_pattern_or_months_per_page: Union[int, list]) -> tuple[int, int]:
    if isinstance(page_pattern_or_months_per_page, int):
        mes = unidade_idx_or_mes
        months_per_page = page_pattern_or_months_per_page
        unidade_idx = mes - 1
        page_pattern = [months_per_page]
    else:
        unidade_idx = unidade_idx_or_mes
        page_pattern = page_pattern_or_months_per_page

    pagina = 0
    restante = unidade_idx
    while True:
        for qtd in page_pattern:
            if restante < qtd:
                return (pagina, restante)
            restante -= qtd
            pagina += 1


def calcular_total_paginas(total_unidades_or_months_per_page: int,
                           page_pattern: Optional[list] = None) -> int:
    if page_pattern is None:
        months_per_page = total_unidades_or_months_per_page
        total_unidades = 12
        page_pattern = [months_per_page]
    else:
        total_unidades = total_unidades_or_months_per_page

    soma_ciclo = sum(page_pattern)
    paginas_cheias = total_unidades // soma_ciclo
    resto = total_unidades % soma_ciclo
    paginas_parciais = 0
    if resto > 0:
        acumulado = 0
        for qtd in page_pattern:
            acumulado += qtd
            paginas_parciais += 1
            if acumulado >= resto:
                break
    return paginas_cheias * len(page_pattern) + paginas_parciais


# ---------------------------------------------------------------
# Agrupamento semanal (align_to_monday)
# ---------------------------------------------------------------

def _agrupar_por_semana(dados_calendario: list[dict]) -> list[list[dict]]:
    """
    Agrupa os dias do calendário em semanas (segunda-feira a domingo).

    Retorna uma lista de semanas, onde cada semana é uma lista de dicionários de dias.
    Semanas parciais no início/fim do ano são incluídas normalmente.
    """
    if not dados_calendario:
        return []

    semanas: list[list[dict]] = []
    semana_atual: list[dict] = []

    for dia in dados_calendario:
        # dia_semana_indice: 0=segunda, 6=domingo
        if dia["dia_semana_indice"] == 0 and semana_atual:
            # Início de nova semana (segunda-feira)
            semanas.append(semana_atual)
            semana_atual = []
        semana_atual.append(dia)

    # Adiciona a última semana se não estiver vazia
    if semana_atual:
        semanas.append(semana_atual)

    return semanas


# ---------------------------------------------------------------
# Registro de fonte
# ---------------------------------------------------------------

def registrar_fonte_customizada(font_file: Path) -> str:
    font_file = Path(font_file)
    if not font_file.exists():
        raise FileNotFoundError(f"Arquivo de fonte não encontrado: {font_file}")
    if font_file.suffix.lower() not in (".ttf", ".otf"):
        raise ValueError("Formato de fonte não suportado.")
    nome_interno = "CustomFont"
    try:
        pdfmetrics.registerFont(TTFont(nome_interno, str(font_file)))
    except Exception as e:
        raise ValueError(f"Não foi possível carregar a fonte: {e}")
    return nome_interno


def configurar_fonte(c, layout: dict, font_name=None, font_size=None, text_color=None):
    fonte = font_name or layout.get("font", "Helvetica")
    tamanho = font_size or layout.get("font_size", 12)
    cor = text_color or layout.get("text_color", [0, 0, 0])
    if layout.get("font_file") and not font_name:
        fonte = registrar_fonte_customizada(Path(layout["font_file"]))
    c.setFont(fonte, tamanho)
    c.setFillColorRGB(cor[0], cor[1], cor[2])
    return fonte


# ---------------------------------------------------------------
# Overlay
# ---------------------------------------------------------------

def gerar_overlay_pdf(
    template_pdf: Path,
    ano: int,
    layout_config: dict,
    output_pdf: Path,
    feriados_opcionais: Optional[list[Path]] = None,
) -> None:
    dados_calendario = gerar_calendario(ano, feriados_opcionais=feriados_opcionais)
    template = PdfReader(str(template_pdf))

    unidade_iteracao = layout_config.get("unidade_iteracao", "mes")
    page_pattern = layout_config["page_pattern"]

    if unidade_iteracao == "mes":
        total_unidades = 12
        unidades = list(range(1, 13))
    else:
        total_unidades = len(dados_calendario)
        unidades = list(range(1, total_unidades + 1))

    # Alinhamento semanal (align_to_monday)
    # Quando True e unidade_iteracao == "dia", agrupa dias em semanas (segunda-domingo)
    # e usa semanas como unidade de paginação.
    align_to_monday = layout_config.get("align_to_monday", False)
    if align_to_monday and unidade_iteracao == "dia":
        # Agrupa dias em semanas começando na segunda-feira
        semanas = _agrupar_por_semana(dados_calendario)
        unidades = semanas
        total_unidades = len(semanas)
        unidade_iteracao = "semana"
    else:
        align_to_monday = False

    total_paginas = calcular_total_paginas(total_unidades, page_pattern)
    if len(template.pages) < total_paginas:
        raise ValueError(f"Template precisa de {total_paginas} páginas, mas tem {len(template.pages)}.")

    # Validar tamanho consistente das páginas do template
    primeira_pagina = template.pages[0]
    largura_ref = float(primeira_pagina.mediabox.width)
    altura_ref = float(primeira_pagina.mediabox.height)
    for i, page in enumerate(template.pages[:total_paginas]):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        if abs(w - largura_ref) > 1 or abs(h - altura_ref) > 1:
            raise ValueError(
                f"Página {i} do template tem tamanho diferente ({w:.0f}x{h:.0f} pts) "
                f"da página 0 ({largura_ref:.0f}x{altura_ref:.0f} pts). "
                "Todas as páginas devem ter o mesmo tamanho."
            )

    writer = PdfWriter()

    for pagina_idx in range(total_paginas):
        unidades_na_pagina = []
        for unidade_idx in range(total_unidades):
            p, _ = calcular_pagina_slot(unidade_idx, page_pattern)
            if p == pagina_idx:
                if unidade_iteracao == "mes":
                    unidades_na_pagina.append({"tipo": "mes", "valor": unidades[unidade_idx]})
                elif unidade_iteracao == "semana":
                    unidades_na_pagina.append({"tipo": "semana", "valor": unidades[unidade_idx]})
                else:
                    dia_info = dados_calendario[unidade_idx]
                    unidades_na_pagina.append({"tipo": "dia", "valor": dia_info})

        overlay_buffer = _criar_overlay_pagina(
            unidades_na_pagina, dados_calendario, layout_config, template.pages[pagina_idx]
        )
        overlay_reader = PdfReader(overlay_buffer)
        overlay_page = overlay_reader.pages[0]
        pagina_original = template.pages[pagina_idx]
        pagina_original.merge_page(overlay_page)
        writer.add_page(pagina_original)

    with open(output_pdf, "wb") as f:
        writer.write(f)


def _obter_slot(layout: dict, unidade_idx: int) -> dict:
    _, slot_idx = calcular_pagina_slot(unidade_idx, layout["page_pattern"])
    return layout["slots"][slot_idx]


def _criar_overlay_pagina(
    unidades_na_pagina: list[dict],
    dados_calendario: list[dict],
    layout: dict,
    pagina_template,
) -> BytesIO:
    largura = float(pagina_template.mediabox.width)
    altura = float(pagina_template.mediabox.height)
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(largura, altura))
    configurar_fonte(c, layout)

    for unidade in unidades_na_pagina:
        if unidade["tipo"] == "mes":
            mes = unidade["valor"]
            dias_do_mes = [d for d in dados_calendario if d["mes"] == mes]
            unidade_idx = mes - 1
        elif unidade["tipo"] == "semana":
            dias_do_mes = unidade["valor"]  # lista de 1-7 dias
            unidade_idx = dias_do_mes[0]["dia_do_ano"] - 1
        else:
            dia_info = unidade["valor"]
            dias_do_mes = [dia_info]
            unidade_idx = dia_info["dia_do_ano"] - 1

        slot = _obter_slot(layout, unidade_idx)
        _desenhar_unidade(c, dias_do_mes, layout, slot)

    c.save()
    buffer.seek(0)
    return buffer


def _desenhar_unidade(c: canvas.Canvas, dias_do_mes: list[dict], layout: dict, slot: dict) -> None:
    offset_x = slot.get("offset_x", 0)
    offset_y = slot.get("offset_y", 0)

    if "campos" in slot:
        if len(dias_do_mes) != 1:
            raise ValueError("Slots com 'campos' só suportam uma unidade por slot (um dia).")
        info = dias_do_mes[0]
        for campo in slot["campos"]:
            tipo = campo["tipo"]
            if tipo == "dia":
                valor = str(info["dia"])
            elif tipo == "dia_semana":
                valor = info["dia_semana"]
            elif tipo == "mes":
                valor = info["nome_mes"]
            elif tipo == "ano":
                valor = str(info["ano"])
            elif tipo == "feriado":
                valor = info.get("feriado") or ""
            else:
                raise ValueError(f"Tipo de campo desconhecido: {tipo}")
            x = offset_x + campo.get("x", 0)
            y = offset_y + campo.get("y", 0)
            configurar_fonte(c, layout,
                             font_name=campo.get("font"),
                             font_size=campo.get("font_size"),
                             text_color=campo.get("text_color"))
            c.drawCentredString(x, y, valor)
    else:
        grid = slot["grid"]
        font_size = layout.get("font_size", 12)
        week_start = layout.get("week_start", "sunday")

        # Para visualização semanal (align_to_monday), a grade tem 1 linha x 7 colunas
        # Os dias já vêm ordenados segunda a domingo
        if len(dias_do_mes) > 1 and len(grid) == 1 and len(grid[0]) == 7:
            # Modo semana: 1 linha, 7 colunas (segunda a domingo)
            for i, dia_info in enumerate(dias_do_mes):
                if i >= 7:
                    break
                celula = grid[0][i]
                x_abs = offset_x + celula["x"]
                y_abs = offset_y + celula["y"]
                x_draw, y_draw = calcular_ponto_desenho(x_abs, y_abs, font_size)
                c.drawCentredString(x_draw, y_draw, str(dia_info["dia"]))
        else:
            # Modo mensal tradicional
            primeiro_dia = dias_do_mes[0]
            primeira_coluna = calcular_coluna(primeiro_dia["dia_semana_indice"], week_start)
            for dia_info in dias_do_mes:
                coluna = calcular_coluna(dia_info["dia_semana_indice"], week_start)
                linha = calcular_linha(dia_info["dia"], primeira_coluna)
                if linha >= len(grid):
                    continue
                celula = grid[linha][coluna]
                x_abs = offset_x + celula["x"]
                y_abs = offset_y + celula["y"]
                x_draw, y_draw = calcular_ponto_desenho(x_abs, y_abs, font_size)
                c.drawCentredString(x_draw, y_draw, str(dia_info["dia"]))


def calcular_ponto_desenho(x_centro, y_centro, font_size):
    return (x_centro, y_centro - (font_size * 0.35))


# ---------------------------------------------------------------
# CLI
# ---------------------------------------------------------------

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Gerar calendário com overlay em PDF.")
    parser.add_argument("--ano", type=int, default=None, help="Ano desejado (padrão: próximo ano).")
    parser.add_argument("--template", type=Path, required=True, help="Caminho do template PDF")
    parser.add_argument("--layout", type=Path, default=CAMINHO_LAYOUT_PADRAO, help="Caminho do layout JSON")
    parser.add_argument("--output", type=Path, default=None, help="Caminho de saída")
    parser.add_argument("--feriados-opcionais", type=Path, nargs="*", default=[])
    args = parser.parse_args()

    ano = args.ano if args.ano is not None else ano_seguinte()
    if args.output is None:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        args.output = output_dir / f"agenda_{ano}.pdf"
    layout = carregar_layout(args.layout)
    gerar_overlay_pdf(
        template_pdf=args.template,
        ano=ano,
        layout_config=layout,
        output_pdf=args.output,
        feriados_opcionais=args.feriados_opcionais,
    )
    print(f"PDF gerado com sucesso: {args.output}")


if __name__ == "__main__":
    main()