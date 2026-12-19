# CuidaBem v9.2.1 — Menu Lateral (st.sidebar)

## O que mudou
- Corrigido `Import io` -> `import io` no topo do `app.py`.
- Substituído o `st.tabs(...)` horizontal principal pelo **menu lateral padrão (`st.sidebar`)** no canto superior esquerdo (`initial_sidebar_state="collapsed"`), ideal para celular.
- Mantida a estrutura de **abas dinâmicas do Admin** (`MAPA_ABAS_ADMIN`) e a sub-aba **🖥️ Espelho do Cuidador (Suporte)**.

## Como usar no Termux
1. Extraia o arquivo `cuidabem_v9.2.1.zip`.
2. Faça backup do seu `app.py` atual antes de substituir (`cp ~/app.py ~/app_backup.py`).
3. Copie o `app.py` (mantendo o seu `database.py`, `pdf_generator.py`, `api_mv.py` e `cuidabem.db` intactos).
