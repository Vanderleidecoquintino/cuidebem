import io
import random
import os
import smtplib
from urllib.parse import quote_plus
from email.message import EmailMessage
from PIL import Image, ImageOps
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from datetime import date, datetime, timedelta
import math


def _safe_float(val, default=0.0):
    try:
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return default
from database import (
    init_db,
    obter_configs,
    salvar_config,
    registrar_conta_cuidador,
    confirmar_codigo_email,
    ativar_email_manual_admin,
    autenticar_cuidador,
    obter_cuidador_por_id,
    listar_cuidadores,
    obter_cuidadores_por_ids,
    atualizar_cuidador_completo_admin,
    excluir_cuidador,
    criar_solicitacao,
    autenticar_familia,
    listar_solicitacoes,
    listar_solicitacoes_por_email,
    listar_solicitacoes_do_cuidador,
    atualizar_alocacao_solicitacao,
    registrar_ponto_facial,
    listar_registros_ponto,
    listar_diario,
    registrar_evento_diario,
    listar_relatorio_escalas,
    listar_relatorio_turnos,
    atualizar_solicitacao_admin,
    excluir_solicitacao,
    excluir_registro_ponto,
    atualizar_pix_cuidador,
    atualizar_preferencia_escala_cuidador,
    atualizar_regra_recebimento_solicitacao,
    atualizar_escala_financeiro_admin,
    registrar_ocorrencia_plantao,
    listar_ocorrencias_plantao,
    excluir_ocorrencia_plantao,
    gerar_agenda_plantoes_contrato,
    listar_agenda_plantoes,
    atualizar_status_dia_agenda,
    marcar_checkout_na_agenda,
    verificar_conflito_horario_cuidador,
    adicionar_dia_agenda_livre,
    gerar_agenda_periodo,
    atualizar_horario_dia_agenda,
    atualizar_valor_dia_agenda,
    excluir_dia_agenda,
    autenticar_admin,
    listar_admins,
    criar_subadmin,
    atualizar_permissoes_admin,
    excluir_admin,
    redefinir_senha_cuidador_admin,
    registrar_ponto_manual_admin,
)
from pdf_generator import gerar_contrato_agencia_pdf

st.set_page_config(
    page_title="CuidaBem | Gestão Profissional de Cuidadores",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_db()
cfg = obter_configs()

def _to_bytes(data):
    """Garante que dados binários (ex.: memoryview do PostgreSQL) virem bytes puros."""
    if data is None:
        return None
    if isinstance(data, memoryview):
        return bytes(data)
    if isinstance(data, bytearray):
        return bytes(data)
    return data

def _formatar_endereco(sol):
    partes = []
    if sol.get("endereco_atendimento"):
        partes.append(sol["endereco_atendimento"])
    if sol.get("complemento_atendimento"):
        partes.append(sol["complemento_atendimento"])
    bai_cid = " - ".join([x for x in [sol.get("bairro_atendimento"), sol.get("cidade_atendimento")] if x])
    if bai_cid:
        partes.append(bai_cid)
    if sol.get("cep_atendimento"):
        partes.append(f"CEP {sol['cep_atendimento']}")
    return ", ".join(partes) if partes else f"{sol.get('bairro_atendimento', '')} - {sol.get('cidade_atendimento', '')}"

def _ler_bytes_upload(uploaded_file):
    """Lê bytes de UploadedFile / camera_input de forma idempotente, segura contra reruns e ponteiro zerado."""
    if uploaded_file is None:
        return b""
    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    try:
        data = uploaded_file.getvalue()
        if data:
            return bytes(data)
    except Exception:
        pass
    try:
        return bytes(uploaded_file.read() or b"")
    except Exception:
        return b""


def _tentar_abrir_pillow(raw_bytes):
    """Tenta abrir imagem com Pillow (incluindo HEIC/HEIF se pillow-heif estiver instalado)."""
    try:
        return Image.open(io.BytesIO(raw_bytes))
    except Exception:
        pass
    try:
        import pillow_heif  # type: ignore
        pillow_heif.register_heif_opener()
        return Image.open(io.BytesIO(raw_bytes))
    except Exception:
        return None


def processar_imagem_upload(uploaded_file, max_dim=1024, qualidade=80, max_bytes_alvo=900 * 1024):
    """Converte imagens (JPG, PNG, WebP, BMP, TIFF, HEIC/HEIF) para JPEG orientado e comprimido."""
    if uploaded_file is None:
        return None
    raw_bytes = uploaded_file if isinstance(uploaded_file, (bytes, bytearray, memoryview)) else _ler_bytes_upload(uploaded_file)
    if isinstance(raw_bytes, memoryview):
        raw_bytes = bytes(raw_bytes)
    if not raw_bytes:
        return None

    img = _tentar_abrir_pillow(raw_bytes)
    if img is None:
        return raw_bytes

    try:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L"):
            if "A" in img.getbands():
                fundo = Image.new("RGB", img.size, (255, 255, 255))
                img_rgba = img.convert("RGBA")
                fundo.paste(img_rgba, mask=img_rgba.split()[-1])
                img = fundo
            else:
                img = img.convert("RGB")
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        q = int(qualidade)
        out = b""
        while q >= 45:
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=q, optimize=True)
            out = buf.getvalue()
            if len(out) <= max_bytes_alvo:
                break
            q -= 10
        return out if out else raw_bytes
    except Exception:
        return raw_bytes


def processar_documento_upload(uploaded_file):
    """Processa PDF ou imagem da galeria mantendo compatibilidade com SQLite/PostgreSQL."""
    if uploaded_file is None:
        return None
    nome_orig = getattr(uploaded_file, "name", None) or "documento"
    raw_bytes = _ler_bytes_upload(uploaded_file)
    if not raw_bytes:
        return None
    mime_orig = (getattr(uploaded_file, "type", "") or "").lower()
    if nome_orig.lower().endswith(".pdf") or "pdf" in mime_orig:
        return (raw_bytes, nome_orig)
    img_otimizada = processar_imagem_upload(uploaded_file, max_dim=1280, qualidade=82, max_bytes_alvo=1500 * 1024)
    if img_otimizada:
        base_nome = os.path.splitext(nome_orig)[0]
        return (img_otimizada, f"{base_nome}.jpg")
    return (raw_bytes, nome_orig)


def _diag_upload(label, up):
    """Exibe diagnóstico compacto do arquivo recebido pelo navegador."""
    if up is None:
        return
    raw = _ler_bytes_upload(up)
    mime = getattr(up, "type", "") or "desconhecido"
    nome = getattr(up, "name", "arquivo")
    st.caption(f"📎 {label}: `{nome}` | tipo: `{mime}` | {len(raw)} bytes")


def render_webrtc_camera_embed(key_prefix="webrtc_cam"):
    """Componente HTML/JS WebRTC para captura de selfie em Android/iframe com fallback de galeria."""
    html_code = f"""
    <div style="font-family: 'Plus Jakarta Sans', sans-serif; border: 1px solid #CBD5E1; border-radius: 12px; padding: 12px; background: #F8FAFC;">
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
        <button type="button" id="{key_prefix}_start" style="background:#1B4965;color:#fff;border:none;padding:8px 12px;border-radius:8px;cursor:pointer;font-weight:600;">📷 Abrir Câmera (WebRTC)</button>
        <button type="button" id="{key_prefix}_snap" disabled style="background:#0F766E;color:#fff;border:none;padding:8px 12px;border-radius:8px;cursor:pointer;font-weight:600;">📸 Capturar Foto</button>
        <button type="button" id="{key_prefix}_stop" disabled style="background:#64748B;color:#fff;border:none;padding:8px 12px;border-radius:8px;cursor:pointer;font-weight:600;">⏹ Parar</button>
      </div>
      <div id="{key_prefix}_status" style="font-size:12px;color:#334155;margin-bottom:8px;">Pronto. Se o iframe bloquear a câmera, use o envio por foto/galeria abaixo.</div>
      <video id="{key_prefix}_video" autoplay playsinline muted style="width:100%;max-height:260px;border-radius:10px;background:#0F172A;display:none;"></video>
      <canvas id="{key_prefix}_canvas" style="display:none;"></canvas>
      <div id="{key_prefix}_preview_wrap" style="margin-top:8px;display:none;">
        <img id="{key_prefix}_img" style="width:100%;max-height:240px;object-fit:contain;border-radius:10px;border:1px solid #CBD5E1;" />
        <div style="margin-top:6px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <a id="{key_prefix}_dl" download="selfie_cuidabem.jpg" style="background:#1E293B;color:#fff;text-decoration:none;padding:6px 10px;border-radius:6px;font-size:12px;font-weight:600;">⬇️ Baixar Selfie para Anexar</a>
          <span style="font-size:12px;color:#475569;">Salve e anexe no campo de galeria ao lado se o iframe não transmitir ao Python.</span>
        </div>
      </div>
    </div>
    <script>
    (function() {{
      let stream = null;
      const btnStart = document.getElementById("{key_prefix}_start");
      const btnSnap = document.getElementById("{key_prefix}_snap");
      const btnStop = document.getElementById("{key_prefix}_stop");
      const video = document.getElementById("{key_prefix}_video");
      const canvas = document.getElementById("{key_prefix}_canvas");
      const statusEl = document.getElementById("{key_prefix}_status");
      const wrap = document.getElementById("{key_prefix}_preview_wrap");
      const img = document.getElementById("{key_prefix}_img");
      const dl = document.getElementById("{key_prefix}_dl");

      function setStatus(msg, isErr) {{
        statusEl.textContent = msg;
        statusEl.style.color = isErr ? "#B91C1C" : "#334155";
      }}

      btnStart.onclick = async function() {{
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {{
          setStatus("Navegador/iframe sem suporte a getUserMedia. Use HTTPS e o campo de galeria.", true);
          return;
        }}
        try {{
          stream = await navigator.mediaDevices.getUserMedia({{
            video: {{ facingMode: {{ ideal: "user" }}, width: {{ ideal: 1280 }}, height: {{ ideal: 720 }} }},
            audio: false
          }});
          video.srcObject = stream;
          video.style.display = "block";
          btnSnap.disabled = false;
          btnStop.disabled = false;
          setStatus("Câmera ativa. Enquadre o rosto e toque em Capturar Foto.");
        }} catch (err) {{
          setStatus("Falha ao acessar câmera (verifique allow='camera' no iframe e permissão Android): " + err.message, true);
        }}
      }};

      btnSnap.onclick = function() {{
        if (!stream) return;
        const w = video.videoWidth || 640;
        const h = video.videoHeight || 480;
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(video, 0, 0, w, h);
        const dataUrl = canvas.toDataURL("image/jpeg", 0.82);
        img.src = dataUrl;
        dl.href = dataUrl;
        wrap.style.display = "block";
        setStatus("Selfie capturada! Baixe/anexe no campo de galeria ou use o st.camera_input.");
      }};

      btnStop.onclick = function() {{
        if (stream) {{
          stream.getTracks().forEach(t => t.stop());
          stream = null;
        }}
        video.style.display = "none";
        btnSnap.disabled = true;
        btnStop.disabled = true;
        setStatus("Câmera encerrada.");
      }};
    }})();
    </script>
    """
    components.html(html_code, height=360, scrolling=False)


def enviar_email_verificacao(destinatario, nome, codigo):
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASSWORD", "")
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))

    if not smtp_user or not smtp_pass:
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"CuidaBem - Código de Verificação: {codigo}"
        msg["From"] = smtp_user
        msg["To"] = destinatario
        msg.set_content(f"""Olá, {nome}!

Seu código de verificação para ativar seu cadastro na plataforma CuidaBem é:

{codigo}

Digite este código na tela de confirmação para concluir sua ativação.
Atenciosamente,
Equipe CuidaBem""")
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True
    except Exception:
        return False

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Esconde completamente o ícone/texto nativo (>>) da sidebar recolhida */
    [data-testid="collapsedControl"] *,
    [data-testid="stSidebarCollapsedControl"] *,
    [data-testid="stExpandSidebarButton"] * {
        display: none !important;
    }

    /* Move o botão do menu para o lado direito, sem fundo azul */
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stExpandSidebarButton"] {
        position: fixed !important;
        top: 10px !important;
        right: 10px !important;
        left: auto !important;
        z-index: 999999 !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        width: 36px !important;
        height: 36px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }

    /* Ícone ☰ limpo na cor escura padrão */
    [data-testid="collapsedControl"]::after,
    [data-testid="stSidebarCollapsedControl"]::after,
    [data-testid="stExpandSidebarButton"]::after {
        content: "☰";
        font-size: 22px;
        font-weight: 600;
        color: #31333F !important;
        line-height: 1;
    }

    /* Dá um pequeno espaço na direita da barra do Streamlit para não sobrepor os ícones */
    [data-testid="stToolbar"] {
        right: 48px !important;
    }

    .top-bar {
        background-color: #1B4965;
        color: #FFFFFF;
        padding: 8px 18px;
        border-radius: 8px;
        font-size: 0.85rem;
        font-weight: 500;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 18px;
    }

    .hero-box {
        background: linear-gradient(135deg, #FBF9F5 0%, #EEF4F8 100%);
        border: 1px solid #DCE6EE;
        border-radius: 16px;
        padding: 28px 32px;
        margin-bottom: 22px;
        box-shadow: 0 4px 20px rgba(27, 73, 101, 0.06);
    }
    .hero-badge {
        display: inline-block;
        background-color: #E0EEF5;
        color: #1B4965;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 5px 12px;
        border-radius: 20px;
        letter-spacing: 0.4px;
        margin-bottom: 12px;
    }
    .hero-title {
        color: #0F293A;
        font-size: 2.05rem;
        font-weight: 700;
        line-height: 1.2;
        margin: 0 0 12px 0;
    }
    .hero-subtitle {
        color: #475569;
        font-size: 1.0rem;
        line-height: 1.55;
        margin-bottom: 18px;
    }
    .trust-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 10px;
    }
    .trust-pill {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        color: #1E293B;
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 0.84rem;
        font-weight: 600;
    }

    .pillar-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #1B4965;
        border-radius: 12px;
        padding: 20px;
        height: 100%;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }
    .pillar-card h4 {
        color: #1B4965;
        margin-top: 0;
        margin-bottom: 8px;
        font-size: 1.05rem;
    }
    .pillar-card p {
        color: #475569;
        font-size: 0.92rem;
        line-height: 1.5;
        margin: 0;
    }

    .verified-tag {
        background-color: #DCFCE7;
        color: #166534;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 700;
    }
    .featured-tag {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-left: 6px;
    }
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="top-bar">
    <span>🩺 <strong>{cfg['nome_marca']}</strong> &nbsp;|&nbsp; {cfg['aviso_topo']}</span>
    <span>📞 Atendimento: {cfg['whatsapp_suporte']}</span>
</div>
""", unsafe_allow_html=True)

OPCOES_CATEGORIA = [
    "Cuidador (CBO 5162-10)",
    "Auxiliar de Enfermagem",
    "Técnico de Enfermagem",
    "Enfermeiro(a)",
]

OPCOES_MENU = [
    "🏛️ Institucional & Equipe",
    "👨‍👩‍👧 Área da Família (Login & Orçamento)",
    "🤝 Área do Cuidador (Login & Cadastro)",
    "📡 IoT & Sensores (ESP32)",
    "⚙️ Back-end & Gestão (Admin)",
]

with st.sidebar:
    st.markdown(f"### 🩺 {cfg['nome_marca']}")
    st.caption("Menu de Navegação — v10.10.10")
    st.divider()
    menu_selecionado = st.radio(
        "Ir para:",
        OPCOES_MENU,
        label_visibility="collapsed",
        key="menu_principal_sidebar",
    )
    st.divider()
    st.caption(f"📞 Atendimento: {cfg['whatsapp_suporte']}")

# ==============================================================================
# ABA 1: CAPA INSTITUCIONAL & VITRINE DE PROFISSIONAIS
# ==============================================================================
if menu_selecionado == "🏛️ Institucional & Equipe":
    capa_path = os.path.join("assets", "capa.jpg")
    if os.path.exists(capa_path):
        st.image(capa_path, width="stretch")
    else:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #1B4965 0%, #2C6E91 100%); color: white; border-radius: 16px; padding: 32px 24px; text-align: center; margin-bottom: 16px;">
            <div style="font-size: 2.6rem; margin-bottom: 8px;">🤝🩺💙</div>
            <h3 style="margin: 0 0 8px 0; color: #FFFFFF;">Cuidado Humanizado e Gerenciado</h3>
            <p style="font-size: 0.92rem; color: #E2E8F0; margin-bottom: 12px;">
                A CuidaBem seleciona, escala e acompanha os profissionais para que sua família tenha tranquilidade total.
            </p>
            <div style="background: rgba(255,255,255,0.14); padding: 6px 12px; border-radius: 8px; font-size: 0.8rem; display: inline-block;">
                Salve sua foto de capa em <strong>assets/capa.jpg</strong> no GitHub para exibi-la aqui no topo.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="hero-box">
        <div class="hero-badge">GESTÃO COMPLETA E CURADORIA TÉCNICA</div>
        <h1 class="hero-title">{cfg['slogan']}</h1>
        <p class="hero-subtitle">{cfg['subtitulo']}</p>
        <div class="trust-pills">
            <span class="trust-pill">✔ Escalas 12h, 24h e Mensal 30 Dias</span>
            <span class="trust-pill">✔ Check-in Facial + GPS</span>
            <span class="trust-pill">✔ Reposição Garantida</span>
            <span class="trust-pill">✔ Diário de Plantão Privado</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.info("📌 **Acesso Rápido:** Clique no ícone **☰** no canto superior esquerdo para navegar entre **👨‍👩‍👧 Área da Família**, **🤝 Área do Cuidador**, **📡 IoT & Sensores** e **⚙️ Back-end & Gestão (Admin)**.")

    p1, p2, p3 = st.columns(3, gap="medium")
    with p1:
        st.markdown("""
        <div class="pillar-card">
            <h4>1. Gestão Centralizada da Escala</h4>
            <p>Você contrata diretamente com a CuidaBem. Nossa coordenação dimensiona a equipe ideal (inclusive cobertura 24h por 30 dias com 4 cuidadores em escala 12x36).</p>
        </div>
        """, unsafe_allow_html=True)
    with p2:
        st.markdown("""
        <div class="pillar-card">
            <h4>2. Check-in Facial & Geolocalização</h4>
            <p>Controle rigoroso de presença: o profissional registra selfie ao vivo e localização GPS na entrada e saída de cada plantão na residência.</p>
        </div>
        """, unsafe_allow_html=True)
    with p3:
        st.markdown("""
        <div class="pillar-card">
            <h4>3. Segurança Clínica (CBO 5162-10)</h4>
            <p>Triagem técnica rigorosa feita por profissionais da área do cuidado e enfermagem, respeitando os limites legais da Lei nº 7.498/1986.</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    with st.container(border=True):
        st.markdown("### 💙 Quem Somos")
        st.write(cfg.get("quem_somos", "A CuidaBem oferece cuidado domiciliar humanizado, seguro e gerenciado."))

    st.divider()
    st.subheader("👥 Conheça Parte do Nosso Corpo Técnico de Cuidadores Verificados")
    st.caption("A alocação dos profissionais disponíveis para a sua região é realizada pela nossa coordenação após a solicitação de atendimento.")

    vitrine = listar_cuidadores(status="aprovado")
    if vitrine:
        cols_v = st.columns(2)
        for idx, c in enumerate(vitrine):
            with cols_v[idx % 2]:
                with st.container(border=True):
                    cf1, cf2 = st.columns([1, 2.8])
                    with cf1:
                        foto_raw = _to_bytes(c.get("foto_bytes"))
                        if foto_raw:
                            st.image(foto_raw, width="stretch")
                        else:
                            st.markdown("""
                            <div style="background:#EEF4F8; border-radius:12px; padding:22px 8px; text-align:center; color:#1B4965;">
                                <div style="font-size:2rem;">👤</div>
                                <div style="font-size:0.72rem; font-weight:600;">Validado</div>
                            </div>
                            """, unsafe_allow_html=True)
                    with cf2:
                        badge_dest = '<span class="featured-tag">★ DESTAQUE</span>' if c.get("destaque") else ""
                        cat_prof = c.get("categoria_profissional") or "Cuidador (CBO 5162-10)"
                        coren_num = (c.get("coren_numero") or "").strip()
                        coren_txt = f" | **COREN:** {coren_num}" if coren_num else ""
                        st.markdown(f"#### {c['nome']} <span class='verified-tag'>🛡️ VERIFICADO</span>{badge_dest}", unsafe_allow_html=True)
                        st.write(f"🩺 **{cat_prof}**{coren_txt}")
                        st.write(f"📍 **{c['cidade']} - {c['bairro']}** | ⭐ **{c['nota']:.1f}** | 💼 **{c['experiencia_anos']} anos exp.**")
                        st.write(f"**Especialidades:** {c['especialidades']}")
                        st.caption(c["curso_info"])

# ==============================================================================
# ABA 2: ÁREA PRIVADA DA FAMÍLIA (PADRONIZADA IGUAL AO CUIDADOR E ADMIN)
# ==============================================================================
elif menu_selecionado == "👨‍👩‍👧 Área da Família (Login & Orçamento)":
    if "familia_email_logado" not in st.session_state:
        st.session_state["familia_email_logado"] = None

    if not st.session_state["familia_email_logado"]:
        st.subheader("👨‍👩‍👧 Portal da Família")
        st.write("Acesse sua área restrita com e-mail e senha para acompanhar o diário e check-in facial, ou crie uma nova solicitação de atendimento.")

        tab_fam_login, tab_fam_criar = st.tabs([
            "🔑 Entrar na Minha Conta",
            "📝 Criar Conta / Nova Solicitação",
        ])

        with tab_fam_login:
            with st.container(border=True):
                st.markdown("#### Acesso Individual da Família")
                st.caption("Por segurança e privacidade (LGPD), os contratos e o diário ficam visíveis apenas para o responsável autenticado.")
                fam_login_email = st.text_input("E-mail cadastrado:", key="fam_login_email")
                fam_login_senha = st.text_input("Senha:", type="password", key="fam_login_senha")

                if st.button("Entrar na Área da Família", type="primary", width="stretch", key="btn_fam_login"):
                    sols_ok, msg_f = autenticar_familia(fam_login_email, fam_login_senha)
                    if sols_ok:
                        st.session_state["familia_email_logado"] = fam_login_email.strip().lower()
                        st.rerun()
                    else:
                        st.error(msg_f)

        with tab_fam_criar:
            st.markdown("#### Passo 1: Triagem & Simulador de Escala")
            st.write("Configure a necessidade do seu familiar. Nossa plataforma calcula automaticamente o dimensionamento da equipe e o investimento:")

            with st.container(border=True):
                c1, c2 = st.columns(2)
                with c1:
                    cidade_busca = st.text_input("Cidade do atendimento *", value="Diadema", key="fam_cid")
                    bairro_busca = st.text_input("Bairro do atendimento *", value="Centro", key="fam_bai")
                    tipo_atendimento = st.selectbox(
                        "Perfil de quem receberá o cuidado",
                        ["Pessoa Idosa", "Acompanhamento Hospitalar", "Pessoa com Deficiência (PcD)", "Criança"],
                        key="fam_tipo",
                    )
                    modalidade = st.selectbox(
                        "Plano / Modalidade de Cobertura *",
                        [
                            "Pacote Mensal Integral 30 dias / 24h (Escala 12x36 - 4 Cuidadores)",
                            "Pacote Mensal 30 dias / 24h (Escala 24x24 - 2 Cuidadores)",
                            "Pacote Mensal Diurno ou Noturno 30 dias / 12h (Escala 12x36 - 2 Cuidadores)",
                            "Pacote Semanal 7 dias / 24h (14 Plantões de 12h - 2 a 4 Cuidadores)",
                            "Plantão Avulso 24h (2 Plantões de 12h - 2 Cuidadores)",
                            "Plantão Avulso 12h (1 Plantão - 1 Cuidador)",
                            "Escala Personalizada / Variável (sob medida)",
                        ],
                        key="fam_mod",
                    )

                with c2:
                    st.markdown("**Atividades necessárias na rotina:**")
                    rotina_alzheimer = st.checkbox("Apoio especializado para Alzheimer / Demência", key="fam_alz")
                    rotina_mobilidade = st.checkbox("Auxílio para banho, troca e mobilidade reduzida", key="fam_mob")
                    rotina_medicacao_oral = st.checkbox("Administração de medicação via oral já prescrita", key="fam_med")
                    exige_enfermagem = st.checkbox(
                        "⚠️ O paciente necessita de curativos complexos, sondas, aspiração ou medicação injetável/venosa",
                        key="fam_enf",
                    )

            if exige_enfermagem:
                st.error("""🚨 **Alerta de Segurança Clínica (COREN / Lei nº 7.498/1986):**

Procedimentos invasivos, manuseio de sondas, curativos complexos e medicações injetáveis **não podem ser executados por cuidadores** — exigem profissional de Enfermagem sob supervisão de Enfermeiro.

Desmarque a opção clínica acima caso deseje contratar cuidadores exclusivamente para acompanhamento e atividades da vida diária.""")
            else:
                valor_base_repasse = float(cfg.get("valor_base_plantao_12h", 170))
                taxa_adm_pct = float(cfg.get("taxa_administracao", 25))

                if "24x24" in modalidade:
                    qtd_plantoes = 30
                    qtd_profissionais = 2
                    explicacao_escala = "30 plantões de 24h no mês (equivalentes a 60 turnos de 12h), operados por **2 cuidadores em revezamento 24x24** (trabalha 24h e folga 24h — 15 plantões/mês por profissional)."
                elif "30 dias / 24h" in modalidade:
                    qtd_plantoes = 60
                    qtd_profissionais = 4
                    explicacao_escala = "60 plantões de 12h no mês, operados por **4 cuidadores em revezamento 12x36** (2 no turno diurno e 2 no turno noturno), garantindo descanso seguro e zero sobrecarga."
                elif "30 dias / 12h" in modalidade:
                    qtd_plantoes = 30
                    qtd_profissionais = 2
                    explicacao_escala = "30 plantões de 12h no mês, operados por **2 cuidadores em revezamento 12x36** (dias pares e ímpares)."
                elif "7 dias / 24h" in modalidade:
                    qtd_plantoes = 14
                    qtd_profissionais = 2
                    explicacao_escala = "14 plantões de 12h na semana, operados por **2 a 4 cuidadores** em turnos alternados."
                elif "Avulso 24h" in modalidade:
                    qtd_plantoes = 2
                    qtd_profissionais = 2
                    explicacao_escala = "2 plantões seguidos de 12h (1 cuidador diurno + 1 cuidador noturno)."
                elif "Personalizada" in modalidade or "Variável" in modalidade:
                    qtd_plantoes = 1
                    qtd_profissionais = 1
                    explicacao_escala = "Escala variável/sob medida (ex.: mistura de plantões 12h, 24h, coberturas e feriados). Nossa coordenação ajustará as datas e valores exatos após o envio."
                else:
                    qtd_plantoes = 1
                    qtd_profissionais = 1
                    explicacao_escala = "1 plantão de 12h com 1 profissional designado pela coordenação."

                fator_turno = 2.0 if "24x24" in modalidade else 1.0
                repasse_total = round(qtd_plantoes * valor_base_repasse * fator_turno, 2)
                fator = max(0.1, 1.0 - (taxa_adm_pct / 100.0))
                valor_total_cliente = round(repasse_total / fator, 2)
                taxa_agencia_valor = round(valor_total_cliente - repasse_total, 2)
                valor_unitario_cliente = round(valor_total_cliente / qtd_plantoes, 2)

                st.divider()
                st.markdown("#### Passo 2: Dimensionamento, Endereço Completo & Cadastro")
                with st.container(border=True):
                    oc1, oc2, oc3, oc4 = st.columns(4)
                    oc1.metric("Equipe Dimensionada", f"{qtd_profissionais} Cuidador(es)")
                    oc2.metric("Total de Plantões (12h)", f"{qtd_plantoes} plantões")
                    oc3.metric("Valor por Plantão (12h)", f"R$ {valor_unitario_cliente:.2f}")
                    oc4.metric("Investimento Total", f"R$ {valor_total_cliente:.2f}")
                    st.info(f"""📋 **Como funciona esta escala:** {explicacao_escala}

🛡️ **Incluso na gestão CuidaBem:** Seleção técnica, contrato formal, controle de presença por **biometria facial + GPS**, diário digital privado e substituição garantida em caso de imprevistos.""")

                    with st.form("form_solicitar_atendimento"):
                        st.markdown("#### 2.1 Dados do Responsável & Acesso Privado")
                        fc1, fc2 = st.columns(2)
                        with fc1:
                            fam_nome = st.text_input("Nome completo do(a) Responsável *")
                            fam_cpf = st.text_input("CPF do(a) Responsável *", placeholder="000.000.000-00")
                            fam_email = st.text_input("E-mail pessoal (será seu login) *", placeholder="familia@exemplo.com")
                            fam_senha = st.text_input("Crie uma senha de acesso (mín. 6 caracteres) *", type="password")
                        with fc2:
                            fam_parentesco = st.text_input("Parentesco com o paciente", placeholder="Ex: Filho(a), Cônjuge, Neto(a)")
                            fam_tel = st.text_input("WhatsApp para contato *", placeholder="(11) 99999-9999")
                            contato_emerg = st.text_input("Contato de emergência secundário", placeholder="Nome + telefone (outro familiar/vizinho)")
                            fam_senha_conf = st.text_input("Confirme sua senha *", type="password")

                        st.divider()
                        st.markdown("#### 2.2 Endereço Completo do Local de Atendimento")
                        e1, e2 = st.columns([2.5, 1])
                        with e1:
                            end_rua = st.text_input("Rua / Avenida e Número *", placeholder="Ex: Rua das Flores, 120")
                        with e2:
                            end_cep = st.text_input("CEP *", placeholder="09910-000")
                        e3, e4 = st.columns(2)
                        with e3:
                            end_comp = st.text_input("Complemento / Apto / Bloco", placeholder="Ex: Casa 2 / Apto 41 Bloco B")
                        with e4:
                            end_ref = st.text_input("Ponto de referência / Regras da portaria", placeholder="Ex: Portão azul, portaria pede RG, tem cachorro")

                        st.divider()
                        st.markdown("#### 2.3 Ficha de Identificação & Foto do Paciente (Privada)")
                        st.caption("Visível apenas para você (logado), para o cuidador escalado e para a coordenação CuidaBem.")
                        pf1, pf2 = st.columns(2)
                        with pf1:
                            pac_nome = st.text_input("Nome do(a) Paciente *", value="Dona Helena")
                            pac_idade = st.text_input("Idade ou Data de Nascimento", placeholder="Ex: 82 anos")
                            data_ini = st.date_input("Data prevista de início *", value=date.today())
                        with pf2:
                            pac_alergias = st.text_input("Alergias / Restrições alimentares", placeholder="Ex: Dipirona, látex, intolerância à lactose")
                            pac_equip = st.text_input("Equipamentos em uso", placeholder="Ex: Cadeira de rodas, andador, cama hospitalar")
                            plano_ref = st.text_input("Plano de saúde / Hospital de referência", placeholder="Ex: Convênio X / Hospital Municipal")

                        pac_foto_up = st.file_uploader("Foto do(a) Paciente (opcional — ajuda na segurança da passagem de plantão)", type=["jpg", "jpeg", "png", "webp", "heic", "heif"], key="fam_pac_foto")

                        necessidades = []
                        if rotina_alzheimer:
                            necessidades.append("Apoio Alzheimer/Demência")
                        if rotina_mobilidade:
                            necessidades.append("Banho/Higiene/Mobilidade")
                        if rotina_medicacao_oral:
                            necessidades.append("Medicação via oral prescrita")
                        obs_triagem = f"{tipo_atendimento} | " + (", ".join(necessidades) if necessidades else "Acompanhamento diário")

                        if st.form_submit_button("✅ Criar Conta e Enviar Solicitação", type="primary", width="stretch"):
                            if not fam_nome or not fam_cpf or not fam_tel or not fam_email or not fam_senha or not pac_nome or not end_rua or not end_cep:
                                st.error("Preencha todos os campos obrigatórios marcados com * (incluindo e-mail, senha e endereço completo).")
                            elif len(fam_senha) < 6:
                                st.error("A senha deve ter pelo menos 6 caracteres.")
                            elif fam_senha != fam_senha_conf:
                                st.error("A confirmação de senha não confere.")
                            else:
                                pac_foto_bytes = processar_imagem_upload(pac_foto_up) if pac_foto_up else None
                                criar_solicitacao(
                                    familia_nome=fam_nome,
                                    familia_cpf=fam_cpf,
                                    familia_telefone=fam_tel,
                                    cidade_atendimento=cidade_busca,
                                    bairro_atendimento=bairro_busca,
                                    paciente_nome=pac_nome,
                                    modalidade=modalidade,
                                    qtd_plantoes=qtd_plantoes,
                                    qtd_profissionais=qtd_profissionais,
                                    data_inicio=data_ini.strftime("%d/%m/%Y"),
                                    valor_repasse_total=repasse_total,
                                    taxa_agencia_valor=taxa_agencia_valor,
                                    valor_total_cliente=valor_total_cliente,
                                    observacoes_triagem=obs_triagem,
                                    familia_email=fam_email,
                                    familia_senha=fam_senha,
                                    parentesco_responsavel=fam_parentesco,
                                    cep_atendimento=end_cep,
                                    endereco_atendimento=end_rua,
                                    complemento_atendimento=end_comp,
                                    referencia_acesso=end_ref,
                                    paciente_idade=pac_idade,
                                    paciente_alergias=pac_alergias,
                                    paciente_equipamentos=pac_equip,
                                    contato_emergencia=contato_emerg,
                                    plano_saude_ref=plano_ref,
                                    paciente_foto_bytes=pac_foto_bytes,
                                )
                                st.session_state["familia_email_logado"] = fam_email.strip().lower()
                                st.rerun()
    else:
        ft1, ft2 = st.columns([4, 1])
        with ft1:
            st.success(f"👨‍👩‍👧 Bem-vindo(a), **`{st.session_state['familia_email_logado']}`**")
        with ft2:
            if st.button("Sair da Conta", width="stretch", key="btn_fam_logout"):
                st.session_state["familia_email_logado"] = None
                st.rerun()

        minhas_sols = listar_solicitacoes_por_email(st.session_state["familia_email_logado"])
        if not minhas_sols:
            st.info("Nenhuma solicitação vinculada a este e-mail.")
        else:
            sol_sel = st.selectbox(
                "Selecione o seu atendimento:",
                options=minhas_sols,
                format_func=lambda x: f"Contrato #{x['id']:04d} — Paciente: {x['paciente_nome']} ({x['status_solicitacao']})",
            )
            with st.container(border=True):
                pf_a, pf_b = st.columns([1, 3])
                with pf_a:
                    foto_pac = _to_bytes(sol_sel.get("paciente_foto_bytes"))
                    if foto_pac:
                        st.image(foto_pac, width="stretch", caption=sol_sel["paciente_nome"])
                    else:
                        st.info("Sem foto cadastrada")
                with pf_b:
                    st.markdown(f"**Paciente:** {sol_sel['paciente_nome']} ({sol_sel.get('paciente_idade') or 'idade não informada'})")
                    st.markdown(f"**Endereço do atendimento:** {_formatar_endereco(sol_sel)}")
                    if sol_sel.get("referencia_acesso"):
                        st.caption(f"Portaria / Referência: {sol_sel['referencia_acesso']}")
                    if sol_sel.get("paciente_alergias"):
                        st.warning(f"⚠️ **Alergias / Restrições:** {sol_sel['paciente_alergias']}")
                    if sol_sel.get("paciente_equipamentos"):
                        st.write(f"**Equipamentos:** {sol_sel['paciente_equipamentos']}")

            # Bloco de pagamento da família
            st_pag = sol_sel.get("status_pagamento") or "Aguardando Pagamento"
            f_pag = sol_sel.get("forma_pagamento") or "Pix"
            lnk_pag = (sol_sel.get("link_pagamento") or "").strip()
            with st.container(border=True):
                st.markdown(f"**💳 Pagamento:** `{f_pag}` — Status: **`{st_pag}`** | Valor Total: **R$ {float(sol_sel.get('valor_total_cliente') or 0):.2f}**")
                if f_pag == "Pix" and cfg.get("chave_pix"):
                    st.caption(f"Chave Pix: **`{cfg['chave_pix']}`** ({cfg.get('titular_pix', 'CuidaBem')})")
                if lnk_pag:
                    st.markdown(f"[🔗 Abrir Link de Pagamento]({lnk_pag})")

            escalados = obter_cuidadores_por_ids(sol_sel.get("cuidadores_alocados", ""))
            if escalados:
                nomes_eq = ", ".join(c["nome"] for c in escalados)
                st.success(f"👥 **Equipe Designada pela CuidaBem:** {nomes_eq}")
            else:
                st.warning("⏳ A coordenação está finalizando a indicação dos profissionais para esta escala.")

            col_d1, col_d2 = st.columns(2)
            with col_d1:
                st.markdown("**📋 Diário de Cuidados:**")
                registros = listar_diario(sol_sel["id"])
                if not registros:
                    st.info("Nenhum registro lançado ainda.")
                else:
                    for reg in registros:
                        st.markdown(f"- **[{reg['horario']}] {reg['evento']}** *(por {reg.get('cuidador_nome', 'Cuidador')})*: {reg['observacao']}")
            with col_d2:
                st.markdown("**📍 Auditoria de Chegada / Saída (Check-in Facial):**")
                pontos = listar_registros_ponto(sol_sel["id"])
                if not pontos:
                    st.info("Nenhum check-in registrado neste contrato ainda.")
                else:
                    for pt in pontos:
                        st.markdown(f"- **{pt['tipo_registro']}** em `{pt['data_hora']}` — *{pt.get('cuidador_nome', '')}* | GPS: `{pt.get('localizacao_gps', 'Não informado')}`")

# ==============================================================================
# ABA 3: ÁREA PRIVADA DO CUIDADOR (CADASTRO COM DOCUMENTOS SEPARADOS, VERIFICAÇÃO E LOGIN)
# ==============================================================================
elif menu_selecionado == "🤝 Área do Cuidador (Login & Cadastro)":
    if "cuidador_logado_id" not in st.session_state:
        st.session_state["cuidador_logado_id"] = None

    if not st.session_state["cuidador_logado_id"]:
        st.subheader("🤝 Portal do Profissional Cuidador")
        st.write("Acesse sua área restrita com e-mail e senha verificados, ou faça seu credenciamento enviando seus documentos separados.")

        tab_login, tab_criar_conta, tab_verificar_email = st.tabs([
            "🔑 Entrar na Minha Conta",
            "📝 Criar Conta (Credenciamento)",
            "✉️ Verificar E-mail (Código)",
        ])

        with tab_login:
            with st.container(border=True):
                st.markdown("#### Acesso Individual do Profissional")
                st.caption("Contas de demonstração pré-aprovadas: `mariana@cuidabem.com` ou `carlos@cuidabem.com` | Senha: `123456`")
                email_login = st.text_input("E-mail cadastrado:", key="login_email")
                senha_login = st.text_input("Senha:", type="password", key="login_senha")

                if st.button("Entrar no Portal do Cuidador", type="primary", width="stretch"):
                    user_obj, msg_login = autenticar_cuidador(email_login, senha_login)
                    if user_obj:
                        st.session_state["cuidador_logado_id"] = user_obj["id"]
                        st.rerun()
                    elif msg_login == "EMAIL_NAO_VERIFICADO":
                        st.warning("⚠️ Seu e-mail ainda não foi verificado! Clique na aba **✉️ Verificar E-mail (Código)** acima para ativar sua conta.")
                    else:
                        st.error(msg_login)

        with tab_criar_conta:
            st.markdown("#### Pré-Cadastro e Credenciamento Profissional")
            st.write("Preencha seus dados reais, crie sua senha e anexe cada documento no seu respectivo campo (aceita foto da galeria ou PDF):")

            with st.form("form_nova_conta_cuidador", clear_on_submit=False):
                nome = st.text_input("Nome completo *")
                c_doc1, c_doc2 = st.columns(2)
                with c_doc1:
                    cpf = st.text_input("CPF *", placeholder="000.000.000-00")
                    email_cad = st.text_input("E-mail pessoal (será seu login) *", placeholder="seuemail@exemplo.com")
                with c_doc2:
                    telefone = st.text_input("WhatsApp *", placeholder="(11) 99999-9999")
                    senha_cad = st.text_input("Crie uma senha de acesso (mín. 6 caracteres) *", type="password")

                senha_conf = st.text_input("Confirme sua senha *", type="password")

                c_cat1, c_cat2 = st.columns(2)
                with c_cat1:
                    categoria_cad = st.selectbox("Categoria Profissional *", OPCOES_CATEGORIA)
                with c_cat2:
                    coren_cad = st.text_input("Número do COREN (obrigatório para Enfermagem)", placeholder="Ex: COREN-SP 123456")

                c_loc1, c_loc2 = st.columns(2)
                with c_loc1:
                    cidade = st.text_input("Cidade onde reside *", value="Diadema")
                with c_loc2:
                    bairro = st.text_input("Bairro *")

                experiencia = st.number_input("Anos de experiência comprovada *", min_value=0, max_value=40, value=2)
                especialidades = st.multiselect(
                    "Áreas de atuação *",
                    ["Idosos", "Alzheimer / Demência", "Mobilidade Reduzida", "Acompanhamento Hospitalar", "PcD", "Infantil"],
                    default=["Idosos"],
                )
                valor_rep = st.number_input("Expectativa de repasse por plantão 12h (R$) *", min_value=80.0, max_value=500.0, value=float(cfg.get("valor_base_plantao_12h", 170)), step=5.0)
                curso = st.text_input("Formação e carga horária *", placeholder="Ex: Curso de Cuidador de Idosos - 160h")
                bio = st.text_area("Apresentação profissional *", placeholder="Descreva sua experiência com pacientes e disponibilidade de escala (12x36 dia/noite)...")

                st.divider()
                st.markdown("#### 📎 Anexos Individuais (Foto da Galeria ou PDF)")
                st.caption("Envie cada item separadamente. Aguarde o nome do arquivo aparecer abaixo do botão antes de enviar o formulário.")

                foto_upload = st.file_uploader("1. Foto Oficial de Rosto (para perfil e check-in facial) *", type=["jpg", "jpeg", "png", "webp", "heic", "heif"], key="cad_foto_rosto")

                up_c1, up_c2 = st.columns(2)
                with up_c1:
                    rg_upload = st.file_uploader("2. Documento de Identidade (RG / CNH com CPF)", key="cad_doc_rg")
                    antecedentes_upload = st.file_uploader("4. Certidão de Antecedentes Criminais", key="cad_doc_ant")
                with up_c2:
                    endereco_upload = st.file_uploader("3. Comprovante de Endereço", key="cad_doc_end")
                    certificado_upload = st.file_uploader("5. Certificado de Curso de Cuidador / Diploma", key="cad_doc_cert")

                aceite_bio = st.checkbox("Declaro que as informações são verdadeiras e concordo com o uso de selfie ao vivo + localização GPS no início e fim dos plantões para segurança dos pacientes (LGPD).")

                if st.form_submit_button("Criar Minha Conta e Enviar Documentos", type="primary", width="stretch"):
                    if not nome or not cpf or not email_cad or not senha_cad or not bairro or not curso or not bio:
                        st.error("Preencha todos os campos obrigatórios marcados com *.")
                    elif len(senha_cad) < 6:
                        st.error("A senha deve ter pelo menos 6 caracteres.")
                    elif senha_cad != senha_conf:
                        st.error("A confirmação de senha não confere.")
                    elif categoria_cad != "Cuidador (CBO 5162-10)" and not coren_cad.strip():
                        st.error("Para categorias de Enfermagem, informe o número do COREN.")
                    elif not aceite_bio:
                        st.error("É necessário aceitar o termo de veracidade e verificação biométrica (LGPD).")
                    else:
                        foto_bytes = processar_imagem_upload(foto_upload) if foto_upload else None
                        rg_pack = processar_documento_upload(rg_upload)
                        end_pack = processar_documento_upload(endereco_upload)
                        ant_pack = processar_documento_upload(antecedentes_upload)
                        cert_pack = processar_documento_upload(certificado_upload)

                        ok, msg_cad, codigo_gerado = registrar_conta_cuidador(
                            nome=nome,
                            cpf=cpf,
                            email=email_cad,
                            senha=senha_cad,
                            telefone=telefone,
                            cidade=cidade,
                            bairro=bairro,
                            experiencia_anos=int(experiencia),
                            especialidades=", ".join(especialidades),
                            valor_repasse_plantao=float(valor_rep),
                            curso_info=curso,
                            bio=bio,
                            foto_bytes=foto_bytes,
                            doc_rg_bytes=rg_pack[0] if rg_pack else None,
                            doc_rg_nome=rg_pack[1] if rg_pack else None,
                            doc_endereco_bytes=end_pack[0] if end_pack else None,
                            doc_endereco_nome=end_pack[1] if end_pack else None,
                            doc_antecedentes_bytes=ant_pack[0] if ant_pack else None,
                            doc_antecedentes_nome=ant_pack[1] if ant_pack else None,
                            doc_certificado_bytes=cert_pack[0] if cert_pack else None,
                            doc_certificado_nome=cert_pack[1] if cert_pack else None,
                            aceite_biometria=1,
                            categoria_profissional=categoria_cad,
                            coren_numero=coren_cad.strip(),
                        )
                        if not ok:
                            st.error(msg_cad)
                        else:
                            enviado_smtp = enviar_email_verificacao(email_cad, nome, codigo_gerado)
                            st.session_state["email_pendente_verif"] = email_cad.strip().lower()
                            if enviado_smtp:
                                st.success(f"{msg_cad} Enviamos o código de 6 dígitos para **{email_cad}**.")
                            else:
                                st.success(f"{msg_cad} Use seu código de ativação agora na aba **✉️ Verificar E-mail**: **`{codigo_gerado}`**")

        with tab_verificar_email:
            with st.container(border=True):
                st.markdown("#### Ativação de Conta por Código de E-mail")
                email_default = st.session_state.get("email_pendente_verif", "")
                email_v = st.text_input("E-mail cadastrado:", value=email_default, key="verif_email_input")
                cod_v = st.text_input("Código de 6 dígitos recebido:", max_chars=6, key="verif_cod_input")
                if st.button("Confirmar Código e Ativar E-mail", type="primary", width="stretch"):
                    ok_v, msg_v = confirmar_codigo_email(email_v, cod_v)
                    if ok_v:
                        st.success(msg_v)
                    else:
                        st.error(msg_v)

    else:
        cuidador_logado = obter_cuidador_por_id(st.session_state["cuidador_logado_id"])
        if not cuidador_logado:
            st.session_state["cuidador_logado_id"] = None
            st.rerun()

        top_c1, top_c2 = st.columns([4, 1])
        with top_c1:
            st.success(f"👤 Bem-vindo(a), **{cuidador_logado['nome']}** (`{cuidador_logado['email']}`)")
        with top_c2:
            if st.button("Sair da Conta", width="stretch"):
                st.session_state["cuidador_logado_id"] = None
                st.rerun()

        if cuidador_logado["status"] == "pendente":
            st.warning("""⏳ **Seu cadastro está em análise pela nossa Curadoria Técnica.**

Seu e-mail já foi verificado com sucesso! Assim que a diretoria validar seus certificados e documentação no Back-end, os seus plantões escalados aparecerão automaticamente aqui.""")
        elif cuidador_logado["status"] == "recusado":
            st.error("❌ Seu credenciamento não foi aprovado pela curadoria técnica no momento. Entre em contato com o suporte da CuidaBem caso precise reenviar algum documento.")
        else:
            meus_contratos = listar_solicitacoes_do_cuidador(cuidador_logado["id"])

            if not meus_contratos:
                st.info("""📋 **Você está ativo(a) e aprovado(a) na base CuidaBem!**

No momento não há nenhum plantão ativo alocado para o seu perfil. Assim que a coordenação escalar você para uma família, o contrato aparecerá aqui para Check-in Facial e Diário.""")
            else:
                # --- Dados Pix do Cuidador (editável pelo próprio profissional) ---
                with st.expander("💳 Meus Dados de Recebimento (Chave Pix)", expanded=not bool((cuidador_logado.get("chave_pix") or "").strip())):
                    op_tpix = ["CPF", "Celular", "E-mail", "Aleatória"]
                    tpix_atual = cuidador_logado.get("tipo_pix") or "CPF"
                    idx_tpix = op_tpix.index(tpix_atual) if tpix_atual in op_tpix else 0
                    px1, px2 = st.columns([1, 2])
                    with px1:
                        meu_tipo_pix = st.selectbox("Tipo de chave:", op_tpix, index=idx_tpix, key="cuid_meu_tpix")
                    with px2:
                        minha_chave_pix = st.text_input("Sua Chave Pix:", value=cuidador_logado.get("chave_pix") or "", placeholder="Digite sua chave para recebimento", key="cuid_minha_cpix")
                    if st.button("💾 Salvar Minha Chave Pix", key="btn_salvar_meu_pix"):
                        atualizar_pix_cuidador(cuidador_logado["id"], meu_tipo_pix, minha_chave_pix.strip())
                        cuidador_logado["tipo_pix"] = meu_tipo_pix
                        cuidador_logado["chave_pix"] = minha_chave_pix.strip()
                        st.success("Chave Pix salva com sucesso!")
                        st.rerun()

                with st.expander("🧭 Minha Preferência de Escala / Disponibilidade", expanded=False):
                    _opcoes_pref_c = [
                        "Sem preferência (disponível para qualquer escala)",
                        "12x36 Diurno",
                        "12x36 Noturno",
                        "24x24 (Alternando dias ímpares/pares)",
                        "Plantões Avulsos / Coberturas",
                        "Escala Personalizada / Variável (sob medida)",
                    ]
                    _pref_atual = str(cuidador_logado.get("preferencia_escala") or "").strip()
                    if _pref_atual and _pref_atual not in _opcoes_pref_c:
                        _opcoes_pref_c.insert(0, _pref_atual)
                    _idx_pref_c = _opcoes_pref_c.index(_pref_atual) if _pref_atual in _opcoes_pref_c else 0
                    minha_pref_escala = st.selectbox(
                        "Escolha sua preferência de turno para orientar a coordenação na alocação:",
                        options=_opcoes_pref_c,
                        index=_idx_pref_c,
                        key="cuid_pref_escala_sel",
                    )
                    if st.button("💾 Salvar Preferência de Escala", key="btn_sv_pref_cuid", width="stretch"):
                        atualizar_preferencia_escala_cuidador(cuidador_logado["id"], minha_pref_escala)
                        cuidador_logado["preferencia_escala"] = minha_pref_escala
                        st.success("Preferência de escala salva com sucesso!")
                        st.rerun()

                st.subheader("📅 Minha Agenda Interativa (12x36 / 24x24) & Previsão de Pix")
                sol_ag_sel = st.selectbox(
                    "Selecione o contrato para ver suas datas e saldo a receber:",
                    options=meus_contratos,
                    format_func=lambda x: f"Contrato #{x['id']:04d} — {x.get('paciente_nome','-')} ({x.get('modalidade','')})",
                    key="cuid_sel_contrato_agenda",
                )
                mod_ag = str(sol_ag_sel.get("modalidade") or "")
                q_plan_tot = max(1, int(sol_ag_sel.get("qtd_plantoes") or 1))
                q_prof_tot = max(1, int(sol_ag_sel.get("qtd_profissionais") or 1))
                q_plan_cuid = max(1, q_plan_tot // q_prof_tot)
                val_rep_tot = float(sol_ag_sel.get("valor_repasse_total") or 0.0)
                val_por_plantao = round(val_rep_tot / q_plan_tot, 2) if val_rep_tot > 0 else float(cuidador_logado.get("valor_repasse_plantao") or 170.0)

                agenda_dias = listar_agenda_plantoes(sol_ag_sel["id"], cuidador_logado["id"])
                if not agenda_dias:
                    ids_aloc_cuid = [
                        int(x)
                        for x in str(sol_ag_sel.get("cuidadores_alocados") or "").split(",")
                        if x.strip().isdigit()
                    ]
                    pos_cuid = ids_aloc_cuid.index(int(cuidador_logado["id"])) if int(cuidador_logado["id"]) in ids_aloc_cuid else 0
                    offset_dias_cuid = pos_cuid % 2
                    gerar_agenda_plantoes_contrato(
                        sol_ag_sel["id"],
                        cuidador_logado["id"],
                        sol_ag_sel.get("data_inicio") or datetime.now().strftime("%d/%m/%Y"),
                        mod_ag,
                        qtd_plantoes_cuidador=q_plan_cuid,
                        valor_plantao=val_por_plantao,
                        offset_dias=offset_dias_cuid,
                    )
                    agenda_dias = listar_agenda_plantoes(sol_ag_sel["id"], cuidador_logado["id"])

                qtd_cumpridos = sum(1 for d in agenda_dias if d.get("status_dia") == "Cumprido")
                qtd_total_ag = len(agenda_dias)
                saldo_base = sum((val_por_plantao if d.get("valor_plantao") is None else _safe_float(d.get("valor_plantao"), 0.0)) for d in agenda_dias if d.get("status_dia") == "Cumprido")
                ocs_cuid = [o for o in listar_ocorrencias_plantao(sol_ag_sel["id"]) if int(o.get("cuidador_id") or 0) == int(cuidador_logado["id"])]
                ajuste_ocs = sum(float(o.get("ajuste_valor") or 0.0) for o in ocs_cuid)
                saldo_liquido = max(0.0, saldo_base + ajuste_ocs)

                with st.container(border=True):
                    ma1, ma2, ma3 = st.columns(3)
                    ma1.metric("Plantões Cumpridos", f"{qtd_cumpridos} / {qtd_total_ag}")
                    _vals_ativos_cuid = sorted({
                        round(_safe_float(_dx.get("valor_plantao"), 0.0), 2)
                        for _dx in agenda_dias
                        if str(_dx.get("status_dia") or "Previsto") in ("Previsto", "Cumprido")
                    })
                    if len(_vals_ativos_cuid) == 1:
                        _lbl_val_cuid = f"R$ {_vals_ativos_cuid[0]:.2f}"
                    elif len(_vals_ativos_cuid) > 1:
                        _lbl_val_cuid = f"R$ {_vals_ativos_cuid[0]:.2f} – R$ {_vals_ativos_cuid[-1]:.2f}"
                    else:
                        _lbl_val_cuid = f"R$ {val_por_plantao:.2f}"
                    ma2.metric("Valor por Plantão", _lbl_val_cuid)
                    ma3.metric("Saldo Acumulado (Pix)", f"R$ {saldo_liquido:.2f}")
                    if qtd_total_ag > 0:
                        st.progress(min(1.0, qtd_cumpridos / qtd_total_ag))
                    if ajuste_ocs != 0:
                        st.caption(f"Inclui ajuste de ocorrências (bônus/descontos): R$ {ajuste_ocs:+.2f}")
                    chave_pix_c = (cuidador_logado.get("chave_pix") or "").strip()
                    if chave_pix_c:
                        st.caption(f"🔑 Chave Pix cadastrada ({cuidador_logado.get('tipo_pix','CPF')}): **`{chave_pix_c}`**")
                    else:
                        st.warning("⚠️ Cadastre sua Chave Pix acima para facilitar o recebimento.")

                # Visão resumida por dia do contrato (mostra quem está escalado em cada data)
                _ids_eq_res = [
                    int(x) for x in str(sol_ag_sel.get("cuidadores_alocados") or "").split(",") if x.strip().isdigit()
                ]
                _eq_res = obter_cuidadores_por_ids(sol_ag_sel.get("cuidadores_alocados") or "")
                _mapa_res_dia = {}
                for _c_r in _eq_res:
                    _ag_r = listar_agenda_plantoes(sol_ag_sel["id"], _c_r["id"])
                    for _d_r in _ag_r:
                        _dt_s = str(_d_r.get("data_plantao") or "").strip()
                        if not _dt_s:
                            continue
                        _cur_n = (_c_r.get("nome") or "Cuidador").split()[0]
                        _st_r = _d_r.get("status_dia") or "Previsto"
                        _ic_r = "✅" if _st_r == "Cumprido" else ("❌" if _st_r == "Falta" else "⏳")
                        _hr_r = str(_d_r.get("horario_previsto") or "").strip()
                        if "24h" in _hr_r.lower() or "24x24" in _hr_r.lower():
                            _t_curto = "24h"
                        elif "noturno" in _hr_r.lower():
                            _t_curto = "Noturno"
                        elif "diurno" in _hr_r.lower():
                            _t_curto = "Diurno"
                        else:
                            _t_curto = _hr_r or "Turno"
                        _v_res = _safe_float(_d_r.get("valor_plantao"), 0.0)
                        _mapa_res_dia.setdefault(_dt_s, []).append(f"{_cur_n} ({_t_curto} — R$ {_v_res:.2f} {_ic_r})")
                if _mapa_res_dia:
                    def _parse_dt_br(ds):
                        try:
                            return datetime.strptime(ds, "%d/%m/%Y")
                        except Exception:
                            return datetime.max
                    _itens_res = [
                        f"**{ds[:5]}** – {', '.join(nomes)}"
                        for ds, nomes in sorted(_mapa_res_dia.items(), key=lambda kv: _parse_dt_br(kv[0]))
                    ]
                    with st.expander("🗓️ Visão resumida da escala do contrato (por dia)", expanded=False):
                        st.markdown(" | ".join(_itens_res))

                with st.expander("📅 Gerar período flexível (ex.: dia 1 ao 10 ou 19/12 ao 05/01)", expanded=False):
                    _p1, _p2 = st.columns(2)
                    with _p1:
                        _p_ini = st.date_input("Data início:", value=date.today(), key=f"cuid_per_ini_{sol_ag_sel['id']}")
                    with _p2:
                        _p_fim = st.date_input("Data fim:", value=date.today(), key=f"cuid_per_fim_{sol_ag_sel['id']}")
                    _p_freq = st.radio(
                        "Frequência:",
                        ["Dia sim, dia não (12x36 / 24x24)", "Todos os dias seguidos"],
                        horizontal=True,
                        key=f"cuid_per_freq_{sol_ag_sel['id']}",
                    )
                    _p_turno = st.radio(
                        "Turno / Escala:",
                        ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)"],
                        key=f"cuid_per_tr_{sol_ag_sel['id']}",
                    )
                    _p_val = st.number_input("Valor por plantão (R$):", min_value=0.0, value=float(val_por_plantao), step=10.0, key=f"cuid_per_val_{sol_ag_sel['id']}")
                    if st.button("📅 Gerar datas desse período", key=f"btn_cuid_per_{sol_ag_sel['id']}", width="stretch"):
                        _passo = 2 if "Dia sim" in _p_freq else 1
                        _criados = gerar_agenda_periodo(
                            sol_ag_sel["id"],
                            cuidador_logado["id"],
                            _p_ini.strftime("%d/%m/%Y"),
                            _p_fim.strftime("%d/%m/%Y"),
                            _p_turno,
                            passo_dias=_passo,
                            valor_plantao=float(_p_val),
                            origem="Período Flexível (Cuidador)",
                        )
                        st.success(f"{_criados} data(s) adicionada(s) em ordem cronológica!")
                        st.rerun()

                with st.expander("➕ Adicionar dia avulso na minha agenda (ex.: 31/12, 02/01)", expanded=False):
                    _av1, _av2 = st.columns([1, 1.5])
                    with _av1:
                        _av_dt = st.date_input("Data do plantão:", value=date.today(), key=f"cuid_av_dt_{sol_ag_sel['id']}")
                    with _av2:
                        _av_turno = st.radio(
                            "Turno / Escala:",
                            ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)", "Personalizado"],
                            key=f"cuid_av_tr_{sol_ag_sel['id']}",
                        )
                    if _av_turno == "Personalizado":
                        _av_hr = st.text_input("Horário livre:", value="08h00 – 20h00", key=f"cuid_av_hr_{sol_ag_sel['id']}").strip()
                    else:
                        _av_hr = _av_turno
                    _av_val = st.number_input("Valor do plantão (R$):", min_value=0.0, value=float(val_por_plantao), step=10.0, key=f"cuid_av_val_{sol_ag_sel['id']}")
                    if st.button("➕ Salvar dia avulso na agenda", key=f"btn_cuid_add_av_{sol_ag_sel['id']}", width="stretch"):
                        adicionar_dia_agenda_livre(
                            sol_ag_sel["id"],
                            cuidador_logado["id"],
                            _av_dt.strftime("%d/%m/%Y"),
                            _av_hr,
                            valor_plantao=float(_av_val),
                            origem="Dia Avulso (Agenda)",
                        )
                        st.success(f"Dia {_av_dt.strftime('%d/%m/%Y')} adicionado à agenda!")
                        st.rerun()

                st.caption("Clique nos botões abaixo para riscar manualmente um plantão — ou faça o **Check-out Facial** abaixo que o sistema risca automaticamente.")
                opcoes_turno_dia = [
                    "Diurno (07h00 – 19h00)",
                    "Noturno (19h00 – 07h00)",
                    "24h seguidas (Escala 24x24)",
                    "Personalizado",
                ]
                for d_item in agenda_dias:
                    st_d = d_item.get("status_dia") or "Previsto"
                    icone = "✅" if st_d == "Cumprido" else ("❌" if st_d == "Falta" else "⏳")
                    hr_atual_d = str(d_item.get("horario_previsto") or "").strip()
                    if "24h" in hr_atual_d.lower() or "24x24" in hr_atual_d.lower():
                        idx_t = 2
                    elif "noturno" in hr_atual_d.lower():
                        idx_t = 1
                    elif "diurno" in hr_atual_d.lower():
                        idx_t = 0
                    else:
                        idx_t = 0 if not hr_atual_d else 3

                    with st.expander(f"{icone} {d_item.get('data_plantao')} — {hr_atual_d} ({st_d})", expanded=False):
                        st.markdown(f"**{icone} {d_item.get('data_plantao')}** — `{hr_atual_d}`")
                        st.caption(f"Status: **{st_d}** ({d_item.get('origem_marcacao','')}) | Valor: R$ {_safe_float(d_item.get('valor_plantao'), 0.0):.2f}")

                        turno_dia_sel = st.radio(
                            "Turno / Escala:",
                            opcoes_turno_dia,
                            index=idx_t,
                            horizontal=True,
                            key=f"ag_turno_rad_{d_item['id']}",
                        )
                        if turno_dia_sel == "Personalizado":
                            hr_final_dia = st.text_input(
                                "Horário:",
                                value=hr_atual_d or "08h00 – 20h00",
                                key=f"ag_turno_txt_{d_item['id']}",
                            ).strip()
                        else:
                            hr_final_dia = turno_dia_sel

                        conflito_card = None
                        if hr_final_dia:
                            conflito_card = verificar_conflito_horario_cuidador(
                                cuidador_logado["id"],
                                d_item.get("data_plantao"),
                                hr_final_dia,
                                excluir_solicitacao_id=sol_ag_sel["id"],
                            )
                        if conflito_card:
                            st.error(
                                f"🔒 Conflito em `{d_item.get('data_plantao')}`: você já está alocado(a) no "
                                f"Contrato #{int(conflito_card.get('solicitacao_id') or 0):04d} "
                                f"({conflito_card.get('horario_previsto','')}). Apenas o Admin pode liberar."
                            )

                        if hr_final_dia != hr_atual_d and hr_final_dia and not conflito_card:
                            if st.button("💾 Salvar Turno", key=f"ag_sv_hr_{d_item['id']}", width="stretch"):
                                atualizar_horario_dia_agenda(d_item["id"], hr_final_dia, origem="Alterado (Cuidador)")
                                st.success("Turno atualizado!")
                                st.rerun()

                        dc2, dc3 = st.columns(2)
                        with dc2:
                            if st_d != "Cumprido":
                                if st.button("✅ Marcar Cumprido", key=f"ag_ok_{d_item['id']}", width="stretch", disabled=bool(conflito_card)):
                                    if hr_final_dia and hr_final_dia != hr_atual_d:
                                        atualizar_horario_dia_agenda(d_item["id"], hr_final_dia, origem="Alterado (Cuidador)")
                                    atualizar_status_dia_agenda(d_item["id"], "Cumprido", origem="Manual (Cuidador)")
                                    st.rerun()
                            else:
                                if st.button("↩️ Desfazer", key=f"ag_undo_{d_item['id']}", width="stretch"):
                                    atualizar_status_dia_agenda(d_item["id"], "Previsto", origem="Desfeito")
                                    st.rerun()
                        with dc3:
                            if st_d != "Falta":
                                if st.button("❌ Falta", key=f"ag_falta_{d_item['id']}", width="stretch"):
                                    atualizar_status_dia_agenda(d_item["id"], "Falta", origem="Manual (Cuidador)")
                                    st.rerun()
                        if st.button("🔓 Liberar Data (remover sem marcar falta)", key=f"ag_lib_{d_item['id']}", width="stretch"):
                            excluir_dia_agenda(d_item["id"])
                            st.success(f"Data {d_item.get('data_plantao')} liberada sem registrar falta!")
                            st.rerun()


                with st.expander("🕒 Reservar Horário Livre neste Contrato (Diurno / Noturno / 24h)", expanded=False):
                    st.caption("Escolha uma data e o turno desejado. Se você já estiver alocado(a) em outro contrato no mesmo dia/turno, o botão de reserva fica oculto — apenas o Admin pode liberar.")
                    hl_c1, hl_c2 = st.columns([1, 1.5])
                    with hl_c1:
                        data_livre = st.date_input("Data desejada:", value=date.today(), key="cuid_data_livre")
                        data_livre_str = data_livre.strftime("%d/%m/%Y")
                    with hl_c2:
                        turno_livre = st.radio(
                            "Turno / Escala:",
                            ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)", "Personalizado"],
                            key="cuid_turno_livre_radio",
                        )
                    if turno_livre == "Personalizado":
                        horario_final_cuid = st.text_input("Informe o horário desejado:", value="08h00 – 20h00", key="cuid_hr_pers").strip()
                    else:
                        horario_final_cuid = turno_livre

                    conflito = verificar_conflito_horario_cuidador(
                        cuidador_logado["id"],
                        data_livre_str,
                        horario_final_cuid,
                    )
                    if conflito:
                        st.error(f"🔒 Indisponível — você já está alocado(a) em `{data_livre_str}` ({conflito.get('horario_previsto','')}) no Contrato #{int(conflito.get('solicitacao_id') or 0):04d}. Apenas o Admin pode liberar ou alterar.")
                    else:
                        st.success(f"🟢 Horário livre em `{data_livre_str}` — **{horario_final_cuid}**")
                        if st.button("✅ Reservar este Horário Livre", type="primary", width="stretch", key="btn_cuid_reservar_livre"):
                            adicionar_dia_agenda_livre(
                                sol_ag_sel["id"],
                                cuidador_logado["id"],
                                data_livre_str,
                                horario_final_cuid,
                                valor_plantao=val_por_plantao,
                                origem="Reserva Livre (Cuidador)",
                            )
                            st.success("Horário reservado na sua agenda!")
                            st.rerun()

                st.divider()
                st.subheader("📋 Resumo de Contratos Ativos (Sincronizado com a Agenda)")
                linhas_turnos = []
                agenda_por_contrato = {}
                for mc in meus_contratos:
                    ag_mc = listar_agenda_plantoes(mc["id"], cuidador_logado["id"])
                    agenda_por_contrato[mc["id"]] = ag_mc
                    cump_mc = sum(1 for d in ag_mc if d.get("status_dia") == "Cumprido")
                    tot_mc = len(ag_mc)
                    prox_d = next((d for d in ag_mc if d.get("status_dia") == "Previsto"), ag_mc[0] if ag_mc else None)
                    if prox_d:
                        horario_prev = prox_d.get("horario_previsto") or "-"
                        data_ref = prox_d.get("data_plantao") or mc.get("data_inicio") or "-"
                        st_ref = prox_d.get("status_dia") or "Previsto"
                    else:
                        mod_txt = str(mc.get("modalidade") or "")
                        if "Noturno" in mod_txt:
                            horario_prev = "19h00 – 07h00 (Noturno)"
                        elif "24h" in mod_txt:
                            horario_prev = "Revezamento 12x36 (07h/19h)"
                        else:
                            horario_prev = "07h00 – 19h00 (Diurno)"
                        data_ref = mc.get("data_inicio") or "-"
                        st_ref = mc.get("status_solicitacao") or "-"
                    end_fmt = _formatar_endereco(mc)
                    regra_rec = mc.get("regra_recebimento_cuidador") or "Pós-plantão"
                    linhas_turnos.append({
                        "Contrato": f"#{mc['id']:04d}",
                        "Paciente": mc.get("paciente_nome") or "-",
                        "Próximo / Ref.": data_ref,
                        "Turno Atual (Agenda)": horario_prev,
                        "Progresso": f"{cump_mc}/{tot_mc} cumpridos" if tot_mc > 0 else "Sem datas",
                        "Recebimento": regra_rec,
                        "Endereço": end_fmt,
                        "Status": st_ref,
                    })

                modo_agenda = st.radio(
                    "Visualizar como:",
                    ["📆 Agenda (Cartões por Data)", "📋 Tabela Compacta"],
                    horizontal=True,
                    key="modo_vis_agenda_cuid",
                )
                if "Agenda" in modo_agenda:
                    for mc in meus_contratos:
                        ag_mc = agenda_por_contrato.get(mc["id"], [])
                        cump_mc = sum(1 for d in ag_mc if d.get("status_dia") == "Cumprido")
                        falt_mc = sum(1 for d in ag_mc if d.get("status_dia") == "Falta")
                        prox_d = next((d for d in ag_mc if d.get("status_dia") == "Previsto"), ag_mc[0] if ag_mc else None)
                        if prox_d:
                            horario_prev = prox_d.get("horario_previsto") or "-"
                            data_ref = prox_d.get("data_plantao") or mc.get("data_inicio") or "A definir"
                        else:
                            mod_txt = str(mc.get("modalidade") or "")
                            if "Noturno" in mod_txt:
                                horario_prev = "19h00 – 07h00 (Noturno)"
                            elif "24h" in mod_txt:
                                horario_prev = "Revezamento 12x36 (07h/19h)"
                            else:
                                horario_prev = "07h00 – 19h00 (Diurno)"
                            data_ref = mc.get("data_inicio") or "A definir"
                        end_fmt = _formatar_endereco(mc)
                        regra_rec = mc.get("regra_recebimento_cuidador") or "Pós-plantão"
                        maps_url = f"https://www.google.com/maps/search/?api=1&query={quote_plus(end_fmt)}"
                        with st.container(border=True):
                            ag1, ag2 = st.columns([2.5, 1.3])
                            with ag1:
                                st.markdown(f"#### 🗓️ {data_ref} &nbsp;|&nbsp; `{horario_prev}`")
                                st.write(f"**Paciente:** {mc.get('paciente_nome') or '-'} (Contrato #{mc['id']:04d})")
                                st.write(f"**Endereço:** {end_fmt} — [Abrir no Google Maps]({maps_url})")
                                if ag_mc:
                                    resumo_datas = " · ".join([f"{d.get('data_plantao')} ({d.get('status_dia')})" for d in ag_mc[:5]])
                                    if len(ag_mc) > 5:
                                        resumo_datas += f" · +{len(ag_mc)-5} dia(s)"
                                    st.caption(f"Datas salvas: {resumo_datas}")
                            with ag2:
                                st.markdown(f"**Progresso:** `{cump_mc}/{len(ag_mc)}` cumpridos")
                                if falt_mc > 0:
                                    st.caption(f"Faltas: {falt_mc}")
                                st.markdown(f"**Recebimento:** `{regra_rec}`")
                                st.caption(f"Status: {mc.get('status_solicitacao') or '-'}")
                else:
                    st.dataframe(pd.DataFrame(linhas_turnos), width="stretch", hide_index=True)

                st.subheader("📸 Check-in / Check-out Facial & Diário dos Meus Plantões")
                sol_atual = st.selectbox(
                    "Selecione seu atendimento escalado:",
                    options=meus_contratos,
                    format_func=lambda x: f"Contrato #{x['id']:04d} — Paciente: {x['paciente_nome']} ({x['bairro_atendimento']})",
                    key="sol_ponto_priv",
                )

                end_completo_c = _formatar_endereco(sol_atual)
                maps_url = f"https://www.google.com/maps/search/?api=1&query={quote_plus(end_completo_c)}"
                with st.container(border=True):
                    fc_a, fc_b = st.columns([1, 3.2])
                    with fc_a:
                        foto_pac_c = _to_bytes(sol_atual.get("paciente_foto_bytes"))
                        if foto_pac_c:
                            st.image(foto_pac_c, width="stretch", caption=sol_atual["paciente_nome"])
                        else:
                            st.info("Sem foto do paciente")
                    with fc_b:
                        st.markdown(f"#### Paciente: {sol_atual['paciente_nome']} ({sol_atual.get('paciente_idade') or '-'})")
                        st.write(f"📍 **Endereço:** {end_completo_c} &nbsp;|&nbsp; [🗺️ Abrir rota no Google Maps]({maps_url})")
                        if sol_atual.get("referencia_acesso"):
                            st.caption(f"Portaria / Referência: {sol_atual['referencia_acesso']}")
                        if sol_atual.get("paciente_alergias"):
                            st.error(f"⚠️ **ATENÇÃO — Alergias/Restrições:** {sol_atual['paciente_alergias']}")
                        if sol_atual.get("paciente_equipamentos"):
                            st.write(f"🛏️ **Equipamentos:** {sol_atual['paciente_equipamentos']}")
                        if sol_atual.get("contato_emergencia"):
                            st.write(f"🚨 **Emergência:** {sol_atual['contato_emergencia']} | **Plano/Hosp.:** {sol_atual.get('plano_saude_ref') or '-'}")

                c_p1, c_p2 = st.columns(2, gap="large")
                with c_p1:
                    with st.container(border=True):
                        st.markdown("#### 1. Registro de Presença (Biometria Facial + GPS)")
                        tipo_ponto = st.radio(
                            "Tipo de registro:",
                            ["Check-in (Início do Plantão)", "Check-out (Encerramento do Plantão)"],
                            horizontal=True,
                        )
                        gps_info = st.text_input(
                            "Localização / Endereço de referência (GPS):",
                            value=end_completo_c,
                        )
                        obs_ponto = st.text_input("Observação de passagem de plantão:", placeholder="Ex: Plantão assumido no horário, paciente estável.")
                        st.caption("👇 Toque primeiro em **Take Photo** para capturar a foto e depois em **Confirmar Presença**:")
                        st.caption("👇 Capture via câmera nativa, envie pela galeria (Android/iframe) ou abra o WebRTC incorporado:")
                        selfie_foto = st.camera_input(
                            "Tire uma selfie ao vivo no local do atendimento *",
                            key=f"cam_selfie_{sol_atual['id']}_{cuidador_logado['id']}",
                        )
                        selfie_fallback = st.file_uploader(
                            "Envio por foto / galeria (JPG, PNG, WebP, HEIC)",
                            type=["jpg", "jpeg", "png", "webp", "heic", "heif"],
                            key=f"cam_fallback_{sol_atual['id']}_{cuidador_logado['id']}",
                        )
                        with st.expander("🌐 Câmera WebRTC (diagnóstico / iframe Android)", expanded=False):
                            render_webrtc_camera_embed(key_prefix=f"rtc_{sol_atual['id']}_{cuidador_logado['id']}")

                        _state_selfie_key = f"selfie_cache_{sol_atual['id']}_{cuidador_logado['id']}"
                        fonte_selfie = selfie_foto or selfie_fallback
                        if fonte_selfie is not None:
                            _raw_s = _ler_bytes_upload(fonte_selfie)
                            if _raw_s:
                                st.session_state[_state_selfie_key] = {
                                    "nome": getattr(fonte_selfie, "name", "selfie.jpg"),
                                    "bytes": _raw_s,
                                }
                                st.caption(f"📎 Foto pronta para envio: `{getattr(fonte_selfie, 'name', 'selfie.jpg')}` ({round(len(_raw_s) / 1024, 1)} KB)")

                        _cached_s = st.session_state.get(_state_selfie_key)
                        if st.button("🔐 Confirmar Presença com Biometria Facial", type="primary", width="stretch", key=f"btn_conf_ponto_{sol_atual['id']}_{cuidador_logado['id']}"):
                            _raw_final = _ler_bytes_upload(fonte_selfie) if fonte_selfie is not None else (_cached_s.get("bytes") if _cached_s else b"")
                            if not _raw_final:
                                st.error("Capture uma selfie com **Take Photo**, use o **WebRTC** ou selecione uma foto na galeria antes de confirmar.")
                            else:
                                selfie_bytes_proc = processar_imagem_upload(_raw_final, max_dim=900, qualidade=80)
                                if not selfie_bytes_proc:
                                    st.error("Não foi possível ler a imagem enviada (arquivo vazio ou corrompido). Tente novamente.")
                                else:
                                    try:
                                        registrar_ponto_facial(
                                            solicitacao_id=sol_atual["id"],
                                            cuidador_id=cuidador_logado["id"],
                                            tipo_registro=tipo_ponto,
                                            localizacao_gps=gps_info or end_completo_c,
                                            selfie_bytes=selfie_bytes_proc,
                                            observacao=obs_ponto or "Registro confirmado dentro do horário.",
                                        )
                                        st.session_state.pop(_state_selfie_key, None)
                                        if "Check-out" in tipo_ponto:
                                            marcou = marcar_checkout_na_agenda(sol_atual["id"], cuidador_logado["id"])
                                            if marcou:
                                                st.success(f"{tipo_ponto} registrado e **dia riscado automaticamente na sua Agenda**! Saldo Pix atualizado.")
                                            else:
                                                st.success(f"{tipo_ponto} registrado com sucesso em nome de **{cuidador_logado['nome']}**!")
                                        else:
                                            st.success(f"{tipo_ponto} registrado com sucesso em nome de **{cuidador_logado['nome']}**!")
                                    except Exception as exc_pt:
                                        st.error(f"Erro ao salvar o ponto no banco de dados: {exc_pt}")
                with c_p2:
                    with st.container(border=True):
                        st.markdown("#### 2. Atualizar Diário de Cuidados da Família")
                        evento = st.selectbox(
                            "Atividade realizada:",
                            [
                                "Alimentação",
                                "Hidratação (Água/Suco)",
                                "Banho e Higiene",
                                "Medicação Oral Prescrita",
                                "Troca / Conforto",
                                "Sinais / Observação Geral",
                            ],
                        )
                        obs_diario = st.text_area("Detalhes para a família:", placeholder="Ex: Almoçou bem, tomou medicação das 12h conforme prescrição.")
                        if st.button("📋 Publicar no Diário do Paciente", type="primary", width="stretch"):
                            registrar_evento_diario(
                                solicitacao_id=sol_atual["id"],
                                cuidador_id=cuidador_logado["id"],
                                paciente_nome=sol_atual["paciente_nome"],
                                evento=evento,
                                observacao=obs_diario or "Realizado conforme rotina.",
                            )
                            st.success("Atividade registrada no diário da família!")

                st.divider()
                st.subheader("🧾 Meu Histórico de Check-in / Check-out (por Cliente)")
                meus_pontos_todos = [
                    _p for _p in listar_registros_ponto()
                    if int(_p.get("cuidador_id") or 0) == int(cuidador_logado["id"])
                ]
                if not meus_pontos_todos:
                    st.info("Você ainda não possui registros de check-in ou check-out facial.")
                else:
                    clientes_c_op = sorted({
                        (int(_p.get("solicitacao_id") or 0), str(_p.get("paciente_nome") or "Sem paciente"))
                        for _p in meus_pontos_todos
                    }, key=lambda x: x[0], reverse=True)

                    cf1, cf2 = st.columns([1.8, 1.2])
                    with cf1:
                        filtro_cli_c = st.selectbox(
                            "Filtrar por Cliente / Paciente:",
                            options=["Todos"] + clientes_c_op,
                            format_func=lambda x: "Todos os clientes / pacientes" if x == "Todos" else f"Contrato #{x[0]:04d} — {x[1]}",
                            key="cuid_filtro_cli_bio",
                        )
                    with cf2:
                        filtro_tipo_c = st.selectbox(
                            "Tipo de registro:",
                            options=["Todos", "Check-in", "Check-out"],
                            key="cuid_filtro_tipo_bio",
                        )

                    pts_c_filt = []
                    for _pt in meus_pontos_todos:
                        if filtro_cli_c != "Todos" and int(_pt.get("solicitacao_id") or 0) != filtro_cli_c[0]:
                            continue
                        if filtro_tipo_c != "Todos" and filtro_tipo_c not in str(_pt.get("tipo_registro") or ""):
                            continue
                        pts_c_filt.append(_pt)

                    if not pts_c_filt:
                        st.warning("Nenhum registro encontrado para esse filtro.")
                    else:
                        pt_c_sel = st.selectbox(
                            f"Selecione o registro ({len(pts_c_filt)} encontrado(s)):",
                            options=pts_c_filt,
                            format_func=lambda x: f"#{x['id']} — {x.get('tipo_registro','')} | {x.get('paciente_nome','-')} ({x.get('data_hora','')})",
                            key="cuid_select_bio_unico",
                        )
                        with st.container(border=True):
                            cb1, cb2 = st.columns([1, 2.8])
                            with cb1:
                                selfie_c_raw = _to_bytes(pt_c_sel.get("selfie_bytes"))
                                if selfie_c_raw:
                                    st.image(selfie_c_raw, width="stretch", caption="Selfie registrada")
                                else:
                                    st.warning("Sem selfie")
                            with cb2:
                                st.markdown(f"#### {pt_c_sel.get('tipo_registro','')}")
                                st.write(f"**Contrato:** #{pt_c_sel['solicitacao_id']:04d} | **Paciente:** {pt_c_sel.get('paciente_nome','-')}")
                                st.write(f"🕒 **Data/Hora:** `{pt_c_sel.get('data_hora','-')}`")
                                st.write(f"📍 **GPS:** `{pt_c_sel.get('localizacao_gps','-')}`")
                                st.write(f"📝 **Observação:** {pt_c_sel.get('observacao','-')}")



        st.divider()
        with st.expander("🤖 Assistente CuidaBem (Recrutador Virtual & Copiloto de Campo)", expanded=False):
            st.caption("Tire dúvidas rápidas sobre sua escala, saldo Pix, endereço, regras legais (CBO 5162-10) ou credenciamento.")

            # Detecta se GEMINI_API_KEY está configurada nos Secrets do Streamlit ou variável de ambiente
            _gemini_key = ""
            try:
                _gemini_key = st.secrets.get("GEMINI_API_KEY", "")
            except Exception:
                _gemini_key = ""
            if not _gemini_key:
                _gemini_key = os.environ.get("GEMINI_API_KEY", "")

            if _gemini_key:
                st.caption("✨ Modo IA ativo (**Gemini**) — com fallback automático para regras locais.")
            else:
                st.caption("⚙️ Modo local ativo — adicione `GEMINI_API_KEY` nos Secrets do Streamlit para ativar a IA.")

            if "chat_cuidabem_msgs" not in st.session_state:
                st.session_state["chat_cuidabem_msgs"] = [
                    {
                        "role": "assistant",
                        "content": (
                            "Olá! Sou o **Assistente CuidaBem** 🤖.\n\n"
                            "Posso te ajudar com:\n\n"
                            "- **escala / próximo plantão**\n"
                            "- **saldo / Pix**\n"
                            "- **endereço / portaria**\n"
                            "- **check-in facial**\n"
                            "- **conflito de horário**\n"
                            "- **regras CBO 5162-10**\n"
                            "- **cadastro / documentos**"
                        ),
                    }
                ]

            def _montar_contexto_cuidador(cuidador_obj, contratos_lista):
                partes = []
                if cuidador_obj:
                    partes.append(f"Cuidador logado: {cuidador_obj.get('nome', '-')} | Status: {cuidador_obj.get('status', '-')}")
                    ch = (cuidador_obj.get("chave_pix") or "").strip()
                    partes.append(f"Chave Pix ({cuidador_obj.get('tipo_pix', 'CPF')}): {ch if ch else 'não cadastrada'}")
                if contratos_lista:
                    partes.append("Contratos e próximos plantões:")
                    for mc in contratos_lista[:5]:
                        ag = listar_agenda_plantoes(mc["id"], cuidador_obj["id"])
                        cump = sum(1 for d in ag if d.get("status_dia") == "Cumprido")
                        saldo_c = sum(_safe_float(d.get("valor_plantao"), 0.0) for d in ag if d.get("status_dia") == "Cumprido")
                        prox = next((d for d in ag if d.get("status_dia") == "Previsto"), None)
                        prox_txt = f"{prox.get('data_plantao')} ({prox.get('horario_previsto')})" if prox else "sem datas previstas pendentes"
                        diario_mc = listar_diario(mc["id"])[:5]
                        resumo_diario_txt = " | ".join(
                            [f"[{r.get('horario','')}] {r.get('evento','')}: {r.get('observacao','')}" for r in diario_mc]
                        ) if diario_mc else "sem registros recentes no diário"
                        alergias_txt = mc.get("paciente_alergias") or "nenhuma informada"
                        partes.append(
                            f"- Contrato #{mc['id']:04d} | Paciente: {mc.get('paciente_nome','-')} | "
                            f"Alergias: {alergias_txt} | "
                            f"Bairro/Cidade: {mc.get('bairro_atendimento','-')}, {mc.get('cidade_atendimento','-')} | "
                            f"Cumpridos: {cump}/{len(ag)} | Saldo estimado: R$ {saldo_c:.2f} | Próximo: {prox_txt} | "
                            f"Últimos registros do diário: {resumo_diario_txt}"
                        )
                return "\n".join(partes) if partes else "Usuário ainda não logado ou sem contratos ativos."

            def _responder_bot_local(pergunta, cuidador_obj, contratos_lista):
                q = (pergunta or "").lower().strip()
                if any(k in q for k in ["pix", "saldo", "receb", "pag", "quanto", "valor", "dinheiro"]):
                    if cuidador_obj and contratos_lista:
                        ch = (cuidador_obj.get("chave_pix") or "").strip()
                        total_cump = 0
                        saldo_est = 0.0
                        for mc in contratos_lista:
                            ag = listar_agenda_plantoes(mc["id"], cuidador_obj["id"])
                            for d in ag:
                                if d.get("status_dia") == "Cumprido":
                                    total_cump += 1
                                    saldo_est += _safe_float(d.get("valor_plantao"), 0.0)
                        pix_info = (
                            f"Chave Pix cadastrada ({cuidador_obj.get('tipo_pix','CPF')}): `{ch}`."
                            if ch else "⚠️ Você ainda não cadastrou sua Chave Pix no topo da Área do Cuidador."
                        )
                        return (
                            f"💰 Você tem **{total_cump} plantão(ões) cumprido(s)** somando aproximadamente "
                            f"**R$ {saldo_est:.2f}** (antes de ajustes de ocorrências).\n\n{pix_info}"
                        )
                    return "💰 Os pagamentos são feitos via **Pix** conforme a regra do contrato (pós-plantão ou mensal). Cadastre sua chave no expander **Meus Dados de Recebimento (Chave Pix)**."

                if any(k in q for k in ["plantão", "plantao", "escala", "horário", "horario", "próximo", "proximo", "agenda", "turno", "contrato"]):
                    if cuidador_obj and contratos_lista:
                        linhas = []
                        for mc in contratos_lista[:5]:
                            ag = listar_agenda_plantoes(mc["id"], cuidador_obj["id"])
                            prox = next((d for d in ag if d.get("status_dia") == "Previsto"), None)
                            if prox:
                                linhas.append(
                                    f"- **Contrato #{mc['id']:04d} ({mc.get('paciente_nome','-')}):** "
                                    f"`{prox.get('data_plantao')}` — {prox.get('horario_previsto')}"
                                )
                            else:
                                linhas.append(
                                    f"- **Contrato #{mc['id']:04d} ({mc.get('paciente_nome','-')}):** sem datas previstas pendentes."
                                )
                        return "📅 **Seus próximos plantões:**\n\n" + "\n".join(linhas)
                    return "📅 Trabalhamos com escalas **12x36** (Diurno 07h–19h / Noturno 19h–07h) e **24x24**."

                if any(k in q for k in ["endereço", "endereco", "onde", "local", "mapa", "portaria", "rua", "rota"]):
                    if cuidador_obj and contratos_lista:
                        mc = contratos_lista[0]
                        end_f = _formatar_endereco(mc)
                        ref = mc.get("referencia_acesso") or "Não informada"
                        return (
                            f"📍 **Contrato #{mc['id']:04d} ({mc.get('paciente_nome','-')}):**\n\n"
                            f"{end_f}\n\n"
                            f"Portaria / Referência: _{ref}_"
                        )
                    return "📍 O endereço completo e o link do Google Maps aparecem dentro da sua conta assim que você for escalado(a) para um paciente."

                if any(k in q for k in ["check", "selfie", "foto", "ponto", "gps", "entrada", "saída", "saida", "bater"]):
                    return (
                        "📸 **Como fazer o Check-in / Check-out Facial:**\n\n"
                        "1. Role até a seção **Check-in / Check-out Facial**.\n"
                        "2. Escolha *Check-in* ou *Check-out* e confira o endereço.\n"
                        "3. Toque em **Take Photo** para tirar a selfie ao vivo.\n"
                        "4. Toque em **Confirmar Presença com Biometria Facial**.\n\n"
                        "No **Check-out**, o sistema risca automaticamente o dia na sua agenda!"
                    )

                if any(k in q for k in ["passagem", "resumo", "rendição", "rendicao", "passar plantão", "passar plantao"]):
                    if cuidador_obj and contratos_lista:
                        mc = contratos_lista[0]
                        diario_mc = listar_diario(mc["id"])[:5]
                        alergias_txt = mc.get("paciente_alergias") or "Nenhuma informada"
                        if not diario_mc:
                            return (
                                f"📋 **Passagem de Plantão — Contrato #{mc['id']:04d} ({mc.get('paciente_nome','-')}):**\n\n"
                                f"- **Alertas / Alergias:** {alergias_txt}\n"
                                f"- **Últimos registros:** Ainda não há registros lançados no diário deste contrato."
                            )
                        itens_d = "\n".join(
                            [f"- **[{r.get('horario','')}] {r.get('evento','')}** *(por {r.get('cuidador_nome','Cuidador')})*: {r.get('observacao','')}" for r in diario_mc]
                        )
                        return (
                            f"📋 **Passagem de Plantão — Contrato #{mc['id']:04d} ({mc.get('paciente_nome','-')}):**\n\n"
                            f"- **Alertas / Alergias:** {alergias_txt}\n\n"
                            f"**Últimos registros do diário:**\n\n{itens_d}"
                        )
                    return "📋 O resumo de **Passagem de Plantão** aparece aqui assim que você estiver logado(a) com um contrato ativo."

                if any(k in q for k in ["diário", "diario", "relato", "aliment", "banho", "remédio", "remedio", "evolução", "evolucao"]):
                    return (
                        "📋 **Como registrar no Diário de Cuidados:**\n\n"
                        "1. Na seção **Atualizar Diário de Cuidados da Família**, escolha a atividade (ex.: Alimentação, Hidratação, Banho, Medicação Oral).\n"
                        "2. Escreva um resumo claro do que foi feito.\n"
                        "3. Clique em **Publicar no Diário do Paciente**."
                    )

                if any(k in q for k in ["conflito", "ocupado", "trava", "bloque", "encaval"]):
                    return (
                        "🔒 **Sobre conflitos de horário:** o sistema verifica automaticamente na base (`agenda_plantoes`) "
                        "se você já tem outro contrato no mesmo dia e turno. Se houver conflito, o botão de salvar/marcar cumprido "
                        "fica travado até ajustar o turno ou pedir liberação ao Admin."
                    )

                if any(k in q for k in ["falta", "dobragem", "atraso", "ocorrência", "ocorrencia", "substitu"]):
                    return (
                        "📌 **Falta, atraso ou dobragem:**\n\n"
                        "Avise a coordenação assim que possível. No cartão do dia você pode marcar **Falta** se necessário, "
                        "e ajustes financeiros (bônus por dobragem ou desconto) são registrados pelo Admin em **Ocorrências**."
                    )

                if any(k in q for k in ["cbo", "lei", "injeção", "injecao", "sonda", "curativo", "enferm", "pode fazer", "coren"]):
                    return (
                        "🩺 **Segurança Clínica (CBO 5162-10 / Lei nº 7.498/1986):**\n\n"
                        "Cuidadores atuam em **acompanhamento e atividades da vida diária** (alimentação, higiene, mobilidade, medicação oral já prescrita).\n\n"
                        "Procedimentos invasivos (sondas, injetáveis, venosos, curativos complexos) **exigem profissional de Enfermagem (COREN)**."
                    )

                if any(k in q for k in ["cadastro", "documento", "vaga", "trabalhar", "recrut", "entr"]):
                    return (
                        "📝 **Triagem / Credenciamento CuidaBem:**\n\n"
                        "Para entrar na equipe, acesse a aba **📝 Criar Conta (Credenciamento)** e envie:\n\n"
                        "- Foto oficial de rosto\n"
                        "- RG/CNH com CPF\n"
                        "- Comprovante de endereço\n"
                        "- Antecedentes criminais\n"
                        "- Certificado de curso (ou COREN, se Enfermagem)\n\n"
                        "Depois, confirme o código de 6 dígitos na aba **✉️ Verificar E-mail**!"
                    )

                return (
                    "Entendi! Ainda estou em evolução — posso te responder agora sobre:\n\n"
                    "- **escala / próximo plantão**\n"
                    "- **saldo / Pix**\n"
                    "- **endereço / portaria**\n"
                    "- **check-in facial**\n"
                    "- **diário de cuidados**\n"
                    "- **falta / dobragem / conflito de horário**\n"
                    "- **regras CBO 5162-10**\n"
                    "- **cadastro / documentos**"
                )

            def _responder_bot_cuidabem(pergunta, cuidador_obj, contratos_lista):
                if _gemini_key:
                    try:
                        from google import genai
                        client = genai.Client(api_key=_gemini_key)
                        contexto = _montar_contexto_cuidador(cuidador_obj, contratos_lista)
                        prompt_completo = (
                            "Você é o Assistente CuidaBem, um copiloto de campo e recrutador virtual da plataforma CuidaBem "
                            "(cuidadores de idosos no Brasil). Responda sempre em português do Brasil, de forma curta, clara e "
                            "organizada em tópicos (usando listas Markdown com '-' e quebras de linha) para fácil leitura no celular. "
                            "Nunca invente dados além do contexto abaixo. Reforce os limites da CBO 5162-10 / Lei 7.498/1986 quando "
                            "o assunto envolver procedimentos invasivos ou enfermagem.\n\n"
                            f"CONTEXTO DA CONTA:\n{contexto}\n\n"
                            f"PERGUNTA DO USUÁRIO:\n{pergunta}"
                        )
                        resp_ia = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=prompt_completo,
                        )
                        texto_ia = (getattr(resp_ia, "text", None) or "").strip()
                        if texto_ia:
                            return texto_ia
                    except Exception:
                        pass
                return _responder_bot_local(pergunta, cuidador_obj, contratos_lista)

            # Botões de atalho para celular
            qb1, qb2, qb3, qb4, qb5 = st.columns(5)
            prompt_atalho = None
            with qb1:
                if st.button("📋 Passagem", key="bot_btn_pass", width="stretch"):
                    prompt_atalho = "Faça o resumo de passagem de plantão com os últimos registros do diário, alergias e alertas."
            with qb2:
                if st.button("📅 Escalas", key="bot_btn_esc", width="stretch"):
                    prompt_atalho = "Quais são minhas escalas e próximos plantões?"
            with qb3:
                if st.button("💰 Saldo Pix", key="bot_btn_pix", width="stretch"):
                    prompt_atalho = "Qual o meu saldo Pix?"
            with qb4:
                if st.button("📍 Endereço", key="bot_btn_end", width="stretch"):
                    prompt_atalho = "Qual o endereço e portaria?"
            with qb5:
                if st.button("📸 Check-in", key="bot_btn_chk", width="stretch"):
                    prompt_atalho = "Como fazer o check-in facial?"

            for m in st.session_state["chat_cuidabem_msgs"]:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])

            prompt_digitado = st.chat_input("Pergunte ao Assistente CuidaBem...", key="bot_cuidabem_input")
            prompt_bot = prompt_atalho or prompt_digitado
            if prompt_bot:
                st.session_state["chat_cuidabem_msgs"].append({"role": "user", "content": prompt_bot})
                c_obj = obter_cuidador_por_id(st.session_state["cuidador_logado_id"]) if st.session_state.get("cuidador_logado_id") else None
                c_list = listar_solicitacoes_do_cuidador(c_obj["id"]) if c_obj else []
                resp = _responder_bot_cuidabem(prompt_bot, c_obj, c_list)
                st.session_state["chat_cuidabem_msgs"].append({"role": "assistant", "content": resp})
                st.rerun()


# ==============================================================================
# ABA 4: SIMULADOR IoT & SENSORES (ESP32 VIRTUAL) INTEGRADO AO DIÁRIO
# ==============================================================================
elif menu_selecionado == "📡 IoT & Sensores (ESP32)":
    st.subheader("📡 Simulador IoT & Telemetria (ESP32 Virtual)")
    st.caption("Simula exatamente o pacote JSON que um ESP32 físico enviará via Wi-Fi. Os alertas de pânico e leituras críticas podem ser gravados direto no Diário de Plantão da família.")

    if "historico_esp" not in st.session_state:
        st.session_state["historico_esp"] = []

    def _gerar_pacote_esp32(paciente, decubito, temp, umidade, botao_panico=False, movimento=True):
        return {
            "device_id": "ESP32-QUARTO-01",
            "paciente": paciente,
            "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "ambiente": {
                "temperatura_c": round(temp, 1),
                "umidade_pct": int(umidade),
            },
            "leito": {
                "decubito_atual": decubito,
                "movimento_detectado": movimento,
            },
            "alerta_panico": botao_panico,
        }

    sols_iot = listar_solicitacoes()
    cuid_iot = listar_cuidadores(status="aprovado")
    cuidador_padrao_id = cuid_iot[0]["id"] if cuid_iot else 1

    col_iot1, col_iot2 = st.columns([1.1, 1.4], gap="large")

    with col_iot1:
        st.markdown("#### 1. Painel de Controle do ESP32 Virtual")
        with st.container(border=True):
            if sols_iot:
                sol_iot_sel = st.selectbox(
                    "Vincular ao Contrato / Paciente:",
                    options=sols_iot,
                    format_func=lambda x: f"Contrato #{x['id']:04d} — {x['paciente_nome']}",
                    key="iot_sol_sel",
                )
                paciente_iot = sol_iot_sel["paciente_nome"]
                sol_iot_id = sol_iot_sel["id"]
            else:
                sol_iot_sel = None
                paciente_iot = st.text_input("Paciente no leito", value="Dona Helena", key="iot_pac_txt")
                sol_iot_id = None

            decubito_iot = st.selectbox(
                "Posição atual (simulada pela câmera / sensor)",
                [
                    "Decúbito Dorsal (barriga para cima)",
                    "Decúbito Lateral Esquerdo",
                    "Decúbito Lateral Direito",
                ],
                key="iot_decubito",
            )
            temp_iot = st.slider("Temperatura do quarto (°C)", 18.0, 32.0, 23.5, 0.5, key="iot_temp")
            umidade_iot = st.slider("Umidade do ar (%)", 20, 90, 55, 1, key="iot_umid")
            movimento_iot = st.toggle("Movimento / presença detectada no quarto", value=True, key="iot_mov")
            salvar_no_diario = st.checkbox("Registrar alertas automaticamente no Diário de Plantão", value=True, key="iot_save_diario")

            cb1, cb2 = st.columns(2)
            with cb1:
                if st.button("📤 Enviar Leitura Normal", type="primary", width="stretch", key="btn_iot_ok"):
                    pacote = _gerar_pacote_esp32(paciente_iot, decubito_iot, temp_iot, umidade_iot, botao_panico=False, movimento=movimento_iot)
                    st.session_state["historico_esp"].insert(0, pacote)
                    if salvar_no_diario and sol_iot_id:
                        obs_msg = f"[ESP32] {temp_iot}°C | Umidade {umidade_iot}% | Posição: {decubito_iot}"
                        if umidade_iot < 40:
                            obs_msg += " (⚠️ Umidade baixa — atenção para BiPAP/TQT)"
                        registrar_evento_diario(sol_iot_id, cuidador_padrao_id, paciente_iot, "Telemetria IoT (ESP32)", obs_msg)
                    st.success("Pacote recebido e processado!")

            with cb2:
                if st.button("🚨 Simular Botão de Pânico", width="stretch", key="btn_iot_panico"):
                    pacote = _gerar_pacote_esp32(paciente_iot, decubito_iot, temp_iot, umidade_iot, botao_panico=True, movimento=True)
                    st.session_state["historico_esp"].insert(0, pacote)
                    if salvar_no_diario and sol_iot_id:
                        registrar_evento_diario(
                            sol_iot_id,
                            cuidador_padrao_id,
                            paciente_iot,
                            "🚨 ALERTA DE PÂNICO (ESP32)",
                            f"Botão físico acionado no quarto! Última posição: {decubito_iot} | Temp: {temp_iot}°C | Umidade: {umidade_iot}%",
                        )
                    st.error("ALERTA DE PÂNICO DISPARADO!")

            if st.button("🎲 Gerar Leitura Aleatória", width="stretch", key="btn_iot_rand"):
                pacote = _gerar_pacote_esp32(
                    paciente_iot,
                    random.choice([
                        "Decúbito Dorsal (barriga para cima)",
                        "Decúbito Lateral Esquerdo",
                        "Decúbito Lateral Direito",
                    ]),
                    random.uniform(20.0, 29.0),
                    random.randint(35, 78),
                    botao_panico=False,
                    movimento=random.choice([True, False]),
                )
                st.session_state["historico_esp"].insert(0, pacote)

    with col_iot2:
        st.markdown("#### 2. O que a Plataforma CuidaBem Recebe")
        if not st.session_state["historico_esp"]:
            st.info("Clique em **Enviar Leitura Normal** ou **Simular Botão de Pânico** ao lado para ver o ESP32 virtual funcionando.")
        else:
            ultimo = st.session_state["historico_esp"][0]

            if ultimo["alerta_panico"]:
                st.error(f"🚨 **CHAMADO URGENTE** — `{ultimo['device_id']}` acionou o botão físico para **{ultimo['paciente']}** em `{ultimo['timestamp']}`!")

            m1, m2, m3 = st.columns(3)
            m1.metric("Temperatura", f"{ultimo['ambiente']['temperatura_c']} °C")
            m2.metric("Umidade", f"{ultimo['ambiente']['umidade_pct']}%")
            m3.metric("Presença", "Sim" if ultimo["leito"]["movimento_detectado"] else "Ausente")

            if ultimo["ambiente"]["umidade_pct"] < 40:
                st.warning("⚠️ Umidade baixa no quarto — atenção especial para pacientes em uso de **BiPAP/CPAP** ou **traqueostomia**.")

            st.markdown(f"**Última posição detectada:** `{ultimo['leito']['decubito_atual']}`")
            st.markdown("**Pacote JSON bruto (idêntico ao que o ESP32 real vai enviar):**")
            st.json(ultimo)

            with st.expander(f"📋 Histórico de leituras ({len(st.session_state['historico_esp'])})"):
                for item in st.session_state["historico_esp"][:10]:
                    tag = "🚨 PÂNICO" if item["alerta_panico"] else "OK"
                    st.write(f"`[{item['timestamp']}]` **{tag}** | {item['ambiente']['temperatura_c']}°C / {item['ambiente']['umidade_pct']}% | {item['leito']['decubito_atual']}")

# ==============================================================================
# ABA 5: BACK-END & GESTÃO DA AGÊNCIA (ADMIN)
# ==============================================================================
elif menu_selecionado == "⚙️ Back-end & Gestão (Admin)":
    st.subheader("⚙️ Back-end & Coordenação Operacional")

    if "admin_autenticado" not in st.session_state:
        st.session_state["admin_autenticado"] = False
    if "admin_usuario" not in st.session_state:
        st.session_state["admin_usuario"] = None

    if not st.session_state["admin_autenticado"]:
        with st.container(border=True):
            st.markdown("#### 🔒 Acesso Restrito à Diretoria / Coordenação")
            st.caption("Admin Global: deixe o e-mail em branco (ou use `admin@cuidabem.com`) e digite a senha mestra (**admin123**). Subadmins entram com e-mail e senha próprios.")
            adm_email_in = st.text_input("E-mail do Admin / Subadmin (opcional para Global):", key="adm_login_email")
            senha_digitada = st.text_input("Senha de acesso:", type="password", key="adm_login_senha")
            if st.button("Entrar no Back-end", type="primary", width="stretch"):
                adm_obj, adm_msg = autenticar_admin(adm_email_in, senha_digitada)
                if adm_obj:
                    st.session_state["admin_autenticado"] = True
                    st.session_state["admin_usuario"] = adm_obj
                    st.rerun()
                else:
                    st.error(adm_msg)
    else:
        adm_atual = st.session_state.get("admin_usuario") or {
            "id": 0,
            "nome": "Admin Global",
            "email": "admin@cuidabem.com",
            "nivel": "global",
            "permissoes": "alocacao,biometria,cuidadores,espelho,relatorios,financeiro,cms",
        }
        is_global = (adm_atual.get("nivel") == "global")
        nivel_badge = "👑 Admin Global" if is_global else "🛠️ Subadmin"

        col_top_adm1, col_top_adm2 = st.columns([4, 1])
        with col_top_adm1:
            st.success(f"{nivel_badge} ativo: **{adm_atual.get('nome', 'Admin')}** (`{adm_atual.get('email', '')}`)")
        with col_top_adm2:
            if st.button("Sair do Admin", width="stretch"):
                st.session_state["admin_autenticado"] = False
                st.session_state["admin_usuario"] = None
                st.rerun()

        MAPA_ABAS_ADMIN = [
            ("alocacao", "📅 Pedidos & Alocação de Equipe"),
            ("biometria", "📸 Auditoria Check-in Facial"),
            ("cuidadores", "🛡️ Banco de Cuidadores (Dossiê & Edição)"),
            ("espelho", "🖥️ Espelho do Cuidador (Suporte)"),
            ("relatorios", "🔎 Relatórios & Escalas"),
            ("financeiro", "📊 Financeiro & Relatórios"),
            ("cms", "🎨 Regras & Taxas (CMS)"),
        ]

        if is_global:
            perms_ativas = {k for k, _ in MAPA_ABAS_ADMIN}
            abas_cfg = list(MAPA_ABAS_ADMIN) + [("admins", "👑 Admins & Permissões")]
        else:
            perms_ativas = {p.strip() for p in str(adm_atual.get("permissoes") or "").split(",") if p.strip()}
            abas_cfg = [(k, lbl) for k, lbl in MAPA_ABAS_ADMIN if k in perms_ativas]

        if not abas_cfg:
            st.warning("Sua conta de subadmin ainda não possui abas liberadas. Fale com o Admin Global.")
            st.stop()

        tabs_obj = st.tabs([lbl for _, lbl in abas_cfg])
        mapa_tabs = {k: tabs_obj[i] for i, (k, _) in enumerate(abas_cfg)}

        from contextlib import nullcontext
        sub_alocacao = mapa_tabs.get("alocacao")
        sub_biometria = mapa_tabs.get("biometria")
        sub_prof = mapa_tabs.get("cuidadores")
        sub_espelho = mapa_tabs.get("espelho")
        sub_relatorios = mapa_tabs.get("relatorios")
        sub_dash = mapa_tabs.get("financeiro")
        sub_cms = mapa_tabs.get("cms")
        sub_admins = mapa_tabs.get("admins")

        if sub_alocacao is None:
            sub_alocacao = nullcontext()
        if sub_biometria is None:
            sub_biometria = nullcontext()
        if sub_prof is None:
            sub_prof = nullcontext()
        if sub_relatorios is None:
            sub_relatorios = nullcontext()
        if sub_dash is None:
            sub_dash = nullcontext()
        if sub_cms is None:
            sub_cms = nullcontext()

        if "alocacao" in mapa_tabs:
         with sub_alocacao:
            st.markdown("#### Solicitações de Famílias — Indique os Cuidadores Disponíveis")
            st.write("Selecione os profissionais aprovados para compor a escala de cada cliente e gere o contrato formal:")

            solicitacoes = listar_solicitacoes()
            cuidadores_disponiveis = listar_cuidadores(status="aprovado")
            mapa_cuidadores = {c["id"]: f"{c['nome']} ({c['bairro']} - {c['cidade']} | {c['especialidades']})" for c in cuidadores_disponiveis}

            if not solicitacoes:
                st.info("Nenhuma solicitação recebida ainda.")
            else:
                f_al1, f_al2 = st.columns([1.2, 2])
                with f_al1:
                    op_st_filtro = ["Todos", "Aguardando Alocação", "Equipe Alocada / Contrato Enviado", "Em Atendimento", "Concluído", "Cancelado"]
                    filtro_st_sol = st.selectbox("Filtrar por status:", op_st_filtro, key="adm_filtro_st_sol")
                with f_al2:
                    busca_sol_txt = st.text_input("Buscar cliente, paciente, telefone ou endereço:", placeholder="Ex: Helena, Silva, Diadema...", key="adm_busca_sol").strip().lower()

                sols_filtradas = []
                for _s in solicitacoes:
                    if filtro_st_sol != "Todos" and (_s.get("status_solicitacao") or "") != filtro_st_sol:
                        continue
                    if busca_sol_txt:
                        alvo = f"{_s.get('id','')} {_s.get('familia_nome','')} {_s.get('paciente_nome','')} {_s.get('familia_telefone','')} {_s.get('bairro_atendimento','')} {_s.get('cidade_atendimento','')}".lower()
                        if busca_sol_txt not in alvo:
                            continue
                    sols_filtradas.append(_s)

                if not sols_filtradas:
                    st.warning("Nenhum cliente/solicitação encontrado com esse filtro.")
                else:
                    sol_escolhida = st.selectbox(
                        f"Selecione o Cliente / Solicitação ({len(sols_filtradas)} encontrado(s)):",
                        options=sols_filtradas,
                        format_func=lambda x: f"#{x['id']:04d} — {x.get('paciente_nome') or '-'} (Família: {x.get('familia_nome') or '-'}) | {x.get('status_solicitacao') or '-'}",
                        key="adm_select_sol_unica",
                    )
                    if True:
                        sol = sol_escolhida
                        with st.container(border=True):
                            s1, s2 = st.columns([2.2, 1.5])
                            with s1:
                                st.markdown(f"### Solicitação #{sol['id']:04d} — `{sol['status_solicitacao'].upper()}`")
                                st.write(f"**Família:** {sol['familia_nome']} | **CPF:** {sol['familia_cpf']} | **WhatsApp:** {sol['familia_telefone']}")
                                if sol.get("familia_email"):
                                    st.write(f"**E-mail (Login Família):** `{sol['familia_email']}` | **Emergência:** {sol.get('contato_emergencia') or '-'}")
                                st.write(f"**Paciente:** {sol['paciente_nome']} ({sol.get('paciente_idade') or '-'})")
                                foto_p_adm = _to_bytes(sol.get("paciente_foto_bytes"))
                                if foto_p_adm:
                                    st.image(foto_p_adm, width=120, caption=sol["paciente_nome"])
                                st.write(f"**Endereço:** {_formatar_endereco(sol)}")
                                if sol.get("paciente_alergias"):
                                    st.warning(f"⚠️ **Alergias:** {sol['paciente_alergias']}")
                                st.write(f"**Plano:** {sol['modalidade']} (Início: {sol['data_inicio']})")
                                st.write(f"**Dimensionamento:** `{sol['qtd_profissionais']} cuidador(es)` | `{sol['qtd_plantoes']} plantões`")
                                st.write(f"**Financeiro:** Cliente paga **R$ {sol['valor_total_cliente']:.2f}** | Repasse equipe: **R$ {sol['valor_repasse_total']:.2f}** | **Lucro Agência: R$ {sol['taxa_agencia_valor']:.2f}**")
                                multa_v = float(sol.get("multa_alteracao_valor") or 0.0)
                                if multa_v > 0:
                                    rev_txt = "revertida aos cuidadores alocados" if sol.get("multa_reverter_cuidadores", 1) else "retida pela agência"
                                    mot_txt = f" — Motivo: {sol.get('multa_motivo')}" if sol.get("multa_motivo") else ""
                                    st.warning(f"💸 **Taxa/Multa por Alteração de Escala:** R$ {multa_v:.2f} ({rev_txt}){mot_txt}")
                                st.caption(f"Triagem: {sol['observacoes_triagem']}")

                            with s2:
                                st.markdown("**Indicar Profissionais da Escala:**")
                                ids_atuais = [int(x) for x in sol.get("cuidadores_alocados", "").split(",") if x.strip().isdigit() and int(x) in mapa_cuidadores]
                                selecionados = st.multiselect(
                                    f"Escolha até {sol['qtd_profissionais']} profissional(is):",
                                    options=list(mapa_cuidadores.keys()),
                                    default=ids_atuais,
                                    format_func=lambda cid: mapa_cuidadores[cid],
                                    key=f"aloc_{sol['id']}",
                                )
                                opcoes_status = ["Aguardando Alocação", "Equipe Alocada / Contrato Enviado", "Em Atendimento", "Concluído", "Cancelado"]
                                idx_st = opcoes_status.index(sol["status_solicitacao"]) if sol["status_solicitacao"] in opcoes_status else 0
                                novo_st_sol = st.selectbox("Status do Contrato:", opcoes_status, index=idx_st, key=f"st_sol_{sol['id']}")

                                op_regra_rec = ["Pós-plantão", "Mensal (mês subsequente)"]
                                regra_atual = sol.get("regra_recebimento_cuidador") or "Pós-plantão"
                                idx_rr = op_regra_rec.index(regra_atual) if regra_atual in op_regra_rec else 0
                                nova_regra_rec = st.selectbox("Recebimento do Cuidador:", op_regra_rec, index=idx_rr, key=f"rr_sol_{sol['id']}")

                                if st.button("💾 Salvar Alocação & Gerar Contrato PDF", key=f"btn_aloc_{sol['id']}", type="primary", width="stretch"):
                                    atualizar_alocacao_solicitacao(sol["id"], selecionados, novo_st_sol)
                                    atualizar_regra_recebimento_solicitacao(sol["id"], nova_regra_rec)
                                    eq_obj = obter_cuidadores_por_ids(",".join(str(i) for i in selecionados))
                                    sol_atualizada = dict(sol)
                                    sol_atualizada["cuidadores_alocados"] = ",".join(str(i) for i in selecionados)
                                    sol_atualizada["status_solicitacao"] = novo_st_sol
                                    pdf_bytes = gerar_contrato_agencia_pdf(sol_atualizada, eq_obj)
                                    st.session_state[f"pdf_sol_{sol['id']}"] = pdf_bytes
                                    st.success("Escala salva e contrato gerado!")

                                if f"pdf_sol_{sol['id']}" in st.session_state:
                                    st.download_button(
                                        label=f"⬇️ Baixar Contrato #{sol['id']:04d} (PDF)",
                                        data=st.session_state[f"pdf_sol_{sol['id']}"],
                                        file_name=f"contrato_cuidabem_{sol['id']:04d}.pdf",
                                        mime="application/pdf",
                                        key=f"dl_pdf_sol_{sol['id']}",
                                        width="stretch",
                                    )

                                with st.expander("✏️ Editar Dados / Pagamento ou 🗑️ Excluir"):
                                    ed_f_nome = st.text_input("Família:", value=sol.get("familia_nome") or "", key=f"ed_fn_{sol['id']}")
                                    ed_f_tel = st.text_input("WhatsApp:", value=sol.get("familia_telefone") or "", key=f"ed_ft_{sol['id']}")
                                    ed_p_nome = st.text_input("Paciente:", value=sol.get("paciente_nome") or "", key=f"ed_pn_{sol['id']}")
                                    ed_end_r = st.text_input("Endereço:", value=sol.get("endereco_atendimento") or "", key=f"ed_er_{sol['id']}")
                                    ed_bai_r = st.text_input("Bairro:", value=sol.get("bairro_atendimento") or "", key=f"ed_br_{sol['id']}")
                                    ed_cid_r = st.text_input("Cidade:", value=sol.get("cidade_atendimento") or "", key=f"ed_cr_{sol['id']}")
                                    ed_dt_ini = st.text_input("Data de Início:", value=sol.get("data_inicio") or "", key=f"ed_di_{sol['id']}")

                                    op_fpag = ["Pix", "Cartão (Link)", "Boleto", "Transferência"]
                                    fpag_atual = sol.get("forma_pagamento") or "Pix"
                                    idx_fp = op_fpag.index(fpag_atual) if fpag_atual in op_fpag else 0
                                    ed_fpag = st.selectbox("Forma de Pagamento:", op_fpag, index=idx_fp, key=f"ed_fp_{sol['id']}")

                                    op_stpag = ["Aguardando Pagamento", "Pago", "Parcelado / Parcial", "Cancelado"]
                                    spag_atual = sol.get("status_pagamento") or "Aguardando Pagamento"
                                    idx_sp = op_stpag.index(spag_atual) if spag_atual in op_stpag else 0
                                    ed_stpag = st.selectbox("Status do Pagamento:", op_stpag, index=idx_sp, key=f"ed_sp_{sol['id']}")

                                    ed_lnk = st.text_input("Link de Pagamento (opcional):", value=sol.get("link_pagamento") or "", key=f"ed_lk_{sol['id']}")

                                    c_ed_a, c_ed_b = st.columns(2)
                                    with c_ed_a:
                                        if st.button("💾 Salvar Edição", key=f"btn_ed_sol_{sol['id']}", width="stretch"):
                                            atualizar_solicitacao_admin(
                                                sol["id"], ed_f_nome, ed_f_tel, ed_p_nome,
                                                ed_end_r, ed_bai_r, ed_cid_r, ed_dt_ini,
                                                novo_st_sol, ed_fpag, ed_stpag, ed_lnk,
                                            )
                                            st.success("Contrato atualizado!")
                                            st.rerun()
                                    with c_ed_b:
                                        conf_del = st.checkbox("Confirmar exclusão", key=f"chk_del_sol_{sol['id']}")
                                        if st.button("🗑️ Excluir Contrato", key=f"btn_del_sol_{sol['id']}", width="stretch"):
                                            if conf_del:
                                                excluir_solicitacao(sol["id"])
                                                st.rerun()
                                            else:
                                                st.warning("Marque 'Confirmar exclusão' primeiro.")

                                with st.expander("⚙️ Alterar Escala, Multas & Ocorrências (Falta / Dobragem)"):
                                    st.markdown("**1. Editar Escala & Valores do Contrato**")
                                    _opcoes_mod = [
                                        "Pacote Mensal Integral 30 dias / 24h (Escala 12x36 - 4 Cuidadores)",
                                        "Pacote Mensal 30 dias / 24h (Escala 24x24 - 2 Cuidadores)",
                                        "Pacote Mensal Diurno ou Noturno 30 dias / 12h (Escala 12x36 - 2 Cuidadores)",
                                        "Pacote Semanal 7 dias / 24h (14 Plantões de 12h - 2 a 4 Cuidadores)",
                                        "Plantão Avulso 24h (2 Plantões de 12h - 2 Cuidadores)",
                                        "Plantão Avulso 12h (1 Plantão - 1 Cuidador)",
                                        "Escala Personalizada / Variável (sob medida)",
                                    ]
                                    _mod_atual = str(sol.get("modalidade") or "").strip()
                                    if _mod_atual and _mod_atual not in _opcoes_mod:
                                        _opcoes_mod.insert(0, _mod_atual)
                                    _idx_mod = _opcoes_mod.index(_mod_atual) if _mod_atual in _opcoes_mod else 0
                                    ed_mod = st.selectbox("Plano / Modalidade:", options=_opcoes_mod, index=_idx_mod, key=f"ed_mod_{sol['id']}")
                                    _is_var_mod = "Personalizada" in str(ed_mod) or "Variável" in str(ed_mod)
                                    _ed_var_ini = None
                                    _ed_var_fim = None
                                    _ed_var_freq = "Dia sim, dia não (12x36 / 24x24)"
                                    _ed_var_turno = "Diurno (07h00 – 19h00)"

                                    esc1, esc2 = st.columns(2)
                                    with esc1:
                                        ed_qprof = st.number_input("Qtd. Cuidadores:", min_value=1, max_value=20, value=int(sol.get("qtd_profissionais") or 1), key=f"ed_qp_{sol['id']}")

                                    if _is_var_mod:
                                        _ag_exist = listar_agenda_plantoes(sol["id"])
                                        _dts_exist = []
                                        for _dx in _ag_exist:
                                            _stx = str(_dx.get("status_dia") or "Previsto")
                                            if _stx in ("Previsto", "Cumprido"):
                                                try:
                                                    _dts_exist.append(datetime.strptime(str(_dx.get("data_plantao") or "").strip(), "%d/%m/%Y").date())
                                                except Exception:
                                                    pass
                                        _def_ini = min(_dts_exist) if _dts_exist else date.today()
                                        _def_fim = max(_dts_exist) if _dts_exist else (date.today() + timedelta(days=9))
                                        _vp1, _vp2 = st.columns(2)
                                        with _vp1:
                                            _ed_var_ini = st.date_input("📅 Data de início (entrada):", value=_def_ini, key=f"ed_var_ini_{sol['id']}")
                                        with _vp2:
                                            _ed_var_fim = st.date_input("📅 Data de fim (saída):", value=_def_fim, key=f"ed_var_fim_{sol['id']}")
                                        _ed_var_freq = st.radio(
                                            "Frequência da escala:",
                                            ["Dia sim, dia não (12x36 / 24x24)", "Todos os dias seguidos"],
                                            horizontal=True,
                                            key=f"ed_var_freq_{sol['id']}",
                                        )
                                        _ed_var_turno = st.radio(
                                            "Turno / Escala:",
                                            ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)"],
                                            key=f"ed_var_turno_{sol['id']}",
                                        )
                                        _d_a, _d_b = (_ed_var_ini, _ed_var_fim) if _ed_var_fim >= _ed_var_ini else (_ed_var_fim, _ed_var_ini)
                                        _total_dias_var = (_d_b - _d_a).days + 1
                                        _passo_var = 2 if "Dia sim" in _ed_var_freq else 1
                                        _calc_qplan_var = max(1, ((_total_dias_var - 1) // _passo_var) + 1)
                                        with esc2:
                                            ed_qplan = st.number_input("Qtd. Plantões (auto):", min_value=1, max_value=200, value=int(_calc_qplan_var), key=f"ed_qpl_var_{sol['id']}_{_ed_var_ini}_{_ed_var_fim}_{_passo_var}")
                                        st.caption(f"Período selecionado: **{_d_a.strftime('%d/%m/%Y')}** até **{_d_b.strftime('%d/%m/%Y')}** ({_total_dias_var} dias corridos → **{ed_qplan}** plantões por cuidador).")
                                    else:
                                        with esc2:
                                            ed_qplan = st.number_input("Qtd. Plantões:", min_value=1, max_value=200, value=int(sol.get("qtd_plantoes") or 1), key=f"ed_qpl_{sol['id']}")

                                    auto_calc = st.checkbox(
                                        "🔄 Recalcular valores automaticamente ao alterar plantões/cuidadores",
                                        value=True,
                                        key=f"ed_auto_calc_{sol['id']}",
                                    )
                                    if auto_calc:
                                        _v_base_rep = float(cfg.get("valor_base_plantao_12h", 170))
                                        _taxa_pct = float(cfg.get("taxa_administracao", 25))
                                        _fator_t = 2.0 if "24x24" in str(ed_mod) else 1.0
                                        _calc_rep = round(int(ed_qplan) * _v_base_rep * _fator_t, 2)
                                        _fator_adm = max(0.1, 1.0 - (_taxa_pct / 100.0))
                                        _calc_cli = round(_calc_rep / _fator_adm, 2)
                                        _calc_tax = round(_calc_cli - _calc_rep, 2)
                                        ef1, ef2, ef3 = st.columns(3)
                                        with ef1:
                                            ed_vcli = st.number_input("Cliente paga (R$):", min_value=0.0, value=_calc_cli, step=10.0, key=f"ed_vc_auto_{sol['id']}_{ed_qprof}_{ed_qplan}_{ed_mod}")
                                        with ef2:
                                            ed_vrep = st.number_input("Repasse equipe (R$):", min_value=0.0, value=_calc_rep, step=10.0, key=f"ed_vr_auto_{sol['id']}_{ed_qprof}_{ed_qplan}_{ed_mod}")
                                        with ef3:
                                            ed_vtax = st.number_input("Lucro Agência (R$):", min_value=0.0, value=_calc_tax, step=10.0, key=f"ed_vt_auto_{sol['id']}_{ed_qprof}_{ed_qplan}_{ed_mod}")
                                        _pl_por_c = round(int(ed_qplan) / max(1, int(ed_qprof)), 1)
                                        _rep_por_c = round(float(ed_vrep) / max(1, int(ed_qprof)), 2)
                                        st.caption(
                                            f"Base: R$ {_v_base_rep:.2f}/plantão 12h (fator {_fator_t:.0f}x) | Taxa agência: {_taxa_pct:.0f}% · "
                                            f"**Divisão por cuidador:** {_pl_por_c:g} plantões/cada (~R$ {_rep_por_c:.2f}/cada)"
                                        )
                                    else:
                                        ef1, ef2, ef3 = st.columns(3)
                                        with ef1:
                                            ed_vcli = st.number_input("Cliente paga (R$):", min_value=0.0, value=float(sol.get("valor_total_cliente") or 0.0), step=10.0, key=f"ed_vc_{sol['id']}")
                                        with ef2:
                                            ed_vrep = st.number_input("Repasse equipe (R$):", min_value=0.0, value=float(sol.get("valor_repasse_total") or 0.0), step=10.0, key=f"ed_vr_{sol['id']}")
                                        with ef3:
                                            ed_vtax = st.number_input("Lucro Agência (R$):", min_value=0.0, value=float(sol.get("taxa_agencia_valor") or 0.0), step=10.0, key=f"ed_vt_{sol['id']}")
                                        _pl_por_c = round(int(ed_qplan) / max(1, int(ed_qprof)), 1)
                                        _rep_por_c = round(float(ed_vrep) / max(1, int(ed_qprof)), 2)
                                        st.caption(f"**Divisão por cuidador:** {_pl_por_c:g} plantões/cada (~R$ {_rep_por_c:.2f}/cada)")

                                    # Tabela Editável de Escala (dia a dia) para escalas mistas/complexas
                                    _eq_tbl = obter_cuidadores_por_ids(sol.get("cuidadores_alocados") or "")
                                    if _eq_tbl:
                                        with st.expander("📋 Tabela Editável de Escala (dia a dia — turno, valor e status)", expanded=False):
                                            _c_tbl = st.selectbox(
                                                "Escolha o profissional para editar dia a dia:",
                                                options=_eq_tbl,
                                                format_func=lambda x: x["nome"],
                                                key=f"adm_tbl_cuid_{sol['id']}",
                                            )
                                            _ag_tbl = listar_agenda_plantoes(sol["id"], _c_tbl["id"])
                                            if _ag_tbl:
                                                _rows_tbl = []
                                                for _r_t in _ag_tbl:
                                                    _rows_tbl.append({
                                                        "ID": int(_r_t["id"]),
                                                        "Data": str(_r_t.get("data_plantao") or "").strip(),
                                                        "Turno / Escala": str(_r_t.get("horario_previsto") or "Diurno (07h00 – 19h00)").strip(),
                                                        "Valor (R$)": _safe_float(_r_t.get("valor_plantao"), 0.0),
                                                        "Status": str(_r_t.get("status_dia") or "Previsto").strip(),
                                                    })
                                                _df_tbl = pd.DataFrame(_rows_tbl)
                                                _df_edit = st.data_editor(
                                                    _df_tbl,
                                                    disabled=["ID"],
                                                    column_config={
                                                        "ID": st.column_config.NumberColumn("ID", width="small"),
                                                        "Data": st.column_config.TextColumn("Data (DD/MM/AAAA)", width="small"),
                                                        "Turno / Escala": st.column_config.SelectboxColumn(
                                                            "Turno / Escala",
                                                            options=[
                                                                "Diurno (07h00 – 19h00)",
                                                                "Noturno (19h00 – 07h00)",
                                                                "24h seguidas (Escala 24x24)",
                                                                "Personalizado",
                                                            ],
                                                        ),
                                                        "Valor (R$)": st.column_config.NumberColumn("Valor (R$)", min_value=0.0, step=10.0, format="%.2f"),
                                                        "Status": st.column_config.SelectboxColumn(
                                                            "Status",
                                                            options=["Previsto", "Cumprido", "Falta", "Liberar (Excluir)"],
                                                        ),
                                                    },
                                                    hide_index=True,
                                                    width="stretch",
                                                    key=f"adm_tbl_ed_{sol['id']}_{_c_tbl['id']}",
                                                )
                                                _df_edit["Valor (R$)"] = pd.to_numeric(_df_edit["Valor (R$)"], errors="coerce").fillna(0.0)
                                                _soma_tbl = _safe_float(_df_edit[_df_edit["Status"].isin(["Previsto", "Cumprido"])]["Valor (R$)"].sum())
                                                _qtd_ativos = int(_df_edit["Status"].isin(["Previsto", "Cumprido"]).sum())
                                                st.caption(
                                                    f"Resumo deste profissional: **{_qtd_ativos} plantão(ões) ativo(s)** "
                                                    f"(Previsto/Cumprido) | Soma: **R$ {_soma_tbl:.2f}**"
                                                )
                                                if st.button("💾 Salvar Tabela & Atualizar Financeiro", key=f"btn_sv_tbl_{sol['id']}_{_c_tbl['id']}", type="primary", width="stretch"):
                                                    for _, _row_e in _df_edit.iterrows():
                                                        _id_e = int(_row_e["ID"])
                                                        _st_e = str(_row_e["Status"] or "Previsto").strip()
                                                        if _st_e == "Liberar (Excluir)":
                                                            excluir_dia_agenda(_id_e)
                                                        else:
                                                            atualizar_horario_dia_agenda(_id_e, str(_row_e["Turno / Escala"] or "").strip(), origem="Tabela Admin")
                                                            atualizar_valor_dia_agenda(_id_e, _safe_float(_row_e["Valor (R$)"]), origem="Tabela Admin")
                                                            atualizar_status_dia_agenda(_id_e, _st_e, origem="Tabela Admin")
                                                    # Recalcula o financeiro total do contrato somando apenas os plantões ativos (Previsto/Cumprido) da EQUIPE ATUALMENTE ALOCADA
                                                    _ids_aloc_atual = {int(_x) for _x in str(sol.get("cuidadores_alocados") or "").split(",") if _x.strip().isdigit()}
                                                    _todos_ag = listar_agenda_plantoes(sol["id"])
                                                    _ativos_all = [
                                                        x for x in _todos_ag
                                                        if str(x.get("status_dia") or "Previsto") in ("Previsto", "Cumprido")
                                                        and (not _ids_aloc_atual or int(x.get("cuidador_id") or 0) in _ids_aloc_atual)
                                                    ]
                                                    _novo_qplan = max(1, len(_ativos_all))
                                                    _novo_rep = round(sum(_safe_float(x.get("valor_plantao")) for x in _ativos_all), 2)
                                                    _tx_pct = float(cfg.get("taxa_administracao", 25))
                                                    _fat_adm = max(0.1, 1.0 - (_tx_pct / 100.0))
                                                    _novo_cli = round(_novo_rep / _fat_adm, 2)
                                                    _novo_tax = round(_novo_cli - _novo_rep, 2)
                                                    atualizar_escala_financeiro_admin(
                                                        sol["id"],
                                                        sol.get("modalidade") or "Escala Personalizada / Variável (sob medida)",
                                                        int(sol.get("qtd_profissionais") or len(_eq_tbl)),
                                                        _novo_qplan,
                                                        _novo_cli,
                                                        _novo_rep,
                                                        _novo_tax,
                                                        float(sol.get("multa_alteracao_valor") or 0.0),
                                                        bool(sol.get("multa_reverter_cuidadores", 1)),
                                                        str(sol.get("multa_motivo") or ""),
                                                    )
                                                    st.success(f"Tabela salva! Contrato recalculado: {_novo_qplan} plantão(ões) | Repasse: R$ {_novo_rep:.2f} | Cliente: R$ {_novo_cli:.2f}")
                                                    st.rerun()
                                                if st.button("🧹 Limpar registros órfãos / ex-cuidadores deste contrato", key=f"btn_limpar_orf_{sol['id']}_{_c_tbl['id']}", width="stretch"):
                                                    _ids_keep = {int(_x) for _x in str(sol.get("cuidadores_alocados") or "").split(",") if _x.strip().isdigit()}
                                                    _all_ag_orf = listar_agenda_plantoes(sol["id"])
                                                    _removidos = 0
                                                    for _row_o in _all_ag_orf:
                                                        if _ids_keep and int(_row_o.get("cuidador_id") or 0) not in _ids_keep:
                                                            excluir_dia_agenda(int(_row_o["id"]))
                                                            _removidos += 1
                                                    st.success(f"Limpeza concluída! {_removidos} registro(s) antigo(s) de ex-cuidadores removido(s).")
                                                    st.rerun()
                                            else:
                                                st.info("Nenhuma data cadastrada ainda para este profissional. Use o gerador acima ou adicione um dia avulso abaixo.")

                                    st.markdown("**2. Taxa / Multa por Alteração de Escala (Cliente)**")
                                    em1, em2 = st.columns(2)
                                    with em1:
                                        ed_multa_val = st.number_input("Valor da multa/taxa (R$):", min_value=0.0, value=float(sol.get("multa_alteracao_valor") or 0.0), step=10.0, key=f"ed_mv_{sol['id']}")
                                    with em2:
                                        ed_multa_rev = st.checkbox("Reverter aos cuidadores alocados", value=bool(sol.get("multa_reverter_cuidadores", 1)), key=f"ed_mr_{sol['id']}")
                                    ed_multa_mot = st.text_input("Motivo da alteração/multa:", value=sol.get("multa_motivo") or "", placeholder="Ex: Cliente cancelou plantão com menos de 24h", key=f"ed_mm_{sol['id']}")

                                    if st.button("💾 Salvar Escala & Multa", key=f"btn_sv_esc_{sol['id']}", type="primary", width="stretch"):
                                        atualizar_escala_financeiro_admin(
                                            sol["id"], ed_mod, ed_qprof, ed_qplan,
                                            ed_vcli, ed_vrep, ed_vtax,
                                            ed_multa_val, ed_multa_rev, ed_multa_mot.strip(),
                                        )
                                        # Sincroniza automaticamente a agenda dos cuidadores já alocados
                                        _eq_sync = obter_cuidadores_por_ids(sol.get("cuidadores_alocados") or "")
                                        if _eq_sync and _is_var_mod and _ed_var_ini and _ed_var_fim:
                                            _d_a_s, _d_b_s = (_ed_var_ini, _ed_var_fim) if _ed_var_fim >= _ed_var_ini else (_ed_var_fim, _ed_var_ini)
                                            _passo_s = 2 if "Dia sim" in _ed_var_freq else 1
                                            _vp_s = round(float(ed_vrep) / max(1, int(ed_qplan)), 2)
                                            for _idx_s, _c_s in enumerate(_eq_sync):
                                                _ini_c = _d_a_s + timedelta(days=(_idx_s % _passo_s)) if _passo_s > 1 else _d_a_s
                                                if _ini_c <= _d_b_s:
                                                    gerar_agenda_periodo(
                                                        sol["id"],
                                                        _c_s["id"],
                                                        _ini_c.strftime("%d/%m/%Y"),
                                                        _d_b_s.strftime("%d/%m/%Y"),
                                                        _ed_var_turno,
                                                        passo_dias=_passo_s,
                                                        valor_plantao=_vp_s,
                                                        origem="Escala Variável (Admin)",
                                                    )
                                            st.success(f"Escala variável salva e datas alocadas para {len(_eq_sync)} cuidador(es)!")
                                            st.rerun()
                                        elif _eq_sync:
                                            _qp_t_s = max(1, int(ed_qplan))
                                            _qpr_t_s = max(1, int(ed_qprof))
                                            _qp_c_s = max(1, _qp_t_s // _qpr_t_s)
                                            _vp_c_s = round(float(ed_vrep) / _qp_t_s, 2)
                                            for _idx_s, _c_s in enumerate(_eq_sync):
                                                gerar_agenda_plantoes_contrato(
                                                    sol["id"], _c_s["id"],
                                                    sol.get("data_inicio") or datetime.now().strftime("%d/%m/%Y"),
                                                    ed_mod,
                                                    qtd_plantoes_cuidador=_qp_c_s,
                                                    valor_plantao=_vp_c_s,
                                                    sobrescrever=True,
                                                    offset_dias=(_idx_s % 2),
                                                )
                                            st.success("Escala, valores, multa atualizados e agenda alternada (Ímpar/Par) sincronizada!")
                                        else:
                                            st.success("Escala, valores e multa atualizados!")
                                        st.rerun()

                                    st.divider()
                                    st.markdown("**3. Ocorrência de Plantão (Falta / Atraso / Dobragem)**")
                                    op_cuid_oc = [(c["id"], c["nome"]) for c in cuidadores_disponiveis]
                                    if op_cuid_oc:
                                        oc_cuid_sel = st.selectbox(
                                            "Profissional envolvido:",
                                            options=op_cuid_oc,
                                            format_func=lambda x: x[1],
                                            key=f"oc_cuid_{sol['id']}",
                                        )
                                        oc_tipo = st.selectbox(
                                            "Tipo de ocorrência:",
                                            [
                                                "Falta sem justificativa (Não recebe o plantão)",
                                                "Falta justificada",
                                                "Dobragem por falta do colega (Bônus / Hora extra)",
                                                "Atraso / Cobertura parcial",
                                            ],
                                            key=f"oc_tipo_{sol['id']}",
                                        )
                                        oc_ajuste = st.number_input("Ajuste financeiro (R$ — negativo p/ desconto, positivo p/ bônus):", value=0.0, step=10.0, key=f"oc_aj_{sol['id']}")
                                        oc_just = st.text_input("Justificativa / Observação:", placeholder="Ex: Ninguém veio render, ficou 4h extras até backup chegar", key=f"oc_ju_{sol['id']}")
                                        if st.button("📌 Registrar Ocorrência", key=f"btn_oc_{sol['id']}", width="stretch"):
                                            registrar_ocorrencia_plantao(
                                                sol["id"], oc_cuid_sel[0], oc_cuid_sel[1],
                                                oc_tipo, oc_ajuste, oc_just.strip(),
                                            )
                                            st.success("Ocorrência registrada!")
                                            st.rerun()

                                    ocs_lista = listar_ocorrencias_plantao(sol["id"])
                                    if ocs_lista:
                                        st.caption("Ocorrências registradas neste contrato:")
                                        for oc in ocs_lista:
                                            oc_c1, oc_c2 = st.columns([4, 1])
                                            with oc_c1:
                                                st.write(f"• **{oc['cuidador_nome']}** — `{oc['tipo_ocorrencia']}` | Ajuste: **R$ {float(oc.get('ajuste_valor') or 0):.2f}** ({oc.get('criado_em','')})")
                                                if oc.get("justificativa"):
                                                    st.caption(f"  _{oc['justificativa']}_")
                                            with oc_c2:
                                                if st.button("🗑️", key=f"del_oc_{oc['id']}"):
                                                    excluir_ocorrencia_plantao(oc["id"])
                                                    st.rerun()

                                with st.expander("💳 Fechamento Pix dos Cuidadores (Agenda 12x36 / 24x24)"):
                                    ids_aloc_px = [int(x) for x in str(sol.get("cuidadores_alocados") or "").split(",") if x.strip().isdigit()]
                                    if not ids_aloc_px:
                                        st.info("Aloque pelo menos um cuidador neste contrato para visualizar o fechamento Pix.")
                                    else:
                                        eq_px = obter_cuidadores_por_ids(sol.get("cuidadores_alocados") or "")
                                        ocs_sol = listar_ocorrencias_plantao(sol["id"])
                                        if st.button("🔄 Regerar Escala Alternada (Ímpar/Par)", key=f"btn_regerar_alt_{sol['id']}", width="stretch"):
                                            qp_t_r = max(1, int(sol.get("qtd_plantoes") or 1))
                                            qpr_t_r = max(1, int(sol.get("qtd_profissionais") or 1))
                                            qp_c_r = max(1, qp_t_r // qpr_t_r)
                                            vp_c_r = round(float(sol.get("valor_repasse_total") or 0.0) / qp_t_r, 2)
                                            for idx_r, c_r in enumerate(eq_px):
                                                gerar_agenda_plantoes_contrato(
                                                    sol["id"], c_r["id"],
                                                    sol.get("data_inicio") or datetime.now().strftime("%d/%m/%Y"),
                                                    sol.get("modalidade") or "",
                                                    qtd_plantoes_cuidador=qp_c_r,
                                                    valor_plantao=vp_c_r,
                                                    sobrescrever=True,
                                                    offset_dias=(idx_r % 2),
                                                )
                                            st.success("Escalas alternadas (Ímpar/Par) regeradas com sucesso!")
                                            st.rerun()

                                        for idx_px, c_px in enumerate(eq_px):
                                            ag_c = listar_agenda_plantoes(sol["id"], c_px["id"])
                                            if not ag_c:
                                                qp_t = max(1, int(sol.get("qtd_plantoes") or 1))
                                                qpr_t = max(1, int(sol.get("qtd_profissionais") or 1))
                                                qp_c = max(1, qp_t // qpr_t)
                                                vp_c = round(float(sol.get("valor_repasse_total") or 0.0) / qp_t, 2)
                                                gerar_agenda_plantoes_contrato(
                                                    sol["id"], c_px["id"],
                                                    sol.get("data_inicio") or datetime.now().strftime("%d/%m/%Y"),
                                                    sol.get("modalidade") or "",
                                                    qtd_plantoes_cuidador=qp_c,
                                                    valor_plantao=vp_c,
                                                    offset_dias=(idx_px % 2),
                                                )
                                                ag_c = listar_agenda_plantoes(sol["id"], c_px["id"])
                                            ativos_c = [d for d in ag_c if str(d.get("status_dia") or "Previsto") in ("Previsto", "Cumprido")]
                                            cump = sum(1 for d in ativos_c if d.get("status_dia") == "Cumprido")
                                            falt = sum(1 for d in ag_c if d.get("status_dia") == "Falta")
                                            s_prev_tbl = round(sum(_safe_float(d.get("valor_plantao"), 0.0) for d in ativos_c), 2)
                                            s_base = round(sum(_safe_float(d.get("valor_plantao"), 0.0) for d in ativos_c if d.get("status_dia") == "Cumprido"), 2)
                                            aj_c = sum(float(o.get("ajuste_valor") or 0.0) for o in ocs_sol if int(o.get("cuidador_id") or 0) == int(c_px["id"]))
                                            s_liq = max(0.0, s_base + aj_c)
                                            ch_px = (c_px.get("chave_pix") or "").strip() or "Não cadastrada"
                                            st.markdown(
                                                f"• **{c_px['nome']}** — `{cump}/{len(ativos_c)}` cumpridos ({len(ativos_c)} ativos na tabela) | `{falt}` falta(s) | "
                                                f"Previsto tabela: **R$ {s_prev_tbl:.2f}** | **A pagar (cumpridos): R$ {s_liq:.2f}** | Pix ({c_px.get('tipo_pix','CPF')}): `{ch_px}`"
                                            )
                                        st.divider()
                                        _adm_mapa_dias = {}
                                        for _c_ar in eq_px:
                                            for _d_ar in listar_agenda_plantoes(sol["id"], _c_ar["id"]):
                                                _dt_ar = str(_d_ar.get("data_plantao") or "").strip()
                                                if _dt_ar:
                                                    _nm_ar = (_c_ar.get("nome") or "Cuidador").split()[0]
                                                    _st_ar = _d_ar.get("status_dia") or "Previsto"
                                                    _ic_ar = "✅" if _st_ar == "Cumprido" else ("❌" if _st_ar == "Falta" else "⏳")
                                                    _hr_ar = str(_d_ar.get("horario_previsto") or "").strip()
                                                    if "24h" in _hr_ar.lower() or "24x24" in _hr_ar.lower():
                                                        _t_curto_ar = "24h"
                                                    elif "noturno" in _hr_ar.lower():
                                                        _t_curto_ar = "Noturno"
                                                    elif "diurno" in _hr_ar.lower():
                                                        _t_curto_ar = "Diurno"
                                                    else:
                                                        _t_curto_ar = _hr_ar or "Turno"
                                                    _adm_mapa_dias.setdefault(_dt_ar, []).append(f"{_nm_ar} ({_t_curto_ar} {_ic_ar})")
                                        if _adm_mapa_dias:
                                            def _parse_dt_adm(ds):
                                                try:
                                                    return datetime.strptime(ds, "%d/%m/%Y")
                                                except Exception:
                                                    return datetime.max
                                            _adm_res_str = " | ".join(
                                                f"**{ds[:5]}** – {', '.join(nms)}"
                                                for ds, nms in sorted(_adm_mapa_dias.items(), key=lambda kv: _parse_dt_adm(kv[0]))
                                            )
                                            st.info(f"🗓️ **Visão resumida por dia:** {_adm_res_str}")

                                        with st.expander("📅 Gerar período flexível (ex.: 01/01 ao 10/01 ou 19/12 ao 05/01)", expanded=False):
                                            _ap_c = st.selectbox(
                                                "Profissional (período):",
                                                options=eq_px,
                                                format_func=lambda x: x["nome"],
                                                key=f"adm_per_cuid_{sol['id']}",
                                            )
                                            _ap1, _ap2 = st.columns(2)
                                            with _ap1:
                                                _ap_ini = st.date_input("Início:", value=date.today(), key=f"adm_per_ini_{sol['id']}")
                                            with _ap2:
                                                _ap_fim = st.date_input("Fim:", value=date.today(), key=f"adm_per_fim_{sol['id']}")
                                            _ap_freq = st.radio(
                                                "Frequência:",
                                                ["Dia sim, dia não (12x36 / 24x24)", "Todos os dias seguidos"],
                                                horizontal=True,
                                                key=f"adm_per_freq_{sol['id']}",
                                            )
                                            _ap_turno = st.radio(
                                                "Turno / Escala:",
                                                ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)"],
                                                key=f"adm_per_tr_{sol['id']}",
                                            )
                                            if st.button("📅 Gerar período na agenda (Admin)", key=f"btn_adm_per_{sol['id']}", width="stretch"):
                                                _qp_t = max(1, int(sol.get("qtd_plantoes") or 1))
                                                _vp_c = round(float(sol.get("valor_repasse_total") or 0.0) / _qp_t, 2)
                                                _passo_a = 2 if "Dia sim" in _ap_freq else 1
                                                _cr_a = gerar_agenda_periodo(
                                                    sol["id"],
                                                    _ap_c["id"],
                                                    _ap_ini.strftime("%d/%m/%Y"),
                                                    _ap_fim.strftime("%d/%m/%Y"),
                                                    _ap_turno,
                                                    passo_dias=_passo_a,
                                                    valor_plantao=_vp_c,
                                                    origem="Período Flexível (Admin)",
                                                )
                                                st.success(f"{_cr_a} data(s) gerada(s) em ordem cronológica para {_ap_c['nome']}!")
                                                st.rerun()

                                        st.markdown("**🕒 Gerenciar Horários Livres / Liberar Agenda (Admin)**")
                                        adm_c_sel = st.selectbox(
                                            "Profissional:",
                                            options=eq_px,
                                            format_func=lambda x: x["nome"],
                                            key=f"adm_hl_cuid_{sol['id']}",
                                        )
                                        ah1, ah2 = st.columns([1, 1.5])
                                        with ah1:
                                            adm_dt_nova = st.date_input("Nova data:", value=date.today(), key=f"adm_hl_dt_{sol['id']}")
                                        with ah2:
                                            adm_turno_novo = st.radio(
                                                "Turno / Escala:",
                                                ["Diurno (07h00 – 19h00)", "Noturno (19h00 – 07h00)", "24h seguidas (Escala 24x24)", "Personalizado"],
                                                key=f"adm_hl_tr_{sol['id']}",
                                            )
                                        if adm_turno_novo == "Personalizado":
                                            adm_hr_final = st.text_input("Horário livre:", value="08h00 – 20h00", key=f"adm_hl_pers_{sol['id']}").strip()
                                        else:
                                            adm_hr_final = adm_turno_novo

                                        if st.button("➕ Adicionar / Liberar Horário (Admin)", key=f"btn_adm_add_hl_{sol['id']}", width="stretch"):
                                            qp_t = max(1, int(sol.get("qtd_plantoes") or 1))
                                            vp_c = round(float(sol.get("valor_repasse_total") or 0.0) / qp_t, 2)
                                            adicionar_dia_agenda_livre(
                                                sol["id"],
                                                adm_c_sel["id"],
                                                adm_dt_nova.strftime("%d/%m/%Y"),
                                                adm_hr_final,
                                                valor_plantao=vp_c,
                                                origem="Liberado / Inserido (Admin)",
                                            )
                                            st.success("Horário adicionado pelo Admin!")
                                            st.rerun()

                                        ag_adm_list = listar_agenda_plantoes(sol["id"], adm_c_sel["id"])
                                        if ag_adm_list:
                                            st.caption(f"Dias na agenda de {adm_c_sel['nome']} (Admin pode editar horário ou remover para liberar):")
                                            ag_edit_sel = st.selectbox(
                                                "Selecione o dia:",
                                                options=ag_adm_list,
                                                format_func=lambda d: f"{d.get('data_plantao')} — {d.get('horario_previsto')} ({d.get('status_dia')})",
                                                key=f"adm_hl_sel_dia_{sol['id']}",
                                            )
                                            novo_hr_ed = st.text_input(
                                                "Alterar horário deste dia:",
                                                value=ag_edit_sel.get("horario_previsto") or "",
                                                key=f"adm_hl_ed_txt_{sol['id']}",
                                            )
                                            ae1, ae2 = st.columns(2)
                                            with ae1:
                                                if st.button("💾 Atualizar Horário", key=f"btn_adm_up_hr_{sol['id']}", width="stretch"):
                                                    atualizar_horario_dia_agenda(ag_edit_sel["id"], novo_hr_ed)
                                                    st.success("Horário atualizado!")
                                                    st.rerun()
                                            with ae2:
                                                if st.button("🔓 Remover / Liberar Dia", key=f"btn_adm_del_hr_{sol['id']}", width="stretch"):
                                                    excluir_dia_agenda(ag_edit_sel["id"])
                                                    st.success("Dia liberado da agenda!")
                                                    st.rerun()

        if "biometria" in mapa_tabs:
         with sub_biometria:
            st.markdown("#### 📸 Auditoria de Biometria Facial & Localização GPS")
            st.write("Compare lado a lado a foto oficial do cadastro com a selfie capturada ao vivo na casa do paciente:")

            pontos_lista = listar_registros_ponto()
            if not pontos_lista:
                st.info("Nenhum registro de check-in/check-out facial realizado ainda.")
            else:
                # Filtros organizados por Cliente/Paciente, Cuidador e Tipo (Check-in / Check-out)
                clientes_op = sorted({
                    (int(_p.get("solicitacao_id") or 0), str(_p.get("paciente_nome") or "Sem paciente"))
                    for _p in pontos_lista
                }, key=lambda x: x[0], reverse=True)
                cuidadores_op = sorted({str(_p.get("cuidador_nome") or "Sem nome") for _p in pontos_lista})

                bf1, bf2, bf3 = st.columns([1.6, 1.4, 1.0])
                with bf1:
                    filtro_cliente_bio = st.selectbox(
                        "Filtrar por Cliente / Paciente:",
                        options=["Todos"] + clientes_op,
                        format_func=lambda x: "Todos os clientes / pacientes" if x == "Todos" else f"Contrato #{x[0]:04d} — {x[1]}",
                        key="adm_filtro_cli_bio",
                    )
                with bf2:
                    filtro_cuid_bio = st.selectbox(
                        "Filtrar por Cuidador(a):",
                        options=["Todos"] + cuidadores_op,
                        format_func=lambda x: "Todos os cuidadores" if x == "Todos" else x,
                        key="adm_filtro_cuid_bio",
                    )
                with bf3:
                    filtro_tipo_bio = st.selectbox(
                        "Tipo de registro:",
                        options=["Todos", "Check-in", "Check-out"],
                        key="adm_filtro_tipo_bio",
                    )

                busca_bio = st.text_input("Busca rápida (opcional):", placeholder="Ex: data, GPS, observação...", key="adm_busca_bio").strip().lower()

                pts_filtrados = []
                for _pt in pontos_lista:
                    if filtro_cliente_bio != "Todos":
                        if int(_pt.get("solicitacao_id") or 0) != filtro_cliente_bio[0]:
                            continue
                    if filtro_cuid_bio != "Todos":
                        if str(_pt.get("cuidador_nome") or "Sem nome") != filtro_cuid_bio:
                            continue
                    if filtro_tipo_bio != "Todos":
                        if filtro_tipo_bio not in str(_pt.get("tipo_registro") or ""):
                            continue
                    if busca_bio:
                        alvo_b = f"{_pt.get('cuidador_nome','')} {_pt.get('paciente_nome','')} {_pt.get('tipo_registro','')} {_pt.get('data_hora','')} {_pt.get('localizacao_gps','')} {_pt.get('observacao','')}".lower()
                        if busca_bio not in alvo_b:
                            continue
                    pts_filtrados.append(_pt)

                if not pts_filtrados:
                    st.warning("Nenhum registro encontrado com esses filtros.")
                else:
                    pt_escolhido = st.selectbox(
                        f"Selecione o registro de ponto ({len(pts_filtrados)} encontrado(s)):",
                        options=pts_filtrados,
                        format_func=lambda x: f"#{x['id']} — {x.get('tipo_registro','')} | {x.get('cuidador_nome','-')} → {x.get('paciente_nome','-')} ({x.get('data_hora','')})",
                        key="adm_select_bio_unico",
                    )
                    if True:
                        pt = pt_escolhido
                        with st.container(border=True):
                            b_col1, b_col2, b_col3 = st.columns([1, 1, 2.5])
                            with b_col1:
                                st.caption("Foto Oficial (Cadastro)")
                                foto_cad = _to_bytes(pt.get("foto_cadastro"))
                                if foto_cad:
                                    st.image(foto_cad, width="stretch")
                                else:
                                    st.info("Sem foto base no cadastro")
                            with b_col2:
                                st.caption("Selfie ao Vivo (Plantão)")
                                selfie_raw = _to_bytes(pt.get("selfie_bytes"))
                                if selfie_raw:
                                    st.image(selfie_raw, width="stretch")
                                else:
                                    st.warning("Sem selfie")
                            with b_col3:
                                st.markdown(f"#### {pt['tipo_registro']} — {pt.get('cuidador_nome', 'Profissional')}")
                                st.write(f"**Contrato:** #{pt['solicitacao_id']:04d} | **Paciente:** {pt.get('paciente_nome', '-')}")
                                st.write(f"🕒 **Data/Hora:** `{pt['data_hora']}`")
                                st.write(f"📍 **Localização GPS:** `{pt.get('localizacao_gps', '-')}`")
                                st.write(f"📝 **Observação:** {pt.get('observacao', '-')}")
                                if st.button("🗑️ Excluir Registro", key=f"del_pt_{pt['id']}"):
                                    excluir_registro_ponto(pt["id"])
                                    st.rerun()

        if "cuidadores" in mapa_tabs:
         with sub_prof:
            st.markdown("#### Dossiê Completo, Documentos Individuais e Edição")
            fp1, fp2 = st.columns([1.2, 2])
            with fp1:
                filtro_st = st.selectbox("Filtrar por status:", ["todos", "pendente", "aprovado", "recusado"], key="adm_filtro_st_prof")
            with fp2:
                busca_prof_txt = st.text_input("Buscar cuidador por nome, CPF, cidade ou categoria:", placeholder="Ex: Mariana, Enfermeiro...", key="adm_busca_prof").strip().lower()
            lista_prof_raw = listar_cuidadores(status=filtro_st)
            lista_prof_filt = [
                _p for _p in lista_prof_raw
                if not busca_prof_txt or busca_prof_txt in f"{_p.get('nome','')} {_p.get('cpf','')} {_p.get('cidade','')} {_p.get('bairro','')} {_p.get('categoria_profissional','')}".lower()
            ]
            if not lista_prof_filt:
                st.warning("Nenhum profissional encontrado com esse filtro.")
                lista_prof = []
            else:
                prof_escolhido = st.selectbox(
                    f"Selecione o Profissional ({len(lista_prof_filt)} encontrado(s)):",
                    options=lista_prof_filt,
                    format_func=lambda x: f"#{x['id']} — {x.get('nome','-')} | {x.get('categoria_profissional','Cuidador')} ({(x.get('status') or '').upper()})",
                    key="adm_select_prof_unico",
                )
                lista_prof = [prof_escolhido]

            for p in lista_prof:
                with st.container(border=True):
                    c_img, c_dados, c_ctrl = st.columns([1.1, 2.4, 1.5])
                    with c_img:
                        foto_prof = _to_bytes(p.get("foto_bytes"))
                        if foto_prof:
                            st.image(foto_prof, width="stretch")
                        else:
                            st.warning("Sem foto oficial")
                        nova_foto_up = st.file_uploader(
                            "Subir / Trocar Foto Oficial",
                            key=f"up_foto_{p['id']}",
                        )

                    with c_dados:
                        verif_txt = "✅ E-mail Verificado" if p.get("email_verificado") else "⚠️ E-mail Pendente"
                        st.markdown(f"#### #{p['id']} — {p['nome']} (`{p['status'].upper()}`) — {verif_txt}")
                        st.caption(f"E-mail: {p.get('email', '-')} | CPF: {p['cpf']}")

                        if not p.get("email_verificado"):
                            if st.button("✅ Ativar e-mail manualmente", key=f"act_mail_{p['id']}"):
                                ativar_email_manual_admin(p["id"])
                                st.success("E-mail ativado!")
                                st.rerun()

                        st_rg = "✅ RG/CPF" if p.get("doc_rg_bytes") else "❌ RG/CPF"
                        st_end = "✅ Endereço" if p.get("doc_endereco_bytes") else "❌ Endereço"
                        st_ant = "✅ Antecedentes" if p.get("doc_antecedentes_bytes") else "❌ Antecedentes"
                        st_cert = "✅ Certificado" if p.get("doc_certificado_bytes") else "❌ Certificado"
                        st.markdown(f"**Checklist Documental:** {st_rg} &nbsp;|&nbsp; {st_end} &nbsp;|&nbsp; {st_ant} &nbsp;|&nbsp; {st_cert}")

                        ed_nome = st.text_input("Nome completo:", value=p["nome"], key=f"ed_nome_{p['id']}")
                        ec1, ec2, ec3 = st.columns(3)
                        with ec1:
                            ed_tel = st.text_input("WhatsApp:", value=p.get("telefone", ""), key=f"ed_tel_{p['id']}")
                        with ec2:
                            ed_cid = st.text_input("Cidade:", value=p["cidade"], key=f"ed_cid_{p['id']}")
                        with ec3:
                            ed_bai = st.text_input("Bairro:", value=p["bairro"], key=f"ed_bai_{p['id']}")

                        cat_atual = p.get("categoria_profissional") or "Cuidador (CBO 5162-10)"
                        idx_cat = OPCOES_CATEGORIA.index(cat_atual) if cat_atual in OPCOES_CATEGORIA else 0
                        ecat1, ecat2 = st.columns(2)
                        with ecat1:
                            ed_cat = st.selectbox("Categoria Profissional:", OPCOES_CATEGORIA, index=idx_cat, key=f"ed_cat_{p['id']}")
                        with ecat2:
                            ed_coren = st.text_input("COREN (se Enfermagem):", value=p.get("coren_numero") or "", key=f"ed_coren_{p['id']}")
                        epx1, epx2 = st.columns([1, 2])
                        op_tpix_adm = ["CPF", "Celular", "E-mail", "Aleatória"]
                        tp_adm_at = p.get("tipo_pix") or "CPF"
                        idx_tpa = op_tpix_adm.index(tp_adm_at) if tp_adm_at in op_tpix_adm else 0
                        with epx1:
                            ed_tpix_adm = st.selectbox("Tipo Pix:", op_tpix_adm, index=idx_tpa, key=f"ed_tpix_{p['id']}")
                        with epx2:
                            ed_cpix_adm = st.text_input("Chave Pix do Profissional:", value=p.get("chave_pix") or "", key=f"ed_cpix_{p['id']}")
                        if st.button("💳 Atualizar Pix do Profissional", key=f"btn_pix_adm_{p['id']}"):
                            atualizar_pix_cuidador(p["id"], ed_tpix_adm, ed_cpix_adm.strip())
                            st.success("Chave Pix atualizada!")
                            st.rerun()

                        ed_esp = st.text_input("Especialidades:", value=p["especialidades"], key=f"ed_esp_{p['id']}")
                        ed_cur = st.text_input("Formação:", value=p["curso_info"], key=f"ed_cur_{p['id']}")
                        ed_bio = st.text_area("Bio / Apresentação:", value=p["bio"], height=68, key=f"ed_bio_{p['id']}")

                        with st.expander("📂 Gerenciar / Baixar / Substituir Documentos Individuais"):
                            d_col1, d_col2 = st.columns(2)
                            with d_col1:
                                rg_raw = _to_bytes(p.get("doc_rg_bytes"))
                                if rg_raw:
                                    st.download_button("⬇️ Baixar RG / CNH", data=rg_raw, file_name=p.get("doc_rg_nome") or "rg.jpg", key=f"dl_rg_{p['id']}", width="stretch")
                                up_rg_adm = st.file_uploader("Enviar/Trocar RG/CNH", key=f"up_rg_{p['id']}")

                                ant_raw = _to_bytes(p.get("doc_antecedentes_bytes"))
                                if ant_raw:
                                    st.download_button("⬇️ Baixar Antecedentes", data=ant_raw, file_name=p.get("doc_antecedentes_nome") or "antecedentes.jpg", key=f"dl_ant_{p['id']}", width="stretch")
                                up_ant_adm = st.file_uploader("Enviar/Trocar Antecedentes", key=f"up_ant_{p['id']}")

                            with d_col2:
                                end_raw = _to_bytes(p.get("doc_endereco_bytes"))
                                if end_raw:
                                    st.download_button("⬇️ Baixar Comp. Endereço", data=end_raw, file_name=p.get("doc_endereco_nome") or "endereco.jpg", key=f"dl_end_{p['id']}", width="stretch")
                                up_end_adm = st.file_uploader("Enviar/Trocar Endereço", key=f"up_end_{p['id']}")

                                cert_raw = _to_bytes(p.get("doc_certificado_bytes"))
                                if cert_raw:
                                    st.download_button("⬇️ Baixar Certificado", data=cert_raw, file_name=p.get("doc_certificado_nome") or "certificado.jpg", key=f"dl_cert_{p['id']}", width="stretch")
                                up_cert_adm = st.file_uploader("Enviar/Trocar Certificado", key=f"up_cert_{p['id']}")

                    with c_ctrl:
                        novo_st = st.selectbox(
                            "Status",
                            ["pendente", "aprovado", "recusado"],
                            index=["pendente", "aprovado", "recusado"].index(p["status"]),
                            key=f"st_{p['id']}",
                        )
                        ed_exp = st.number_input("Anos Exp.", min_value=0, max_value=50, value=int(p["experiencia_anos"]), key=f"ed_exp_{p['id']}")
                        novo_val = st.number_input("Repasse 12h (R$)", value=float(p["valor_repasse_plantao"]), step=5.0, key=f"val_{p['id']}")
                        nova_nota = st.number_input("Nota (1 a 5)", min_value=1.0, max_value=5.0, value=float(p["nota"]), step=0.1, key=f"nt_{p['id']}")
                        novo_dest = st.checkbox("Destacar na vitrine", value=bool(p.get("destaque", 0)), key=f"dst_{p['id']}")

                        b_save, b_del = st.columns(2)
                        with b_save:
                            if st.button("💾 Salvar", key=f"sv_{p['id']}", type="primary", width="stretch"):
                                foto_tratada = processar_imagem_upload(nova_foto_up) if nova_foto_up else None
                                rg_tratado = processar_documento_upload(up_rg_adm) if up_rg_adm else None
                                end_tratado = processar_documento_upload(up_end_adm) if up_end_adm else None
                                ant_tratado = processar_documento_upload(up_ant_adm) if up_ant_adm else None
                                cert_tratado = processar_documento_upload(up_cert_adm) if up_cert_adm else None

                                atualizar_cuidador_completo_admin(
                                    cuidador_id=p["id"],
                                    nome=ed_nome,
                                    telefone=ed_tel,
                                    cidade=ed_cid,
                                    bairro=ed_bai,
                                    experiencia_anos=ed_exp,
                                    especialidades=ed_esp,
                                    curso_info=ed_cur,
                                    bio=ed_bio,
                                    status=novo_st,
                                    valor_repasse=novo_val,
                                    nota=nova_nota,
                                    destaque=novo_dest,
                                    nova_foto_bytes=foto_tratada,
                                    novo_rg=rg_tratado,
                                    novo_endereco=end_tratado,
                                    novo_antecedentes=ant_tratado,
                                    novo_certificado=cert_tratado,
                                    categoria_profissional=ed_cat,
                                    coren_numero=ed_coren.strip(),
                                )
                                st.success("Dossiê atualizado!")
                                st.rerun()
                        with b_del:
                            if st.button("🗑️ Excluir", key=f"dl_{p['id']}", width="stretch"):
                                excluir_cuidador(p["id"])
                                st.rerun()

        if "relatorios" in mapa_tabs:
         with sub_relatorios:
            st.markdown("#### 🔎 Consulta Cruzada: Cuidador x Paciente x Horário de Turnos")
            tipo_consulta = st.selectbox(
                "Escolha a consulta (equivalente ao SQL):",
                [
                    "INNER JOIN — Cuidadores x Pacientes (Escalas Alocadas)",
                    "LEFT JOIN — Todas as Solicitações x Cuidadores (inclui pendentes)",
                    "INNER JOIN — Horários de Turno / Check-in Facial",
                ],
                key="rel_tipo_join",
            )

            f1, f2, f3 = st.columns(3)
            with f1:
                busca_cuidador = st.text_input("Buscar por nome do cuidador:", placeholder="Ex: Mariana", key="rel_busca_c")
            with f2:
                busca_paciente = st.text_input("Buscar por nome do paciente:", placeholder="Ex: Dona Helena", key="rel_busca_p")
            with f3:
                filtro_turno = st.selectbox(
                    "Filtrar por turno / horário:",
                    ["Todos", "Diurno (06h–18h)", "Noturno (18h–06h)", "Check-in", "Check-out"],
                    key="rel_filtro_turno",
                )

            if "Horários de Turno" in tipo_consulta:
                dados = listar_relatorio_turnos()
                df = pd.DataFrame(dados)
                if not df.empty:
                    if busca_cuidador:
                        df = df[df["cuidador_nome"].str.contains(busca_cuidador, case=False, na=False)]
                    if busca_paciente:
                        df = df[df["paciente_nome"].str.contains(busca_paciente, case=False, na=False)]
                    if filtro_turno in ("Diurno (06h–18h)", "Noturno (18h–06h)"):
                        df = df[df["turno"] == filtro_turno]
                    elif filtro_turno in ("Check-in", "Check-out"):
                        df = df[df["tipo_registro"].str.contains(filtro_turno, case=False, na=False)]
            else:
                incluir_pendentes = "LEFT JOIN" in tipo_consulta
                dados = listar_relatorio_escalas(incluir_sem_alocacao=incluir_pendentes)
                df = pd.DataFrame(dados)
                if not df.empty:
                    if busca_cuidador:
                        df = df[df["cuidador_nome"].str.contains(busca_cuidador, case=False, na=False)]
                    if busca_paciente:
                        df = df[df["paciente_nome"].str.contains(busca_paciente, case=False, na=False)]
                    if filtro_turno == "Diurno (06h–18h)":
                        df = df[df["modalidade"].str.contains("Diurno|24h|12h", case=False, na=False)]
                    elif filtro_turno == "Noturno (18h–06h)":
                        df = df[df["modalidade"].str.contains("Noturno|24h", case=False, na=False)]

            if df.empty:
                st.info("Nenhum registro encontrado para os filtros selecionados.")
            else:
                st.caption(f"Mostrando **{len(df)}** registro(s).")
                st.dataframe(df, width="stretch", hide_index=True)
                st.download_button(
                    "📥 Exportar resultado filtrado (CSV)",
                    data=df.to_csv(index=False).encode("utf-8"),
                    file_name="relatorio_cuidabem_filtrado.csv",
                    mime="text/csv",
                )

        if "financeiro" in mapa_tabs:
         with sub_dash:
            todos_cuidadores = listar_cuidadores(status="todos")
            todas_sol = listar_solicitacoes()

            aprov_qtd = sum(1 for c in todos_cuidadores if c["status"] == "aprovado")
            faturamento_bruto = sum(s["valor_total_cliente"] for s in todas_sol)
            repasse_equipe = sum(s["valor_repasse_total"] for s in todas_sol)
            lucro_agencia = sum(s["taxa_agencia_valor"] for s in todas_sol)

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Cuidadores Ativos", aprov_qtd)
            k2.metric("Faturamento Bruto", f"R$ {faturamento_bruto:.2f}")
            k3.metric("Repasse Profissionais", f"R$ {repasse_equipe:.2f}")
            k4.metric("Receita Líquida Agência", f"R$ {lucro_agencia:.2f}")

            st.divider()
            if todas_sol:
                df_s = pd.DataFrame(todas_sol)
                st.download_button(
                    "📥 Exportar Relatório Financeiro de Contratos (CSV)",
                    data=df_s.to_csv(index=False).encode("utf-8"),
                    file_name="financeiro_cuidabem.csv",
                    mime="text/csv",
                )

        if "cms" in mapa_tabs:
         with sub_cms:
            st.markdown("#### Configurações de Preço, Taxa da Agência e Textos do Site")
            st.write("Altere taxas e valores sem modificar o front-end:")

            with st.form("form_cms"):
                novo_nome_marca = st.text_input("Nome da Agência", value=cfg["nome_marca"])
                novo_aviso = st.text_input("Faixa de aviso superior", value=cfg["aviso_topo"])
                novo_slogan = st.text_input("Título principal da capa", value=cfg["slogan"])
                novo_subtitulo = st.text_area("Subtítulo da capa", value=cfg["subtitulo"])
                novo_quem_somos = st.text_area("Texto da seção 'Quem Somos'", value=cfg.get("quem_somos", ""), height=100)
                c_pix1, c_pix2 = st.columns(2)
                with c_pix1:
                    nova_chave_pix = st.text_input("Chave Pix da Agência", value=cfg.get("chave_pix", ""))
                with c_pix2:
                    novo_titular_pix = st.text_input("Titular / Nome no Pix", value=cfg.get("titular_pix", ""))

                c_cms1, c_cms2, c_cms3 = st.columns(3)
                with c_cms1:
                    novo_whats = st.text_input("WhatsApp Central", value=cfg["whatsapp_suporte"])
                with c_cms2:
                    novo_repasse_base = st.number_input("Repasse Base Plantão 12h (R$)", min_value=80, max_value=500, value=int(float(cfg["valor_base_plantao_12h"])))
                with c_cms3:
                    nova_taxa = st.number_input("Margem / Taxa Administração (%)", min_value=5, max_value=60, value=int(float(cfg["taxa_administracao"])))

                if st.form_submit_button("💾 Salvar Regras e Atualizar Site", type="primary", width="stretch"):
                    salvar_config("nome_marca", novo_nome_marca)
                    salvar_config("aviso_topo", novo_aviso)
                    salvar_config("slogan", novo_slogan)
                    salvar_config("subtitulo", novo_subtitulo)
                    salvar_config("whatsapp_suporte", novo_whats)
                    salvar_config("valor_base_plantao_12h", novo_repasse_base)
                    salvar_config("taxa_administracao", nova_taxa)
                    salvar_config("quem_somos", novo_quem_somos)
                    salvar_config("chave_pix", nova_chave_pix)
                    salvar_config("titular_pix", novo_titular_pix)
                    st.success("Regras e configurações atualizadas!")
                    st.rerun()


        if sub_espelho is not None:
            with sub_espelho:
                st.markdown("#### 🖥️ Espelho do Cuidador (Suporte & Edição Total)")
                st.caption("Veja exatamente o que o cuidador vê em campo e corrija qualquer item se ele perder a senha, errar o check-in/out ou precisar de ajuda com documentos.")

                todos_c_esp = listar_cuidadores(status="todos")
                if not todos_c_esp:
                    st.info("Nenhum cuidador cadastrado ainda.")
                else:
                    c_esp_sel = st.selectbox(
                        "Selecione o Cuidador para espelhar:",
                        options=todos_c_esp,
                        format_func=lambda x: f"#{x['id']} — {x.get('nome','-')} ({x.get('email','-')}) | {(x.get('status') or '').upper()}",
                        key="esp_sel_cuid",
                    )

                    # Bloco 1: Conta, Senha, E-mail e Pix
                    with st.expander("🔑 Acesso, Senha, E-mail & Chave Pix", expanded=False):
                        ec1, ec2 = st.columns(2)
                        with ec1:
                            nova_s_esp = st.text_input("Redefinir senha do cuidador (mín. 6 caracteres):", type="password", key=f"esp_ns_{c_esp_sel['id']}")
                            if st.button("🔐 Salvar Nova Senha", key=f"esp_btn_ns_{c_esp_sel['id']}", width="stretch"):
                                if len(nova_s_esp) < 6:
                                    st.error("A senha deve ter pelo menos 6 caracteres.")
                                else:
                                    redefinir_senha_cuidador_admin(c_esp_sel["id"], nova_s_esp)
                                    st.success("Senha redefinida com sucesso!")
                        with ec2:
                            verif_at = "Verificado" if c_esp_sel.get("email_verificado") else "Pendente"
                            st.write(f"**Status do E-mail:** `{verif_at}`")
                            if not c_esp_sel.get("email_verificado"):
                                if st.button("✅ Ativar E-mail Manualmente", key=f"esp_btn_actm_{c_esp_sel['id']}", width="stretch"):
                                    ativar_email_manual_admin(c_esp_sel["id"])
                                    st.success("E-mail ativado!")
                                    st.rerun()

                    # Bloco 2: Contratos, Agenda e Lançamento/Correção de Check-in/out Manual
                    contratos_esp = listar_solicitacoes_do_cuidador(c_esp_sel["id"])
                    if not contratos_esp:
                        st.info("Este cuidador ainda não possui contratos ativos alocados.")
                    else:
                        sol_esp_sel = st.selectbox(
                            "Contrato em campo:",
                            options=contratos_esp,
                            format_func=lambda x: f"Contrato #{x['id']:04d} — {x.get('paciente_nome','-')} ({x.get('modalidade','')})",
                            key="esp_sel_sol",
                        )

                        with st.expander("📸 Lançar Check-in / Check-out Manual (sem câmera)", expanded=True):
                            st.caption("Use quando o cuidador não conseguir usar a câmera ou precisar corrigir um ponto.")
                            pm1, pm2 = st.columns(2)
                            with pm1:
                                tipo_pm = st.radio(
                                    "Tipo de registro:",
                                    ["Check-in (Início do Plantão)", "Check-out (Encerramento do Plantão)"],
                                    key=f"esp_pm_tipo_{c_esp_sel['id']}",
                                )
                                dh_pm = st.text_input(
                                    "Data e Hora:",
                                    value=datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                                    key=f"esp_pm_dh_{c_esp_sel['id']}",
                                )
                            with pm2:
                                gps_pm = st.text_input(
                                    "Localização / Endereço (GPS):",
                                    value=_formatar_endereco(sol_esp_sel),
                                    key=f"esp_pm_gps_{c_esp_sel['id']}",
                                )
                                obs_pm = st.text_input(
                                    "Observação / Justificativa:",
                                    value="Lançado manualmente pelo suporte Admin.",
                                    key=f"esp_pm_obs_{c_esp_sel['id']}",
                                )
                            if st.button("💾 Registrar Ponto Manual & Atualizar Agenda", type="primary", key=f"esp_btn_pm_{c_esp_sel['id']}", width="stretch"):
                                registrar_ponto_manual_admin(
                                    sol_esp_sel["id"],
                                    c_esp_sel["id"],
                                    tipo_pm,
                                    dh_pm,
                                    gps_pm,
                                    obs_pm,
                                )
                                if "Check-out" in tipo_pm:
                                    marcar_checkout_na_agenda(sol_esp_sel["id"], c_esp_sel["id"])
                                st.success("Ponto manual registrado em nome do cuidador!")
                                st.rerun()

                        st.markdown("##### 📅 Agenda do Cuidador neste Contrato")
                        ag_esp = listar_agenda_plantoes(sol_esp_sel["id"], c_esp_sel["id"])
                        if not ag_esp:
                            st.info("Sem datas geradas para este contrato ainda.")
                        else:
                            for d_e in ag_esp:
                                ic_e = "✅" if d_e.get("status_dia") == "Cumprido" else ("❌" if d_e.get("status_dia") == "Falta" else "⏳")
                                _v_esp_lbl = _safe_float(d_e.get("valor_plantao"), 0.0)
                                with st.expander(f"{ic_e} {d_e.get('data_plantao')} — {d_e.get('horario_previsto')} | R$ {_v_esp_lbl:.2f} ({d_e.get('status_dia')})", expanded=False):
                                    ae1, ae2, ae3, ae4 = st.columns([2, 1, 1, 1])
                                    with ae1:
                                        _v_esp = _safe_float(d_e.get("valor_plantao"), 0.0)
                                        st.markdown(f"**{ic_e} {d_e.get('data_plantao')}** — `{d_e.get('horario_previsto')}` | **R$ {_v_esp:.2f}**")
                                        st.caption(f"Status: **{d_e.get('status_dia')}** ({d_e.get('origem_marcacao','')})")
                                        _ec1, _ec2 = st.columns([2, 1])
                                        with _ec1:
                                            _nv_esp = st.number_input("Valor (R$)", min_value=0.0, value=float(_v_esp), step=10.0, key=f"esp_val_{d_e['id']}", label_visibility="collapsed")
                                        with _ec2:
                                            if st.button("💾", key=f"esp_svv_{d_e['id']}", help="Salvar valor (Admin Espelho)", width="stretch"):
                                                atualizar_valor_dia_agenda(d_e["id"], _safe_float(_nv_esp, 0.0), origem="Admin Espelho")
                                                st.rerun()
                                    with ae2:
                                        if st.button("✅ Cumprido", key=f"esp_ok_{d_e['id']}", width="stretch"):
                                            atualizar_status_dia_agenda(d_e["id"], "Cumprido", origem="Manual (Admin Espelho)")
                                            st.rerun()
                                    with ae3:
                                        if st.button("⏳ Previsto", key=f"esp_pr_{d_e['id']}", width="stretch"):
                                            atualizar_status_dia_agenda(d_e["id"], "Previsto", origem="Alterado (Admin Espelho)")
                                            st.rerun()
                                    with ae4:
                                        if st.button("❌ Falta", key=f"esp_fl_{d_e['id']}", width="stretch"):
                                            atualizar_status_dia_agenda(d_e["id"], "Falta", origem="Manual (Admin Espelho)")
                                            st.rerun()
                                        if st.button("🗑️ Excluir", key=f"esp_del_{d_e['id']}", width="stretch"):
                                            excluir_dia_agenda(int(d_e["id"]))
                                            st.rerun()

                    # Bloco 3: Envio / Substituição rápida de documentos pelo Admin
                    with st.expander("📂 Subir / Substituir Documentos do Cuidador", expanded=False):
                        dc1, dc2 = st.columns(2)
                        with dc1:
                            esp_up_foto = st.file_uploader("Foto Oficial de Rosto", key=f"esp_up_foto_{c_esp_sel['id']}")
                            esp_up_rg = st.file_uploader("RG / CNH com CPF", key=f"esp_up_rg_{c_esp_sel['id']}")
                            esp_up_ant = st.file_uploader("Antecedentes Criminais", key=f"esp_up_ant_{c_esp_sel['id']}")
                        with dc2:
                            esp_up_end = st.file_uploader("Comprovante de Endereço", key=f"esp_up_end_{c_esp_sel['id']}")
                            esp_up_cert = st.file_uploader("Certificado / COREN", key=f"esp_up_cert_{c_esp_sel['id']}")
                        if st.button("💾 Salvar Documentos Enviados", key=f"esp_btn_docs_{c_esp_sel['id']}", width="stretch"):
                            atualizar_cuidador_completo_admin(
                                cuidador_id=c_esp_sel["id"],
                                nome=c_esp_sel["nome"],
                                telefone=c_esp_sel.get("telefone", ""),
                                cidade=c_esp_sel.get("cidade", ""),
                                bairro=c_esp_sel.get("bairro", ""),
                                experiencia_anos=int(c_esp_sel.get("experiencia_anos") or 0),
                                especialidades=c_esp_sel.get("especialidades", ""),
                                curso_info=c_esp_sel.get("curso_info", ""),
                                bio=c_esp_sel.get("bio", ""),
                                status=c_esp_sel.get("status", "pendente"),
                                valor_repasse=float(c_esp_sel.get("valor_repasse_plantao") or 170.0),
                                nota=float(c_esp_sel.get("nota") or 5.0),
                                destaque=bool(c_esp_sel.get("destaque", 0)),
                                nova_foto_bytes=processar_imagem_upload(esp_up_foto) if esp_up_foto else None,
                                novo_rg=processar_documento_upload(esp_up_rg) if esp_up_rg else None,
                                novo_endereco=processar_documento_upload(esp_up_end) if esp_up_end else None,
                                novo_antecedentes=processar_documento_upload(esp_up_ant) if esp_up_ant else None,
                                novo_certificado=processar_documento_upload(esp_up_cert) if esp_up_cert else None,
                            )
                            st.success("Documentos salvos no perfil do cuidador!")
                            st.rerun()

        if sub_admins is not None:
            with sub_admins:
                st.markdown("#### 👑 Gestão de Admin Global & Subadmins (Permissões por Aba)")
                st.caption("Por padrão, novos subadmins começam com todas as abas liberadas — desmarque as que você quiser restringir.")

                with st.expander("➕ Criar Novo Subadmin", expanded=True):
                    sa1, sa2, sa3 = st.columns(3)
                    with sa1:
                        sa_nome = st.text_input("Nome:", key="new_sa_nome")
                    with sa2:
                        sa_email = st.text_input("E-mail (login):", key="new_sa_email")
                    with sa3:
                        sa_senha = st.text_input("Senha (mín. 6 caracteres):", type="password", key="new_sa_senha")

                    sa_perms = st.multiselect(
                        "Abas liberadas para este subadmin:",
                        options=[k for k, _ in MAPA_ABAS_ADMIN],
                        default=[k for k, _ in MAPA_ABAS_ADMIN],
                        format_func=lambda k: dict(MAPA_ABAS_ADMIN).get(k, k),
                        key="new_sa_perms",
                    )
                    if st.button("✅ Criar Subadmin", type="primary", width="stretch", key="btn_create_sa"):
                        ok_sa, msg_sa = criar_subadmin(sa_nome, sa_email, sa_senha, sa_perms, nivel="subadmin")
                        if ok_sa:
                            st.success(msg_sa)
                            st.rerun()
                        else:
                            st.error(msg_sa)

                lista_adm = listar_admins()
                if not lista_adm:
                    st.info("Nenhum subadmin cadastrado ainda. Apenas o Admin Global está ativo.")
                else:
                    for a in lista_adm:
                        with st.container(border=True):
                            st.markdown(f"**#{a['id']} — {a['nome']}** (`{a['email']}`) | Nível: `{a['nivel']}`")
                            p_atuais = [p.strip() for p in str(a.get("permissoes") or "").split(",") if p.strip() in dict(MAPA_ABAS_ADMIN)]
                            ed_p = st.multiselect(
                                "Permissões de abas:",
                                options=[k for k, _ in MAPA_ABAS_ADMIN],
                                default=p_atuais,
                                format_func=lambda k: dict(MAPA_ABAS_ADMIN).get(k, k),
                                key=f"ed_adm_p_{a['id']}",
                            )
                            ac1, ac2, ac3 = st.columns([1.2, 1.5, 1])
                            with ac1:
                                ed_at = st.checkbox("Conta Ativa", value=bool(a.get("ativo", 1)), key=f"ed_adm_at_{a['id']}")
                            with ac2:
                                ed_ns = st.text_input("Nova senha (opcional):", type="password", key=f"ed_adm_ns_{a['id']}")
                            with ac3:
                                if st.button("💾 Salvar", key=f"sv_adm_{a['id']}", width="stretch"):
                                    atualizar_permissoes_admin(a["id"], ed_p, ativo=ed_at, nova_senha=ed_ns or None)
                                    st.success("Permissões atualizadas!")
                                    st.rerun()
                            if st.button("🗑️ Excluir Subadmin", key=f"del_adm_{a['id']}"):
                                excluir_admin(a["id"])
                                st.rerun()
