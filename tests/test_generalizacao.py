import pytest
from pdf_overlay import (
    calcular_pagina_slot,
    calcular_total_paginas,
    carregar_layout,
)
from pathlib import Path
import json


def test_calcular_pagina_slot_padrao_simples():
    assert calcular_pagina_slot(0, [1]) == (0, 0)
    assert calcular_pagina_slot(1, [1]) == (1, 0)
    assert calcular_pagina_slot(11, [1]) == (11, 0)


def test_calcular_pagina_slot_12_por_pagina():
    for i in range(12):
        assert calcular_pagina_slot(i, [12]) == (0, i)


def test_calcular_pagina_slot_padrao_irregular():
    pattern = [2, 2, 1, 2]
    # Sequência: página0: 0,1; página1: 2,3; página2: 4; página3: 5,6; página4: 7,8...
    assert calcular_pagina_slot(0, pattern) == (0, 0)
    assert calcular_pagina_slot(1, pattern) == (0, 1)
    assert calcular_pagina_slot(2, pattern) == (1, 0)
    assert calcular_pagina_slot(3, pattern) == (1, 1)
    assert calcular_pagina_slot(4, pattern) == (2, 0)
    assert calcular_pagina_slot(5, pattern) == (3, 0)
    assert calcular_pagina_slot(6, pattern) == (3, 1)


def test_calcular_total_paginas():
    assert calcular_total_paginas(12, [1]) == 12
    assert calcular_total_paginas(12, [12]) == 1
    # Para 12 unidades e padrão [2,2,1,2], soma=7; 1 ciclo completo (7 unid, 4 páginas) + 5 restantes (padrão [2,2,1] = 3 páginas) => 7 páginas
    assert calcular_total_paginas(12, [2, 2, 1, 2]) == 7


def test_carregar_layout_com_campos(tmp_path):
    layout_data = {
        "unidade_iteracao": "dia",
        "page_pattern": [1],
        "slots": [
            {
                "offset_x": 0,
                "offset_y": 0,
                "campos": [
                    {"tipo": "dia", "x": 50, "y": 60, "font_size": 20}
                ]
            }
        ],
        "font": "Helvetica",
        "font_size": 12,
        "text_color": [0, 0, 0]
    }
    f = tmp_path / "layout_diario.json"
    f.write_text(json.dumps(layout_data), encoding="utf-8")
    layout = carregar_layout(f)
    assert layout["unidade_iteracao"] == "dia"
    assert layout["page_pattern"] == [1]
    assert "campos" in layout["slots"][0]


def test_conversao_mm_origem_superior_slots(tmp_path):
    layout_data = {
        "unidade_iteracao": "mes",
        "page_pattern": [1],
        "unidade_coordenadas": "mm",
        "origem": "superior_esquerda",
        "altura_pagina_mm": 297,
        "slots": [
            {
                "offset_x": 10,
                "offset_y": 20,
                "grid": [
                    [{"x": 5, "y": 15} for _ in range(7)] for _ in range(6)
                ]
            }
        ]
    }
    f = tmp_path / "layout_mm_superior.json"
    f.write_text(json.dumps(layout_data), encoding="utf-8")
    layout = carregar_layout(f)

    slot = layout["slots"][0]
    # offset_x convertido: 10mm -> 28.3465pt
    assert abs(slot["offset_x"] - 28.3465) < 0.001
    # offset_y invertido: altura 297mm -> 841.89pt; y=20mm -> 56.693pt; invertido = 841.89 - 56.693 = 785.197
    assert abs(slot["offset_y"] - 785.197) < 0.01

    # grid é local, não invertido: x=5mm -> 14.173pt, y=15mm -> 42.519pt
    celula = slot["grid"][0][0]
    assert abs(celula["x"] - 14.173) < 0.01
    assert abs(celula["y"] - 42.519) < 0.01


def test_carregar_layout_dia_com_grid_levanta_erro(tmp_path):
    layout_data = {
        "unidade_iteracao": "dia",
        "page_pattern": [1],
        "slots": [
            {
                "offset_x": 0,
                "offset_y": 0,
                "grid": [[{"x": 10, "y": 20} for _ in range(7)] for _ in range(6)]
            }
        ]
    }
    f = tmp_path / "layout_invalido_dia_grid.json"
    f.write_text(json.dumps(layout_data), encoding="utf-8")
    with pytest.raises(ValueError, match="não são suportados"):
        carregar_layout(f)