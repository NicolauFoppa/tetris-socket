import ipaddress
import os
import random
import socket
import threading
import pygame

LARGURA, ALTURA = 160, 168
ESCALA = 4
TAM_BLOCO = 8
COLUNAS, LINHAS = 10, 20
EFEITO_LCD = True

PORTA = 13001
TIMEOUT = 5

ESCURO = (15, 56, 15)
MEDIO = (48, 98, 48)
CLARO = (139, 172, 15)
FUNDO = (155, 188, 15)
CINZA = (100, 112, 100)

S = [['.....',
      '.....',
      '..00.',
      '.00..',
      '.....'],
     ['.....',
      '..0..',
      '..00.',
      '...0.',
      '.....']]

Z = [['.....',
      '.....',
      '.00..',
      '..00.',
      '.....'],
     ['.....',
      '..0..',
      '.00..',
      '.0...',
      '.....']]

I = [['.....',
      '..0..',
      '..0..',
      '..0..',
      '..0..'],
     ['.....',
      '0000.',
      '.....',
      '.....',
      '.....']]

O = [['.....',
      '.....',
      '.00..',
      '.00..',
      '.....']]

J = [['.....',
      '.0...',
      '.000.',
      '.....',
      '.....'],
     ['.....',
      '..00.',
      '..0..',
      '..0..',
      '.....'],
     ['.....',
      '.....',
      '.000.',
      '...0.',
      '.....'],
     ['.....',
      '..0..',
      '..0..',
      '.00..',
      '.....']]

L = [['.....',
      '...0.',
      '.000.',
      '.....',
      '.....'],
     ['.....',
      '..0..',
      '..0..',
      '..00.',
      '.....'],
     ['.....',
      '.....',
      '.000.',
      '.0...',
      '.....'],
     ['.....',
      '.00..',
      '..0..',
      '..0..',
      '.....']]

T = [['.....',
      '..0..',
      '.000.',
      '.....',
      '.....'],
     ['.....',
      '..0..',
      '..00.',
      '..0..',
      '.....'],
     ['.....',
      '.....',
      '.000.',
      '..0..',
      '.....'],
     ['.....',
      '..0..',
      '.00..',
      '..0..',
      '.....']]

shapes = [S, Z, I, O, J, L, T]
CORES_PECAS = [MEDIO, ESCURO, CLARO, MEDIO, ESCURO, CLARO, MEDIO]


def carregar_fonte(tamanho):
    pasta = os.path.dirname(os.path.abspath(__file__))
    try:
        return pygame.font.Font(os.path.join(pasta, "PressStart2P-Regular.ttf"), tamanho)
    except FileNotFoundError:
        return pygame.font.Font(None, tamanho + 4)


JOGADORES = 2
MARGEM_X = (LARGURA * JOGADORES - LARGURA) // 2

pygame.init()
janela = pygame.display.set_mode((LARGURA * JOGADORES * ESCALA, ALTURA * ESCALA))
pygame.display.set_caption("Tetris")
tela = pygame.Surface((LARGURA, ALTURA))
quadro = pygame.Surface((LARGURA * JOGADORES, ALTURA))
relogio = pygame.time.Clock()
fonte = carregar_fonte(8)
pygame.key.set_repeat(400, 40)

estado = "menu"
rodando = True
tempo = 0.0

OPCOES = ["JOGAR", "SAIR"]
selecionada = 0

LETRAS = {
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "S": [".##", "#..", ".#.", "..#", "##."],
    "P": ["##.", "#.#", "##.", "#..", "#.."],
}

PILHA = [
    "X    XX   " + "XX    XXX    XX   X " + "   XXX   X",
    "XX XXXXX X" + "XXX XXXXXXX XXXXX XX" + "XX XXXXXXX",
]

LETRAS_NUMEROS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
DIGITOS_IP = "0123456789."


class CampoTexto:
    def __init__(self, x, y, limite=8, permitidos=LETRAS_NUMEROS):
        self.limite = limite
        self.permitidos = permitidos
        self.rect = pygame.Rect(x, y, limite * 8 + 8, 14)
        self.texto = ""
        self.ativo = True

    def evento(self, evento):
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            pos = (evento.pos[0] // ESCALA - MARGEM_X, evento.pos[1] // ESCALA)
            self.ativo = self.rect.collidepoint(pos)
        elif not self.ativo:
            return None
        elif evento.type == pygame.TEXTINPUT:
            for c in evento.text.upper():
                if c in self.permitidos and len(self.texto) < self.limite:
                    self.texto += c
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_BACKSPACE:
                self.texto = self.texto[:-1]
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return self.texto.strip()
        return None

    def desenhar(self, tempo):
        pygame.draw.rect(tela, FUNDO, self.rect)
        pygame.draw.rect(tela, ESCURO if self.ativo else MEDIO, self.rect, 1)
        img = fonte.render(self.texto, False, ESCURO)
        tela.blit(img, (self.rect.x + 4, self.rect.y + 3))

        if self.ativo and len(self.texto) < self.limite and int(tempo * 2) % 2 == 0:
            x = self.rect.x + 4 + img.get_width()
            pygame.draw.rect(tela, ESCURO, (x, self.rect.y + 3, 7, 7))

class Peca(object):
    def __init__(self, x, y, shape):
        self.x = x
        self.y = y
        self.shape = shape
        self.rotation = 0
        self.cor = CORES_PECAS[shapes.index(shape)]


def escrever(texto, cor, pos, centralizado=True):
    img = fonte.render(texto, False, cor)
    rect = img.get_rect(center=pos) if centralizado else img.get_rect(topleft=pos)
    tela.blit(img, rect)


def desenhar_bloco(x, y, cor, tam=TAM_BLOCO, superficie=None):
    if superficie is None:
        superficie = tela
    pygame.draw.rect(superficie, ESCURO, (x, y, tam, tam))
    pygame.draw.rect(superficie, cor, (x + 1, y + 1, tam - 2, tam - 2))
    pygame.draw.rect(superficie, FUNDO, (x + 2, y + 2, 1, 1))


def desenhar_titulo(texto, y, tam=6):
    x = (LARGURA - (len(texto) * 4 - 1) * tam) // 2
    for n, letra in enumerate(texto):
        cor = ESCURO if n % 2 == 0 else MEDIO
        for lin, linha in enumerate(LETRAS[letra]):
            for col, c in enumerate(linha):
                if c == "#":
                    desenhar_bloco(x + col * tam, y + lin * tam, cor, tam)
        x += 4 * tam


def desenhar_seta(x, y):
    for i in range(7):
        pygame.draw.rect(tela, ESCURO, (x, y + i, 4 - abs(3 - i), 1))


def desenhar_moldura(rect, dupla=True):
    pygame.draw.rect(tela, FUNDO, rect)
    pygame.draw.rect(tela, ESCURO, rect, 1)
    if dupla:
        pygame.draw.rect(tela, ESCURO, rect.inflate(-4, -4), 1)


def desenhar_tijolo(x, y):
    pygame.draw.rect(tela, MEDIO, (x, y, 8, 8))
    pygame.draw.line(tela, ESCURO, (x, y + 3), (x + 7, y + 3))
    pygame.draw.line(tela, ESCURO, (x, y + 7), (x + 7, y + 7))
    pygame.draw.line(tela, ESCURO, (x + 5, y), (x + 5, y + 2))
    pygame.draw.line(tela, ESCURO, (x + 1, y + 4), (x + 1, y + 6))


def criar_efeito_lcd():
    camada = pygame.Surface(janela.get_size(), pygame.SRCALPHA)
    cor = (*ESCURO, 30)
    for x in range(0, janela.get_width(), ESCALA):
        pygame.draw.line(camada, cor, (x, 0), (x, janela.get_height()))
    for y in range(0, janela.get_height(), ESCALA):
        pygame.draw.line(camada, cor, (0, y), (janela.get_width(), y))
    return camada


def ip_valido(texto):
    try:
        ipaddress.IPv4Address(texto)
        return True
    except ValueError:
        return False


conexaoP1 = None
conexaoP2 = None
conectando = False
seed = None
status = "ENTER: CONECTAR"


def convert_shape_format(piece):
    positions = []
    shape_format = piece.shape[piece.rotation % len(piece.shape)]

    for i, line in enumerate(shape_format):
        row = list(line)
        for j, column in enumerate(row):
            if column == '0':
                positions.append((piece.x + j, piece.y + i))

    for i, pos in enumerate(positions):
        positions[i] = (pos[0] - 2, pos[1] -4)
    return positions

def valid_space(piece, grid):
    for x, y in convert_shape_format(piece):
        if x < 0 or x >= COLUNAS or y >= LINHAS:
            return False
        if y >= 0 and grid[y][x] is not None:
            return False
    return True


def criar_grade(travadas):
    grade = [[None for _ in range(COLUNAS)] for _ in range(LINHAS)]
    for (x, y), cor in travadas.items():
        grade[y][x] = cor
    return grade


def limpar_linhas(grade, travadas):
    cheias = [y for y in range(LINHAS) if None not in grade[y]]
    if not cheias:
        return 0

    novas = {}
    for (x, y), cor in travadas.items():
        if y in cheias:
            continue
        desce = sum(1 for c in cheias if c > y)
        novas[(x, y + desce)] = cor
    travadas.clear()
    travadas.update(novas)
    return len(cheias)


def conectar(ip):
    global conexaoP1, conectando, status, conexaoP2, seed
    soqueteP1 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    soqueteP1.settimeout(TIMEOUT)
    soqueteP2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    soqueteP2.settimeout(TIMEOUT)
    try:
        soqueteP1.connect((ip, PORTA))
        soqueteP1.settimeout(None)
        conexaoP1 = soqueteP1
      
        soqueteP2.connect((ip, PORTA))
        soqueteP2.settimeout(None)
        conexaoP2 = soqueteP2

        threading.Thread(target=receber, args=(conexaoP1, jogos[0]), daemon=True).start()
        threading.Thread(target=receber, args=(conexaoP2, jogos[1]), daemon=True).start()
        status = "AGUARDANDO SEED"
    except ConnectionRefusedError:
        status = "CONEXAO RECUSADA"
    except socket.timeout:
        status = "SEM RESPOSTA"
    except OSError:
        status = "ERRO DE REDE"

    if conexaoP1 is None or conexaoP2 is None:
        soqueteP1.close()
        soqueteP2.close()
        campo.ativo = True
    conectando = False

def receber(soquete, jogo):
    global seed, status
    buffer = ""
    while True:
        try:
            dados = soquete.recv(1024).decode('utf-8')
        except OSError:
            break
        if not dados:
            break
        buffer += dados
        while "\n" in buffer:
            mensagem, buffer = buffer.split("\n", 1)
            mensagem = mensagem.strip()
            if mensagem.startswith("START:"):
                if jogo is jogos[0]:
                    seed = int(mensagem.split(":", 1)[1])
            elif mensagem.startswith("FIM:"):
                jogo.resultado = mensagem.split(":", 1)[1]
            elif mensagem.startswith("LIXO:"):
                try:
                    _, qtd, buraco = mensagem.split(":")
                    jogo.lixo_pendente.append((int(qtd), int(buraco)))
                except ValueError:
                    pass
            elif mensagem == "OPONENTE_SAIU":
                status = "OPONENTE SAIU"
    status = "DESCONECTADO"


efeito_lcd = criar_efeito_lcd()


# menu

def escolher(opcao):
    global estado, rodando, status
    if opcao == "JOGAR":
        estado = "ip"
        campo.ativo = True
        status = "ENTER: CONECTAR"
    elif opcao == "SAIR":
        rodando = False


def eventos_menu(evento):
    global selecionada, tempo
    if evento.type != pygame.KEYDOWN:
        return
    if evento.key in (pygame.K_UP, pygame.K_w):
        selecionada = (selecionada - 1) % len(OPCOES)
        tempo = 0
    elif evento.key in (pygame.K_DOWN, pygame.K_s):
        selecionada = (selecionada + 1) % len(OPCOES)
        tempo = 0
    elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        escolher(OPCOES[selecionada])
    elif evento.key == pygame.K_ESCAPE:
        escolher("SAIR")


def desenhar_menu():
    tela.fill(FUNDO)
    desenhar_titulo("TETRIS", 16)

    desenhar_moldura(pygame.Rect(36, 76, 88, 46))
    for i, texto in enumerate(OPCOES):
        y = 87 + i * 16
        if i == selecionada:
            escrever(texto, ESCURO, (60, y), centralizado=False)
            if int(tempo * 3) % 2 == 0:
                desenhar_seta(50, y)
        else:
            escrever(texto, MEDIO, (60, y), centralizado=False)

    escrever("SETAS + ENTER", MEDIO, (LARGURA // 2, 138))


def desenhar_pilha(superficie):
    for lin, linha in enumerate(PILHA):
        for col, c in enumerate(linha):
            if c == "X":
                cor = MEDIO if (col // 2 + lin) % 2 == 0 else CLARO
                y = ALTURA - (len(PILHA) - lin) * TAM_BLOCO
                desenhar_bloco(col * TAM_BLOCO, y, cor, superficie=superficie)


# tela do ip

campo = CampoTexto(0, 68, limite=15, permitidos=DIGITOS_IP)
campo.rect.centerx = LARGURA // 2


def eventos_ip(evento):
    global estado, conectando, status
    if conectando:
        return
    if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
        estado = "menu"
        return

    ip = campo.evento(evento)
    if ip is None:
        return
    if ip_valido(ip):
        conectando = True
        campo.ativo = False
        threading.Thread(target=conectar, args=(ip,), daemon=True).start()
    else:
        status = "IP INVALIDO"


def atualizar_ip():
    global estado
    if conexaoP1 is not None and seed is not None:
        estado = "jogo"
        jogos[0].conexao = conexaoP1
        jogos[1].conexao = conexaoP2
        iniciar_partida(seed)


def desenha_ip():
    tela.fill(FUNDO)
    desenhar_titulo("IP", 16)
    escrever("DO SERVIDOR", ESCURO, (LARGURA // 2, 56))

    campo.desenhar(tempo)
    escrever(f"PORTA {PORTA}", MEDIO, (LARGURA // 2, 96))

    if conectando:
        pontos = "." * (int(tempo * 3) % 4)
        escrever("CONECTANDO" + pontos.ljust(3), ESCURO, (LARGURA // 2, 120))
    else:
        escrever(status, ESCURO, (LARGURA // 2, 120))

    escrever("ESC: VOLTAR", MEDIO, (LARGURA // 2, 152))


# jogo

TABULEIRO = pygame.Rect(8, 0, COLUNAS * TAM_BLOCO, LINHAS * TAM_BLOCO)
PONTOS_LINHAS = [0, 40, 100, 300, 1200]

TECLAS_P1 = {"esq": pygame.K_a, "dir": pygame.K_d, "girar": pygame.K_w,
             "desce": pygame.K_s, "drop": pygame.K_SPACE}
TECLAS_P2 = {"esq": pygame.K_LEFT, "dir": pygame.K_RIGHT, "girar": pygame.K_UP,
             "desce": pygame.K_DOWN, "drop": pygame.K_RETURN}


class Jogo:
    def __init__(self, nome, teclas):
        self.nome = nome
        self.teclas = teclas
        self.gerador = random.Random()  # sorteia as peças; com a mesma seed os dois recebem a mesma sequência
        self.conexao = None
        self.iniciar()

    def iniciar(self, seed=None):
        self.gerador.seed(seed)
        self.travadas = {}
        self.grade = criar_grade(self.travadas)
        self.peca_atual = self.nova_peca()
        self.proxima_peca = self.nova_peca()
        self.pontos = 0
        self.timer_queda = 0.0
        self.fim_de_jogo = False
        self.resultado = None
        self.lixo_pendente = []

    def nova_peca(self):
        return Peca(5, 2, self.gerador.choice(shapes))

    def intervalo_queda(self):
        return 0.8

    def mover(self, dx, dy, giro=0):
        peca = self.peca_atual
        peca.x += dx
        peca.y += dy
        peca.rotation += giro
        if valid_space(peca, self.grade):
            return True
        peca.x -= dx
        peca.y -= dy
        peca.rotation -= giro
        return False

    def travar_peca(self):
        for x, y in convert_shape_format(self.peca_atual):
            if y < 0:
                self.perder()
            else:
                self.travadas[(x, y)] = self.peca_atual.cor
        self.grade = criar_grade(self.travadas)

        apagadas = limpar_linhas(self.grade, self.travadas)
        if apagadas:
            self.pontos += PONTOS_LINHAS[apagadas]
            self.grade = criar_grade(self.travadas)
            self.enviar(f"ATAQUE:{apagadas}")

        self.peca_atual, self.proxima_peca = self.proxima_peca, self.nova_peca()
        if not valid_space(self.peca_atual, self.grade):
            self.perder()

    def perder(self):
        if not self.fim_de_jogo:
            self.fim_de_jogo = True
            self.enviar("GAMEOVER")

    def enviar(self, mensagem):
        if self.conexao is None:
            return
        try:
            self.conexao.sendall(f"{mensagem}\n".encode('utf-8'))
        except OSError:
            pass

    def receber_lixo(self, qtd, buraco):
        novas = {}
        for (x, y), cor in self.travadas.items():
            if y - qtd < 0:
                self.perder()
            else:
                novas[(x, y - qtd)] = cor
        for y in range(LINHAS - qtd, LINHAS):
            for x in range(COLUNAS):
                if x != buraco:
                    novas[(x, y)] = CINZA
        self.travadas = novas
        self.grade = criar_grade(self.travadas)

        while not valid_space(self.peca_atual, self.grade):
            self.peca_atual.y -= 1

    def tecla(self, tecla):
        if self.fim_de_jogo:
            return
        if tecla == self.teclas["esq"]:
            self.mover(-1, 0)
        elif tecla == self.teclas["dir"]:
            self.mover(1, 0)
        elif tecla == self.teclas["girar"]:
            self.mover(0, 0, giro=1)
        elif tecla == self.teclas["desce"]:
            if not self.mover(0, 1):
                self.travar_peca()
            self.timer_queda = 0
        elif tecla == self.teclas["drop"]:
            while self.mover(0, 1):
                pass
            self.travar_peca()
            self.timer_queda = 0

    def atualizar(self, dt):
        if self.fim_de_jogo:
            return
        while self.lixo_pendente:
            self.receber_lixo(*self.lixo_pendente.pop(0))

        self.timer_queda += dt
        if self.timer_queda >= self.intervalo_queda():
            self.timer_queda = 0
            if not self.mover(0, 1):
                self.travar_peca()


jogos = [Jogo("P1", TECLAS_P1), Jogo("P2", TECLAS_P2)]
tempo_jogo = 0.0
seed_atual = None


def iniciar_partida(seed=None):
    global tempo_jogo, seed_atual
    if seed is None:
        seed = random.randint(100000, 999999)
    for jogo in jogos:
        jogo.iniciar(seed)
    tempo_jogo = 0.0
    seed_atual = seed


def online():
    return jogos[0].conexao is not None


def partida_acabou():
    if online():
        return any(jogo.resultado for jogo in jogos)
    return any(jogo.fim_de_jogo for jogo in jogos)


def eventos_jogo(evento):
    global estado
    if evento.type != pygame.KEYDOWN:
        return
    if evento.key == pygame.K_ESCAPE:
        estado = "menu"
    elif partida_acabou():
        if evento.key == pygame.K_r:
            if online():
                jogos[0].enviar("REINICIAR")
            else:
                iniciar_partida()
    else:
        for jogo in jogos:
            jogo.tecla(evento.key)


def atualizar_jogo(dt):
    global tempo_jogo
    if seed is not None and seed != seed_atual:
        iniciar_partida(seed)
    if partida_acabou():
        return
    tempo_jogo += dt
    for jogo in jogos:
        jogo.atualizar(dt)


def desenhar_proxima(proxima_peca, rect, tam=6):
    formato = proxima_peca.shape[0]
    blocos = [(j, i) for i, linha in enumerate(formato) for j, c in enumerate(linha) if c == '0']
    min_x = min(j for j, _ in blocos)
    min_y = min(i for _, i in blocos)
    largura = (max(j for j, _ in blocos) - min_x + 1) * tam
    altura = (max(i for _, i in blocos) - min_y + 1) * tam
    x0 = rect.centerx - largura // 2
    y0 = rect.centery - altura // 2
    for j, i in blocos:
        desenhar_bloco(x0 + (j - min_x) * tam, y0 + (i - min_y) * tam, proxima_peca.cor, tam)


def desenhar_jogo(jogo):
    tela.fill(CLARO)

    pygame.draw.rect(tela, FUNDO, TABULEIRO)
    for y in range(0, ALTURA, TAM_BLOCO):
        desenhar_tijolo(0, y)
        desenhar_tijolo(TABULEIRO.right, y)
    for x in range(TABULEIRO.left, TABULEIRO.right, TAM_BLOCO):
        desenhar_tijolo(x, TABULEIRO.bottom)

    for (x, y), cor in jogo.travadas.items():
        desenhar_bloco(TABULEIRO.x + x * TAM_BLOCO, TABULEIRO.y + y * TAM_BLOCO, cor)
    for x, y in convert_shape_format(jogo.peca_atual):
        if y >= 0:
            desenhar_bloco(TABULEIRO.x + x * TAM_BLOCO, TABULEIRO.y + y * TAM_BLOCO, jogo.peca_atual.cor)

    centro = (TABULEIRO.right + 8 + LARGURA) // 2
    desenhar_moldura(pygame.Rect(97, 4, 62, 26), dupla=False)
    escrever("PONTOS", ESCURO, (centro, 12))
    escrever(str(jogo.pontos), ESCURO, (centro, 22))
    desenhar_moldura(pygame.Rect(97, 36, 62, 44), dupla=False)
    escrever("PROXIMA", ESCURO, (centro, 44))
    desenhar_proxima(jogo.proxima_peca, pygame.Rect(97, 50, 62, 28))
    desenhar_moldura(pygame.Rect(97, 86, 62, 26), dupla=False)
    escrever("TEMPO", ESCURO, (centro, 94))
    minutos, segundos = divmod(int(tempo_jogo), 60)
    escrever(f"{minutos}:{segundos:02}", ESCURO, (centro, 104))
    escrever(jogo.nome, ESCURO, (centro, 134))
    escrever("ESC", ESCURO, (centro, 148))
    escrever("MENU", ESCURO, (centro, 158))

    if partida_acabou():
        desenhar_moldura(pygame.Rect(TABULEIRO.x + 4, 56, TABULEIRO.width - 8, 48))
        resultado = jogo.resultado or ("PERDEU" if jogo.fim_de_jogo else "VENCEU")
        escrever(resultado, ESCURO, (TABULEIRO.centerx, 72))
        if int(tempo * 2) % 2 == 0:
            escrever("TECLA R", MEDIO, (TABULEIRO.centerx, 90))


while rodando:
    dt = relogio.tick(60) / 1000
    tempo += dt

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            rodando = False
        elif estado == "menu":
            eventos_menu(evento)
        elif estado == "ip":
            eventos_ip(evento)
        elif estado == "jogo":
            eventos_jogo(evento)

    quadro.fill(FUNDO)
    if estado == "menu":
        desenhar_menu()
        quadro.blit(tela, (MARGEM_X, 0))
        desenhar_pilha(quadro)
    elif estado == "ip":
        atualizar_ip()
        desenha_ip()
        quadro.blit(tela, (MARGEM_X, 0))
    elif estado == "jogo":
        atualizar_jogo(dt)
        for i, jogo in enumerate(jogos):
            desenhar_jogo(jogo)
            quadro.blit(tela, (i * LARGURA, 0))

    pygame.transform.scale(quadro, janela.get_size(), janela)
    if EFEITO_LCD:
        janela.blit(efeito_lcd, (0, 0))
    pygame.display.flip()

for conexao in (conexaoP1, conexaoP2):
    if conexao is not None:
        conexao.close()
pygame.quit()