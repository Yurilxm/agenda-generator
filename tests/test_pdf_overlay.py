"""
Testes para as funções de mapeamento de grade e fonte do pdf_overlay.
"""

import sys
import json
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pdf_overlay import (
    calcular_coluna,
    calcular_linha,
    carregar_layout,
    registrar_fonte_customizada,
)


# ---------------------------------------------------------------
# Testes de cálculo de coluna
# ---------------------------------------------------------------

@pytest.mark.parametrize(
    "dia_semana_indice, esperado_monday, esperado_sunday",
    [
        (0, 0, 1),  # segunda
        (1, 1, 2),  # terça
        (2, 2, 3),  # quarta
        (3, 3, 4),  # quinta
        (4, 4, 5),  # sexta
        (5, 5, 6),  # sábado
        (6, 6, 0),  # domingo
    ],
)
def test_coluna_monday(dia_semana_indice, esperado_monday, esperado_sunday):
    assert calcular_coluna(dia_semana_indice, "monday") == esperado_monday
    assert calcular_coluna(dia_semana_indice, "sunday") == esperado_sunday


# ---------------------------------------------------------------
# Testes de cálculo de linha (variando o dia de início do mês)
# ---------------------------------------------------------------

@pytest.mark.parametrize("primeira_coluna", range(7))
def test_linha_primeira_semana_para_todas_as_colunas(primeira_coluna):
    # O dia 1 sempre fica na linha 0
    assert calcular_linha(1, primeira_coluna) == 0
    # Dia (7 - primeira_coluna) é o último dia da primeira semana
    ultimo_dia_primeira_semana = 7 - primeira_coluna
    assert calcular_linha(ultimo_dia_primeira_semana, primeira_coluna) == 0
    # Dia seguinte inicia a segunda semana
    assert calcular_linha(ultimo_dia_primeira_semana + 1, primeira_coluna) == 1


# ---------------------------------------------------------------
# Teste de carregamento de layout com conversão de unidades
# ---------------------------------------------------------------

def test_carregar_layout_valido(tmp_path: Path):
    layout_data = {
        "week_start": "sunday",
        "grid": [
            [{"x": 50, "y": 632} for _ in range(7)] for _ in range(6)
        ],
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0]
    }
    layout_file = tmp_path / "layout.json"
    layout_file.write_text(json.dumps(layout_data), encoding="utf-8")

    layout = carregar_layout(layout_file)
    assert layout["week_start"] == "sunday"
    assert len(layout["grid"]) == 6


def test_carregar_layout_invalido_grade_curta(tmp_path: Path):
    layout_data = {
        "week_start": "sunday",
        "grid": [[{"x": 0, "y": 0} for _ in range(7)] for _ in range(3)],
    }
    layout_file = tmp_path / "layout_invalido.json"
    layout_file.write_text(json.dumps(layout_data), encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_layout(layout_file)


# ---------------------------------------------------------------
# Testes para fonte customizada
# ---------------------------------------------------------------

def test_registrar_fonte_customizada_arquivo_inexistente(tmp_path: Path):
    fonte_inexistente = tmp_path / "inexistente.ttf"
    with pytest.raises(FileNotFoundError):
        registrar_fonte_customizada(fonte_inexistente)


def test_registrar_fonte_customizada_formato_invalido(tmp_path: Path):
    fonte_invalida = tmp_path / "fonte.txt"
    fonte_invalida.write_text("não é uma fonte", encoding="utf-8")
    with pytest.raises(ValueError, match="Formato de fonte não suportado"):
        registrar_fonte_customizada(fonte_invalida)


@mock.patch("pdf_overlay.pdfmetrics.registerFont")
@mock.patch("pdf_overlay.TTFont")
def test_registrar_fonte_customizada_sucesso(mock_ttf, mock_register, tmp_path: Path):
    fonte_valida = tmp_path / "fonte.ttf"
    fonte_valida.write_bytes(b"dummy font bytes")
    nome = registrar_fonte_customizada(fonte_valida)
    assert nome == "CustomFont"
    mock_ttf.assert_called_once_with("CustomFont", str(fonte_valida))
    mock_register.assert_called_once()