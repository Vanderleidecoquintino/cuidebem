# CuidaBem — v10.10.11

Pacote da versão **v10.10.11** com integração modular ao **Supabase Storage** e fallback automático para o banco (`BLOB`/`BYTEA`).

## Arquivos incluídos
- `app.py` — fluxo de check-in/check-out facial integrado ao `upload_bytes_supabase()`, indicador de status do Storage no menu lateral e rótulo `v10.10.11`.
- `database.py` — migração segura de colunas opcionais (`foto_url`, `paciente_foto_url`, `selfie_url`) preservando compatibilidade com SQLite e PostgreSQL.
- `storage_supabase.py` — cliente REST para upload no Supabase Storage sem exigir dependências extras.
- `pdf_generator.py` — mantido integralmente.
- `.streamlit/config.toml` — `maxUploadSize = 25`.

## Secrets no Streamlit Cloud
```toml
SUPABASE_URL = "https://SEU-PROJETO.supabase.co"
SUPABASE_KEY = "SUA_CHAVE_SERVICE_ROLE_OU_ANON"
SUPABASE_BUCKET = "cuidabem-arquivos"
```
