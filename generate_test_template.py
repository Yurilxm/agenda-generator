"""
Gera um PDF de teste com 12 páginas, cada uma com uma grade 7x6 numerada de 1 a 42.
O PDF serve para validar o posicionamento do overlay para um ano inteiro.
"""

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from pathlib import Path

def desenhar_grade(c, numero_inicial=1):
    largura, altura = A4
    margem_esquerda = 50
    margem_superior = 100
    largura_celula = (largura - 2 * margem_esquerda) / 7
    altura_celula = (altura - 2 * margem_superior) / 6

    # Cabeçalho com nomes dos dias (começando no domingo)
    dias_semana = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
    c.setFont("Helvetica-Bold", 10)
    for i, nome in enumerate(dias_semana):
        x = margem_esquerda + i * largura_celula + largura_celula / 2
        y = altura - margem_superior + 10
        c.drawCentredString(x, y, nome)

    # Desenha linhas da grade e números
    c.setFont("Helvetica", 12)
    numero = numero_inicial
    for linha in range(6):
        y_linha = altura - margem_superior - (linha + 1) * altura_celula
        for col in range(7):
            x_celula = margem_esquerda + col * largura_celula
            c.rect(x_celula, y_linha, largura_celula, altura_celula)
            x_centro = x_celula + largura_celula / 2
            y_centro = y_linha + altura_celula / 2
            c.drawCentredString(x_centro, y_centro - 6, str(numero))
            numero += 1


def gerar_pdf_teste(caminho_saida: Path):
    c = canvas.Canvas(str(caminho_saida), pagesize=A4)

    for pagina in range(12):
        if pagina > 0:
            c.showPage()  # inicia nova página
        desenhar_grade(c)

    c.save()
    print(f"PDF de teste gerado em: {caminho_saida}")

if __name__ == "__main__":
    saida = Path("templates") / "template_teste_grade.pdf"
    saida.parent.mkdir(exist_ok=True)
    gerar_pdf_teste(saida)