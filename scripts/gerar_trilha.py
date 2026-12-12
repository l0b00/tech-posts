"""Gera a trilha de fundo dos Reels da Iguana (musicas/trilha_iguana.m4a).

A musica e sintetizada aqui mesmo, nota por nota, entao nao tem direitos de terceiros.
Eletronica calma, 30 s, 90 BPM: acordes longos, um arpejo suave, grave e um chimbal baixinho.
Roda uma vez so (precisa de numpy e ffmpeg):  python3 scripts/gerar_trilha.py
"""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

TAXA = 44100
BPM = 90
TEMPO = 60 / BPM                  # um tempo
COMPASSO = 4 * TEMPO
DUR = 30.0
N = int(TAXA * DUR)

# Am7 - Fmaj7 - Cmaj7 - G6 (notas MIDI), um acorde por compasso
ACORDES = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 64]]
GRAVES = [45, 41, 36, 43]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def passa_baixa(x, corte):
    """Filtro de um polo, para tirar o brilho."""
    a = np.exp(-2 * np.pi * corte / TAXA)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def envelope(n, ataque, queda):
    t = np.arange(n) / TAXA
    e = np.minimum(1, t / max(ataque, 1e-4)) * np.exp(-t / queda)
    return e


def main():
    esq = np.zeros(N)
    dir_ = np.zeros(N)
    t_total = np.arange(N) / TAXA
    rng = np.random.default_rng(7)

    n_comp = int(np.ceil(DUR / COMPASSO))
    for c in range(n_comp):
        ini = int(c * COMPASSO * TAXA)
        if ini >= N:
            break
        acorde = ACORDES[c % 4]
        # pad: cada nota com dois osciladores levemente desafinados (abre o estereo)
        n = min(int((COMPASSO + 1.5) * TAXA), N - ini)
        t = np.arange(n) / TAXA
        env = np.minimum(1, t / 0.8) * np.minimum(1, np.maximum(0, (COMPASSO + 1.5 - t) / 1.5))
        for m in acorde:
            f = hz(m)
            onda_e = np.sin(2 * np.pi * f * 0.998 * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
            onda_d = np.sin(2 * np.pi * f * 1.002 * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
            esq[ini:ini + n] += 0.045 * env * onda_e
            dir_[ini:ini + n] += 0.045 * env * onda_d
        # grave: nota longa e redonda no comeco do compasso
        ng = min(int(COMPASSO * TAXA), N - ini)
        tg = np.arange(ng) / TAXA
        g = np.sin(2 * np.pi * hz(GRAVES[c % 4]) * tg) * envelope(ng, 0.02, 1.6)
        esq[ini:ini + ng] += 0.16 * g
        dir_[ini:ini + ng] += 0.16 * g
        # arpejo em colcheias, uma oitava acima, alternando os lados
        notas = acorde + [acorde[1] + 12, acorde[2] + 12, acorde[1] + 12, acorde[0] + 12]
        for k, m in enumerate(notas):
            ia = ini + int(k * TEMPO / 2 * TAXA)
            if ia >= N:
                break
            na = min(int(1.2 * TAXA), N - ia)
            ta = np.arange(na) / TAXA
            f = hz(m + 12)
            p = (np.sin(2 * np.pi * f * ta) + 0.25 * np.sin(2 * np.pi * 3 * f * ta)) * envelope(na, 0.004, 0.28)
            lado = 0.7 if k % 2 else 0.3
            esq[ia:ia + na] += 0.05 * p * (1 - lado)
            dir_[ia:ia + na] += 0.05 * p * lado
        # chimbal: ruido curtinho no contratempo
        for k in range(4):
            ih = ini + int((k + 0.5) * TEMPO * TAXA)
            if ih >= N:
                break
            nh = min(int(0.06 * TAXA), N - ih)
            ruido = rng.standard_normal(nh)
            ruido = ruido - np.concatenate([[0], ruido[:-1]])  # tira o grave do ruido
            h = ruido * envelope(nh, 0.001, 0.015)
            esq[ih:ih + nh] += 0.012 * h
            dir_[ih:ih + nh] += 0.012 * h

    esq = passa_baixa(esq, 5000)
    dir_ = passa_baixa(dir_, 5000)
    # entra e sai suave
    fade = np.minimum(1, t_total / 1.0) * np.minimum(1, (DUR - t_total) / 2.0)
    estereo = np.stack([esq * fade, dir_ * fade], axis=1)
    estereo *= 0.5 / np.max(np.abs(estereo))   # pico em -6 dB: fica de fundo
    pcm = (estereo * 32767).astype(np.int16)

    saida = Path(__file__).resolve().parent.parent / "musicas" / "trilha_iguana.m4a"
    saida.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "trilha.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(TAXA)
            w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "aac", "-b:a", "128k",
                        str(saida)], check=True)
    print(saida)


if __name__ == "__main__":
    main()
