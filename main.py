"""
Ponto de entrada principal do gerador de agendas personalizadas.

Uso:
    python main.py --template templates/modelo.pdf

Isso gerará automaticamente a agenda do próximo ano.
Para especificar um ano manualmente:
    python main.py --ano 2028 --template templates/modelo.pdf

Argumentos adicionais:
    --layout config/layout_agenda_diaria.json
    --output output/agenda_ANO.pdf
    --feriados-opcionais config/feriados_estaduais.json config/feriados_municipais.json
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dates_engine import ano_seguinte
from pdf_overlay import carregar_layout, gerar_overlay_pdf

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------

CAMINHO_LAYOUT_PADRAO = (
    Path(__file__).resolve().parent / "config" / "layout_agenda_diaria.json"
)

# ---------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gerar agenda personalizada em PDF a partir de um template."
    )
    parser.add_argument(
        "--ano",
        type=int,
        default=None,
        help="Ano para o qual gerar a agenda (padrão: próximo ano, ex.: 2027 em 2026).",
    )
    parser.add_argument(
        "--template",
        type=Path,
        required=True,
        help="Caminho do PDF de template (mínimo 12 páginas).",
    )
    parser.add_argument(
        "--layout",
        type=Path,
        default=CAMINHO_LAYOUT_PADRAO,
        help="Caminho do arquivo de layout JSON (padrão: config/layout_agenda_diaria.json).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Caminho do PDF de saída (padrão: output/agenda_ANO.pdf).",
    )
    parser.add_argument(
        "--feriados-opcionais",
        type=Path,
        nargs="*",
        default=[],
        help="Arquivos JSON de feriados estaduais/municipais opcionais.",
    )

    args = parser.parse_args()

    # Determina o ano: usa o próximo ano se não for informado
    ano = args.ano if args.ano is not None else ano_seguinte()

    # Define o caminho de saída padrão
    output_pdf = args.output
    if output_pdf is None:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        output_pdf = output_dir / f"agenda_{ano}.pdf"

    # Carrega o layout do template
    try:
        layout_config = carregar_layout(args.layout)
    except FileNotFoundError:
        print(f"Erro: arquivo de layout não encontrado: {args.layout}")
        raise

    # Gera o PDF com overlay
    gerar_overlay_pdf(
        template_pdf=args.template,
        ano=ano,
        layout_config=layout_config,
        output_pdf=output_pdf,
        feriados_opcionais=args.feriados_opcionais,
    )

    print(f"Agenda gerada com sucesso: {output_pdf}")


if __name__ == "__main__":
    main()