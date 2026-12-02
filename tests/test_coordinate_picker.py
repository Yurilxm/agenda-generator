"""Testes para as funções utilitárias da ferramenta de seleção de coordenadas."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import coordinate_picker as cp


def test_gerar_grid_interpolacao_basica():
    p1 = (0, 0)
    p2 = (60, 50)
    grid = cp.gerar_grid(p1, p2, rows=6, cols=7)
    assert len(grid) == 6
    assert len(grid[0]) == 7
    # Verifica espaçamento
    assert grid[0][1][0] == pytest.approx(10)  # x: 60 / 6 = 10
    assert grid[1][0][1] == pytest.approx(10)  # y: 50 / 5 = 10
    assert grid[-1][-1] == (60, 50)


def test_converter_ponto_para_pdf():
    pixel = (100, 200)
    x_pt, y_pt = cp.converter_ponto_para_pdf(pixel, page_width_pt=595, page_height_pt=842, scale=2.0)
    assert x_pt == pytest.approx(50)
    assert y_pt == pytest.approx(742)  # 842 - (200/2) = 742


def test_gerar_json_layout_grade():
    grid_pt = [
        [(10, 20), (30, 20)],
        [(10, 40), (30, 40)],
    ]
    layout = cp.gerar_json_layout_grade(grid_pt, week_start="monday", months_per_page=2)
    assert layout["week_start"] == "monday"
    assert layout["months_per_page"] == 2
    assert layout["unidade"] == "pt"
    assert len(layout["grid"]) == 2
    assert layout["grid"][0][0] == {"x": 10.0, "y": 20.0}
    assert layout["grid"][1][1] == {"x": 30.0, "y": 40.0}


def test_gerar_grid_local_e_offset_grade_global():
    # Simula cliques nos centros extremos de uma grade 7x6 numa imagem
    # scale=2, page_height_pt=842
    p1 = (100, 100)  # célula (0,0)
    p2 = (220, 300)  # célula (5,6)
    offset_x, offset_y, grid_local = cp.gerar_grid_local_e_offset(
        p1, p2, rows=6, cols=7, scale=2.0, page_height_pt=842
    )
    # Verifica dimensões da grade local
    assert len(grid_local) == 6
    assert len(grid_local[0]) == 7
    # Verifica que a primeira célula (linha 0, coluna 0) tem coordenadas
    # relativas ao slot: canto superior esquerdo do slot vira (x pequeno, y alto)
    # Não testaremos valores exatos, apenas sanidade.
    assert grid_local[0][0]["x"] > 0
    assert grid_local[0][0]["y"] > 0
    # Offset deve ser positivo
    assert offset_x > 0
    assert offset_y > 0


def test_gerar_json_layout_multi_grade():
    slots = [
        {"offset_x": 10, "offset_y": 20, "grid": [[{"x": 0, "y": 0} for _ in range(7)] for _ in range(6)]}
        for _ in range(2)
    ]
    layout = cp.gerar_json_layout_multi_grade(slots, week_start="monday", months_per_page=2)
    assert layout["months_per_page"] == 2
    assert layout["page_pattern"] == [2]
    assert len(layout["slots"]) == 2


def test_gerar_json_layout_campos():
    slots = [{"offset_x": 0, "offset_y": 0, "campos": [{"tipo": "dia", "x": 10, "y": 20}]}]
    layout = cp.gerar_json_layout_campos(slots, page_pattern=[1])
    assert layout["unidade_iteracao"] == "dia"
    assert layout["page_pattern"] == [1]
    assert "campos" in layout["slots"][0]