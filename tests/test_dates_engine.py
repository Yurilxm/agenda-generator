"""
Testes automatizados para o módulo dates_engine.
Execute com: pytest
"""

import json
import sys
from datetime import date
from pathlib import Path

import pytest
from dateutil.easter import easter

# Garante que o diretório raiz do projeto esteja no path para importar dates_engine.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dates_engine import (  # noqa: E402
    carregar_feriados_fixos,
    gerar_calendario,
)


# ---------------------------------------------------------------
# Testes de dia da semana e ano bissexto
# ---------------------------------------------------------------

def test_primeiro_de_janeiro_2027_eh_sexta_feira():
    dados = gerar_calendario(2027)
    dia_1 = next(d for d in dados if d["data"] == date(2027, 1, 1))
    assert dia_1["dia_semana"] == "sexta-feira"
    assert dia_1["dia_semana_indice"] == 4  # 4 = sexta no Python weekday()


def test_2028_eh_ano_bissexto():
    dados_2028 = gerar_calendario(2028)
    fevereiro_2028 = [d for d in dados_2028 if d["mes"] == 2]
    assert len(fevereiro_2028) == 29

    dados_2027 = gerar_calendario(2027)
    fevereiro_2027 = [d for d in dados_2027 if d["mes"] == 2]
    assert len(fevereiro_2027) == 28


# ---------------------------------------------------------------
# Testes de feriados móveis
# ---------------------------------------------------------------

def test_pascoa_carnaval_sexta_santa_corpus_christi_2027():
    dados = gerar_calendario(2027)

    # Calcula as datas esperadas usando a própria dateutil
    pascoa = easter(2027)
    carnaval = pascoa - __import__("datetime").timedelta(days=47)
    sexta_santa = pascoa - __import__("datetime").timedelta(days=2)
    corpus_christi = pascoa + __import__("datetime").timedelta(days=60)

    # Converte para o formato ISO e verifica se estão marcados corretamente
    def chave(data):
        return f"{data.month:02d}-{data.day:02d}"

    chaves_esperadas = {
        chave(carnaval): "Carnaval",
        chave(sexta_santa): "Sexta-feira Santa",
        chave(pascoa): "Páscoa",
        chave(corpus_christi): "Corpus Christi",
    }

    for data_iso, nome_esperado in chaves_esperadas.items():
        dia_info = next(
            d for d in dados if d["data_iso"].startswith(f"2027-{data_iso}")
        )
        assert dia_info["eh_feriado"] is True
        assert dia_info["feriado"] == nome_esperado


# ---------------------------------------------------------------
# Teste de feriados fixos
# ---------------------------------------------------------------

def test_feriado_fixo_7_setembro_independencia():
    dados = gerar_calendario(2027)
    dia_7_set = next(d for d in dados if d["data"] == date(2027, 9, 7))
    assert dia_7_set["eh_feriado"] is True
    assert dia_7_set["feriado"] == "Independência do Brasil"


# ---------------------------------------------------------------
# Teste de camada opcional de feriados
# ---------------------------------------------------------------

def test_camada_opcional_estadual(tmp_path: Path):
    # Cria um arquivo temporário com um feriado estadual fictício
    feriado_estadual = tmp_path / "feriados_estaduais.json"
    feriado_estadual.write_text(
        json.dumps({"10-20": "Feriado Estadual de Teste"}), encoding="utf-8"
    )

    dados = gerar_calendario(2027, feriados_opcionais=[feriado_estadual])
    dia_20_out = next(d for d in dados if d["data"] == date(2027, 10, 20))
    assert dia_20_out["eh_feriado"] is True
    assert dia_20_out["feriado"] == "Feriado Estadual de Teste"


# ---------------------------------------------------------------
# Teste de validação de datas inválidas no JSON
# ---------------------------------------------------------------

def test_validacao_data_invalida_31_fevereiro(tmp_path: Path):
    arquivo_invalido = tmp_path / "feriados_invalidos.json"
    arquivo_invalido.write_text(
        json.dumps({"02-31": "Data inválida"}), encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Data inválida"):
        carregar_feriados_fixos(arquivo_invalido)


# ---------------------------------------------------------------
# Teste de véspera de feriado (virada de ano)
# ---------------------------------------------------------------

def test_31_dezembro_eh_vespera_de_ano_novo():
    dados = gerar_calendario(2027)
    dia_31_dez = next(d for d in dados if d["data"] == date(2027, 12, 31))
    assert dia_31_dez["vespera_feriado"] is True


# ---------------------------------------------------------------
# Teste de dia útil
# ---------------------------------------------------------------

def test_dia_util():
    dados = gerar_calendario(2027)

    # 01/01/2027: feriado (sexta) => não é útil
    dia_1 = next(d for d in dados if d["data"] == date(2027, 1, 1))
    assert dia_1["dia_util"] is False

    # 02/01/2027: sábado => não é útil
    dia_2 = next(d for d in dados if d["data"] == date(2027, 1, 2))
    assert dia_2["dia_util"] is False

    # 04/01/2027: segunda-feira, não feriado => útil
    dia_4 = next(d for d in dados if d["data"] == date(2027, 1, 4))
    assert dia_4["dia_util"] is True