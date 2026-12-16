import os
import pandas as pd
import streamlit as st
from datetime import date
from database import (
    init_db,
    obter_configs,
    salvar_config,
    listar_cuidadores,
    cadastrar_cuidador,
    atualizar_cuidador_admin,
    excluir_cuidador,
    registrar_plantao,
    listar_plantoes,
    atualizar_status_plantao,
    listar_diario,
    registrar_evento_diario,
)
from pdf_generator import gerar_contrato_pdf

st.set_page_config(
    page_title="CuidaBem | Plataforma Institucional de Cuidadores",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicializa banco de dados e carrega configurações do CMS
init_db()
cfg = obter_configs()

# ==============================================================================
# ESTILO VISUAL FORMAL E INSTITUCIONAL (CSS CUSTOMIZADO)
# ==============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Esconde menu padrão superior poluído */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Barra superior institucional */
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

    /* Hero / Capa Institucional */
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
        font-size: 2.1rem;
        font-weight: 700;
        line-height: 1.2;
        margin: 0 0 12px 0;
    }
    .hero-subtitle {
        color: #475569;
        font-size: 1.02rem;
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

    /* Cards de Pilares */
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

    /* Selo de verificado no perfil */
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

    /* Botões principais */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# Barra superior institucional
st.markdown(f"""
<div class="top-bar">
    <span>🩺 <strong>{cfg['nome_marca']}</strong> &nbsp;|&nbsp; {cfg['aviso_topo']}</span>
    <span>📞 Suporte: {cfg['whatsapp_suporte']}</span>
</div>
""", unsafe_allow_html=True)

# Navegação Principal
aba_inicio, aba_familia, aba_cuidador, aba_backend = st.tabs([
    "🏛️ Institucional & Início",
    "👨‍👩‍👧 Área da Família (Contratar)",
    "🤝 Área do Cuidador (Cadastro & Plantão)",
    "⚙️ Back-end & Gestão (Admin)",
])

# ==============================================================================
# ABA 1: CAPA INSTITUCIONAL & INÍCIO
# ==============================================================================
with aba_inicio:
    col_hero_txt, col_hero_img = st.columns([1.25, 1], gap="large")

    with col_hero_txt:
        st.markdown(f"""
        <div class="hero-box">
            <div class="hero-badge">CURADORIA TÉCNICA EM SAÚDE E CUIDADO</div>
            <h1 class="hero-title">{cfg['slogan']}</h1>
            <p class="hero-subtitle">{cfg['subtitulo']}</p>
            <div class="trust-pills">
                <span class="trust-pill">✔ Verificação Documental</span>
                <span class="trust-pill">✔ Triagem Clínica Segura</span>
                <span class="trust-pill">✔ Contrato Digital em PDF</span>
                <span class="trust-pill">✔ Diário de Plantão ao Vivo</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_hero_img:
        capa_path = os.path.join("assets", "capa.jpg")
        if os.path.exists(capa_path):
            st.image(capa_path, use_container_width=True)
        else:
            st.markdown("""
            <div style="background: linear-gradient(135deg, #1B4965 0%, #2C6E91 100%); color: white; border-radius: 16px; padding: 36px 24px; text-align: center; height: 100%;">
                <div style="font-size: 2.6rem; margin-bottom: 10px;">🤝🩺💙</div>
                <h3 style="margin: 0 0 10px 0; color: #FFFFFF;">Cuidado Humanizado e Diverso</h3>
                <p style="font-size: 0.92rem; color: #E2E8F0; margin-bottom: 14px;">
                    Profissionais avaliados individualmente por especialistas da área da saúde e enfermagem.
                </p>
                <div style="background: rgba(255,255,255,0.14); padding: 8px 12px; border-radius: 8px; font-size: 0.8rem;">
                    💡 Dica: Salve sua imagem de capa como <strong>assets/capa.jpg</strong> no GitHub para exibi-la aqui!
                </div>
            </div>
            """, unsafe_allow_html=True)

    # 3 Pilares Formais
    p1, p2, p3 = st.columns(3, gap="medium")
    with p1:
        st.markdown("""
        <div class="pillar-card">
            <h4>1. Triagem Inteligente (CBO 5162-10)</h4>
            <p>Nosso protocolo separa automaticamente demandas de acompanhamento diário de procedimentos invasivos privativos da enfermagem (Lei nº 7.498/1986).</p>
        </div>
        """, unsafe_allow_html=True)
    with p2:
        st.markdown("""
        <div class="pillar-card">
            <h4>2. Curadoria por Especialistas</h4>
            <p>Cada cuidador passa por validação de certificados, antecedentes e análise da nossa equipe técnica antes de ser liberado para atendimento às famílias.</p>
        </div>
        """, unsafe_allow_html=True)
    with p3:
        st.markdown("""
        <div class="pillar-card">
            <h4>3. Transparência e Contrato Formal</h4>
            <p>Emissão imediata de Termo de Intermediação em PDF e registro em tempo real de alimentação, hidratação, higiene e medicação oral prescrita.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    aprovados = listar_cuidadores(status="aprovado")
    plantoes_todos = listar_plantoes()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Cuidadores Verificados", len(aprovados))
    m2.metric("Plantões Registrados", len(plantoes_todos))
    m3.metric("Conformidade Legal", "CBO 5162-10")
    m4.metric("Atendimento Regional", "ABC & Grande SP")

# ==============================================================================
# ABA 2: ÁREA DA FAMÍLIA
# ==============================================================================
with aba_familia:
    st.subheader("Passo 1: Triagem Rápida de Necessidades")
    st.write("Preencha os critérios abaixo para filtrarmos profissionais compatíveis e assegurarmos o escopo correto do atendimento:")

    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            cidade_busca = st.text_input("Cidade do atendimento", value="Diadema")
            tipo_atendimento = st.selectbox(
                "Perfil de quem receberá o cuidado",
                ["Pessoa Idosa", "Acompanhamento Hospitalar", "Pessoa com Deficiência (PcD)", "Criança"],
            )
            turno = st.selectbox("Modalidade / Turno desejado", ["Diurno (12h)", "Noturno (12h)", "Plantão 24h", "Avulso (6h)"])

        with c2:
            st.markdown("**Atividades necessárias na rotina:**")
            rotina_alzheimer = st.checkbox("Apoio especializado para Alzheimer / Demência")
            rotina_mobilidade = st.checkbox("Auxílio para banho, troca e mobilidade reduzida")
            rotina_medicacao_oral = st.checkbox("Administração de medicação via oral já prescrita")
            exige_enfermagem = st.checkbox(
                "⚠️ O paciente necessita de curativos complexos, sondas, aspiração ou medicação injetável/venosa"
            )

    if exige_enfermagem:
        st.error("""🚨 **Alerta de Segurança Clínica (COREN / Lei nº 7.498/1986):**

Procedimentos invasivos, manuseio de sondas, curativos complexos e medicações injetáveis **não podem ser executados por cuidadores** — exigem profissional de Enfermagem sob supervisão de Enfermeiro.

Desmarque a opção clínica acima caso deseje contratar um cuidador exclusivamente para acompanhamento e atividades da vida diária.""")
    else:
        st.divider()
        st.subheader("Passo 2: Profissionais Verificados Disponíveis")
        cuidadores = listar_cuidadores(status="aprovado", cidade=cidade_busca)

        if not cuidadores:
            st.warning(f"Nenhum cuidador aprovado encontrado para '{cidade_busca}'. Limpe o campo de cidade para ver todos os profissionais.")
        else:
            for c in cuidadores:
                with st.container(border=True):
                    col_foto, col_info, col_acao = st.columns([1, 3.2, 1.3])
                    with col_foto:
                        if c.get("foto_bytes"):
                            st.image(c["foto_bytes"], use_container_width=True)
                        else:
                            st.markdown("""
                            <div style="background:#EEF4F8; border-radius:12px; padding:24px 10px; text-align:center; color:#1B4965;">
                                <div style="font-size:2.2rem;">👤</div>
                                <div style="font-size:0.75rem; font-weight:600;">Foto Validada</div>
                            </div>
                            """, unsafe_allow_html=True)
                    with col_info:
                        badge_destaque = '<span class="featured-tag">★ DESTAQUE</span>' if c.get("destaque") else ""
                        st.markdown(
                            f"### {c['nome']} &nbsp;<span class='verified-tag'>🛡️ VERIFICADO</span>{badge_destaque}",
                            unsafe_allow_html=True,
                        )
                        st.write(f"📍 **{c['cidade']} - {c['bairro']}** &nbsp;|&nbsp; ⭐ **{c['nota']:.1f}** &nbsp;|&nbsp; 💼 **{c['experiencia_anos']} anos de experiência**")
                        st.write(f"**Especialidades:** {c['especialidades']}")
                        st.write(f"**Formação validada:** {c['curso_info']}")
                        st.caption(c["bio"])
                    with col_acao:
                        st.metric("Plantão (12h)", f"R$ {c['valor_plantao']:.2f}")
                        if st.button("Contratar & Gerar PDF", key=f"sel_{c['id']}", type="primary", use_container_width=True):
                            st.session_state["cuidador_contrato"] = c

            # Formulário de contratação e geração de PDF
            if "cuidador_contrato" in st.session_state:
                c_sel = st.session_state["cuidador_contrato"]
                st.divider()
                st.subheader(f"📄 Formalização de Plantão — {c_sel['nome']}")
                with st.form("form_contrato_pdf"):
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        fam_nome = st.text_input("Nome completo do(a) Contratante *")
                        fam_cpf = st.text_input("CPF do(a) Contratante *", placeholder="000.000.000-00")
                        fam_tel = st.text_input("WhatsApp do(a) Contratante *", placeholder="(11) 99999-9999")
                    with fc2:
                        pac_nome = st.text_input("Nome do(a) Paciente *", value="Dona Helena")
                        data_ini = st.date_input("Data de início do plantão *", value=date.today())
                        st.info(f"Valor acordado: **R$ {c_sel['valor_plantao']:.2f}** ({turno})")

                    necessidades = []
                    if rotina_alzheimer:
                        necessidades.append("Apoio Alzheimer/Demência")
                    if rotina_mobilidade:
                        necessidades.append("Banho/Higiene/Mobilidade")
                    if rotina_medicacao_oral:
                        necessidades.append("Medicação via oral prescrita")
                    obs_triagem = f"{tipo_atendimento} | " + (", ".join(necessidades) if necessidades else "Acompanhamento diário")

                    gerar_btn = st.form_submit_button("✅ Confirmar Contratação e Emitir Termo PDF", type="primary", use_container_width=True)
                    if gerar_btn:
                        if not fam_nome or not fam_cpf or not pac_nome:
                            st.error("Preencha nome, CPF e nome do paciente para emitir o contrato.")
                        else:
                            pid = registrar_plantao(
                                cuidador_id=c_sel["id"],
                                familia_nome=fam_nome,
                                familia_cpf=fam_cpf,
                                familia_telefone=fam_tel,
                                paciente_nome=pac_nome,
                                turno=turno,
                                data_inicio=data_ini.strftime("%d/%m/%Y"),
                                valor_total=c_sel["valor_plantao"],
                                taxa_percentual=cfg["taxa_percentual"],
                                observacoes_triagem=obs_triagem,
                            )
                            pdf_bytes = gerar_contrato_pdf(
                                plantao_id=pid,
                                familia_nome=fam_nome,
                                familia_cpf=fam_cpf,
                                paciente_nome=pac_nome,
                                cuidador=c_sel,
                                turno=turno,
                                data_inicio=data_ini.strftime("%d/%m/%Y"),
                                valor_total=c_sel["valor_plantao"],
                                observacoes=obs_triagem,
                            )
                            st.session_state["ultimo_pdf"] = pdf_bytes
                            st.session_state["ultimo_pdf_nome"] = f"contrato_cuidabem_{pid:04d}.pdf"
                            st.success("Plantão formalizado com sucesso! Faça o download do documento abaixo.")

                if "ultimo_pdf" in st.session_state:
                    st.download_button(
                        label="⬇️ Baixar Termo de Intermediação (PDF)",
                        data=st.session_state["ultimo_pdf"],
                        file_name=st.session_state["ultimo_pdf_nome"],
                        mime="application/pdf",
                        use_container_width=True,
                    )

        st.divider()
        st.subheader("Passo 3: Diário do Plantão em Tempo Real")
        if cuidadores:
            cuidador_escolhido = st.selectbox(
                "Selecione o profissional em atendimento para acompanhar a rotina:",
                options=cuidadores,
                format_func=lambda x: f"{x['nome']} — {x['cidade']} ({x['bairro']})",
            )
            registros = listar_diario(cuidador_escolhido["id"])
            if not registros:
                st.info("Nenhum registro lançado neste plantão até o momento.")
            else:
                for reg in registros:
                    st.markdown(f"- **[{reg['horario']}] {reg['evento']}** — *Paciente: {reg['paciente_nome']}* | {reg['observacao']}")

# ==============================================================================
# ABA 3: ÁREA DO CUIDADOR
# ==============================================================================
with aba_cuidador:
    col_cad, col_plantao = st.columns(2, gap="large")

    with col_cad:
        st.subheader("Credenciamento Profissional")
        st.write("Envie seus dados e documentos comprobatórios para análise da nossa equipe técnica.")

        with st.form("form_cadastro_cuidador", clear_on_submit=True):
            nome = st.text_input("Nome completo *")
            c_doc1, c_doc2 = st.columns(2)
            with c_doc1:
                cpf = st.text_input("CPF *", placeholder="000.000.000-00")
            with c_doc2:
                telefone = st.text_input("WhatsApp *", placeholder="(11) 99999-9999")

            c_loc1, c_loc2 = st.columns(2)
            with c_loc1:
                cidade = st.text_input("Cidade *", value="Diadema")
            with c_loc2:
                bairro = st.text_input("Bairro *")

            experiencia = st.number_input("Anos de experiência comprovada *", min_value=0, max_value=40, value=2)
            especialidades = st.multiselect(
                "Áreas de atuação *",
                ["Idosos", "Alzheimer / Demência", "Mobilidade Reduzida", "Acompanhamento Hospitalar", "PcD", "Infantil"],
                default=["Idosos"],
            )
            valor = st.number_input("Valor pretendido por plantão 12h (R$) *", min_value=80.0, max_value=600.0, value=175.0, step=5.0)
            curso = st.text_input("Formação e carga horária *", placeholder="Ex: Curso de Cuidador de Idosos - 160h")
            bio = st.text_area("Apresentação profissional *", placeholder="Descreva sua experiência com pacientes e rotina de cuidados...")

            st.markdown("**Documentação Obrigatória para Curadoria:**")
            foto_upload = st.file_uploader("Foto de perfil profissional (JPG ou PNG)", type=["jpg", "jpeg", "png"])
            doc_upload = st.file_uploader("Certificado de curso / RG / Antecedentes (PDF, JPG ou PNG)", type=["pdf", "jpg", "jpeg", "png"])

            enviado = st.form_submit_button("Enviar para Análise da Curadoria", type="primary", use_container_width=True)
            if enviado:
                if not nome or not cpf or not bairro or not curso or not bio:
                    st.error("Preencha todos os campos obrigatórios marcados com *.")
                else:
                    foto

