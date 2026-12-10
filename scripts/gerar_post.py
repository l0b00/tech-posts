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

FONTS = Path(__file__).resolve().parent.parent / "fonts"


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


def main(caminho):
    global W, H
    caminho = Path(caminho)
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if dados.get("formato") == "story":
        W, H = 1080, 1920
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
