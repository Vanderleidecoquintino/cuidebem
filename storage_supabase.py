import os
import uuid
import urllib.request
import urllib.error

try:
    import streamlit as st
except Exception:
    st = None


def _get_secret(key, default=""):
    if st is not None:
        try:
            val = st.secrets.get(key, "")
            if val:
                return str(val).strip()
        except Exception:
            pass
    return str(os.environ.get(key, default) or "").strip()


def supabase_storage_configurado():
    url = _get_secret("SUPABASE_URL", "").rstrip("/")
    key = _get_secret("SUPABASE_KEY", "") or _get_secret("SUPABASE_SERVICE_ROLE_KEY", "")
    bucket = _get_secret("SUPABASE_BUCKET", "cuidabem-arquivos")
    return bool(url and key and bucket), url, key, bucket


def upload_bytes_supabase(data_bytes, pasta="uploads", nome_arquivo="arquivo.jpg", content_type="image/jpeg"):
    """Envia bytes para o Supabase Storage via REST API e retorna (url_ou_path, erro)."""
    ok, base_url, api_key, bucket = supabase_storage_configurado()
    if not ok:
        return None, "Supabase Storage não configurado (defina SUPABASE_URL e SUPABASE_KEY nos Secrets)."
    if not data_bytes:
        return None, "Arquivo vazio."

    ext = os.path.splitext(nome_arquivo or "")[1].lower()
    if not ext:
        ext = ".jpg" if "jpeg" in (content_type or "") else ".bin"
    object_path = f"{pasta.strip('/')}/{uuid.uuid4().hex}{ext}"
    endpoint = f"{base_url}/storage/v1/object/{bucket}/{object_path}"

    req = urllib.request.Request(
        endpoint,
        data=bytes(data_bytes),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "apikey": api_key,
            "Content-Type": content_type or "application/octet-stream",
            "x-upsert": "true",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            if 200 <= resp.status < 300:
                public_url = f"{base_url}/storage/v1/object/public/{bucket}/{object_path}"
                return public_url, None
            return None, f"HTTP {resp.status} ao enviar para o Supabase Storage."
    except urllib.error.HTTPError as e:
        try:
            detalhe = e.read().decode("utf-8", errors="replace")[:240]
        except Exception:
            detalhe = str(e)
        return None, f"Erro HTTP {e.code} no Supabase Storage: {detalhe}"
    except Exception as exc:
        return None, f"Falha de rede no Supabase Storage: {exc}"
