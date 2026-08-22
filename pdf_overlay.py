"""
Módulo de overlay de calendário em PDF.

Responsabilidades:
- Abrir um template PDF (uma página por mês).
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
# Funções de carregamento e validação do layout
# ---------------------------------------------------------------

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
    """
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    # Validações básicas
    if "grid" not in dados or not isinstance(dados["grid"], list):
        raise ValueError("Layout inválido: 'grid' deve ser uma lista de linhas.")

    if len(dados["grid"]) < 6:
        raise ValueError("Layout inválido: a grade deve ter ao menos 6 linhas (semanas).")

    for i, linha in enumerate(dados["grid"]):
        if not isinstance(linha, list) or len(linha) < 7:
            raise ValueError(f"Linha {i} da grade deve ter 7 colunas.")

        for j, celula in enumerate(linha):
            if not isinstance(celula, dict) or "x" not in celula or "y" not in celula:
                raise ValueError(f"Célula ({i},{j}) deve conter 'x' e 'y' numéricos.")
            if not isinstance(celula["x"], (int, float)) or not isinstance(celula["y"], (int, float)):
                raise ValueError(f"Célula ({i},{j}) deve ter coordenadas numéricas.")

    if "week_start" not in dados or dados["week_start"] not in ("monday", "sunday"):
        raise ValueError("Layout inválido: 'week_start' deve ser 'monday' ou 'sunday'.")

    # --- Conversão de unidades e origem ---
    unidade = dados.get("unidade", "pt")
    origem = dados.get("origem", "inferior_esquerda")

    if unidade not in ("pt", "mm"):
        raise ValueError("Layout inválido: 'unidade' deve ser 'pt' ou 'mm'.")
    if origem not in ("inferior_esquerda", "superior_esquerda"):
        raise ValueError("Layout inválido: 'origem' deve ser 'inferior_esquerda' ou 'superior_esquerda'.")

    # Determina a altura da página em pontos caso precise converter origem superior
    altura_pagina_pt = None
    if origem == "superior_esquerda":
        if "altura_pagina_pt" in dados:
            altura_pagina_pt = float(dados["altura_pagina_pt"])
        elif "altura_pagina_mm" in dados:
            altura_pagina_pt = float(dados["altura_pagina_mm"]) * 2.83465
        else:
            altura_pagina_pt = 297 * 2.83465  # padrão A4

    fator_mm_para_pt = 2.83465

    for linha in dados["grid"]:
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

    return dados


def _week_start_index(week_start: str) -> int:
    """
    Converte o texto de configuração para o índice do dia da semana no Python.

    No Python, weekday():
        0 = segunda-feira
        6 = domingo

    Se a semana começa na segunda, o índice de início é 0.
    Se começa no domingo, o índice de início é 6.
    """
    return 0 if week_start == "monday" else 6


def calcular_coluna(dia_semana_indice: int, week_start: str) -> int:
    """
    Calcula a coluna (0 a 6) na grade a partir do índice do dia da semana (0=seg, 6=dom)
    e da configuração de início da semana.

    Exemplos:
        week_start = "monday":
            segunda -> coluna 0, terça -> 1, ..., domingo -> 6
        week_start = "sunday":
            domingo -> coluna 0, segunda -> 1, ..., sábado -> 6
    """
    start = _week_start_index(week_start)
    return (dia_semana_indice - start) % 7


def calcular_linha(dia_do_mes: int, primeira_coluna: int) -> int:
    """
    Calcula a linha da semana (0 a 5) na grade para um dia do mês,
    dado a coluna do primeiro dia do mês.

    Fórmula: (dia + primeira_coluna - 1) // 7
    Exemplo: se o primeiro dia cai na coluna 2 (0-based), dia 1 -> linha 0,
    dia 7 -> linha 1, dia 8 -> linha 1, etc.
    """
    return (dia_do_mes + primeira_coluna - 1) // 7


# ---------------------------------------------------------------
# Funções de configuração de fonte
# ---------------------------------------------------------------

def registrar_fonte_customizada(font_file: Path) -> str:
    """
    Registra uma fonte TrueType/OpenType a partir de um caminho .ttf/.otf.

    Retorna o nome interno da fonte para uso com canvas.setFont().
    Levanta FileNotFoundError se o arquivo não existir.
    Levanta ValueError se o formato não for suportado.
    """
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
    """
    Configura a fonte no canvas do reportlab.

    Retorna o nome da fonte efetivamente usada.
    """
    fonte = layout.get("font", "Helvetica")
    font_file = layout.get("font_file")

    if font_file:
        # Registra a fonte customizada e usa seu nome interno
        fonte = registrar_fonte_customizada(Path(font_file))

    c.setFont(fonte, layout.get("font_size", 12))
    return fonte


# ---------------------------------------------------------------
# Função principal de overlay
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
        template_pdf: caminho do PDF de template (uma página por mês, mínimo 12 páginas).
        ano: ano para o qual gerar o calendário.
        layout_config: dicionário com a configuração de layout.
        output_pdf: caminho onde salvar o PDF final.
        feriados_opcionais: lista opcional de arquivos JSON de feriados estaduais/municipais.
    """
    dados_calendario = gerar_calendario(
        ano,
        feriados_opcionais=feriados_opcionais,
    )

    template = PdfReader(str(template_pdf))
    total_paginas_template = len(template.pages)
    if total_paginas_template < 12:
        raise ValueError(
            f"O template deve ter pelo menos 12 páginas (uma por mês). "
            f"Encontrado: {total_paginas_template}"
        )

    writer = PdfWriter()

    for mes in range(1, 13):
        dias_do_mes = [d for d in dados_calendario if d["mes"] == mes]

        overlay_buffer = _criar_overlay_mes(
            dias_do_mes,
            layout_config,
            template.pages[mes - 1],
        )

        overlay_reader = PdfReader(overlay_buffer)
        overlay_page = overlay_reader.pages[0]

        pagina_original = template.pages[mes - 1]
        pagina_original.merge_page(overlay_page)
        writer.add_page(pagina_original)

    with open(output_pdf, "wb") as arquivo_saida:
        writer.write(arquivo_saida)


def _criar_overlay_mes(
    dias_do_mes: list[dict],
    layout: dict,
    pagina_template,
) -> BytesIO:
    """
    Cria um PDF de overlay para um mês específico, contendo os números dos dias.
    Retorna um BytesIO com o conteúdo do PDF de overlay.
    """
    largura = float(pagina_template.mediabox.width)
    altura = float(pagina_template.mediabox.height)

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=(largura, altura))

    # Configura fonte (padrão ou customizada)
    configurar_fonte(c, layout)

    # Define cor
    cor_texto = layout.get("text_color", [0, 0, 0])
    c.setFillColorRGB(cor_texto[0], cor_texto[1], cor_texto[2])

    primeiro_dia = dias_do_mes[0]
    primeira_coluna = calcular_coluna(
        primeiro_dia["dia_semana_indice"], layout["week_start"]
    )

    grid = layout["grid"]
    for dia_info in dias_do_mes:
        coluna = calcular_coluna(dia_info["dia_semana_indice"], layout["week_start"])
        linha = calcular_linha(dia_info["dia"], primeira_coluna)

        if linha >= len(grid):
            continue

        celula = grid[linha][coluna]
        x = celula["x"]
        y = celula["y"]

        numero = str(dia_info["dia"])
        # Usa drawCentredString para centralizar o texto no ponto (x, y)
        c.drawCentredString(x, y, numero)

    c.save()
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------
# CLI (opcional, mas mantida para uso direto)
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