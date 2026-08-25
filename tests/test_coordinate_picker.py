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


def test_gerar_json_layout():
    grid_pt = [
        [(10, 20), (30, 20)],
        [(10, 40), (30, 40)],
    ]
    layout = cp.gerar_json_layout(grid_pt, 595, 842, week_start="monday", months_per_page=2)
    assert layout["week_start"] == "monday"
    assert layout["months_per_page"] == 2
    assert layout["unidade"] == "pt"
    assert len(layout["grid"]) == 2
    assert layout["grid"][0][0] == {"x": 10.0, "y": 20.0}