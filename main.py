"""
Ponto de entrada principal do gerador de agendas/calendários personalizados.

Uso:
    python main.py --produto agenda --template templates/modelo_agenda.pdf
    python main.py --produto calendario --template templates/modelo_calendario.pdf

O ano é opcional; se omitido, usa automaticamente o próximo ano.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dates_engine import ano_seguinte
from pdf_overlay import carregar_layout, gerar_overlay_pdf

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------

LAYOUT_AGENDA = Path(__file__).resolve().parent / "config" / "layout_agenda_diaria.json"
LAYOUT_CALENDARIO = Path(__file__).resolve().parent / "config" / "layout_calendario_parede.json"


# ---------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gerar agenda ou calendário personalizado em PDF a partir de um template."
    )
    parser.add_argument(
        "--produto",
        choices=("agenda", "calendario"),
        default="agenda",
        help="Tipo de produto (padrão: agenda).",
    )
    parser.add_argument("--ano", type=int, default=None,
                        help="Ano desejado (padrão: próximo ano).")
    parser.add_argument("--template", type=Path, required=True,
                        help="Caminho do PDF de template.")
    parser.add_argument("--layout", type=Path, default=None,
                        help="Caminho do arquivo de layout JSON. Se omitido, usa o padrão do produto.")
    parser.add_argument("--output", type=Path, default=None,
                        help="Caminho do PDF de saída. Se omitido, gera output/<produto>_ANO.pdf.")
    parser.add_argument("--feriados-opcionais", type=Path, nargs="*", default=[],
                        help="Arquivos JSON de feriados estaduais/municipais opcionais.")

    args = parser.parse_args()

    # Define layout padrão conforme produto
    layout_padrao = LAYOUT_AGENDA if args.produto == "agenda" else LAYOUT_CALENDARIO
    layout_caminho = args.layout if args.layout is not None else layout_padrao

    # Verifica existência do layout
    if not layout_caminho.exists():
        print(f"Erro: arquivo de layout não encontrado: {layout_caminho}")
        print("Use --layout para indicar um arquivo existente ou verifique o padrão do produto.")
        raise SystemExit(1)

    # Determina ano
    ano = args.ano if args.ano is not None else ano_seguinte()

    # Define saída padrão
    output_pdf = args.output
    if output_pdf is None:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        sufixo = "agenda" if args.produto == "agenda" else "calendario"
        output_pdf = output_dir / f"{sufixo}_{ano}.pdf"

    # Carrega layout e gera overlay
    layout_config = carregar_layout(layout_caminho)
    gerar_overlay_pdf(
        template_pdf=args.template,
        ano=ano,
        layout_config=layout_config,
        output_pdf=output_pdf,
        feriados_opcionais=args.feriados_opcionais,
    )

    print(f"{args.produto.capitalize()} gerada com sucesso: {output_pdf}")


if __name__ == "__main__":
    main()