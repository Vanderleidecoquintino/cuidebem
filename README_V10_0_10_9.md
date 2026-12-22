# CuidaBem — v10.0.10.9

Pacote completo e organizado da versão **v10.0.10.9**.

## Alterações em relação à v10.0.10.8
- **`app.py` (Câmera & Upload de Documentos):**
  - Nova função `_ler_bytes_upload()` com `seek(0)` e leitura segura para evitar arquivos vazios/zerados entre `reruns`.
  - `processar_imagem_upload()` e `processar_documento_upload()` agora usam compressão segura (`Pillow` -> JPEG `quality=82`, orientação EXIF) com **fallback para os bytes originais** caso a conversão falhe.
  - **Check-in / Check-out Facial:**
    - Adicionada `key` fixa no `st.camera_input` por contrato e cuidador.
    - Adicionado botão alternativo de envio pela galeria/arquivo (`st.file_uploader`) para quando a câmera do navegador falhar.
    - Exibição do nome e tamanho (KB) da foto pronta para envio antes de confirmar.
    - Tratamento de erro explícito (`try/except`) ao gravar no banco.
  - **Espelho do Admin (Documentos):** tratamento de erro explícito ao salvar documentos no perfil do cuidador.
  - Rótulo do menu lateral atualizado para **`v10.0.10.9`**.
- **`database.py`:**
  - Corrigida `atualizar_preferencia_escala_cuidador()` para usar `_get_conn()` e `_ph()` (compatibilidade SQLite e PostgreSQL/Supabase).
  - Adicionada migração automática da coluna `preferencia_escala` em `_garantir_colunas_pg()` e `_garantir_colunas_sqlite()`.
- **`pdf_generator.py`:** mantido integralmente da base anterior.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.9/` no mesmo diretório do seu `cuidabem.db` (o banco não está incluído para proteger os seus dados locais).
2. Envie `app.py`, `database.py` e `pdf_generator.py` para a raiz do GitHub e faça **Reboot app** no Streamlit Cloud.
3. No navegador ou celular, faça um reload limpo para testar a câmera e os documentos.
