# CuidaBem — v10.0.10.4

Pacote completo e organizado da versão **v10.0.10.4**.

## Alterações em relação à v10.0.10.3
- **`app.py`:** tipografia **DM Sans** aplicada aos cartões, `st.expander` e blocos de clientes (preservando ícones) e etiqueta do menu lateral atualizada para `v10.0.10.4`.
- **`database.py`:** correção da referência `_conn()` para `_get_conn()` em `atualizar_preferencia_escala_cuidador`, utilização de `_ph()` para compatibilidade SQLite/PostgreSQL e migração automática da coluna `preferencia_escala`.
- **`pdf_generator.py`:** mantido integralmente da base anterior.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.4/` no mesmo diretório do seu `cuidabem.db` (o banco não está incluído para proteger os seus dados locais).
2. Envie `app.py`, `database.py` e `pdf_generator.py` para o GitHub e faça **Reboot app** no Streamlit Cloud.
