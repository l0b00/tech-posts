"""Gera as artes da conta de tecnologia (estilo moderno clean) a partir de um JSON.

Uso: python3 scripts/gerar_post.py <pasta>/post.json
Saida: slide_1.jpg, slide_2.jpg ... (e story.mp4 se for story) na mesma pasta.

Post do feed (1080x1350):
{"slides": [
  {"tipo": "capa",    "rotulo": "PROGRAMACAO", "titulo": "...", "subtitulo": "..."},
  {"tipo": "texto",   "titulo": "...", "corpo": "..."},
  {"tipo": "codigo",  "titulo": "...", "linguagem": "Python", "codigo": "...", "legenda": "..."},
  {"tipo": "noticia", "rotulo": "NOTICIA", "titulo": "...", "corpo": "...", "fonte": "Nome da fonte"},
  {"tipo": "fim",     "texto": "Salve para consultar depois."}
]}
Story (1080x1920): {"formato": "story", "slides": [{"tipo": "story", "rotulo": "...",
  "texto": "...", "apoio": "...", "codigo": "(opcional)", "linguagem": "(opcional)"}, ...]}
  -> gera slide_N.jpg e story.mp4 (15s no total).
  Preferido: 1 slide com "gancho" (frase de contexto, ex.: "Olha essa dica para ...") + "texto"
  (a dica) + "codigo" + "apoio" (por que funciona), tudo junto na tela.
  Quando a dica for longa demais para 1 tela: 2 slides; o 1o (gancho) fica 4s e o 2o o resto.
  Cada slide aceita "duracao" (segundos) para ajustar.

Reel (1080x1920, 18s, com a trilha): {"formato": "reel", "slides": [{"tipo": "reel",
  "rotulo": "PROMPT", "gancho": "...", "texto": "...", "codigo": "(opcional)",
  "linguagem": "(opcional)", "apoio": "...", "fim": "Mande para ..."}]}  ("gancho" e "texto" obrigatorios)
  O gancho (ate ~40 letras) abre o video sozinho; depois o texto entra linha por linha, o codigo
  aparece como se fosse digitado e o apoio (o porque) fecha. "fim" e a chamada para enviar.
  Mude o tempo com "duracao": N (de 15 a 25). Gera reel.mp4 e capa.jpg (a capa e o gancho grande, para a grade do perfil).
  Publique os dois: "midia": ["reels/<pasta>/reel.mp4", "reels/<pasta>/capa.jpg"].
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

W, H = 1080, 1350
M = 96
FUNDO = (247, 248, 250)
CARTAO = (255, 255, 255)
TEXTO = (17, 24, 39)
SUAVE = (100, 110, 128)
DESTAQUE = (79, 70, 229)    # indigo
DESTAQUE2 = (6, 182, 212)   # ciano
CODIGO_BG = (30, 33, 45)
CODIGO_TX = (226, 232, 240)

RAIZ = Path(__file__).resolve().parent.parent
FONTS = RAIZ / "fonts"
MUSICA = RAIZ / "musicas" / "trilha_iguana.m4a"  # feita pelo scripts/gerar_trilha.py, sem direitos de terceiros


def f(nome, t):
    return ImageFont.truetype(str(FONTS / nome), t)


def titulo_f(t):
    return f("InterDisplay-ExtraBold.otf", t)


def bold_f(t):
    return f("InterDisplay-Bold.otf", t)


def corpo_f(t):
    return f("Inter-Regular.otf", t)


def medio_f(t):
    return f("Inter-SemiBold.otf", t)


def mono_f(t):
    return f("DejaVuSansMono.ttf", t)


def quebrar(d, texto, fonte, largura):
    linhas = []
    for par in texto.split("\n"):
        atual = ""
        for p in par.split():
            teste = (atual + " " + p).strip()
            if d.textlength(teste, font=fonte) <= largura:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = p
        linhas.append(atual)
    return linhas


def ajustar(d, texto, criar, largura, alt_max, maior, menor, el=1.35):
    for t in range(maior, menor - 1, -2):
        fo = criar(t)
        ls = quebrar(d, texto, fo, largura)
        if len(ls) * t * el <= alt_max:
            return fo, ls, t
    fo = criar(menor)
    return fo, quebrar(d, texto, fo, largura), menor


def linhas(d, ls, fo, t, y, cor, el=1.35, x=M, centro=False):
    for l in ls:
        xx = (W - d.textlength(l, font=fo)) / 2 if centro else x
        d.text((xx, y), l, font=fo, fill=cor)
        y += t * el
    return y


def pilula(d, x, y, texto, cor=DESTAQUE):
    fo = medio_f(26)
    w = d.textlength(texto, font=fo)
    d.rounded_rectangle([x, y, x + w + 40, y + 50], radius=25, fill=cor)
    d.text((x + 20, y + 10), texto, font=fo, fill=(255, 255, 255))
    return y + 50


def base(n, total):
    img = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(img)
    # faixa de cor no topo
    d.rectangle([0, 0, W, 14], fill=DESTAQUE)
    d.rectangle([W * 2 // 3, 0, W, 14], fill=DESTAQUE2)
    if total > 1:
        fo = medio_f(26)
        txt = f"{n}/{total}"
        d.text((W - M - d.textlength(txt, font=fo), H - 90), txt, font=fo, fill=SUAVE)
        # bolinhas de progresso
        for i in range(total):
            cx = M + i * 26
            d.ellipse([cx, H - 80, cx + 12, H - 68], fill=DESTAQUE if i < n else (210, 214, 222))
    return img, d


def bloco_codigo(img, d, codigo, linguagem, y, alt_max):
    larg = W - 2 * M
    fo, ls, t = None, None, 34
    for t in range(34, 20, -2):
        fo = mono_f(t)
        ls = codigo.split("\n")
        if max(d.textlength(l, font=fo) for l in ls) <= larg - 64 and len(ls) * t * 1.5 + 110 <= alt_max:
            break
    alt = len(ls) * t * 1.5 + 100
    d.rounded_rectangle([M, y, W - M, y + alt], radius=24, fill=CODIGO_BG)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([M + 30 + i * 30, y + 28, M + 48 + i * 30, y + 46], fill=c)
    if linguagem:
        fl = medio_f(22)
        d.text((W - M - 30 - d.textlength(linguagem, font=fl), y + 24), linguagem, font=fl, fill=(148, 163, 184))
    yy = y + 76
    for l in ls:
        d.text((M + 32, yy), l, font=fo, fill=CODIGO_TX)
        yy += t * 1.5
    return y + alt


def centralizar(img, topo=60, base_=150):
    """Centraliza verticalmente o conteudo entre a faixa do topo e o rodape."""
    area = img.crop((0, topo, W, H - base_))
    fundo = Image.new("RGB", area.size, FUNDO)
    bbox = ImageChops.difference(area, fundo).getbbox()
    if not bbox:
        return img
    conteudo = area.crop((0, bbox[1], W, bbox[3]))
    limpo = Image.new("RGB", area.size, FUNDO)
    limpo.paste(conteudo, (0, (area.size[1] - conteudo.size[1]) // 2))
    img.paste(limpo, (0, topo))
    return img


def s_capa(s, n, total):
    img, d = base(n, total)
    y = 300
    if s.get("rotulo"):
        y = pilula(d, M, y, s["rotulo"].upper()) + 50
    fo, ls, t = ajustar(d, s["titulo"], titulo_f, W - 2 * M, 560, 100, 56, 1.12)
    y = linhas(d, ls, fo, t, y, TEXTO, 1.12)
    if s.get("subtitulo"):
        y += 40
        f2, l2, t2 = ajustar(d, s["subtitulo"], corpo_f, W - 2 * M, 260, 40, 28)
        linhas(d, l2, f2, t2, y, SUAVE)
    if total > 1:
        fa = medio_f(28)
        d.text((M, H - 160), "Arraste  →", font=fa, fill=DESTAQUE)
    return img


def s_texto(s, n, total):
    img, d = base(n, total)
    y = 150
    if s.get("titulo"):
        fo, ls, t = ajustar(d, s["titulo"], bold_f, W - 2 * M, 250, 60, 40, 1.15)
        y = linhas(d, ls, fo, t, y, TEXTO, 1.15) + 20
        d.rounded_rectangle([M, y, M + 90, y + 8], radius=4, fill=DESTAQUE2)
        y += 50
    fo, ls, t = ajustar(d, s["corpo"], corpo_f, W - 2 * M, H - y - 220, 42, 28, 1.5)
    linhas(d, ls, fo, t, y, TEXTO, 1.5)
    return centralizar(img)


def s_codigo(s, n, total):
    img, d = base(n, total)
    y = 150
    if s.get("titulo"):
        fo, ls, t = ajustar(d, s["titulo"], bold_f, W - 2 * M, 200, 54, 36, 1.15)
        y = linhas(d, ls, fo, t, y, TEXTO, 1.15) + 40
    reserva = 220 if s.get("legenda") else 120
    y = bloco_codigo(img, d, s["codigo"], s.get("linguagem", ""), y, H - y - reserva - 60)
    if s.get("legenda"):
        y += 40
        f2, l2, t2 = ajustar(d, s["legenda"], corpo_f, W - 2 * M, H - y - 140, 36, 26, 1.45)
        linhas(d, l2, f2, t2, y, SUAVE, 1.45)
    return centralizar(img)


def s_noticia(s, n, total):
    img, d = base(n, total)
    y = 150
    y = pilula(d, M, y, s.get("rotulo", "NOTÍCIA").upper(), DESTAQUE2) + 50
    fo, ls, t = ajustar(d, s["titulo"], titulo_f, W - 2 * M, 420, 72, 44, 1.12)
    y = linhas(d, ls, fo, t, y, TEXTO, 1.12) + 40
    if s.get("corpo"):
        f2, l2, t2 = ajustar(d, s["corpo"], corpo_f, W - 2 * M, H - y - 260, 40, 28, 1.5)
        y = linhas(d, l2, f2, t2, y, TEXTO, 1.5)
    if s.get("fonte"):
        ff = medio_f(26)
        d.text((M, H - 170), f"Fonte: {s['fonte']}", font=ff, fill=SUAVE)
    return img


def s_fim(s, n, total):
    img, d = base(n, total)
    fo, ls, t = ajustar(d, s.get("texto", "Salve para consultar depois."), titulo_f, W - 2 * M, 420, 72, 44, 1.15)
    alt = len(ls) * t * 1.15
    y = (H - alt) / 2 - 60
    linhas(d, ls, fo, t, y, TEXTO, 1.15, centro=True)
    return img


def s_story(s, n, total):
    img = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 16], fill=DESTAQUE)
    d.rectangle([W * 2 // 3, 0, W, 16], fill=DESTAQUE2)
    y = 330
    if s.get("rotulo"):
        fo = medio_f(30)
        r = s["rotulo"].upper()
        wv = d.textlength(r, font=fo)
        x = (W - wv - 44) / 2
        d.rounded_rectangle([x, y, x + wv + 44, y + 56], radius=28, fill=DESTAQUE)
        d.text((x + 22, y + 11), r, font=fo, fill=(255, 255, 255))
        y += 130
    if s.get("gancho"):
        fg, lg, tg = ajustar(d, s["gancho"], medio_f, W - 2 * M, 220, 46, 32, 1.3)
        y = linhas(d, lg, fg, tg, y, SUAVE, 1.3, centro=True) + 36
    fo, ls, t = ajustar(d, s["texto"], titulo_f, W - 2 * M, 560 if s.get("gancho") else 640, 84, 46, 1.15)
    y = linhas(d, ls, fo, t, y, TEXTO, 1.15, centro=True) + 50
    if s.get("codigo"):
        y = bloco_codigo(img, d, s["codigo"], s.get("linguagem", ""), y, 560) + 40
    if s.get("apoio"):
        f2, l2, t2 = ajustar(d, s["apoio"], corpo_f, W - 2 * M, 240, 40, 28, 1.4)
        linhas(d, l2, f2, t2, max(y, H - 420), SUAVE, 1.4, centro=True)
    return img


TIPOS = {"capa": s_capa, "texto": s_texto, "codigo": s_codigo, "noticia": s_noticia,
         "fim": s_fim, "story": s_story}


# ---------- Reel: o texto entra aos poucos. A tela do Instagram cobre o rodape e o lado direito,
# entao tudo fica no miolo (que tambem e o pedaco que aparece na grade do perfil).
MR = 120          # margem lateral do Reel
TOPO_R = 200      # area segura: de TOPO_R ate BASE_R (abaixo disso ficam a legenda e o @)
BASE_R = 1320


def camada(ls, fo, cor, el=1.3):
    """Linhas centralizadas num PNG transparente da largura do video."""
    passo = int(fo.size * el)
    img = Image.new("RGBA", (W, passo * len(ls) + fo.size // 2), (*cor, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(ls):
        d.text(((W - d.textlength(l, font=fo)) / 2, i * passo), l, font=fo, fill=(*cor, 255))
    return img


def pilula_r(texto):
    fo = medio_f(30)
    d = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    wv = d.textlength(texto, font=fo)
    img = Image.new("RGBA", (W, 60), (*DESTAQUE, 0))
    d = ImageDraw.Draw(img)
    x = (W - wv - 44) / 2
    d.rounded_rectangle([x, 0, x + wv + 44, 56], radius=28, fill=(*DESTAQUE, 255))
    d.text((x + 22, 11), texto, font=fo, fill=(255, 255, 255, 255))
    return img


def codigo_r(codigo, linguagem, alt_max):
    """Cartao escuro (sem as linhas) e uma camada por linha, para entrarem como se fossem digitadas."""
    d = ImageDraw.Draw(Image.new("RGB", (W, 10)))
    larg = W - 2 * MR
    ls = codigo.split("\n")
    t = 34
    for t in range(34, 20, -2):
        if max(d.textlength(l, font=mono_f(t)) for l in ls) <= larg - 64 and len(ls) * t * 1.5 + 110 <= alt_max:
            break
    fo = mono_f(t)
    passo = int(t * 1.5)
    alt = len(ls) * passo + 100
    cartao = Image.new("RGBA", (W, alt), (*CODIGO_BG, 0))
    dc = ImageDraw.Draw(cartao)
    dc.rounded_rectangle([MR, 0, W - MR, alt], radius=24, fill=(*CODIGO_BG, 255))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        dc.ellipse([MR + 30 + i * 30, 28, MR + 48 + i * 30, 46], fill=(*c, 255))
    if linguagem:
        fl = medio_f(22)
        dc.text((W - MR - 30 - dc.textlength(linguagem, font=fl), 24), linguagem, font=fl,
                fill=(148, 163, 184, 255))
    linhas_img = []
    for i, l in enumerate(ls):
        li = Image.new("RGBA", (W, passo), (*CODIGO_TX, 0))
        ImageDraw.Draw(li).text((MR + 32, 0), l, font=fo, fill=(*CODIGO_TX, 255))
        linhas_img.append((li, 76 + i * passo))
    return cartao, linhas_img, alt


def montar_reel(s, dur):
    """Devolve as camadas: (imagem, y, entra, sai). sai=None fica ate o fim."""
    d = ImageDraw.Draw(Image.new("RGB", (W, H)))
    larg = W - 2 * MR
    faixa = Image.new("RGBA", (W, 16), (*DESTAQUE, 255))
    ImageDraw.Draw(faixa).rectangle([W * 2 // 3, 0, W, 16], fill=(*DESTAQUE2, 255))
    camadas = [(faixa, 0, 0, None)]

    # 1) gancho sozinho no meio da tela
    fg, lg, tg = ajustar(d, s["gancho"], titulo_f, larg, 460, 92, 56, 1.15)
    img = camada(lg, fg, TEXTO, 1.15)
    camadas.append((img, int(H / 2 - 120 - img.height / 2), 0, 2.6))

    # 2) o corpo: rotulo, texto, codigo e apoio, centralizados na area segura
    partes = []  # (tipo, dados, altura)
    if s.get("rotulo"):
        partes.append(("rotulo", pilula_r(s["rotulo"].upper()), 60 + 50))
    ft, lt, tt = ajustar(d, s["texto"], bold_f, larg, 300 if s.get("codigo") else 480, 64, 40, 1.2)
    partes.append(("texto", (lt, ft, tt), int(len(lt) * tt * 1.2) + 50))
    if s.get("codigo"):
        cartao, lc, altc = codigo_r(s["codigo"], s.get("linguagem", ""), 480)
        partes.append(("codigo", (cartao, lc), altc + 50))
    if s.get("apoio"):
        fa, la, ta = ajustar(d, s["apoio"], corpo_f, larg, 200, 36, 28, 1.4)
        partes.append(("apoio", (la, fa, ta), int(len(la) * ta * 1.4) + 40))
    fim = None
    if s.get("fim"):
        ff, lf, tf = ajustar(d, s["fim"], medio_f, larg, 110, 38, 30, 1.3)
        fim = camada(lf, ff, DESTAQUE, 1.3)
    total = sum(p[2] for p in partes) + (fim.height + 30 if fim else 0)
    y = max(TOPO_R, int((TOPO_R + BASE_R) / 2 - total / 2))

    quando = 2.9
    for tipo, dd, alt in partes:
        if tipo == "rotulo":
            camadas.append((dd, y, quando, None))
        elif tipo == "texto":
            ls, fo, t = dd
            passo = int(t * 1.2)
            for i, l in enumerate(ls):
                camadas.append((camada([l], fo, TEXTO, 1.2), y + i * passo, quando, None))
                quando += 0.45
        elif tipo == "codigo":
            cartao, lc = dd
            quando += 0.2
            camadas.append((cartao, y, quando, None))
            quando += 0.5
            intervalo = min(0.6, 4.0 / max(len(lc), 1))
            for li, dy in lc:
                camadas.append((li, y + dy, quando, None))
                quando += intervalo
        elif tipo == "apoio":
            ls, fo, t = dd
            quando += 0.4
            camadas.append((camada(ls, fo, SUAVE, 1.4), y, quando, None))
            quando += 1.0
        y += alt

    # 3) a chamada final, logo abaixo do corpo
    if fim:
        camadas.append((fim, y + 30, max(quando + 0.5, dur - 4.5), None))
    return camadas


def capa_reel(s):
    """Capa da grade: o rotulo e o gancho, grandes, no meio (o pedaco que a grade mostra)."""
    capa = Image.new("RGB", (W, H), FUNDO)
    d = ImageDraw.Draw(capa)
    d.rectangle([0, 0, W, 16], fill=DESTAQUE)
    d.rectangle([W * 2 // 3, 0, W, 16], fill=DESTAQUE2)
    fg, lg, tg = ajustar(d, s["gancho"], titulo_f, W - 2 * MR, 520, 100, 60, 1.15)
    alt = len(lg) * tg * 1.15
    y = H / 2 - alt / 2 + (40 if s.get("rotulo") else 0)
    if s.get("rotulo"):
        p = pilula_r(s["rotulo"].upper())
        capa.paste(p, (0, int(y - 110)), p)
    linhas(d, lg, fg, tg, y, TEXTO, 1.15, centro=True)
    return capa


def faixa_de_audio(com_musica, dur):
    """Entrada, filtro e taxa de som para o ffmpeg. Sem musica (ou sem o arquivo), faixa muda."""
    if com_musica and MUSICA.exists():
        return (["-i", str(MUSICA)],
                ["-af", f"afade=t=in:st=0:d=0.5,afade=t=out:st={max(dur - 2, 0)}:d=2,apad"], "128k")
    return ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"], [], "64k"


def gerar_reel(s, dados, pasta):
    import tempfile
    dur = int(dados.get("duracao", 18))
    camadas = montar_reel(s, dur)
    capa_reel(s).save(pasta / "capa.jpg", "JPEG", quality=92)
    with tempfile.TemporaryDirectory() as tmp:
        cor = "0x%02X%02X%02X" % FUNDO
        entradas = ["-f", "lavfi", "-i", f"color=c={cor}:s={W}x{H}:r=30:d={dur}"]
        filtros, atual = ["[0:v]format=gbrp[v0]"], "v0"
        for i, (img, y, entra, sai) in enumerate(camadas, 1):
            png = Path(tmp) / f"c{i}.png"
            img.save(png)
            entradas += ["-loop", "1", "-framerate", "30", "-t", str(dur), "-i", str(png)]
            efeito = "format=rgba"
            if entra > 0:
                efeito += f",fade=t=in:st={entra:.2f}:d=0.35:alpha=1"
            if sai is not None:
                efeito += f",fade=t=out:st={sai:.2f}:d=0.3:alpha=1"
            filtros.append(f"[{i}:v]{efeito}[c{i}]")
            filtros.append(f"[{atual}][c{i}]overlay=0:{y}:format=gbrp[v{i}]")
            atual = f"v{i}"
        filtros.append(f"[{atual}]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]")
        audio, filtro, taxa = faixa_de_audio(dados.get("musica", True), dur)
        video = pasta / "reel.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", *entradas, *audio,
            "-filter_complex", ";".join(filtros),
            "-map", "[v]", "-map", f"{len(camadas) + 1}:a", "-t", str(dur), *filtro,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30", "-g", "60",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", taxa, "-movflags", "+faststart",
            str(video),
        ], check=True)
    return [video, pasta / "capa.jpg"]


def main(caminho):
    global W, H
    caminho = Path(caminho)
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if dados.get("formato") in ("story", "reel"):
        W, H = 1080, 1920
    if dados.get("formato") == "reel":
        for o in gerar_reel(dados["slides"][0], dados, caminho.parent):
            print(o)
        return
    slides = dados["slides"]
    saidas = []
    for i, s in enumerate(slides, 1):
        img = TIPOS[s["tipo"]](s, i, len(slides))
        out = caminho.parent / f"slide_{i}.jpg"
        img.save(out, "JPEG", quality=92)
        saidas.append(out)
    if dados.get("formato") == "story":
        # Video de ~15s. Com 2+ slides, divide o tempo entre eles com transicao suave
        # (ex.: slide 1 = gancho/contexto, slide 2 = a dica explicada).
        dur = float(dados.get("duracao", 15))
        video = caminho.parent / "story.mp4"
        n = len(saidas)
        # tempo de cada slide: usa "duracao" do slide se houver; senao o 1o (gancho) fica 4s
        # e os demais dividem o restante.
        tempos = [s_.get("duracao") for s_ in slides]
        if n > 1 and tempos[0] is None:
            tempos[0] = 4
        livres = [i for i, t_ in enumerate(tempos) if t_ is None]
        resto = max(dur - sum(t_ for t_ in tempos if t_ is not None), 2 * max(len(livres), 1))
        for i in livres:
            tempos[i] = resto / len(livres)
        dur = sum(tempos)
        xf = 0.5
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for sp, t_ in zip(saidas, tempos):
            cmd += ["-loop", "1", "-framerate", "30", "-t", f"{t_ + xf:.2f}", "-i", str(sp)]
        cmd += ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
        if n == 1:
            filtro = "[0:v]fade=t=in:st=0:d=0.6,format=yuv420p[v]"
        else:
            partes, ant, acum = [], "[0:v]", 0.0
            for i in range(1, n):
                acum += tempos[i - 1]
                saida = f"[x{i}]"
                partes.append(f"{ant}[{i}:v]xfade=transition=fade:duration={xf}:offset={acum:.2f}{saida}")
                ant = saida
            filtro = ";".join(partes) + f";{ant}fade=t=in:st=0:d=0.6,format=yuv420p[v]"
        cmd += ["-filter_complex", filtro, "-map", "[v]", "-map", f"{n}:a", "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(video)]
        subprocess.run(cmd, check=True)
        saidas.append(video)
    for o in saidas:
        print(o)


if __name__ == "__main__":
    main(sys.argv[1])
