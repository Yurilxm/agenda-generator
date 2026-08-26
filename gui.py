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
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import traceback

from dates_engine import ano_seguinte
from pdf_overlay import carregar_layout, gerar_overlay_pdf

# Paleta de cores baseada no CSS fornecido
BABY_BLUE = "#bde0fe"
BABY_PINK = "#ffafcc"
BABY_LILAC = "#cdb4db"
BLUE_MID = "#a2d2ff"
PINK_MID = "#ff85a1"
LILAC_MID = "#b695c0"
WHITE_SOFT = "#fff9fc"
TEXT_DARK = "#4a3f5c"
TEXT_MID = "#7a6a8a"

COR_FUNDO = "#e8d5f5"       # fundo lilás claro
COR_CARD = WHITE_SOFT
COR_TITULO = TEXT_DARK
COR_TEXTO = TEXT_DARK
COR_BOTAO = PINK_MID
COR_BOTAO_HOVER = "#ff6b94"
COR_BOTAO_TEXTO = "white"
COR_STATUS_OK = "#2e7d32"
COR_STATUS_ERRO = "#c62828"
COR_STATUS_INFO = "#1565c0"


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
        root.geometry("620x540")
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
        """Desenha gradiente simples e bolhas no fundo."""
        self.canvas = tk.Canvas(self.root, bg=COR_FUNDO, highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)

        largura = 620
        altura = 540
        for i in range(altura):
            r = int(0xe8 + (0xff - 0xe8) * i / altura)
            g = int(0xd5 + (0xff - 0xd5) * i / altura)
            b = int(0xf5 + (0xff - 0xf5) * i / altura)
            cor = f"#{r:02x}{g:02x}{b:02x}"
            self.canvas.create_line(0, i, largura, i, fill=cor)

        bolhas = [
            (30, 500, 60, 530, BABY_PINK),
            (80, 100, 120, 140, BABY_BLUE),
            (450, 80, 490, 120, BABY_LILAC),
            (550, 450, 590, 490, BABY_PINK),
            (200, 50, 220, 70, BLUE_MID),
            (400, 500, 430, 530, BABY_LILAC),
            (50, 250, 70, 270, BABY_BLUE),
        ]
        for x1, y1, x2, y2, cor in bolhas:
            self.canvas.create_oval(x1, y1, x2, y2, fill=cor, outline="")

        self.canvas.create_text(560, 60, text="❤", font=("Segoe UI", 14), fill=PINK_MID)
        self.canvas.create_text(60, 430, text="⭐", font=("Segoe UI", 12), fill=LILAC_MID)
        self.canvas.create_text(580, 380, text="⭐", font=("Segoe UI", 10), fill=PINK_MID)

    def criar_widgets(self):
        card = tk.Frame(self.root, bg=COR_CARD, bd=0, highlightthickness=2,
                        highlightbackground=BABY_PINK, padx=20, pady=20)
        card.place(relx=0.5, rely=0.5, anchor="center", width=500, height=430)

        titulo = tk.Label(
            card,
            text="✨ Gerador de Agendas ✨",
            font=("Segoe UI", 16, "bold"),
            bg=COR_CARD,
            fg=LILAC_MID,
        )
        titulo.pack(pady=(0, 10))

        subtitulo = tk.Label(
            card,
            text="Crie agendas e calendários personalizados",
            font=("Segoe UI", 10),
            bg=COR_CARD,
            fg=TEXT_MID,
        )
        subtitulo.pack(pady=(0, 15))

        def criar_campo(parent, label, var, command=None, button_text="Procurar...", width=28):
            frame = tk.Frame(parent, bg=COR_CARD)
            frame.pack(fill="x", pady=5)

            lbl = tk.Label(frame, text=label, font=("Segoe UI", 10),
                           bg=COR_CARD, fg=TEXT_DARK, width=22, anchor="w")
            lbl.pack(side="left")

            entry = tk.Entry(frame, textvariable=var, font=("Segoe UI", 10),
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
        tk.Label(produto_frame, text="Produto:", font=("Segoe UI", 10),
                 bg=COR_CARD, fg=TEXT_DARK, width=22, anchor="w").pack(side="left")
        combo = ttk.Combobox(produto_frame, textvariable=self.produto_var,
                             values=["agenda", "calendario"], state="readonly",
                             width=26, font=("Segoe UI", 10))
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
                 font=("Segoe UI", 10), bg=COR_CARD, fg=TEXT_DARK,
                 width=22, anchor="w").pack(side="left")
        tk.Entry(ano_frame, textvariable=self.ano_var, font=("Segoe UI", 10),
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
            font=("Segoe UI", 12, "bold"),
        )
        btn_gerar.pack(pady=(15, 5))

        # Status
        self.status_label = tk.Label(card, text="", font=("Segoe UI", 9),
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
                layout_path = Path("config/layout_agenda_diaria.json")
            else:
                layout_path = Path("config/layout_calendario_parede.json")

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
            output_dir = Path("output")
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
        except Exception as e:
            self.status_label.config(text="Erro ao gerar PDF", fg=COR_STATUS_ERRO)
            messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}\n\n{traceback.format_exc()}")


if __name__ == "__main__":
    root = tk.Tk()
    app = GeradorApp(root)
    root.mainloop()