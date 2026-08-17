import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import csv
import os
from datetime import datetime

# ─────────────────────────────────────────────
#  Cores e estilo
# ─────────────────────────────────────────────
COR_FUNDO       = "#F7F6F3"
COR_CARD        = "#FFFFFF"
COR_BORDA       = "#E0DED8"
COR_PRIMARIA    = "#1D6A47"   # verde escuro
COR_PRIMARIA_HV = "#155236"
COR_PERIGO      = "#C0392B"
COR_TEXTO       = "#1E1E1E"
COR_TEXTO_2     = "#5A5A5A"
COR_PRESENTE    = "#EAF6EE"
COR_AUSENTE     = "#FDECEA"
COR_BADGE_P     = "#1D6A47"
COR_BADGE_A     = "#C0392B"
FONT_TITULO     = ("Helvetica", 18, "bold")
FONT_SUBTITULO  = ("Helvetica", 11)
FONT_LABEL      = ("Helvetica", 10)
FONT_BOLD       = ("Helvetica", 10, "bold")
FONT_MONO       = ("Courier", 10)

# ─────────────────────────────────────────────
#  Modelo de dados
# ─────────────────────────────────────────────
class Reserva:
    def __init__(self, nome: str, turno: str, data: str):
        self.nome    = nome.strip()
        self.turno   = turno.strip()
        self.data    = data.strip()
        self.presente = False

# ─────────────────────────────────────────────
#  Aplicação principal
# ─────────────────────────────────────────────
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Conferência do Refeitório")
        self.geometry("860x680")
        self.minsize(700, 520)
        self.configure(bg=COR_FUNDO)
        self.resizable(True, True)

        self.reservas: list[Reserva] = []
        self.arquivo_csv = tk.StringVar(value="Nenhum arquivo carregado")
        self.filtro_nome  = tk.StringVar()
        self.filtro_turno = tk.StringVar(value="Todos")
        self.filtro_nome.trace_add("write", lambda *_: self._renderizar_lista())
        self.filtro_turno.trace_add("write", lambda *_: self._renderizar_lista())

        self._construir_ui()

    # Construção da interface
    def _construir_ui(self):
        self._barra_topo()
        self._painel_filtros()
        self._cards_resumo()
        self._lista_reservas()
        self._barra_acoes()

    def _barra_topo(self):
        topo = tk.Frame(self, bg=COR_PRIMARIA, pady=14)
        topo.pack(fill="x")

        tk.Label(topo, text="🍽  Conferência do Refeitório",
                 font=FONT_TITULO, fg="white", bg=COR_PRIMARIA).pack(side="left", padx=20)

        btn_csv = tk.Button(topo, text="📂  Carregar CSV",
                            font=FONT_LABEL, bg="white", fg=COR_PRIMARIA,
                            relief="flat", cursor="hand2", padx=10, pady=4,
                            command=self._carregar_csv)
        btn_csv.pack(side="right", padx=16)

        tk.Label(topo, textvariable=self.arquivo_csv,
                 font=FONT_LABEL, fg="#C8E6C9", bg=COR_PRIMARIA).pack(side="right", padx=4)

    def _painel_filtros(self):
        frame = tk.Frame(self, bg=COR_FUNDO, pady=10, padx=16)
        frame.pack(fill="x")

        tk.Label(frame, text="Buscar nome:", font=FONT_LABEL,
                 bg=COR_FUNDO, fg=COR_TEXTO_2).pack(side="left")

        entry = tk.Entry(frame, textvariable=self.filtro_nome,
                         font=FONT_LABEL, width=30, relief="solid",
                         bd=1, bg="white", fg=COR_TEXTO)
        entry.pack(side="left", padx=(6, 20), ipady=4)

        tk.Label(frame, text="Turno:", font=FONT_LABEL,
                 bg=COR_FUNDO, fg=COR_TEXTO_2).pack(side="left")

        self._combo_turno = ttk.Combobox(frame, textvariable=self.filtro_turno,
                                          state="readonly", width=14, font=FONT_LABEL)
        self._combo_turno["values"] = ["Todos"]
        self._combo_turno.pack(side="left", padx=6, ipady=3)

    def _cards_resumo(self):
        self._frame_cards = tk.Frame(self, bg=COR_FUNDO, padx=16)
        self._frame_cards.pack(fill="x", pady=(0, 8))

        self._var_total    = tk.StringVar(value="0")
        self._var_presente = tk.StringVar(value="0")
        self._var_ausente  = tk.StringVar(value="0")

        dados = [
            ("Total de reservas", self._var_total,    COR_TEXTO),
            ("Presentes",         self._var_presente, COR_PRIMARIA),
            ("Ausentes",          self._var_ausente,  COR_PERIGO),
        ]
        for label, var, cor in dados:
            card = tk.Frame(self._frame_cards, bg=COR_CARD,
                            relief="solid", bd=1, padx=18, pady=10)
            card.pack(side="left", padx=(0, 10))
            tk.Label(card, textvariable=var, font=("Helvetica", 22, "bold"),
                     fg=cor, bg=COR_CARD).pack()
            tk.Label(card, text=label, font=FONT_LABEL,
                     fg=COR_TEXTO_2, bg=COR_CARD).pack()

    def _lista_reservas(self):
        frame_ext = tk.Frame(self, bg=COR_FUNDO, padx=16)
        frame_ext.pack(fill="both", expand=True)

        # Cabeçalho da tabela
        cab = tk.Frame(frame_ext, bg=COR_BORDA)
        cab.pack(fill="x")
        for texto, peso in [("Nome", 5), ("Turno", 2), ("Data", 2), ("Situação", 2)]:
            tk.Label(cab, text=texto, font=FONT_BOLD, bg=COR_BORDA,
                     fg=COR_TEXTO_2, pady=6, padx=10,
                     anchor="w").pack(side="left", fill="x", expand=(peso == 5))

        # Área com scroll
        container = tk.Frame(frame_ext, bg=COR_FUNDO)
        container.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(container, bg=COR_FUNDO, highlightthickness=0)
        scroll = tk.Scrollbar(container, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._frame_lista = tk.Frame(self._canvas, bg=COR_FUNDO)
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._frame_lista, anchor="nw")

        self._frame_lista.bind("<Configure>", self._on_frame_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self._label_vazio = tk.Label(self._frame_lista,
                                     text="Carregue um arquivo CSV para começar.",
                                     font=FONT_SUBTITULO, fg=COR_TEXTO_2, bg=COR_FUNDO)
        self._label_vazio.pack(pady=40)

    def _barra_acoes(self):
        barra = tk.Frame(self, bg=COR_BORDA, pady=10, padx=16)
        barra.pack(fill="x", side="bottom")

        botoes = [
            ("✅  Marcar todos presentes",  self._marcar_todos,   COR_PRIMARIA, "white"),
            ("❌  Limpar presenças",        self._limpar_todos,   "#E8E6E0",    COR_TEXTO),
            ("📄  Exportar relatório CSV",  self._exportar_csv,   "#E8E6E0",    COR_TEXTO),
            ("📋  Ver resumo",              self._ver_resumo,     "#E8E6E0",    COR_TEXTO),
        ]
        for texto, cmd, bg, fg in botoes:
            tk.Button(barra, text=texto, font=FONT_LABEL, bg=bg, fg=fg,
                      relief="flat", cursor="hand2", padx=12, pady=6,
                      command=cmd).pack(side="left", padx=(0, 8))

    #  Lógica de dados 
    def _carregar_csv(self):
        caminho = filedialog.askopenfilename(
            title="Selecionar planilha CSV",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos", "*.*")])
        if not caminho:
            return

        try:
            with open(caminho, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                colunas = [c.strip().lower() for c in (reader.fieldnames or [])]

                if "nome" not in colunas:
                    messagebox.showerror("Erro",
                        "O CSV deve ter pelo menos a coluna 'nome'.\n"
                        "Colunas encontradas: " + ", ".join(reader.fieldnames or []))
                    return

                self.reservas = []
                for linha in reader:
                    # Chaves normalizadas para minusculo: um CSV exportado do
                    # Excel costuma vir com cabecalho "Nome"/"Turno"/"Data".
                    linha_norm = {(k or "").strip().lower(): v for k, v in linha.items()}
                    nome  = (linha_norm.get("nome") or "").strip()
                    turno = (linha_norm.get("turno") or "—").strip()
                    data  = (linha_norm.get("data") or "—").strip()
                    if nome:
                        self.reservas.append(Reserva(nome, turno, data))

            if not self.reservas:
                messagebox.showwarning("Aviso", "O arquivo está vazio ou sem nomes válidos.")
                return

            self.arquivo_csv.set(os.path.basename(caminho))
            turnos = sorted(set(r.turno for r in self.reservas))
            self._combo_turno["values"] = ["Todos"] + turnos
            self.filtro_turno.set("Todos")
            self._atualizar_contadores()
            self._renderizar_lista()

        except Exception as e:
            messagebox.showerror("Erro ao ler CSV", str(e))

    def _reservas_filtradas(self) -> list[Reserva]:
        busca = self.filtro_nome.get().lower().strip()
        turno = self.filtro_turno.get()
        return [
            r for r in self.reservas
            if (busca in r.nome.lower())
            and (turno == "Todos" or r.turno == turno)
        ]

    def _renderizar_lista(self):
        for widget in self._frame_lista.winfo_children():
            widget.destroy()

        filtradas = self._reservas_filtradas()

        if not self.reservas:
            tk.Label(self._frame_lista,
                     text="Carregue um arquivo CSV para começar.",
                     font=FONT_SUBTITULO, fg=COR_TEXTO_2, bg=COR_FUNDO).pack(pady=40)
            return

        if not filtradas:
            tk.Label(self._frame_lista,
                     text="Nenhuma reserva encontrada com esse filtro.",
                     font=FONT_SUBTITULO, fg=COR_TEXTO_2, bg=COR_FUNDO).pack(pady=40)
            return

        for reserva in filtradas:
            self._criar_linha(reserva)

    def _criar_linha(self, reserva: Reserva):
        cor_bg = COR_PRESENTE if reserva.presente else COR_CARD

        row = tk.Frame(self._frame_lista, bg=cor_bg,
                       highlightbackground=COR_BORDA, highlightthickness=1)
        row.pack(fill="x", pady=1)

        def toggle(r=reserva, frame=row):
            r.presente = not r.presente
            self._atualizar_contadores()
            self._renderizar_lista()

        # Nome
        lbl_nome = tk.Label(row, text=reserva.nome, font=FONT_BOLD if reserva.presente else FONT_LABEL,
                 bg=cor_bg, fg=COR_TEXTO, anchor="w",
                 pady=10, padx=10)
        lbl_nome.pack(side="left", fill="x", expand=True)

        # Turno
        lbl_turno = tk.Label(row, text=reserva.turno, font=FONT_LABEL, width=12,
                 bg=cor_bg, fg=COR_TEXTO_2, anchor="w")
        lbl_turno.pack(side="left")

        # Data
        lbl_data = tk.Label(row, text=reserva.data, font=FONT_LABEL, width=12,
                 bg=cor_bg, fg=COR_TEXTO_2, anchor="w")
        lbl_data.pack(side="left")

        # Badge de situação
        badge_txt = "✅ Presente" if reserva.presente else "○  Ausente"
        badge_bg  = "#D4EDDA" if reserva.presente else "#F8D7DA"
        badge_fg  = COR_BADGE_P if reserva.presente else COR_BADGE_A
        lbl_badge = tk.Label(row, text=badge_txt, font=FONT_LABEL,
                 bg=badge_bg, fg=badge_fg,
                 padx=8, pady=2)
        lbl_badge.pack(side="left", padx=8)

        # Botão de ação
        btn_txt = "Desmarcar" if reserva.presente else "Marcar presente"
        tk.Button(row, text=btn_txt, font=FONT_LABEL,
                  bg=COR_PRIMARIA if not reserva.presente else "#E0E0E0",
                  fg="white" if not reserva.presente else COR_TEXTO,
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=toggle).pack(side="right", padx=10, pady=6)

        # Clicar em qualquer parte da linha alterna a presenca, nao so nas
        # frestas do Frame - os Labels cobrem quase toda a area visivel.
        for widget in (row, lbl_nome, lbl_turno, lbl_data, lbl_badge):
            widget.bind("<Button-1>", lambda e: toggle())

    def _atualizar_contadores(self):
        total    = len(self.reservas)
        presentes = sum(1 for r in self.reservas if r.presente)
        self._var_total.set(str(total))
        self._var_presente.set(str(presentes))
        self._var_ausente.set(str(total - presentes))

    #  Ações dos botões 
    def _marcar_todos(self):
        for r in self._reservas_filtradas():
            r.presente = True
        self._atualizar_contadores()
        self._renderizar_lista()

    def _limpar_todos(self):
        # Mesmo escopo de "_marcar_todos": com um filtro ativo, so afeta as
        # reservas visiveis na tela - evita apagar marcacoes escondidas pelo filtro.
        alvo = self._reservas_filtradas()
        pergunta = ("Limpar as presenças visíveis (filtro ativo)?"
                    if len(alvo) != len(self.reservas)
                    else "Limpar todas as presenças marcadas?")
        if not messagebox.askyesno("Confirmar", pergunta):
            return
        for r in alvo:
            r.presente = False
        self._atualizar_contadores()
        self._renderizar_lista()

    def _exportar_csv(self):
        if not self.reservas:
            messagebox.showwarning("Aviso", "Nenhuma reserva carregada.")
            return

        data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
        sugerido  = f"relatorio_{data_hora}.csv"
        caminho   = filedialog.asksaveasfilename(
            title="Salvar relatório",
            defaultextension=".csv",
            initialfile=sugerido,
            filetypes=[("CSV", "*.csv")])

        if not caminho:
            return

        try:
            presentes = sum(1 for r in self.reservas if r.presente)
            with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["nome", "turno", "data", "situacao"])
                for r in self.reservas:
                    writer.writerow([r.nome, r.turno, r.data,
                                     "Presente" if r.presente else "Ausente"])
                writer.writerow([])
                writer.writerow(["Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
                writer.writerow(["Total", len(self.reservas)])
                writer.writerow(["Presentes", presentes])
                writer.writerow(["Ausentes", len(self.reservas) - presentes])

            messagebox.showinfo("Exportado!", f"Relatório salvo em:\n{caminho}")
        except Exception as e:
            messagebox.showerror("Erro ao exportar", str(e))

    def _ver_resumo(self):
        if not self.reservas:
            messagebox.showwarning("Aviso", "Nenhuma reserva carregada.")
            return

        presentes = [r for r in self.reservas if r.presente]
        ausentes  = [r for r in self.reservas if not r.presente]

        janela = tk.Toplevel(self)
        janela.title("Resumo da conferência")
        janela.geometry("500x500")
        janela.configure(bg=COR_FUNDO)

        tk.Label(janela, text="Resumo da conferência",
                 font=FONT_TITULO, bg=COR_FUNDO, fg=COR_TEXTO,
                 pady=16).pack()

        txt = tk.Text(janela, font=FONT_MONO, bg=COR_CARD,
                      fg=COR_TEXTO, relief="solid", bd=1,
                      padx=12, pady=12, wrap="word")
        txt.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        linhas = [
            f"Data/hora: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            f"Total de reservas: {len(self.reservas)}",
            f"Presentes: {len(presentes)}",
            f"Ausentes:  {len(ausentes)}",
            "",
            "─── PRESENTES ─────────────────────────────",
        ]
        for r in presentes:
            linhas.append(f"  ✓  {r.nome:<30}  {r.turno}")

        linhas += ["", "─── AUSENTES ──────────────────────────────"]
        for r in ausentes:
            linhas.append(f"  ✗  {r.nome:<30}  {r.turno}")

        txt.insert("1.0", "\n".join(linhas))
        txt.config(state="disabled")

  
    def _on_frame_configure(self, _):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")



if __name__ == "__main__":
    app = App()
    app.mainloop()