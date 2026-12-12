"""Publica no Instagram (@0_iguana01) os itens vencidos da AGENDA.json, pela API oficial.

Roda no GitHub Actions. Precisa dos segredos IG_ACCESS_TOKEN e IG_USER_ID.

Uso:
  python3 scripts/publicar.py            publica o que estiver vencido
  python3 scripts/publicar.py --teste    so confere token, conta e limite (nao publica)

Cada item da AGENDA.json:
{
  "id": "texto unico",
  "quando": "2026-12-10T18:00:00-03:00",
  "tipo": "IMAGEM" | "CARROSSEL" | "STORY" | "REEL",
  "midia": ["posts/<pasta>/slide_1.jpg", ...]   (STORY: ["stories/<pasta>/story.mp4"])
                                                 (REEL: ["reels/<pasta>/reel.mp4", "reels/<pasta>/capa.jpg"])
  "legenda": "texto"                              (nao usado em STORY)
}
O resultado (publicado / erro / expirado, link) vai para STATUS.json, nunca para a AGENDA,
para o Claude e o robo nao editarem o mesmo arquivo. Para tentar de novo um item com erro,
apague a entrada dele no STATUS.json.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AGENDA = RAIZ / "AGENDA.json"   # escrita so pelo Claude (itens a publicar)
STATUS = RAIZ / "STATUS.json"   # escrita so por este script (resultado de cada item, por id)
REPO = os.environ.get("GITHUB_REPOSITORY", "l0b00/tech-posts")
VERSAO = os.environ.get("IG_API_VERSION", "v25.0")
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip().strip('"').strip("'")
# Token do login do Instagram comeca com "IG" e usa graph.instagram.com.
# Token do login unificado / usuario do sistema (comeca com "EAA") usa graph.facebook.com.
HOST = "graph.instagram.com" if TOKEN.startswith("IG") else "graph.facebook.com"
BASE = f"https://{HOST}/{VERSAO}"
IG_ID = os.environ.get("IG_USER_ID", "")
ATRASO_MAX = timedelta(hours=6)  # item vencido ha mais que isso nao e publicado (vira "expirado")


class ErroAPI(Exception):
    pass


def chamar(metodo, caminho, params=None):
    params = dict(params or {})
    params["access_token"] = TOKEN
    dados = urllib.parse.urlencode(params).encode()
    url = f"{BASE}/{caminho}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + dados.decode())
    else:
        req = urllib.request.Request(url, data=dados, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors="replace")
        # nunca imprimir o token
        raise ErroAPI(f"{metodo} {caminho} -> HTTP {e.code}: {corpo.replace(TOKEN, '***')}") from None


def limitar_hashtags(legenda, maximo=5):
    """O Instagram aceita no maximo 5 hashtags por post: mantem as 5 primeiras e remove o resto."""
    import re
    vistas = 0
    def troca(m):
        nonlocal vistas
        vistas += 1
        return m.group(0) if vistas <= maximo else ""
    texto = re.sub(r"(?<!\w)#\w+", troca, legenda)
    return re.sub(r"[ \t]{2,}", " ", texto).strip()


def url_publica(caminho_rel, sha):
    partes = "/".join(urllib.parse.quote(p) for p in caminho_rel.split("/"))
    return f"https://raw.githubusercontent.com/{REPO}/{sha}/{partes}"


def esperar_pronto(container_id, limite_s=300):
    inicio = time.time()
    while time.time() - inicio < limite_s:
        st = chamar("GET", container_id, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise ErroAPI(f"container {container_id} com status {code}: {st.get('status')}")
        time.sleep(5)
    raise ErroAPI(f"container {container_id} nao ficou pronto em {limite_s}s")


def publicar_item(item, sha):
    tipo = item["tipo"].upper()
    urls = [url_publica(m, sha) for m in item["midia"]]
    legenda = limitar_hashtags(item.get("legenda", ""))
    if tipo == "IMAGEM":
        c = chamar("POST", f"{IG_ID}/media", {"image_url": urls[0], "caption": legenda})["id"]
    elif tipo == "CARROSSEL":
        filhos = []
        for u in urls[:10]:
            filhos.append(chamar("POST", f"{IG_ID}/media", {"image_url": u, "is_carousel_item": "true"})["id"])
        for f in filhos:
            esperar_pronto(f)
        c = chamar("POST", f"{IG_ID}/media", {
            "media_type": "CAROUSEL", "children": ",".join(filhos), "caption": legenda,
        })["id"]
    elif tipo == "STORY":
        chave = "video_url" if urls[0].lower().endswith((".mp4", ".mov")) else "image_url"
        c = chamar("POST", f"{IG_ID}/media", {"media_type": "STORIES", chave: urls[0]})["id"]
    elif tipo == "REEL":
        params = {"media_type": "REELS", "video_url": urls[0], "caption": legenda, "share_to_feed": "true"}
        if len(urls) > 1:
            params["cover_url"] = urls[1]
        c = chamar("POST", f"{IG_ID}/media", params)["id"]
    else:
        raise ErroAPI(f"tipo desconhecido: {tipo}")
    esperar_pronto(c)
    pub = chamar("POST", f"{IG_ID}/media_publish", {"creation_id": c})
    media_id = pub["id"]
    try:
        link = chamar("GET", media_id, {"fields": "permalink"}).get("permalink", "")
    except ErroAPI:
        link = ""
    return media_id, link


def teste():
    print(f"Token: comeca com '{TOKEN[:3]}', {len(TOKEN)} caracteres | API: {HOST}")
    conta = chamar("GET", IG_ID, {"fields": "username"})
    print(f"Conta: @{conta.get('username')} | id: {IG_ID}")
    lim = chamar("GET", f"{IG_ID}/content_publishing_limit", {"fields": "config,quota_usage"})
    print(f"Limite de publicacao: {json.dumps(lim.get('data', lim), ensure_ascii=False)}")
    print("OK: token valido e conta acessivel.")


def main():
    if not TOKEN or not IG_ID:
        sys.exit("Faltam os segredos IG_ACCESS_TOKEN e/ou IG_USER_ID.")
    if "--teste" in sys.argv:
        teste()
        return
    # Checagem rapida do token a cada execucao (so registra no log; nao falha a execucao)
    try:
        conta = chamar("GET", IG_ID, {"fields": "username"})
        print(f"Token OK: @{conta.get('username')}")
    except ErroAPI as e:
        print(f"AVISO token: {e}")
    agenda = json.loads(AGENDA.read_text(encoding="utf-8")) if AGENDA.exists() else []
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip()
    agora = datetime.now(timezone.utc)
    erros = []
    for item in sorted(agenda, key=lambda i: i["quando"]):
        if item["id"] in status:
            continue
        quando = datetime.fromisoformat(item["quando"])
        if quando > agora:
            continue
        if agora - quando > ATRASO_MAX:
            status[item["id"]] = {"status": "expirado", "obs": "passou mais de 6h do horario; nao publicado"}
            print(f"[expirado] {item['id']}")
            STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            continue
        try:
            media_id, link = publicar_item(item, sha)
            status[item["id"]] = {"status": "publicado", "media_id": media_id, "link": link,
                                  "publicado_em": agora.isoformat(timespec="seconds")}
            print(f"[publicado] {item['id']} -> {link or media_id}")
        except Exception as e:  # noqa: BLE001
            status[item["id"]] = {"status": "erro", "erro": str(e)[:500],
                                  "em": agora.isoformat(timespec="seconds")}
            erros.append(f"{item['id']}: {e}")
            print(f"[erro] {item['id']}: {e}")
        # grava a cada item: se a execucao cair no meio, o que ja saiu fica registrado
        STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if erros:
        Path(os.environ.get("RUNNER_TEMP", "/tmp"), "erros.txt").write_text("\n\n".join(erros), encoding="utf-8")
        sys.exit(1)


if __name__ == "__main__":
    main()
