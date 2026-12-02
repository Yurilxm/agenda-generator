"""
Módulo de cálculo de calendário.

Responsabilidades:
- Carregar feriados fixos nacionais de config/feriados.json.
- Aceitar camadas opcionais de feriados estaduais/municipais.
- Calcular feriados móveis (Páscoa, Carnaval, Sexta-feira Santa, Corpus Christi).
- Gerar uma lista com todos os dias do ano contendo:
  data, dia da semana, mês, se é feriado e qual, se é véspera de feriado
  e se é dia útil.
"""

from __future__ import annotations

import calendar
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

from dateutil.easter import easter

# ---------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------

DIAS_SEMANA = [
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
]

MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]

# Caminho padrão do arquivo de feriados nacionais.
CAMINHO_FERIADOS_PADRAO = (
    Path(__file__).resolve().parent / "config" / "feriados.json"
)


# ---------------------------------------------------------------
# Função auxiliar
# ---------------------------------------------------------------

def ano_seguinte(ano_atual: Optional[int] = None) -> int:
    """
    Retorna o próximo ano (ano corrente + 1).

    Se `ano_atual` não for informado, usa o ano atual do sistema.
    Exemplo: em 2026 retorna 2027; em 2027 retorna 2028.
    """
    if ano_atual is None:
        ano_atual = date.today().year
    return ano_atual + 1


# ---------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------

def _formatar_chave(dia: int, mes: int) -> str:
    """
    Formata dia e mês como chave no padrão MM-DD.

    Exemplo: _formatar_chave(7, 9) -> "09-07"
    """
    return f"{mes:02d}-{dia:02d}"


def _validar_feriados(dados: dict) -> dict:
    """
    Valida a estrutura e as datas de um dicionário de feriados.

    Regras:
    - Deve ser um dicionário.
    - Chaves no formato "MM-DD" (ex.: "01-01").
    - Mês entre 1 e 12.
    - Dia válido para o mês (considerando ano bissexto para permitir 29/02).
    - Nome do feriado deve ser string não vazia.

    Levanta ValueError com mensagem clara se algo estiver inválido.
    """
    if not isinstance(dados, dict):
        raise ValueError(
            "O arquivo de feriados deve conter um objeto JSON no formato MM-DD -> nome."
        )

    for chave, nome in dados.items():
        if not isinstance(chave, str) or len(chave) != 5 or chave[2] != "-":
            raise ValueError(
                f"Chave de feriado inválida: {chave!r}. Use o formato MM-DD (ex.: '01-01')."
            )

        try:
            mes = int(chave[:2])
            dia = int(chave[3:])
        except ValueError:
            raise ValueError(
                f"Chave de feriado inválida: {chave!r}. Use apenas números no formato MM-DD."
            )

        if not (1 <= mes <= 12):
            raise ValueError(
                f"Feriado com mês inválido: {chave!r}. O mês deve estar entre 01 e 12."
            )

        # Usa um ano bissexto (2024) para validar 29/02.
        try:
            date(2024, mes, dia)
        except ValueError:
            raise ValueError(
                f"Data inválida para feriado: {chave!r}. Verifique se o dia existe no mês informado."
            )

        if not isinstance(nome, str) or not nome.strip():
            raise ValueError(
                f"O nome do feriado para {chave!r} deve ser uma string não vazia."
            )

    return dados


def carregar_feriados_fixos(
    caminho: Path = CAMINHO_FERIADOS_PADRAO,
) -> dict[str, str]:
    """
    Carrega e valida os feriados fixos nacionais a partir de um JSON.

    O JSON deve ter o formato:
        {
            "01-01": "Confraternização Universal",
            "04-21": "Tiradentes"
        }

    Retorna um dicionário chave "MM-DD" -> nome do feriado.
    """
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    return _validar_feriados(dados)


def carregar_feriados_opcionais(caminho: Path) -> dict[str, str]:
    """
    Carrega e valida um arquivo opcional de feriados (estaduais/municipais).

    Se o caminho não existir, levanta FileNotFoundError.
    O formato é o mesmo do arquivo nacional: MM-DD -> nome.
    """
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de feriados opcionais não encontrado: {caminho}")

    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    return _validar_feriados(dados)


def _feriados_moveis(ano: int) -> dict[str, str]:
    """
    Calcula os feriados móveis do ano a partir da data da Páscoa.

    - Carnaval = Páscoa - 47 dias (terça-feira de Carnaval)
    - Sexta-feira Santa = Páscoa - 2 dias
    - Corpus Christi = Páscoa + 60 dias

    Retorna um dicionário MM-DD -> nome do feriado.
    """
    pascoa = easter(ano)
    carnaval = pascoa - timedelta(days=47)
    sexta_santa = pascoa - timedelta(days=2)
    corpus_christi = pascoa + timedelta(days=60)

    return {
        _formatar_chave(pascoa.day, pascoa.month): "Páscoa",
        _formatar_chave(carnaval.day, carnaval.month): "Carnaval",
        _formatar_chave(sexta_santa.day, sexta_santa.month): "Sexta-feira Santa",
        _formatar_chave(corpus_christi.day, corpus_christi.month): "Corpus Christi",
    }


def _construir_lista_feriados(
    caminho_feriados_nacionais: Path,
    feriados_opcionais: Optional[list[Path]] = None,
    ano: int = 2027,
) -> dict[str, str]:
    """
    Junta os feriados nacionais, os móveis e os opcionais (estaduais/municipais).

    Ordem de precedência (o último sobrescreve o anterior se houver colisão):
    1. Nacionais fixos
    2. Móveis (Páscoa, Carnaval, etc.)
    3. Opcionais (na ordem em que forem fornecidos)
    """
    feriados: dict[str, str] = {}

    # Nacionais fixos
    feriados.update(carregar_feriados_fixos(caminho_feriados_nacionais))

    # Móveis do ano
    feriados.update(_feriados_moveis(ano))

    # Opcionais
    if feriados_opcionais:
        for caminho in feriados_opcionais:
            feriados.update(carregar_feriados_opcionais(caminho))

    return feriados


# ---------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------

def gerar_calendario(
    ano: int,
    caminho_feriados_nacionais: Path = CAMINHO_FERIADOS_PADRAO,
    feriados_opcionais: Optional[list[Path]] = None,
) -> list[dict]:
    """
    Gera os dados de todos os dias do ano informado.

    Parâmetros:
        ano: ano desejado (ex.: 2027).
        caminho_feriados_nacionais: caminho do JSON com feriados fixos nacionais.
        feriados_opcionais: lista opcional de caminhos para JSONs de feriados
                            estaduais/municipais que serão somados.

    Retorna uma lista de dicionários, um para cada dia do ano, com o formato:

    {
        "data": datetime.date,
        "data_iso": "2027-01-01",
        "dia": 1,
        "mes": 1,
        "nome_mes": "janeiro",
        "ano": 2027,
        "dia_semana": "sexta-feira",
        "dia_semana_indice": 4,  # 0 = segunda, 6 = domingo
        "eh_feriado": True,
        "feriado": "Confraternização Universal",  # ou None se não for feriado
        "vespera_feriado": False,
        "dia_util": False,  # True se não for fim de semana nem feriado
        "dia_do_ano": 1,  # índice do dia no ano, começando em 1
    }
    """
    caminho_feriados_nacionais = Path(caminho_feriados_nacionais)
    if not caminho_feriados_nacionais.exists():
        raise FileNotFoundError(
            f"Arquivo de feriados nacionais não encontrado: {caminho_feriados_nacionais}"
        )

    feriados = _construir_lista_feriados(
        caminho_feriados_nacionais,
        feriados_opcionais,
        ano,
    )

    dias_do_ano: list[dict] = []

    for mes in range(1, 13):
        _, total_dias = calendar.monthrange(ano, mes)

        for dia in range(1, total_dias + 1):
            data = date(ano, mes, dia)
            chave = _formatar_chave(dia, mes)

            nome_feriado = feriados.get(chave)
            eh_feriado = nome_feriado is not None
            fim_de_semana = data.weekday() >= 5
            dia_util = not (fim_de_semana or eh_feriado)

            # Verifica se o próximo dia é feriado.
            # Para 31/12, data_seguinte será 01/01 do ano seguinte.
            # Como os feriados fixos se repetem todos os anos, o dicionário
            # contém a chave "01-01" e a véspera é marcada corretamente.
            data_seguinte = data + timedelta(days=1)
            chave_seguinte = _formatar_chave(data_seguinte.day, data_seguinte.month)
            vespera_feriado = chave_seguinte in feriados

            dias_do_ano.append(
                {
                    "data": data,
                    "data_iso": data.isoformat(),
                    "dia": dia,
                    "mes": mes,
                    "nome_mes": MESES[mes - 1],
                    "ano": ano,
                    "dia_semana": DIAS_SEMANA[data.weekday()],
                    "dia_semana_indice": data.weekday(),
                    "eh_feriado": eh_feriado,
                    "feriado": nome_feriado,
                    "vespera_feriado": vespera_feriado,
                    "dia_util": dia_util,
                    "dia_do_ano": len(dias_do_ano) + 1,  # <-- ADICIONADO
                }
            )

    return dias_do_ano


# ---------------------------------------------------------------
# Teste rápido
# ---------------------------------------------------------------

if __name__ == "__main__":
    import sys

    # Configurar encoding UTF-8 para saída no terminal Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Se não for informado ano, usa automaticamente o próximo ano.
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else ano_seguinte()

    print(f"Gerando dados para o ano {ano}\n")
    dados = gerar_calendario(ano)

    print(f"Janeiro de {ano}:")
    print("-" * 80)
    for d in dados:
        if d["mes"] == 1:
            print(
                f"{d['dia']:02d}/{d['mes']:02d}/{d['ano']} "
                f"{d['dia_semana']:<15} "
                f"feriado={d['feriado']} "
                f"véspera={d['vespera_feriado']} "
                f"útil={d['dia_util']} "
                f"dia_do_ano={d['dia_do_ano']}"
            )