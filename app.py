import io
import random
import os
import smtplib
from urllib.parse import quote_plus
from email.message import EmailMessage
from PIL import Image, ImageOps
import pandas as pd
import streamlit as st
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
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=DM+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* DM Sans nos cards, expanders e blocos de clientes (preservando ícones) */
    [data-testid="stExpander"],
    [data-testid="stExpander"] summary,
    [data-testid="stExpanderDetails"],
    [data-testid="stVerticalBlockBorderWrapper"],
    .card-cliente,
    .secao-clientes,
    .secao-clientes * {
        font-family: 'DM Sans', sans-serif !important;
    }
    [data-testid="stExpanderDetails"] p,
    [data-testid="stExpanderDetails"] span,
    [data-testid="stExpanderDetails"] label,
    .card-cliente p,
    .card-cliente span,
    .secao-clientes p,
    .secao-clientes span,
    .secao-clientes label {
        font-weight: 400;
        letter-spacing: -0.01em;
    }
    [data-testid="stExpander"] summary p,
    .card-cliente h1, .card-cliente h2, .card-cliente h3, .card-cliente strong,
    .secao-clientes h1, .secao-clientes h2, .secao-clientes h3, .secao-clientes strong {
        font-weight: 600;
    }
    .material-icons,
    [data-testid="stIconMaterial"],
    [data-testid="stExpander"] svg:not(.lucide) {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    }
</style>
""", unsafe_allow_html=True)
