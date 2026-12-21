import customtkinter as ctk
from datetime import datetime, timedelta
import pygame
import os
import shutil
from tkinter import filedialog, messagebox
import json
from PIL import Image


PASTA_PROGRAMA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_ROTINA = os.path.join(PASTA_PROGRAMA, "rotina.json")

PASTA_LOGOS = os.path.join(PASTA_PROGRAMA, "logos")
PASTA_AUDIOS = os.path.join(PASTA_PROGRAMA, "audios")
PASTA_REMOVIDOS = os.path.join(PASTA_PROGRAMA, "removidos")
os.makedirs(PASTA_AUDIOS, exist_ok=True)
os.makedirs(PASTA_REMOVIDOS, exist_ok=True)
os.makedirs(PASTA_LOGOS, exist_ok=True)
ARQUIVO_LOGO = os.path.join(PASTA_LOGOS, "logo.png")
ARQUIVO_LOGO2 = os.path.join(PASTA_LOGOS, "Logo_cfn.png")

pygame.mixer.init()
pygame.init()

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
TODOS = tuple(range(7))
UTEIS = tuple(range(5))
ROTINA = []
SEMANA_PT = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
             "sexta-feira", "sábado", "domingo"]

def salvar_rotina():
    with open(ARQUIVO_ROTINA, "w", encoding="utf-8") as f:
        json.dump(ROTINA, f, ensure_ascii=False, indent=2)
def carregar_rotina():
    if not os.path.exists(ARQUIVO_ROTINA):
        return
    try:
        with open(ARQUIVO_ROTINA, "r", encoding="utf-8") as f:
            dados = json.load(f)
        ROTINA.clear()
        ROTINA.extend([h, n, a, tuple(d)] for h, n, a, d in dados)
    except Exception as e:
        print(f"Erro ao ler rotina.json: {e}")
carregar_rotina()

def em(hhmm, ref):
    h, m = map(int, hhmm.split(":"))
    return ref.replace(hour=h, minute=m, second=0, microsecond=0)


def proximo(now):
    """Próximo evento de hoje; se acabou o dia, o primeiro de amanhã."""
    if not ROTINA:
        return None, None
    for ev in ROTINA:
        if now.weekday() in ev[3] and em(ev[0], now) > now:
            return ev, em(ev[0], now)
    amanha = now + timedelta(days=1)
    for ev in ROTINA:
        if amanha.weekday() in ev[3]:
            return ev, em(ev[0], amanha)
    return ROTINA[0], em(ROTINA[0][0], amanha)


def contagem(td):
    s = max(int(td.total_seconds()), 0)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def dias_txt(dias):
    if len(dias) == 7:
        return "Diário"
    if tuple(dias) == UTEIS:
        return "Seg–Sex"
    if tuple(dias) == (5, 6):
        return "Sáb–Dom"
    return ", ".join(DIAS[d] for d in dias)

def carregar_logo(arquivo, altura):
    if not os.path.exists(arquivo):
        return None
    img = Image.open(arquivo)
    largura = int(altura * img.width / img.height)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(largura, altura))


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Fonoclama")
        self.geometry("1250x760")
        self.minsize(1150, 640)

        self.live = []  # funções que atualizam widgets a cada tick
        self.ja_tocou = set()
        self.tocando = None
        self.vol = 80
        self.aba_atual = "Hoje"
        pygame.mixer.music.set_volume(self.vol / 100)
        self.status = ctk.StringVar(value="⏹  Parado")
        self.atual = None
        self.layouts = {
            "Painel": self.build_painel,
            "Rotina": self.build_abas,
            "Operador": self.build_operador,
            "Linha do tempo": self.build_timeline,
            "Modo TV": self.build_tv,
            "Sobre": self.build_sobre, #informacoes sobre o desenvolvedor
        }

        # ---- barra superior ----
        top = ctk.CTkFrame(self, corner_radius=0)
        top.pack(fill="x")
        ctk.CTkLabel(top, text="🔔 Fonoclama",
                     font=("Segoe UI", 18, "bold")).pack(side="left", padx=15, pady=12)
        self.seg = ctk.CTkSegmentedButton(top, values=list(self.layouts),
                                          command=self.show)
        self.seg.pack(side="left", padx=20)
        self.sw = ctk.CTkSwitch(top, text="Modo escuro", command=self.toggle_tema)
        self.sw.select()
        self.sw.pack(side="right", padx=15)

        # ---- área de pré-visualização ----
        self.preview = ctk.CTkFrame(self)
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)

        self.seg.set("Painel")
        self.show("Painel")
        self.tick()

    # ------------------------------------------------------------------
    # infraestrutura
    # ------------------------------------------------------------------
    def show(self, nome):
        self.atual = nome
        self.live = []
        for w in self.preview.winfo_children():
            w.destroy()
        self.preview.configure(fg_color=ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        self.layouts[nome](self.preview)

        agora = datetime.now()          
        for fn in list(self.live):
            try:
                fn(agora)
            except Exception as e:
                print("Erro ao preencher:", e)

    def tick(self):
        now = datetime.now()
        try:
            self.checar_agenda(now)
        except Exception as e:
            print("Erro na agenda:", e)
        for fn in list(self.live):
            try:
                fn(now)
            except Exception as e:
                print("Erro no tick:", e)
        self.after(500, self.tick)
        if not pygame.mixer.music.get_busy() and self.status.get().startswith("▶"):
            self.status.set("⏹ Parado")

    def checar_agenda(self, now):
        hhmm_agora = now.strftime("%H:%M")
        hoje = now.date()
        for hhmm, nome, arquivo, dias in ROTINA:
            if hhmm != hhmm_agora:
                continue
            if now.weekday() not in dias:
                continue
            chave = (hoje, hhmm, nome)
            if chave in self.ja_tocou:
                continue
            self.ja_tocou.add(chave)
            self.tocar_arquivo(arquivo, nome)

    def toggle_tema(self):
        ctk.set_appearance_mode("dark" if self.sw.get() else "light")

    def tocar_arquivo(self, arquivo, nome=""):
        caminho = os.path.join(PASTA_AUDIOS, os.path.basename(arquivo))
        if not os.path.exists(caminho):
            self.status.set(f"⚠ Áudio não encontrado: {arquivo}")
            return
        try:
            pygame.mixer.music.load(caminho)
            pygame.mixer.music.set_volume(self.vol / 100)
            pygame.mixer.music.play()
            self.tocando = nome or arquivo
            self.status.set(f"▶ Tocando: {nome or arquivo}")
        except Exception as e:
            self.status.set(f"⚠ Erro ao reproduzir: {e}")

    def tocar(self, nome):
        for hhmm, evento, arquivo, dias in ROTINA:
            if evento == nome:
                self.tocar_arquivo(arquivo, nome)
                return

    def parar(self):
        pygame.mixer.music.stop()
        self.tocando = None
        self.status.set("⏹ Parado")

    def parar_toque(self, nome):
        if self.tocando == nome:
            self.parar()

    def mudar_volume(self, valor):
        self.vol = float(valor)
        pygame.mixer.music.set_volume(self.vol / 100)

    def excluir_toque(self, i):
        ev = ROTINA[i]
        if not messagebox.askyesno("Excluir toque",
                               f"Excluir '{ev[1]}' ({ev[0]})?"):
            return
        arquivo = ev[2]
        ROTINA.pop(i)
        salvar_rotina()

        if not any(t[2] == arquivo for t in ROTINA):
            origem = os.path.join(PASTA_AUDIOS, arquivo)
            if os.path.exists(origem):
                base, ext = os.path.splitext(arquivo)
                carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
                destino = os.path.join(PASTA_REMOVIDOS, f"{base}_{carimbo}{ext}")
                try:
                    shutil.move(origem, destino)
                except OSError as e:
                    messagebox.showwarning(
                        "Áudio não movido",
                        f"O toque foi excluído, mas o arquivo ficou em audios/:\n{e}")
        self.show(self.atual)

    def alternar_dia(self, i, d):
        dias = set(ROTINA[i][3])
        if d in dias:
            if len(dias) == 1:
                messagebox.showwarning("Atenção", "O toque precisa ter pelo menos um dia.")
                return
            dias.remove(d)
        else:
            dias.add(d)
        ROTINA[i][3] = tuple(sorted(dias))
        salvar_rotina()
        self.show(self.atual)

    # ------------------------------------------------------------------
    # blocos reutilizáveis
    # ------------------------------------------------------------------
    def lista_rotina(self, parent, now, altura=None, excluir=False):
        box = ctk.CTkScrollableFrame(parent, height=altura or 200)
        prox, _ = proximo(now)
        for i, (hhmm, nome, arq, dias) in enumerate(ROTINA):
            hoje = now.weekday() in dias
            passou = em(hhmm, now) < now
            if not hoje:
                badge, cor = "— não é hoje", "gray50"
            elif i == ROTINA.index(prox) and not passou:
                badge, cor = "⏭ Próximo", "#1f6aa5"
            elif passou:
                badge, cor = "✔ Tocado", "gray50"
            else:
                badge, cor = "⏳ Pendente", "gray50"
            row = ctk.CTkFrame(box)
            row.pack(fill="x", pady=3, padx=3)
            ctk.CTkLabel(row, text=hhmm, font=("Consolas", 20, "bold"),
                         width=80).pack(side="left", padx=8, pady=8)
            col = ctk.CTkFrame(row, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(col, text=nome, anchor="w",
                         font=("Segoe UI", 14, "bold")).pack(anchor="w")
            ctk.CTkLabel(col, text=f"{arq}  •  {dias_txt(dias)}", anchor="w",
                         text_color="gray60").pack(anchor="w")
            ctk.CTkLabel(row, text=badge, text_color=cor, width=110).pack(side="left")
            ctk.CTkButton(row, text="▶", width=36,
                          command=lambda n=nome: self.tocar(n)).pack(side="left", padx=8)
            if excluir:
                ctk.CTkButton(row, text="■", width=36, fg_color="#b03a3a",
                  hover_color="#8a2d2d",
                  command=lambda n=nome: self.parar_toque(n)).pack(side="left", padx=(0, 8))
                ctk.CTkButton(row, text="🗑", width=36, fg_color="#b03a3a",
                              hover_color="#8a2d2d",
                              command=lambda i=i: self.excluir_toque(i)).pack(side="left", padx=(0, 8))
        return box

    def controles(self, parent, grande=False):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        h = 90 if grande else 40
        fonte = ("Segoe UI", 26 if grande else 14, "bold")
        ctk.CTkButton(f, text="▶  TOCAR AGORA" if grande else "▶ Tocar", height=h,
                      font=fonte, fg_color="#2e8b57", hover_color="#236b43",
                      command=self.tocar_proximo).pack(
            side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(f, text="■  PARAR" if grande else "■ Parar", height=h,
                      font=fonte, fg_color="#b03a3a", hover_color="#8a2d2d",
                      command=self.parar).pack(side="left", fill="x", expand=True, padx=5)
        return f

    def tocar_proximo(self):
        ev, _ = proximo(datetime.now())
        if ev is None:
            self.status.set("⚠ Nenhum toque cadastrado")
            return
        self.tocar_arquivo(ev[2], ev[1])

    def volume(self, parent):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        ctk.CTkLabel(f, text="🔊 Volume").pack(side="left", padx=8)
        sl = ctk.CTkSlider(f, from_=0, to=100, command=self.mudar_volume)
        sl.set(self.vol)    # mostra a posição guardada
        sl.pack(side="left", fill="x", expand=True, padx=8)
        return f

    def linha_logos(self, parent, altura, arquivos=(ARQUIVO_LOGO, ARQUIVO_LOGO2)):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        self._logos = []
        for arq in arquivos:
            ci = carregar_logo(arq, altura)
            if ci:
                self._logos.append(ci)
                ctk.CTkLabel(f, image=ci, text="").pack(side="left", padx=15)
        return f

    # ------------------------------------------------------------------
    # LAYOUT 1: PAINEL
    # ------------------------------------------------------------------
    def build_painel(self, p):
        p.grid_columnconfigure(0, weight=3)
        p.grid_columnconfigure(1, weight=2)
        p.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(p)
        head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=10)

        self.linha_logos(head, 60, (ARQUIVO_LOGO,)).pack(side="left", padx=(20, 0), pady=10)

        clock = ctk.CTkLabel(head, font=("Segoe UI", 38, "bold"))
        clock.pack(side="left", padx=20, pady=10)
        data = ctk.CTkLabel(head, font=("Segoe UI", 15), text_color="gray60")
        data.pack(side="left")
        ctk.CTkLabel(head, textvariable=self.status,
                     font=("Segoe UI", 15, "bold")).pack(side="right", padx=20)

        now = datetime.now()
        ctk.CTkLabel(p, text="Rotina de hoje",
                     font=("Segoe UI", 16, "bold")).grid(row=1, column=0, sticky="nw", padx=15)
        self.lista_rotina(p, now).grid(row=1, column=0, sticky="nsew",
                                       padx=10, pady=(35, 10))

        side = ctk.CTkFrame(p)
        side.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        ctk.CTkLabel(side, text="PRÓXIMO TOQUE",
                     text_color="gray60").pack(pady=(20, 0))
        nome = ctk.CTkLabel(side, font=("Segoe UI", 20, "bold"), wraplength=330)
        nome.pack(pady=5)
        cont = ctk.CTkLabel(side, font=("Consolas", 40, "bold"), text_color="#1f9fff")
        cont.pack(pady=5)
        self.controles(side).pack(fill="x", padx=10, pady=20)
        self.volume(side).pack(fill="x", padx=10)

        def upd(n):
            clock.configure(text=n.strftime("%H:%M:%S"))
            data.configure(text=f"{SEMANA_PT[n.weekday()]}, {n:%d/%m/%Y}")
            ev, t = proximo(n)
            if ev is None:
               nome.configure(text="Nenhum toque cadastrado")
               cont.configure(text="--:--:--")
               return
            nome.configure(text=f"{ev[0]} - {ev[1]}")
            cont.configure(text=contagem(t - n))
        self.live.append(upd)


    # ------------------------------------------------------------------
    # LAYOUT 2: ABAS
    # ------------------------------------------------------------------
    def build_abas(self, p):
        tabs = ctk.CTkTabview(p, command=lambda: setattr(self, "aba_atual", tabs.get()))
        tabs.pack(fill="both", expand=True, padx=10, pady=10)
        for n in ("Hoje", "Agenda semanal", "Biblioteca"):
            tabs.add(n)
        tabs.set(self.aba_atual)

        # Hoje
        t = tabs.tab("Hoje")
        topo = ctk.CTkFrame(t, fg_color="transparent")
        topo.pack(fill="x")
        clock = ctk.CTkLabel(topo, text=datetime.now().strftime("%H:%M:%S"),
                             font=("Segoe UI", 26, "bold"))
        clock.pack(side="left", padx=10)
        ctk.CTkLabel(topo, textvariable=self.status).pack(side="right", padx=10)
        self.live.append(lambda n: clock.configure(text=n.strftime("%H:%M:%S")))
        self.lista_rotina(t, datetime.now(), excluir=True).pack(fill="both", expand=True, pady=8)
        self.volume(t).pack(fill="x", padx=10, pady=(0, 5))
        # Agenda semanal
        s = tabs.tab("Agenda semanal")
        grade = ctk.CTkFrame(s)
        grade.pack(fill="both", expand=True, padx=5, pady=5)
        ctk.CTkLabel(grade, text="Horário", font=("Segoe UI", 13, "bold")).grid(
            row=0, column=0, padx=6, pady=6)
        for c, d in enumerate(DIAS, 1):
            grade.grid_columnconfigure(c, weight=1)
            ctk.CTkLabel(grade, text=d, font=("Segoe UI", 13, "bold")).grid(
                row=0, column=c, padx=4, pady=6)
        for i, (hhmm, nm, _, dias) in enumerate(ROTINA):
            ctk.CTkLabel(grade, text=f"{hhmm}\n{nm}", justify="left").grid(
                row=i + 1, column=0, padx=6, pady=3, sticky="w")
            for c in range(7):
                on = c in dias
                cel = ctk.CTkLabel(grade, text="🔔" if on else "—", corner_radius=6,
                                   fg_color="#1f6aa5" if on else "transparent")
                cel.grid(row=i + 1, column=c + 1, padx=4, pady=3, sticky="nsew")
                cel.bind("<Button-1>", lambda e, i=i, c=c: self.alternar_dia(i, c))

        # Biblioteca
        def add_audio():
            from tkinter import filedialog
            caminho_completo = filedialog.askopenfilename(
                title="Selecione o arquivo .mp3",
                filetypes=[("Arquivos de Áudio", "*.mp3")]
            )
            if not caminho_completo:
                return
            
            nome_arquivo = os.path.basename(caminho_completo)
            destino = os.path.join(PASTA_AUDIOS, nome_arquivo)

            if os.path.exists(destino):
                if not messagebox.askyesno(
                    "Áudio já existe",
                    f"Já existe '{nome_arquivo}' na biblioteca.\n"
                    "Substituir? Todos os toques que usam esse arquivo vão tocar a nova versão."):
                    return
            try:
                shutil.copy2(caminho_completo, destino)
            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível copiar o áudio:\n{e}")
                return

            popup = ctk.CTkToplevel(self)
            popup.title("Configurar Toque")
            popup.geometry("480x400")
            popup.resizable(False, False)
            popup.lift()
            popup.attributes("-topmost", True)

            ctk.CTkLabel(popup, text=f"🎵 {nome_arquivo}", font=("Segoe UI", 14, "bold"), text_color="#1f6aa5").pack(pady=10)

            ctk.CTkLabel(popup, text="Nome do Evento:").pack(anchor="w", padx=25)
            txt_nome = ctk.CTkEntry(popup, width=330, placeholder_text="Ex: Almoço de Sexta")
            txt_nome.pack(pady=(2, 10))

            ctk.CTkLabel(popup, text="Horário (HH:MM):").pack(anchor="w", padx=25)
            txt_hora = ctk.CTkEntry(popup, width=330, placeholder_text="Ex: 12:00")
            txt_hora.pack(pady=(2, 15))

            ctk.CTkLabel(popup, text="Dias da semana").pack(anchor="w", padx=25)
            vars_dias = [ctk.IntVar(value=1) for _ in DIAS]

            linha = ctk.CTkFrame(popup, fg_color="transparent")
            linha.pack(pady=(2, 5))
            for i, d in enumerate(DIAS):
                  ctk.CTkCheckBox(linha, text=d, variable=vars_dias[i],
                                    width=50, checkbox_width=20, checkbox_height=20).pack(side="left", padx=3)

            def marcar(selecao):
                    for i,v in enumerate(vars_dias):
                        v.set(1 if i in selecao else 0)

            atalhos = ctk.CTkFrame(popup, fg_color="transparent")
            atalhos.pack(pady=(0, 10))
            ctk.CTkButton(atalhos, text="Todos", width=90,
                              command=lambda: marcar(TODOS)).pack(side="left", padx=4)
            ctk.CTkButton(atalhos, text="Seg-Sex", width=90,
                              command=lambda: marcar(UTEIS)).pack(side="left", padx=4)
            ctk.CTkButton(atalhos, text="Sáb-Dom", width=90,
                              command=lambda: marcar((5, 6))).pack(side="left", padx=4)
                
            def salvar_e_fechar():
                    nome = txt_nome.get().strip()
                    hora = txt_hora.get().strip()

                    if not nome or not hora:
                        return
                    try:
                        hora = datetime.strptime(hora, "%H:%M").strftime("%H:%M")
                    except ValueError:
                        messagebox.showerror("Horário inválido", "Use o formato HH:MM, ex: 12:00", parent=popup)
                        return
                    dias = tuple(i for i, v in enumerate(vars_dias) if v.get())
                    if not dias:
                        messagebox.showerror("Sem dias", "Marque pelo menos um dia da semana.", parent=popup)
                        return
                    
                    ROTINA.append([hora, nome, nome_arquivo, dias])
                    ROTINA.sort(key=lambda x: x[0])
                    salvar_rotina()
                    popup.destroy()
                    self.show(self.atual)
            ctk.CTkButton(popup, text="Adicionar à Rotina", fg_color="#2e8b57", 
                                  hover_color="#236b43", command=salvar_e_fechar).pack(pady=5)
                
        b = tabs.tab("Biblioteca")
        bar = ctk.CTkFrame(b, fg_color="transparent")
        bar.pack(fill="x")

        ctk.CTkButton(bar, text="➕ Adicionar áudio", command=add_audio, width=150).pack(side="left", padx=5)
        ctk.CTkEntry(bar, placeholder_text="Buscar...").pack(
            side="left", fill="x", expand=True, padx=5)
        lib = ctk.CTkScrollableFrame(b)
        lib.pack(fill="both", expand=True, pady=8)
        for i, (_, nome, arq, _) in enumerate(ROTINA):
            r = ctk.CTkFrame(lib)
            r.pack(fill="x", pady=3)
            ctk.CTkLabel(r, text=f"🎵 {arq}", width=220, anchor="w").pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(r, text=nome, text_color="gray60").pack(side="left")
            ctk.CTkButton(r, text="🗑", width=36, fg_color="#b03a3a",
                          hover_color="#8a2d2d",
                          command=lambda i=i: self.excluir_toque(i)).pack(side="right", padx=(0, 8))
            ctk.CTkButton(r, text="▶ Testar", width=80,
                          command=lambda n=nome: self.tocar(n)).pack(side="right", padx=8)


    # ------------------------------------------------------------------
    # LAYOUT 3: OPERADOR
    # ------------------------------------------------------------------

    def build_operador(self, p):
        centro = ctk.CTkFrame(p, fg_color="transparent")
        centro.pack(expand=True, fill="both", padx=30, pady=20)

        # linha com logo + relógio lado a lado
        topo = ctk.CTkFrame(centro, fg_color="transparent")
        topo.pack(pady=(10, 0))

        self.linha_logos(topo, 80, (ARQUIVO_LOGO2,)).pack(side="left", padx=(0, 20))

        clock = ctk.CTkLabel(topo, font=("Segoe UI", 84, "bold"))
        clock.pack(side="left")

        data = ctk.CTkLabel(centro, font=("Segoe UI", 18), text_color="gray60")
        data.pack()

        card = ctk.CTkFrame(centro)
        card.pack(fill="x", pady=20)
        nome = ctk.CTkLabel(card, font=("Segoe UI", 24, "bold"))
        nome.pack(pady=(15, 0))
        cont = ctk.CTkLabel(card, font=("Consolas", 32), text_color="#1f9fff")
        cont.pack(pady=(0, 15))

        ctk.CTkLabel(centro, textvariable=self.status,
                     font=("Segoe UI", 18, "bold")).pack(pady=5)
        self.controles(centro, grande=True).pack(fill="x", pady=10)
        self.volume(centro).pack(fill="x", pady=5)

        def upd(n):
            clock.configure(text=n.strftime("%H:%M:%S"))
            data.configure(text=f"{SEMANA_PT[n.weekday()]}, {n:%d/%m/%Y}")
            ev, t = proximo(n)
            if ev is None:
                nome.configure(text="Nenhum toque cadastrado")
                cont.configure(text="--:--:--")
                return
            nome.configure(text=f"Próximo: {ev[0]} — {ev[1]}")
            cont.configure(text=f"faltam {contagem(t - n)}")
        self.live.append(upd)

    # ------------------------------------------------------------------
    # LAYOUT 4: LINHA DO TEMPO
    # ------------------------------------------------------------------
    def build_timeline(self, p):
        head = ctk.CTkFrame(p, fg_color="transparent")
        head.pack(fill="x", padx=15, pady=(15, 5))
        clock = ctk.CTkLabel(head, font=("Segoe UI", 30, "bold"))
        clock.pack(side="left")
        ctk.CTkLabel(head, textvariable=self.status,
                     font=("Segoe UI", 14, "bold")).pack(side="right")

        # faixa de 24h
        faixa = ctk.CTkFrame(p, height=70)
        faixa.pack(fill="x", padx=20, pady=(15, 5))
        barra = ctk.CTkFrame(faixa, height=8, fg_color="gray40")
        barra.place(relx=0.02, rely=0.5, relwidth=0.96, anchor="w")
        for h in (0, 6, 12, 18, 24):
            ctk.CTkLabel(faixa, text=f"{h:02d}h", text_color="gray60").place(
                relx=0.02 + 0.96 * h / 24, rely=0.88, anchor="center")
        for hhmm, nome, _, _ in ROTINA:
            hh, mm = map(int, hhmm.split(":"))
            x = 0.02 + 0.96 * (hh * 60 + mm) / 1440
            ctk.CTkLabel(faixa, text="", width=16, height=16, corner_radius=8,
                         fg_color="#1f6aa5").place(relx=x, rely=0.5, anchor="center")
        agora = ctk.CTkFrame(faixa, width=3, height=50, fg_color="#e04040")
        agora.place(relx=0.02, rely=0.5, anchor="center")

        # lista vertical estilo timeline
        box = ctk.CTkScrollableFrame(p)
        box.pack(fill="both", expand=True, padx=15, pady=10)
        for i, (hhmm, nome, arq, dias) in enumerate(ROTINA):
            r = ctk.CTkFrame(box, fg_color="transparent")
            r.pack(fill="x")
            ctk.CTkLabel(r, text=hhmm, font=("Consolas", 18, "bold"),
                         width=70).pack(side="left", padx=5)
            ctk.CTkLabel(r, text="●", text_color="#1f6aa5",
                         font=("Segoe UI", 18)).pack(side="left")
            card = ctk.CTkFrame(r)
            card.pack(side="left", fill="x", expand=True, padx=10, pady=6)
            ctk.CTkLabel(card, text=nome, font=("Segoe UI", 14, "bold")).pack(
                side="left", padx=12, pady=10)
            ctk.CTkLabel(card, text=dias_txt(dias),
                         text_color="gray60").pack(side="left")
            ctk.CTkButton(card, text="▶", width=36,
                          command=lambda n=nome: self.tocar(n)).pack(side="right", padx=8)
            if i < len(ROTINA) - 1:
                ctk.CTkLabel(box, text="│", text_color="gray50").pack(anchor="w", padx=107)

        def upd(n):
            clock.configure(text=n.strftime("%H:%M:%S"))
            clock.configure(text=n.strftime("%H:%M:%S"))
            x = 0.02 + 0.96 * (n.hour * 60 + n.minute) / 1440
            agora.place(relx=x, rely=0.5, anchor="center")
        upd(datetime.now())
        self.live.append(upd)

    # ------------------------------------------------------------------
    # LAYOUT 6: MODO TV
    # ------------------------------------------------------------------
    def build_tv(self, p):
        p.configure(fg_color=("#e8eef5", "#0d1117"))

        head = ctk.CTkFrame(p, fg_color="transparent")
        head.pack(fill="x", padx=30, pady=(20, 5))
        self.linha_logos(head, 80, (ARQUIVO_LOGO2,)).pack(side="left", padx=(0, 20))
        clock = ctk.CTkLabel(head, font=("Segoe UI", 72, "bold"))
        clock.pack(side="left")
        dcol = ctk.CTkFrame(head, fg_color="transparent")
        dcol.pack(side="right")
        data = ctk.CTkLabel(dcol, font=("Segoe UI", 22), anchor="e")
        data.pack(anchor="e")
        ctk.CTkLabel(dcol, textvariable=self.status, font=("Segoe UI", 18, "bold"),
                     text_color="#2ecc71").pack(anchor="e")

        lista = ctk.CTkFrame(p, fg_color="transparent")
        lista.pack(fill="both", expand=True, padx=30, pady=10)
        linhas = []
        for ev in ROTINA:
            row = ctk.CTkFrame(lista, corner_radius=12)
            row.pack(fill="x", pady=5)
            ctk.CTkLabel(row, text=ev[0], font=("Consolas", 34, "bold"),
                         width=140).pack(side="left", padx=15, pady=10)
            ctk.CTkLabel(row, text=ev[1], font=("Segoe UI", 26)).pack(side="left")
            tag = ctk.CTkLabel(row, text="", font=("Segoe UI", 20, "bold"),
                               width=260, anchor="e")
            tag.pack(side="right", padx=20)
            linhas.append((ev, row, tag))

        def upd(n):
            clock.configure(text=n.strftime("%H:%M:%S"))
            data.configure(text=f"{SEMANA_PT[n.weekday()]}\n{n:%d/%m/%Y}")
            prox, t = proximo(n)
            for ev, row, tag in linhas:
                hoje = n.weekday() in ev[3]
                if ev == prox:
                    row.configure(fg_color="#1f6aa5")
                    tag.configure(text=f"⏭ em {contagem(t - n)}")
                elif hoje and em(ev[0], n) < n:
                    row.configure(fg_color=("gray85", "gray20"))
                    tag.configure(text="✔ tocado")
                else:
                    row.configure(fg_color=("gray90", "gray17"))
                    tag.configure(text="" if hoje else "— não é hoje")
        self.live.append(upd)

    # ------------------------------------------------------------------
    # LAYOUT 7: SOBRE
    # ------------------------------------------------------------------

    def build_sobre(self, p):
        centro = ctk.CTkFrame(p, fg_color="transparent")
        centro.place(relx=0.5, rely=0.5, anchor="center")

        self.linha_logos(centro, 80, (ARQUIVO_LOGO2,)).pack(pady=(0, 10))

        ctk.CTkLabel(centro, text="Fonoclama",
                     font=("Segoe UI", 32, "bold")).pack()
        ctk.CTkLabel(centro, text="Agendador Automático de Toques",
                     font=("Segoe UI", 16), text_color="gray60").pack(pady=(0, 20))

        ctk.CTkLabel(centro, text="Desenvolvido por: CB-FN-IF Matheus Tavares Gomes", font=("Segoe UI", 16)).pack(pady=2)
        ctk.CTkLabel(centro, text="Seção de Tecnologia da Informação / OM: CEFAN",
                     font=("Segoe UI", 14), text_color="gray60").pack(pady=2)
        ctk.CTkLabel(centro, text="Versão 1.0",
                     font=("Segoe UI", 14), text_color="gray60").pack(pady=(15, 0))


if __name__ == "__main__":
    App().mainloop()