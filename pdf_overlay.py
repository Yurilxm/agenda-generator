"""
Módulo de overlay de calendário em PDF.

Responsabilidades:
- Abrir um template PDF (uma página por mês ou múltiplos meses por página).
- Ler um layout configurável (JSON) com as posições x/y de cada célula da grade.
- Para cada dia do ano, calcular a página (mês) e a posição na grade (linha/coluna)
  usando o dia_semana_indice e o cálculo de linha da semana.
- Desenhar os números dos dias em cima do template usando reportlab.
- Salvar o PDF final com as páginas originais + overlay.

O layout pode ser definido em:
- Pontos PDF (origem inferior esquerda) — padrão.
- Milímetros com origem superior esquerda (comum no Canva/Illustrator) — basta adicionar
  os campos "unidade": "mm", "origem": "superior_esquerda" e "altura_pagina_mm".
A conversão para o sistema do PDF é feita automaticamente.

Suporte a fonte customizada:
- No layout, o campo opcional "font_file" pode conter o caminho de um arquivo .ttf/.otf.
- Se presente, a fonte é registrada com o nome "CustomFont" e usada para os números.
- Se ausente, utiliza a fonte padrão Helvetica.

IMPORTANTE (posicionamento):
As coordenadas fornecidas no layout devem apontar para o CENTRO de cada célula.
O texto será desenhado com drawCentredString, garantindo centralização horizontal e vertical.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Optional
from io import BytesIO

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from dates_engine import gerar_calendario, ano_seguinte

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------

CAMINHO_LAYOUT_PADRAO = (
    Path(__file__).resolve().parent / "config" / "layout_agenda_diaria.json"
)


# ---------------------------------------------------------------
# Funções auxiliares de layout
# ---------------------------------------------------------------

def _validar_grid(grid: list, contexto: str = "grid") -> None:
    """Valida se `grid` é uma lista 6x7 com células {x, y} numéricos."""
    if not isinstance(grid, list) or len(grid) < 6:
        raise ValueError(f"Layout inválido: {contexto} deve ter ao menos 6 linhas (semanas).")
    for i, linha in enumerate(grid):
        if not isinstance(linha, list) or len(linha) < 7:
            raise ValueError(f"Layout inválido: linha {i} do {contexto} deve ter 7 colunas.")
        for j, celula in enumerate(linha):
            if not isinstance(celula, dict) or "x" not in celula or "y" not in celula:
                raise ValueError(f"Layout inválido: célula ({i},{j}) do {contexto} deve conter 'x' e 'y'.")
            if not isinstance(celula["x"], (int, float)) or not isinstance(celula["y"], (int, float)):
                raise ValueError(f"Layout inválido: célula ({i},{j}) do {contexto} deve ter coordenadas numéricas.")


def _converter_grid(grid: list, unidade: str, fator_mm_para_pt: float,
                    origem: str, altura_pagina_pt: float) -> None:
    """Converte as coordenadas de todas as células de um grid."""
    for linha in grid:
        for celula in linha:
            x = float(celula["x"])
            y = float(celula["y"])

            if unidade == "mm":
                x *= fator_mm_para_pt
                y *= fator_mm_para_pt

            if origem == "superior_esquerda":
                y = altura_pagina_pt - y

            celula["x"] = x
            celula["y"] = y


def _converter_offset(offset: dict, unidade: str, fator_mm_para_pt: float) -> dict:
    """Converte offsets de unidades (mm -> pt). A origem não se aplica a offsets."""
    offset = dict(offset)
    if unidade == "mm":
        offset["offset_x"] = float(offset["offset_x"]) * fator_mm_para_pt
        offset["offset_y"] = float(offset["offset_y"]) * fator_mm_para_pt
    else:
        offset["offset_x"] = float(offset["offset_x"])
        offset["offset_y"] = float(offset["offset_y"])
    return offset


def carregar_layout(caminho: Path = CAMINHO_LAYOUT_PADRAO) -> dict:
    """
    Carrega, valida e converte as coordenadas do layout.

    O layout pode ser informado em:
    - Pontos PDF (padrão), sem campos adicionais.
    - Milímetros com origem no canto superior esquerdo (comum em ferramentas de design),
      bastando adicionar:
        "unidade": "mm",
        "origem": "superior_esquerda",
        "altura_pagina_mm": 297   (altura da página em mm)
    A conversão para pontos PDF (origem inferior esquerda) é feita automaticamente.

    As coordenadas devem indicar o CENTRO de cada célula.

    Para layouts com múltiplos meses por página, o campo `months_per_page` define quantos
    meses cabem em cada página. Se > 1, é obrigatório fornecer `slots`, uma lista com
    exatamente `months_per_page` itens. Cada slot contém `offset_x`, `offset_y` e,
    opcionalmente, seu próprio `grid`. Caso o slot não tenha `grid`, usa-se o `grid` global.
    """
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    # Valida months_per_page
    months_per_page = dados.get("months_per_page", 1)
    if not isinstance(months_per_page, int) or months_per_page <= 0:
        raise ValueError("Layout inválido: 'months_per_page' deve ser um inteiro positivo.")
    dados["months_per_page"] = months_per_page

    # Valida week_start
    if "week_start" not in dados or dados["week_start"] not in ("monday", "sunday"):
        raise ValueError("Layout inválido: 'week_start' deve ser 'monday' ou 'sunday'.")

    # Conversão de unidades/origem
    unidade = dados.get("unidade", "pt")
    origem = dados.get("origem", "inferior_esquerda")
    if unidade not in ("pt", "mm"):
        raise ValueError("Layout inválido: 'unidade' deve ser 'pt' ou 'mm'.")
    if origem not in ("inferior_esquerda", "superior_esquerda"):
        raise ValueError("Layout inválido: 'origem' deve ser 'inferior_esquerda' ou 'superior_esquerda'.")

    altura_pagina_pt = None
    if origem == "superior_esquerda":
        if "altura_pagina_pt" in dados:
            altura_pagina_pt = float(dados["altura_pagina_pt"])
        elif "altura_pagina_mm" in dados:
            altura_pagina_pt = float(dados["altura_pagina_mm"]) * 2.83465
        else:
            altura_pagina_pt = 297 * 2.83465  # A4

    fator_mm_para_pt = 2.83465

    # Converte grid global se existir (compatível com months_per_page == 1)
    if "grid" in dados:
        _validar_grid(dados["grid"], contexto="grid")
        _converter_grid(dados["grid"], unidade, fator_mm_para_pt, origem, altura_pagina_pt)
    else:
        # Se não houver grid global, ainda pode ser usado apenas por slots
        pass

    # Se houver meses múltiplos, valida e converte slots
    if months_per_page > 1:
        slots = dados.get("slots")
        if not isinstance(slots, list) or len(slots) != months_per_page:
            raise ValueError(
                f"Layout inválido: com months_per_page={months_per_page}, "
                f"é necessário fornecer 'slots' com exatamente {months_per_page} itens."
            )
        for i, slot in enumerate(slots):
            if not isinstance(slot, dict):
                raise ValueError(f"Layout inválido: slot {i} deve ser um dicionário.")
            if "offset_x" not in slot or "offset_y" not in slot:
                raise ValueError(f"Layout inválido: slot {i} deve ter 'offset_x' e 'offset_y'.")
            # Converte offsets
            slot = _converter_offset(slot, unidade, fator_mm_para_pt)
            # Valida e converte grid do slot, se existir
            if "grid" in slot:
                _validar_grid(slot["grid"], contexto=f"slot {i} grid")
                _converter_grid(slot["grid"], unidade, fator_mm_para_pt, origem, altura_pagina_pt)
            slots[i] = slot

    return dados


# ---------------------------------------------------------------
# Funções de cálculo de grade
# ---------------------------------------------------------------

def _week_start_index(week_start: str) -> int:
    """Converte o texto de configuração para o índice do dia da semana no Python."""
    return 0 if week_start == "monday" else 6


def calcular_coluna(dia_semana_indice: int, week_start: str) -> int:
    """Calcula a coluna (0 a 6) na grade para o dia da semana."""
    start = _week_start_index(week_start)
    return (dia_semana_indice - start) % 7


def calcular_linha(dia_do_mes: int, primeira_coluna: int) -> int:
    """Calcula a linha da semana (0 a 5) na grade."""
    return (dia_do_mes + primeira_coluna - 1) // 7


# ---------------------------------------------------------------
# Funções de fonte
# ---------------------------------------------------------------

def registrar_fonte_customizada(font_file: Path) -> str:
    """Registra uma fonte TrueType/OpenType."""
    font_file = Path(font_file)
    if not font_file.exists():
        raise FileNotFoundError(f"Arquivo de fonte não encontrado: {font_file}")
    if font_file.suffix.lower() not in (".ttf", ".otf"):
        raise ValueError(f"Formato de fonte não suportado: {font_file.suffix}. Use .ttf ou .otf.")

    nome_interno = "CustomFont"
    try:
        pdfmetrics.registerFont(TTFont(nome_interno, str(font_file)))
    except Exception as erro:
        raise ValueError(f"Não foi possível carregar a fonte: {erro}") from erro
    return nome_interno


def configurar_fonte(c, layout: dict) -> str:
    """Configura a fonte no canvas e retorna o nome usado."""
    fonte = layout.get("font", "Helvetica")
    font_file = layout.get("font_file")
    if font_file:
        fonte = registrar_fonte_customizada(Path(font_file))
    c.setFont(fonte, layout.get("font_size", 12))
    return fonte


# ---------------------------------------------------------------
# Função pura para centralização vertical
# ---------------------------------------------------------------

def calcular_ponto_desenho(x_centro: float, y_centro: float, font_size: float) -> tuple[float, float]:
    """
    Retorna o ponto de referência para drawCentredString centralizar verticalmente.

    O `drawCentredString` centraliza horizontalmente a partir do x fornecido,
    mas usa a linha de base do texto como referência vertical. Para centralizar
    verticalmente na célula, deslocamos o y para cima (subtraímos) por uma fração
    do tamanho da fonte. O fator 0.35 é uma boa aproximação para fontes comuns.
    """
    return (x_centro, y_centro - (font_size * 0.35))


# ---------------------------------------------------------------
# Funções de paginação
# ---------------------------------------------------------------

def calcular_pagina_slot(mes: int, months_per_page: int) -> tuple[int, int]:
    """Calcula (índice da página, índice do slot) para um mês (1-12)."""
    pagina = (mes - 1) // months_per_page
    slot = (mes - 1) % months_per_page
    return (pagina, slot)


def calcular_total_paginas(months_per_page: int) -> int:
    """Retorna o total de páginas necessárias para 12 meses."""
    return math.ceil(12 / months_per_page)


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
    """
    Gera o PDF final com os números dos dias sobrepostos ao template.

    Parâmetros:
        template_pdf: caminho do PDF de template.
        ano: ano para o qual gerar o calendário.
        layout_config: dicionário com a configuração de layout.
        output_pdf: caminho onde salvar o PDF final.
        feriados_opcionais: lista opcional de arquivos JSON de feriados adicionais.
    """
    dados_calendario = gerar_calendario(ano, feriados_opcionais=feriados_opcionais)
    template = PdfReader(str(template_pdf))

    months_per_page = layout_config.get("months_per_page", 1)
    total_paginas_necessarias = calcular_total_paginas(months_per_page)

    if len(template.pages) < total_paginas_necessarias:
        raise ValueError(
            f"O template deve ter pelo menos {total_paginas_necessarias} página(s). "
            f"Encontrado: {len(template.pages)}"
        )

    writer = PdfWriter()

    for pagina_idx in range(total_paginas_necessarias):
        meses_na_pagina = [
            mes for mes in range(1, 13)
            if calcular_pagina_slot(mes, months_per_page)[0] == pagina_idx
        ]

        overlay_buffer = _criar_overlay_pagina(
            meses_na_pagina,
            dados_calendario,
            layout_config,
            template.pages[pagina_idx],
        )

        overlay_reader = PdfReader(overlay_buffer)
        overlay_page = overlay_reader.pages[0]
        pagina_original = template.pages[pagina_idx]
        pagina_original.merge_page(overlay_page)
        writer.add_page(pagina_original)

    with open(output_pdf, "wb") as arquivo_saida:
        writer.write(arquivo_saida)


def _obter_slot(layout: dict, mes: int) -> dict:
    """Retorna o slot correspondente ao mês, ou dict vazio se months_per_page=1."""
    months_per_page = layout.get("months_per_page", 1)
    if months_per_page == 1:
        return {}
    slots = layout["slots"]
    _, slot_idx = calcular_pagina_slot(mes, months_per_page)
    return slots[slot_idx]


def _criar_overlay_pagina(
    meses_na_pagina: list[int],
    dados_calendario: list[dict],
    layout: dict,
    pagina_template,
) -> BytesIO:
    """Cria um overlay para uma página contendo todos os meses daquela página."""
    largura = float(pagina_template.mediabox.width)
    altura = float(pagina_template.mediabox.height)

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(largura, altura))
    configurar_fonte(c, layout)

    cor_texto = layout.get("text_color", [0, 0, 0])
    c.setFillColorRGB(cor_texto[0], cor_texto[1], cor_texto[2])

    for mes in meses_na_pagina:
        dias_do_mes = [d for d in dados_calendario if d["mes"] == mes]
        slot = _obter_slot(layout, mes)
        _desenhar_mes_no_canvas(c, dias_do_mes, layout, slot)

    c.save()
    buffer.seek(0)
    return buffer


def _desenhar_mes_no_canvas(c, dias_do_mes: list[dict], layout: dict, slot: dict) -> None:
    """Desenha os números de um mês em um canvas já configurado."""
    # Grid a ser usado
    grid = slot.get("grid") if "grid" in slot else layout.get("grid")
    if grid is None:
        raise ValueError("Layout inválido: não foi possível encontrar um grid para desenhar o mês.")

    offset_x = slot.get("offset_x", 0)
    offset_y = slot.get("offset_y", 0)
    font_size = layout.get("font_size", 12)

    primeiro_dia = dias_do_mes[0]
    primeira_coluna = calcular_coluna(primeiro_dia["dia_semana_indice"], layout["week_start"])

    for dia_info in dias_do_mes:
        coluna = calcular_coluna(dia_info["dia_semana_indice"], layout["week_start"])
        linha = calcular_linha(dia_info["dia"], primeira_coluna)

        if linha >= len(grid):
            continue

        celula = grid[linha][coluna]
        x_abs = offset_x + celula["x"]
        y_abs = offset_y + celula["y"]

        x_draw, y_draw = calcular_ponto_desenho(x_abs, y_abs, font_size)
        c.drawCentredString(x_draw, y_draw, str(dia_info["dia"]))


# ---------------------------------------------------------------
# CLI
# ---------------------------------------------------------------

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Gerar calendário com overlay em PDF.")
    parser.add_argument("--ano", type=int, default=None,
                        help="Ano desejado (padrão: próximo ano).")
    parser.add_argument("--template", type=Path, required=True,
                        help="Caminho do template PDF")
    parser.add_argument("--layout", type=Path, default=CAMINHO_LAYOUT_PADRAO,
                        help="Caminho do arquivo de layout JSON")
    parser.add_argument("--output", type=Path, default=None,
                        help="Caminho de saída (padrão: output/agenda_ANO.pdf)")
    parser.add_argument("--feriados-opcionais", type=Path, nargs="*", default=[],
                        help="Arquivos JSON de feriados estaduais/municipais opcionais")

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