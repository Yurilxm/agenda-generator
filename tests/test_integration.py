"""
Testes de integração end-to-end para o gerador de agendas.
Testa a geração completa de PDFs a partir de templates.
"""

import tempfile
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dates_engine import gerar_calendario, ano_seguinte
from pdf_overlay import carregar_layout, gerar_overlay_pdf
from generate_test_template import gerar_pdf_agenda, gerar_pdf_calendario_parede


class TestIntegracaoAgendaMensal:
    """Testes de integração para agenda mensal (1 mês por página)."""

    def test_gerar_agenda_mensal_completa(self, tmp_path: Path):
        """Gera agenda mensal completa e valida estrutura."""
        # Criar template de teste
        template_pdf = tmp_path / "template_agenda.pdf"
        gerar_pdf_agenda(template_pdf, with_numbers=True)

        # Criar layout simples
        layout_json = tmp_path / "layout_agenda.json"
        layout_data = {
            "week_start": "sunday",
            "grid": [[{"x": 50 + col * 70, "y": 600 - row * 80} for col in range(7)] for row in range(6)],
            "font": "Helvetica",
            "font_size": 12,
            "text_color": [0, 0, 0],
        }
        layout_json.write_text(__import__("json").dumps(layout_data), encoding="utf-8")

        # Gerar PDF
        output_pdf = tmp_path / "agenda_2027.pdf"
        layout_config = carregar_layout(layout_json)
        gerar_overlay_pdf(
            template_pdf=template_pdf,
            ano=2027,
            layout_config=layout_config,
            output_pdf=output_pdf,
        )

        # Validar que PDF foi gerado
        assert output_pdf.exists()
        assert output_pdf.stat().st_size > 0

        # Validar número de páginas (12 meses = 12 páginas)
        from pypdf import PdfReader
        reader = PdfReader(str(output_pdf))
        assert len(reader.pages) == 12

    def test_agenda_mensal_ano_bissexto(self, tmp_path: Path):
        """Testa agenda para ano bissexto (2028)."""
        template_pdf = tmp_path / "template_agenda.pdf"
        gerar_pdf_agenda(template_pdf, with_numbers=True)

        layout_json = tmp_path / "layout_agenda.json"
        layout_data = {
            "week_start": "sunday",
            "grid": [[{"x": 50 + col * 70, "y": 600 - row * 80} for col in range(7)] for row in range(6)],
            "font": "Helvetica",
            "font_size": 12,
            "text_color": [0, 0, 0],
        }
        layout_json.write_text(__import__("json").dumps(layout_data), encoding="utf-8")

        output_pdf = tmp_path / "agenda_2028.pdf"
        layout_config = carregar_layout(layout_json)
        gerar_overlay_pdf(
            template_pdf=template_pdf,
            ano=2028,
            layout_config=layout_config,
            output_pdf=output_pdf,
        )

        assert output_pdf.exists()
        from pypdf import PdfReader
        reader = PdfReader(str(output_pdf))
        assert len(reader.pages) == 12


class TestIntegracaoCalendarioParede:
    """Testes de integração para calendário de parede (12 meses em 1 página)."""

    def test_gerar_calendario_parede_completo(self, tmp_path: Path):
        """Gera calendário de parede completo."""
        template_pdf = tmp_path / "template_calendario.pdf"
        layout_json = tmp_path / "layout_calendario.json"

        gerar_pdf_calendario_parede(template_pdf, layout_out=layout_json, with_numbers=True)

        output_pdf = tmp_path / "calendario_2027.pdf"
        layout_config = carregar_layout(layout_json)
        gerar_overlay_pdf(
            template_pdf=template_pdf,
            ano=2027,
            layout_config=layout_config,
            output_pdf=output_pdf,
        )

        assert output_pdf.exists()
        from pypdf import PdfReader
        reader = PdfReader(str(output_pdf))
        assert len(reader.pages) == 1  # 12 meses em 1 página


class TestIntegracaoFeriadosOpcionais:
    """Testes de integração com feriados opcionais."""

    def test_feriados_estaduais_e_municipais(self, tmp_path: Path):
        """Testa camadas de feriados estaduais e municipais."""
        # Criar arquivos de feriados opcionais
        feriados_estaduais = tmp_path / "feriados_estaduais.json"
        feriados_estaduais.write_text(
            __import__("json").dumps({"07-09": "Revolução Constitucionalista (SP)"}), encoding="utf-8"
        )

        feriados_municipais = tmp_path / "feriados_municipais.json"
        feriados_municipais.write_text(
            __import__("json").dumps({"01-25": "Aniversário de São Paulo"}), encoding="utf-8"
        )

        # Gerar calendário com feriados opcionais
        dados = gerar_calendario(
            2027,
            feriados_opcionais=[feriados_estaduais, feriados_municipais]
        )

        # Verificar feriado estadual
        dia_9_jul = next(d for d in dados if d["data_iso"] == "2027-07-09")
        assert dia_9_jul["eh_feriado"] is True
        assert "Revolução Constitucionalista" in dia_9_jul["feriado"]

        # Verificar feriado municipal
        dia_25_jan = next(d for d in dados if d["data_iso"] == "2027-01-25")
        assert dia_25_jan["eh_feriado"] is True
        assert "Aniversário de São Paulo" in dia_25_jan["feriado"]


class TestIntegracaoAlignToMonday:
    """Testes de integração para align_to_monday (visualização semanal)."""

    def test_align_to_monday_agrupa_semanas(self, tmp_path: Path):
        """Testa que align_to_monday agrupa dias em semanas."""
        from pdf_overlay import _agrupar_por_semana

        dados = gerar_calendario(2027)
        semanas = _agrupar_por_semana(dados)

        # 2027 tem 52 semanas completas + algumas parciais
        assert len(semanas) >= 52

        # Cada semana tem 7 dias (exceto primeira/última que podem ser parciais)
        for semana in semanas:
            assert len(semana) <= 7

        # Verificar ordem: segunda a domingo
        for semana in semanas:
            if len(semana) == 7:
                for i, dia in enumerate(semana):
                    assert dia["dia_semana_indice"] == i  # 0=segunda, 6=domingo


class TestIntegracaoCLI:
    """Testes de integração via CLI (main.py)."""

    def test_main_cli_agenda(self, tmp_path: Path, monkeypatch):
        """Testa CLI para agenda mensal."""
        import main

        template_pdf = tmp_path / "template.pdf"
        gerar_pdf_agenda(template_pdf, with_numbers=True)

        layout_json = tmp_path / "layout.json"
        layout_data = {
            "week_start": "sunday",
            "grid": [[{"x": 50 + col * 70, "y": 600 - row * 80} for col in range(7)] for row in range(6)],
            "font": "Helvetica",
            "font_size": 12,
            "text_color": [0, 0, 0],
        }
        layout_json.write_text(__import__("json").dumps(layout_data), encoding="utf-8")

        output_pdf = tmp_path / "agenda_cli.pdf"

        # Simular argumentos CLI
        test_args = [
            "main.py",
            "--produto", "agenda",
            "--template", str(template_pdf),
            "--layout", str(layout_json),
            "--output", str(output_pdf),
            "--ano", "2027",
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        main.main()

        assert output_pdf.exists()
        assert output_pdf.stat().st_size > 0

    def test_main_cli_calendario(self, tmp_path: Path, monkeypatch):
        """Testa CLI para calendário de parede."""
        import main

        template_pdf = tmp_path / "template_cal.pdf"
        layout_json = tmp_path / "layout_cal.json"
        gerar_pdf_calendario_parede(template_pdf, layout_out=layout_json, with_numbers=True)

        output_pdf = tmp_path / "calendario_cli.pdf"

        test_args = [
            "main.py",
            "--produto", "calendario",
            "--template", str(template_pdf),
            "--layout", str(layout_json),
            "--output", str(output_pdf),
            "--ano", "2027",
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        main.main()

        assert output_pdf.exists()
        from pypdf import PdfReader
        reader = PdfReader(str(output_pdf))
        assert len(reader.pages) == 1


class TestIntegracaoLayoutValidation:
    """Testes de validação de layout."""

    def test_template_tamanho_inconsistente_falha(self, tmp_path: Path):
        """Testa que template com páginas de tamanhos diferentes falha."""
        from reportlab.lib.pagesizes import A4, A3
        from reportlab.pdfgen import canvas
        from pdf_overlay import gerar_overlay_pdf, carregar_layout

        # Criar template com 12 páginas, onde uma tem tamanho diferente
        template_pdf = tmp_path / "template_misto.pdf"
        c = canvas.Canvas(str(template_pdf), pagesize=A4)
        for i in range(12):
            if i == 5:  # 6ª página com tamanho A3
                c.setPageSize(A3)
            c.drawString(100, 700, f"Página {i+1}")
            if i < 11:
                c.showPage()
        c.save()

        layout_json = tmp_path / "layout.json"
        layout_data = {
            "week_start": "sunday",
            "grid": [[{"x": 50 + col * 70, "y": 600 - row * 80} for col in range(7)] for row in range(6)],
            "font": "Helvetica",
            "font_size": 12,
            "text_color": [0, 0, 0],
        }
        layout_json.write_text(__import__("json").dumps(layout_data), encoding="utf-8")

        layout_config = carregar_layout(layout_json)

        # Deve falhar com erro de tamanho inconsistente
        with pytest.raises(ValueError, match="tamanho diferente"):
            gerar_overlay_pdf(
                template_pdf=template_pdf,
                ano=2027,
                layout_config=layout_config,
                output_pdf=tmp_path / "output.pdf",
            )