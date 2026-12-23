# Guia de Integração (iframe / Embed), Android e Correções — CuidaBem v10.10.10

## Causas identificadas das falhas de envio
1. **Leitura repetida / ponteiro zerado em `rerun`:** `UploadedFile` e `camera_input` podem perder o ponteiro de leitura após `rerun` sem `seek(0)` e cache em `st.session_state`.
2. **Conversão silenciosa com `return None`:** imagens fora do padrão (ex.: `RGBA`/transparência, `WebP`, `HEIC`/`HEIF` de celulares modernos) podiam falhar na conversão e descartar o arquivo sem aviso.
3. **Bloqueio de câmera em `iframe`:** sem `allow="camera; microphone; geolocation"` no `<iframe>` do site hospedeiro, o Chromium/Android bloqueia `getUserMedia` e `st.camera_input`.
4. **Falta de fallback por galeria e WebRTC:** quando o `st.camera_input` falha no WebView/iframe do Android, o cuidador não tinha alternativa imediata na mesma tela.

## O que foi corrigido na v10.10.10
- **`app.py`:**
  - `_ler_bytes_upload()` com `seek(0)` e leitura segura.
  - `processar_imagem_upload()` com `ImageOps.exif_transpose`, composição de transparência (`RGBA`/`LA`/`P`) em fundo branco, compressão adaptativa (`max_bytes_alvo`) e fallback para bytes originais (com suporte opcional a `pillow-heif`).
  - Cache temporário de selfie em `st.session_state` para evitar perda no `rerun`.
  - Componente HTML/JS **WebRTC** (`render_webrtc_camera_embed`) + `st.file_uploader` de galeria como fallback no Check-in/Check-out Facial.
  - Tipos de imagem explícitos (`jpg`, `jpeg`, `png`, `webp`, `heic`, `heif`) nos uploads de foto.
  - Rótulo do menu lateral atualizado para **`v10.10.10`**.
- **`database.py`:** `_blob()` normaliza `memoryview`/`bytearray`/`bytes` antes de gravar em `BYTEA` (PostgreSQL) ou `BLOB` (SQLite).
- **`.streamlit/config.toml`:** `maxUploadSize = 25`.

## Configuração necessária no site que incorpora o app via `iframe`
```html
<iframe
  src="https://cuidebem-7rr3u9knykcwf6un7j6bqw.streamlit.app/"
  width="100%"
  height="900"
  style="border: 0; border-radius: 12px;"
  allow="camera; microphone; geolocation; clipboard-read; clipboard-write"
  referrerpolicy="strict-origin-when-cross-origin"
></iframe>
```
- O site pai e o app devem rodar em **HTTPS**.
- No Android, verifique se o navegador/WebView tem permissão de **Câmera** e **Armazenamento/Arquivos** habilitada.
