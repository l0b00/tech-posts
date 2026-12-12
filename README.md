# tech-posts

Conteúdo e publicação automática do Instagram **@0_iguana01** (tecnologia; foco inicial em IA, seus usos e melhorias), gerados pelo Claude.

## Como funciona
1. Uma tarefa agendada do Claude cria as artes do dia e adiciona os itens em `AGENDA.json`.
2. O GitHub Actions (`.github/workflows/publicar.yml`) roda a cada 10 min e publica pela API oficial do Instagram os itens cujo horário chegou (`scripts/publicar.py`). O resultado vai para `STATUS.json`.
3. Se algo falhar, o Actions abre uma *issue* aqui (o GitHub avisa por e-mail). Toda segunda ele testa se o token continua válido.

## Arquivos
- `scripts/gerar_post.py`: artes no estilo moderno clean (feed 1080x1350; story 1080x1920 + vídeo de 15s; Reel 1080x1920 de 18s, com capa e a trilha)
- `scripts/publicar.py`: publica pela API (segredos `IG_ACCESS_TOKEN` e `IG_USER_ID`)
- `AGENDA.json` (fila, escrita pelo Claude) · `STATUS.json` (resultado, escrito pelo robô) · `HISTORICO.md` (para não repetir temas)
- `posts/`, `reels/`, `stories/`: artes · `fonts/`: Inter (OFL) e DejaVu Sans Mono
- `musicas/trilha_iguana.m4a`: trilha dos Reels, sintetizada pelo `scripts/gerar_trilha.py` (sem direitos de terceiros)
