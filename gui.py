"""
Interface gráfica amigável para gerar agendas e calendários personalizados.
Visual pastel inspirado no site da marca, com botões arredondados.

Uso:
    python gui.py

Funcionalidades:
- Seleção de produto (agenda ou calendário).
- Seleção de template PDF e layout JSON.
- Definição do ano (padrão: próximo ano automático).
- Escolha do local de salvamento.
- Botão para gerar PDF com feedback visual.

Visual:
- Fundo lilás suave com bolhas decorativas.
- Card central branco com borda rosa.
- Botão com cantos arredondados (Canvas).
- Fontes grandes e legíveis.
- Temas configuráveis via config/theme.json
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import logging
import json

BASE_DIR = Path(__file__).resolve().parent

from dates_engine import ano_seguinte
from pdf_overlay import carregar_layout, gerar_overlay_pdf

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Theme:
    """Gerenciador de temas visuais carregados de JSON."""

    DEFAULT_COLORS = {
        "baby_blue": "#bde0fe",
        "baby_pink": "#ffafcc",
        "baby_lilac": "#cdb4db",
        "blue_mid": "#a2d2ff",
        "pink_mid": "#ff85a1",
        "lilac_mid": "#b695c0",
        "white_soft": "#fff9fc",
        "text_dark": "#4a3f5c",
        "text_mid": "#7a6a8a",
        "fundo": "#e8d5f5",
        "card": "#fff9fc",
        "titulo": "#4a3f5c",
        "texto": "#4a3f5c",
        "botao": "#ff85a1",
        "botao_hover": "#ff6b94",
        "botao_texto": "white",
        "status_ok": "#2e7d32",
        "status_erro": "#c62828",
        "status_info": "#1565c0",
    }

    DEFAULT_DIMENSIONS = {
        "window_width": 620,
        "window_height": 540,
        "card_width": 500,
        "card_height": 430,
        "card_padding": 20,
        "card_border_width": 2,
    }

    DEFAULT_FONTS = {
        "title": ["Segoe UI", 16, "bold"],
        "subtitle": ["Segoe UI", 10],
        "label": ["Segoe UI", 10],
        "entry": ["Segoe UI", 10],
        "button": ["Segoe UI", 12, "bold"],
        "status": ["Segoe UI", 9],
        "combo": ["Segoe UI", 10],
    }

    DEFAULT_DECORATIONS = {
        "bubbles": [
            [30, 500, 60, 530, "baby_pink"],
            [80, 100, 120, 140, "baby_blue"],
            [450, 80, 490, 120, "baby_lilac"],
            [550, 450, 590, 490, "baby_pink"],
            [200, 50, 220, 70, "blue_mid"],
            [400, 500, 430, 530, "baby_lilac"],
            [50, 250, 70, 270, "baby_blue"],
        ],
        "icons": [
            [560, 60, "❤", 14, "pink_mid"],
            [60, 430, "⭐", 12, "lilac_mid"],
            [580, 380, "⭐", 10, "pink_mid"],
        ],
    }

    def __init__(self, theme_path: Path | None = None):
        self.colors = self.DEFAULT_COLORS.copy()
        self.dimensions = self.DEFAULT_DIMENSIONS.copy()
        self.fonts = self.DEFAULT_FONTS.copy()
        self.decorations = self.DEFAULT_DECORATIONS.copy()

        if theme_path and theme_path.exists():
            self._load_from_file(theme_path)

    def _load_from_file(self, theme_path: Path) -> None:
        try:
            with open(theme_path, encoding="utf-8") as f:
                data = json.load(f)
            if "colors" in data:
                self.colors.update(data["colors"])
            if "dimensions" in data:
                self.dimensions.update(data["dimensions"])
            if "fonts" in data:
                self.fonts.update(data["fonts"])
            if "decorations" in data:
                self.decorations.update(data["decorations"])
            logger.info(f"Tema carregado: {theme_path}")
        except Exception as e:
            logger.warning(f"Erro ao carregar tema {theme_path}: {e}. Usando padrão.")

    def get_color(self, key: str) -> str:
        return self.colors.get(key, self.DEFAULT_COLORS.get(key, "#000000"))

    def get_dimension(self, key: str) -> int:
        return self.dimensions.get(key, self.DEFAULT_DIMENSIONS.get(key, 0))

    def get_font(self, key: str) -> tuple:
        return tuple(self.fonts.get(key, self.DEFAULT_FONTS.get(key, ("Segoe UI", 10))))

    def get_decorations(self) -> dict:
        return self.decorations


# Carregar tema padrão
_THEME = Theme(BASE_DIR / "config" / "theme.json")

# Expor cores como constantes para compatibilidade
BABY_BLUE = _THEME.get_color("baby_blue")
BABY_PINK = _THEME.get_color("baby_pink")
BABY_LILAC = _THEME.get_color("baby_lilac")
BLUE_MID = _THEME.get_color("blue_mid")
PINK_MID = _THEME.get_color("pink_mid")
LILAC_MID = _THEME.get_color("lilac_mid")
WHITE_SOFT = _THEME.get_color("white_soft")
TEXT_DARK = _THEME.get_color("text_dark")
TEXT_MID = _THEME.get_color("text_mid")

COR_FUNDO = _THEME.get_color("fundo")
COR_CARD = _THEME.get_color("card")
COR_TITULO = _THEME.get_color("titulo")
COR_TEXTO = _THEME.get_color("texto")
COR_BOTAO = _THEME.get_color("botao")
COR_BOTAO_HOVER = _THEME.get_color("botao_hover")
COR_BOTAO_TEXTO = _THEME.get_color("botao_texto")
COR_STATUS_OK = _THEME.get_color("status_ok")
COR_STATUS_ERRO = _THEME.get_color("status_erro")
COR_STATUS_INFO = _THEME.get_color("status_info")


class RoundedButton(tk.Canvas):
    """Botão com cantos arredondados desenhado em Canvas."""
    def __init__(self, parent, text, command, width=140, height=45, radius=20,
                 bg=COR_BOTAO, fg="white", hover_bg=COR_BOTAO_HOVER,
                 font=("Segoe UI", 12, "bold")):
        super().__init__(parent, width=width, height=height,
                         bg=parent["bg"], highlightthickness=0)
        self.command = command
        self.bg = bg
        self.fg = fg
        self.hover_bg = hover_bg
        self.font = font
        self.radius = radius
        self.text = text

        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
        self.draw_button(bg)

    def draw_button(self, color):
        self.delete("all")
        w = self.winfo_reqwidth()
        h = self.winfo_reqheight()
        r = self.radius
        # Cria o formato arredondado
        self.create_oval(0, 0, r*2, r*2, fill=color, outline=color)
        self.create_oval(w-r*2, 0, w, r*2, fill=color, outline=color)
        self.create_oval(0, h-r*2, r*2, h, fill=color, outline=color)
        self.create_oval(w-r*2, h-r*2, w, h, fill=color, outline=color)
        self.create_rectangle(r, 0, w-r, h, fill=color, outline=color)
        self.create_rectangle(0, r, w, h-r, fill=color, outline=color)
        # Texto centralizado
        self.create_text(w//2, h//2, text=self.text, fill=self.fg, font=self.font)

    def on_enter(self, event):
        self.draw_button(self.hover_bg)

    def on_leave(self, event):
        self.draw_button(self.bg)

    def on_click(self, event):
        self.command()


class GeradorApp:
    def __init__(self, root):
        self.root = root
        root.title("Gerador de Agendas e Calendários")
        w = _THEME.get_dimension("window_width")
        h = _THEME.get_dimension("window_height")
        root.geometry(f"{w}x{h}")
        root.resizable(False, False)
        root.configure(bg=COR_FUNDO)

        # Variáveis
        self.produto_var = tk.StringVar(value="agenda")
        self.template_path = tk.StringVar()
        self.layout_path = tk.StringVar()
        self.ano_var = tk.StringVar()
        self.saida_path = tk.StringVar()

        self.criar_fundo_decorativo()
        self.criar_widgets()

    def criar_fundo_decorativo(self):
        """Desenha gradiente otimizado e bolhas no fundo usando tema."""
        self.canvas = tk.Canvas(self.root, bg=COR_FUNDO, highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)

        largura = _THEME.get_dimension("window_width")
        altura = _THEME.get_dimension("window_height")

        # Criar gradiente usando PhotoImage (muito mais rápido que N linhas)
        self._gradient_img = tk.PhotoImage(width=largura, height=altura)
        # Cores do gradiente derivadas do tema
        cor_inicio = _THEME.get_color("fundo")  # #e8d5f5
        cor_fim = "#ffffff"
        r1, g1, b1 = int(cor_inicio[1:3], 16), int(cor_inicio[3:5], 16), int(cor_inicio[5:7], 16)
        r2, g2, b2 = int(cor_fim[1:3], 16), int(cor_fim[3:5], 16), int(cor_fim[5:7], 16)
        for y in range(altura):
            r = int(r1 + (r2 - r1) * y / altura)
            g = int(g1 + (g2 - g1) * y / altura)
            b = int(b1 + (b2 - b1) * y / altura)
            cor = f"#{r:02x}{g:02x}{b:02x}"
            self._gradient_img.put(cor, to=(0, y, largura, y + 1))
        self.canvas.create_image(0, 0, image=self._gradient_img, anchor="nw")

        # Bolhas decorativas do tema
        for bolha in _THEME.get_decorations().get("bubbles", []):
            x1, y1, x2, y2, cor_key = bolha
            cor = _THEME.get_color(cor_key)
            self.canvas.create_oval(x1, y1, x2, y2, fill=cor, outline="")

        # Ícones decorativos do tema
        for icone in _THEME.get_decorations().get("icons", []):
            x, y, texto, tamanho, cor_key = icone
            cor = _THEME.get_color(cor_key)
            self.canvas.create_text(x, y, text=texto, font=("Segoe UI", tamanho), fill=cor)

    def criar_widgets(self):
        card_w = _THEME.get_dimension("card_width")
        card_h = _THEME.get_dimension("card_height")
        card_pad = _THEME.get_dimension("card_padding")
        card_border = _THEME.get_dimension("card_border_width")

        card = tk.Frame(self.root, bg=COR_CARD, bd=0, highlightthickness=card_border,
                        highlightbackground=BABY_PINK, padx=card_pad, pady=card_pad)
        card.place(relx=0.5, rely=0.5, anchor="center", width=card_w, height=card_h)

        titulo_font = _THEME.get_font("title")
        titulo = tk.Label(
            card,
            text="✨ Gerador de Agendas ✨",
            font=titulo_font,
            bg=COR_CARD,
            fg=LILAC_MID,
        )
        titulo.pack(pady=(0, 10))

        subtitulo_font = _THEME.get_font("subtitle")
        subtitulo = tk.Label(
            card,
            text="Crie agendas e calendários personalizados",
            font=subtitulo_font,
            bg=COR_CARD,
            fg=TEXT_MID,
        )
        subtitulo.pack(pady=(0, 15))

        label_font = _THEME.get_font("label")
        entry_font = _THEME.get_font("entry")
        button_font = _THEME.get_font("button")
        combo_font = _THEME.get_font("combo")
        status_font = _THEME.get_font("status")

        def criar_campo(parent, label, var, command=None, button_text="Procurar...", width=28):
            frame = tk.Frame(parent, bg=COR_CARD)
            frame.pack(fill="x", pady=5)

            lbl = tk.Label(frame, text=label, font=label_font,
                           bg=COR_CARD, fg=TEXT_DARK, width=22, anchor="w")
            lbl.pack(side="left")

            entry = tk.Entry(frame, textvariable=var, font=entry_font,
                             bd=1, relief="solid", width=width)
            entry.pack(side="left", padx=5)

            if command:
                btn = tk.Button(frame, text=button_text, command=command,
                                font=("Segoe UI", 9), bg=COR_BOTAO, fg="white",
                                activebackground=COR_BOTAO_HOVER, activeforeground="white",
                                bd=0, padx=8, pady=2, cursor="hand2")
                btn.pack(side="left")
            return frame

        # Produto
        produto_frame = tk.Frame(card, bg=COR_CARD)
        produto_frame.pack(fill="x", pady=5)
        tk.Label(produto_frame, text="Produto:", font=label_font,
                 bg=COR_CARD, fg=TEXT_DARK, width=22, anchor="w").pack(side="left")
        combo = ttk.Combobox(produto_frame, textvariable=self.produto_var,
                             values=["agenda", "calendario"], state="readonly",
                             width=26, font=combo_font)
        combo.pack(side="left", padx=5)

        # Template
        criar_campo(card, "Template PDF:", self.template_path,
                    command=self.selecionar_template)

        # Layout
        criar_campo(card, "Layout JSON (opcional):", self.layout_path,
                    command=self.selecionar_layout)

        # Ano
        ano_frame = tk.Frame(card, bg=COR_CARD)
        ano_frame.pack(fill="x", pady=5)
        tk.Label(ano_frame, text="Ano (vazio = próximo ano):",
                 font=label_font, bg=COR_CARD, fg=TEXT_DARK,
                 width=22, anchor="w").pack(side="left")
        tk.Entry(ano_frame, textvariable=self.ano_var, font=entry_font,
                 bd=1, relief="solid", width=10).pack(side="left", padx=5)

        # Saída
        criar_campo(card, "Salvar como (opcional):", self.saida_path,
                    command=self.selecionar_saida, button_text="Salvar...")

        # Botão gerar arredondado
        btn_gerar = RoundedButton(
            card,
            text="Gerar PDF",
            command=self.gerar_pdf,
            width=160,
            height=45,
            radius=20,
            bg=PINK_MID,
            fg="white",
            hover_bg=COR_BOTAO_HOVER,
            font=button_font,
        )
        btn_gerar.pack(pady=(15, 5))

        # Status
        self.status_label = tk.Label(card, text="", font=status_font,
                                     bg=COR_CARD, fg=COR_STATUS_INFO)
        self.status_label.pack(pady=(5, 0))

    # Métodos de seleção e geração
    def selecionar_template(self):
        arquivo = filedialog.askopenfilename(
            title="Selecione o template PDF",
            filetypes=[("PDF files", "*.pdf")]
        )
        if arquivo:
            self.template_path.set(arquivo)

    def selecionar_layout(self):
        arquivo = filedialog.askopenfilename(
            title="Selecione o arquivo de layout JSON",
            filetypes=[("JSON files", "*.json")]
        )
        if arquivo:
            self.layout_path.set(arquivo)

    def selecionar_saida(self):
        arquivo = filedialog.asksaveasfilename(
            title="Salvar PDF como",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if arquivo:
            self.saida_path.set(arquivo)

    def gerar_pdf(self):
        if not self.template_path.get():
            messagebox.showerror("Erro", "Selecione um template PDF.")
            return

        template = Path(self.template_path.get())
        if not template.exists():
            messagebox.showerror("Erro", f"Arquivo de template não encontrado:\n{template}")
            return

        layout_path = None
        if self.layout_path.get():
            layout_path = Path(self.layout_path.get())
            if not layout_path.exists():
                messagebox.showerror("Erro", f"Arquivo de layout não encontrado:\n{layout_path}")
                return
        else:
            if self.produto_var.get() == "agenda":
                layout_path = BASE_DIR / "config" / "layout_agenda_diaria.json"
            else:
                layout_path = BASE_DIR / "config" / "layout_calendario_parede.json"

        ano = None
        if self.ano_var.get():
            try:
                ano = int(self.ano_var.get())
            except ValueError:
                messagebox.showerror("Erro", "Ano deve ser um número inteiro.")
                return
        else:
            ano = ano_seguinte()

        if self.saida_path.get():
            output_pdf = Path(self.saida_path.get())
        else:
            output_dir = BASE_DIR / "output"
            output_dir.mkdir(exist_ok=True)
            sufixo = "agenda" if self.produto_var.get() == "agenda" else "calendario"
            output_pdf = output_dir / f"{sufixo}_{ano}.pdf"

        try:
            self.status_label.config(text="Gerando PDF...", fg=COR_STATUS_INFO)
            self.root.update()

            layout_config = carregar_layout(layout_path)
            gerar_overlay_pdf(
                template_pdf=template,
                ano=ano,
                layout_config=layout_config,
                output_pdf=output_pdf,
            )

            self.status_label.config(
                text=f"PDF gerado com sucesso: {output_pdf}",
                fg=COR_STATUS_OK,
            )
            messagebox.showinfo("Sucesso", f"PDF gerado:\n{output_pdf}")
        except FileNotFoundError as e:
            self.status_label.config(text="Arquivo não encontrado", fg=COR_STATUS_ERRO)
            messagebox.showerror("Erro", f"Arquivo não encontrado:\n{e}")
        except ValueError as e:
            self.status_label.config(text="Configuração inválida", fg=COR_STATUS_ERRO)
            messagebox.showerror("Erro de configuração", f"Parâmetro inválido:\n{e}")
        except Exception as e:
            self.status_label.config(text="Erro interno", fg=COR_STATUS_ERRO)
            # Log técnico para debug (não mostrado ao usuário)
            logger.error("Erro ao gerar PDF", exc_info=True)
            messagebox.showerror(
                "Erro",
                "Ocorreu um erro inesperado ao gerar o PDF.\n"
                "Verifique os arquivos de template e layout e tente novamente.\n\n"
                f"Detalhes técnicos: {type(e).__name__}: {e}"
            )


if __name__ == "__main__":
    root = tk.Tk()
    app = GeradorApp(root)
    root.mainloop()