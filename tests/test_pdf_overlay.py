"""
Testes para as funções de mapeamento de grade, fonte e paginação do pdf_overlay.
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
    calcular_pagina_slot,
    calcular_total_paginas,
    calcular_ponto_desenho,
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
# Testes de cálculo de linha
# ---------------------------------------------------------------

@pytest.mark.parametrize("primeira_coluna", range(7))
def test_linha_primeira_semana_para_todas_as_colunas(primeira_coluna):
    assert calcular_linha(1, primeira_coluna) == 0
    ultimo_dia_primeira_semana = 7 - primeira_coluna
    assert calcular_linha(ultimo_dia_primeira_semana, primeira_coluna) == 0
    assert calcular_linha(ultimo_dia_primeira_semana + 1, primeira_coluna) == 1


# ---------------------------------------------------------------
# Testes de layout
# ---------------------------------------------------------------

def test_carregar_layout_valido(tmp_path: Path):
    layout_data = {
        "week_start": "sunday",
        "grid": [[{"x": 50, "y": 632} for _ in range(7)] for _ in range(6)],
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0],
    }
    layout_file = tmp_path / "layout.json"
    layout_file.write_text(json.dumps(layout_data), encoding="utf-8")

    layout = carregar_layout(layout_file)
    assert layout["week_start"] == "sunday"
    # Com a nova estrutura, o grid está dentro do slot implícito
    assert len(layout["slots"][0]["grid"]) == 6
    assert layout["months_per_page"] == 1


def test_carregar_layout_invalido_grade_curta(tmp_path: Path):
    layout_data = {
        "week_start": "sunday",
        "grid": [[{"x": 0, "y": 0} for _ in range(7)] for _ in range(3)],
    }
    layout_file = tmp_path / "layout_invalido.json"
    layout_file.write_text(json.dumps(layout_data), encoding="utf-8")

    with pytest.raises(ValueError):
        carregar_layout(layout_file)


def test_carregar_layout_com_multiplos_slots(tmp_path: Path):
    layout_data = {
        "week_start": "sunday",
        "months_per_page": 12,
        "unidade": "pt",
        "origem": "inferior_esquerda",
        "slots": [
            {
                "offset_x": 0,
                "offset_y": 0,
                "grid": [[{"x": 10, "y": 20} for _ in range(7)] for _ in range(6)],
            }
            for _ in range(12)
        ],
    }
    layout_file = tmp_path / "layout_calendario.json"
    layout_file.write_text(json.dumps(layout_data), encoding="utf-8")

    layout = carregar_layout(layout_file)
    assert layout["months_per_page"] == 12
    assert len(layout["slots"]) == 12


# ---------------------------------------------------------------
# Testes de fonte customizada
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


# ---------------------------------------------------------------
# Testes de paginação (Frente C) – com compatibilidade
# ---------------------------------------------------------------

def test_calcular_pagina_slot_agenda():
    assert calcular_pagina_slot(1, 1) == (0, 0)
    assert calcular_pagina_slot(12, 1) == (11, 0)


def test_calcular_pagina_slot_calendario_anual():
    assert calcular_pagina_slot(1, 12) == (0, 0)
    assert calcular_pagina_slot(12, 12) == (0, 11)


def test_calcular_pagina_slot_2_por_pagina():
    assert calcular_pagina_slot(1, 2) == (0, 0)
    assert calcular_pagina_slot(2, 2) == (0, 1)
    assert calcular_pagina_slot(3, 2) == (1, 0)
    assert calcular_pagina_slot(4, 2) == (1, 1)


def test_calcular_total_paginas():
    assert calcular_total_paginas(1) == 12
    assert calcular_total_paginas(12) == 1
    assert calcular_total_paginas(2) == 6


# ---------------------------------------------------------------
# Testes de centralização (Frente A)
# ---------------------------------------------------------------

def test_calcular_ponto_desenho_centraliza_verticalmente():
    x, y = calcular_ponto_desenho(100, 200, 12)
    assert x == 100
    assert y == pytest.approx(200 - 4.2)  # 12 * 0.35