import io
import random
import os
import smtplib
from urllib.parse import quote_plus
from email.message import EmailMessage
from PIL import Image, ImageOps
import pandas as pd
import streamlit as st
from datetime import date, datetime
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
    atualizar_horario_dia_agenda,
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

def processar_imagem_upload(uploaded_file, max_dim=700):
    """Converte qualquer imagem da galeria (JPG, PNG, WebP, etc.) para JPEG leve e orientado."""
    if not uploaded_file:
        return None
    try:
        raw_bytes = uploaded_file.getvalue()
        img = Image.open(io.BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        img.thumbnail((max_dim, max_dim))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        return buf.getvalue()
    except Exception:
        return None

def processar_documento_upload(uploaded_file):
    """Aceita PDF ou foto da galeria; se for imagem, comprime para JPEG leve; se for PDF, mantém original."""
    if not uploaded_file:
        return None
    nome_orig = uploaded_file.name or "documento"
    raw_bytes = uploaded_file.getvalue()
    if nome_orig.lower().endswith(".pdf"):
        return (raw_bytes, nome_orig)
    img_otimizada = processar_imagem_upload(uploaded_file, max_dim=1200)
    if img_otimizada:
        base_nome = os.path.splitext(nome_orig)[0]
        return (img_otimizada, f"{base_nome}.jpg")
    return (raw_bytes, nome_orig)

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
    st.caption("Menu de Navegação — v9.2.1")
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
# SEÇÃO 1: CAPA INSTITUCIONAL & VITRINE DE PROFISSIONAIS
# ==============================================================================
if menu_selecionado == "🏛️ Institucional & Equipe":
    st.info("📌 **Navegação:** Use o menu lateral no canto superior esquerdo para acessar a Área da Família, Área do Cuidador, IoT ou Back-end Admin.")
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

    st.subheader("👥 Conheça Parte do Nosso Corpo Técnico de Cuidadores Verificados")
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
# SEÇÃO 2: ÁREA PRIVADA DA FAMÍLIA
# ==============================================================================
elif menu_selecionado == "👨‍👩‍👧 Área da Família (Login & Orçamento)":
    st.subheader("👨‍👩‍👧 Portal da Família")
    st.info("Cole aqui o bloco completo de `aba_familia` do seu app.py atual caso queira customizações extras — o menu lateral já está ativo.")

# ==============================================================================
# SEÇÃO 3: ÁREA PRIVADA DO CUIDADOR
# ==============================================================================
elif menu_selecionado == "🤝 Área do Cuidador (Login & Cadastro)":
    st.subheader("🤝 Portal do Profissional Cuidador")
    st.info("Menu lateral ativo! Cole aqui o bloco `aba_cuidador` do seu app.py original.")

# ==============================================================================
# SEÇÃO 4: SIMULADOR IoT & SENSORES (ESP32 VIRTUAL)
# ==============================================================================
elif menu_selecionado == "📡 IoT & Sensores (ESP32)":
    st.subheader("📡 Simulador IoT & Telemetria (ESP32 Virtual)")
    st.info("Menu lateral ativo! Cole aqui o bloco `aba_iot` do seu app.py original.")

# ==============================================================================
# SEÇÃO 5: BACK-END & GESTÃO (ADMIN + ABAS DINÂMICAS + ESPELHO DO CUIDADOR)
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
            st.caption("Admin Global: deixe o e-mail em branco (ou use `admin@cuidabem.com`) e digite a senha mestra (**admin123**).")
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
            abas_cfg = list(MAPA_ABAS_ADMIN) + [("admins", "👑 Admins & Permissões")]
        else:
            perms_ativas = {p.strip() for p in str(adm_atual.get("permissoes") or "").split(",") if p.strip()}
            abas_cfg = [(k, lbl) for k, lbl in MAPA_ABAS_ADMIN if k in perms_ativas]

        tabs_obj = st.tabs([lbl for _, lbl in abas_cfg])
        mapa_tabs = {k: tabs_obj[i] for i, (k, _) in enumerate(abas_cfg)}

        sub_espelho = mapa_tabs.get("espelho")
        if sub_espelho is not None:
            with sub_espelho:
                st.markdown("#### 🖥️ Espelho do Cuidador (Suporte & Edição Total)")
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
                    with st.expander("🔑 Acesso, Senha, E-mail & Chave Pix", expanded=False):
                        ec1, ec2 = st.columns(2)
                        with ec1:
                            nova_s_esp = st.text_input("Redefinir senha (mín. 6 caracteres):", type="password", key=f"esp_ns_{c_esp_sel['id']}")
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
