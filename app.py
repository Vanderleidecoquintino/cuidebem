import os
import pandas as pd
import streamlit as st
from datetime import date
from database import (
    init_db,
    obter_configs,
    salvar_config,
    listar_cuidadores,
    obter_cuidadores_por_ids,
    cadastrar_cuidador,
    atualizar_cuidador_admin,
    excluir_cuidador,
    criar_solicitacao,
    listar_solicitacoes,
    atualizar_alocacao_solicitacao,
    registrar_ponto_facial,
    listar_registros_ponto,
    listar_diario,
    registrar_evento_diario,
)
from pdf_generator import gerar_contrato_agencia_pdf

st.set_page_config(
    page_title="CuidaBem | Gestão Profissional de Cuidadores",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicializa banco de dados e configurações
init_db()
cfg = obter_configs()

# ==============================================================================
# ESTILO VISUAL FORMAL E INSTITUCIONAL
# ==============================================================================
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

# Barra superior institucional
st.markdown(f"""
<div class="top-bar">
    <span>🩺 <strong>{cfg['nome_marca']}</strong> &nbsp;|&nbsp; {cfg['aviso_topo']}</span>
    <span>📞 Atendimento: {cfg['whatsapp_suporte']}</span>
</div>
""", unsafe_allow_html=True)

aba_inicio, aba_familia, aba_cuidador, aba_backend = st.tabs([
    "🏛️ Institucional & Equipe",
    "👨‍👩‍👧 Área da Família (Orçamento & Diário)",
    "🤝 Portal do Cuidador (Check-in Facial & Cadastro)",
    "⚙️ Back-end & Gestão (Admin)",
])

# ==============================================================================
# ABA 1: CAPA INSTITUCIONAL & VITRINE DE PROFISSIONAIS (SEM CONTATO DIRETO)
# ==============================================================================
with aba_inicio:
    col_hero_txt, col_hero_img = st.columns([1.25, 1], gap="large")

    with col_hero_txt:
        st.markdown(f"""
        <div class="hero-box">
            <div class="hero-badge">GESTÃO COMPLETA E CURADORIA TÉCNICA</div>
            <h1 class="hero-title">{cfg['slogan']}</h1>
            <p class="hero-subtitle">{cfg['subtitulo']}</p>
            <div class="trust-pills">
                <span class="trust-pill">✔ Escalas 12h, 24h e Mensal 30 Dias</span>
                <span class="trust-pill">✔ Check-in Facial + GPS</span>
                <span class="trust-pill">✔ Reposição Garantida</span>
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
                <h3 style="margin: 0 0 10px 0; color: #FFFFFF;">Cuidado Humanizado e Gerenciado</h3>
                <p style="font-size: 0.92rem; color: #E2E8F0; margin-bottom: 14px;">
                    A CuidaBem seleciona, escala e acompanha os profissionais para que sua família tenha tranquilidade total.
                </p>
                <div style="background: rgba(255,255,255,0.14); padding: 8px 12px; border-radius: 8px; font-size: 0.8rem;">
                    Salve sua capa em <strong>assets/capa.jpg</strong> no GitHub para exibi-la aqui.
                </div>
            </div>
            """, unsafe_allow_html=True)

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
                        if c.get("foto_bytes"):
                            st.image(c["foto_bytes"], use_container_width=True)
                        else:
                            st.markdown("""
                            <div style="background:#EEF4F8; border-radius:12px; padding:22px 8px; text-align:center; color:#1B4965;">
                                <div style="font-size:2rem;">👤</div>
                                <div style="font-size:0.72rem; font-weight:600;">Validado</div>
                            </div>
                            """, unsafe_allow_html=True)
                    with cf2:
                        badge_dest = '<span class="featured-tag">★ DESTAQUE</span>' if c.get("destaque") else ""
                        st.markdown(f"#### {c['nome']} <span class='verified-tag'>🛡️ VERIFICADO</span>{badge_dest}", unsafe_allow_html=True)
                        st.write(f"📍 **{c['cidade']} - {c['bairro']}** | ⭐ **{c['nota']:.1f}** | 💼 **{c['experiencia_anos']} anos exp.**")
                        st.write(f"**Especialidades:** {c['especialidades']}")
                        st.caption(c["curso_info"])

# ==============================================================================
# ABA 2: ÁREA DA FAMÍLIA (SIMULADOR DE ESCALA + SOLICITAÇÃO + DIÁRIO)
# ==============================================================================
with aba_familia:
    st.subheader("Passo 1: Triagem & Simulador de Escala")
    st.write("Configure a necessidade do seu familiar. Nossa plataforma calcula automaticamente o dimensionamento da equipe e o investimento:")

    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            cidade_busca = st.text_input("Cidade do atendimento *", value="Diadema")
            bairro_busca = st.text_input("Bairro do atendimento *", value="Centro")
            tipo_atendimento = st.selectbox(
                "Perfil de quem receberá o cuidado",
                ["Pessoa Idosa", "Acompanhamento Hospitalar", "Pessoa com Deficiência (PcD)", "Criança"],
            )
            modalidade = st.selectbox(
                "Plano / Modalidade de Cobertura *",
                [
                    "Pacote Mensal Integral 30 dias / 24h (Escala 12x36 - 4 Cuidadores)",
                    "Pacote Mensal Diurno ou Noturno 30 dias / 12h (Escala 12x36 - 2 Cuidadores)",
                    "Pacote Semanal 7 dias / 24h (14 Plantões de 12h - 2 a 4 Cuidadores)",
                    "Plantão Avulso 24h (2 Plantões de 12h - 2 Cuidadores)",
                    "Plantão Avulso 12h (1 Plantão - 1 Cuidador)",
                ],
            )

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

Desmarque a opção clínica acima caso deseje contratar cuidadores exclusivamente para acompanhamento e atividades da vida diária.""")
    else:
        # Cálculo automático de plantões, equipe e valores com taxa da agência
        valor_base_repasse = float(cfg.get("valor_base_plantao_12h", 170))
        taxa_adm_pct = float(cfg.get("taxa_administracao", 25))

        if "30 dias / 24h" in modalidade:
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
        else:
            qtd_plantoes = 1
            qtd_profissionais = 1
            explicacao_escala = "1 plantão de 12h com 1 profissional designado pela coordenação."

        repasse_total = round(qtd_plantoes * valor_base_repasse, 2)
        # Cálculo de margem sobre o preço final (Preço Final = Repasse / (1 - taxa%))
        fator = max(0.1, 1.0 - (taxa_adm_pct / 100.0))
        valor_total_cliente = round(repasse_total / fator, 2)
        taxa_agencia_valor = round(valor_total_cliente - repasse_total, 2)
        valor_unitario_cliente = round(valor_total_cliente / qtd_plantoes, 2)

        st.divider()
        st.subheader("Passo 2: Dimensionamento da Equipe & Orçamento")
        with st.container(border=True):
            oc1, oc2, oc3, oc4 = st.columns(4)
            oc1.metric("Equipe Dimensionada", f"{qtd_profissionais} Cuidador(es)")
            oc2.metric("Total de Plantões (12h)", f"{qtd_plantoes} plantões")
            oc3.metric("Valor por Plantão (12h)", f"R$ {valor_unitario_cliente:.2f}")
            oc4.metric("Investimento Total", f"R$ {valor_total_cliente:.2f}")
            st.info(f"📋 **Como funciona esta escala:** {explicacao_escala}

"
                    f"🛡️ **Incluso na gestão CuidaBem:** Seleção técnica, contrato formal, controle de presença por **biometria facial + GPS**, diário digital e substituição garantida em caso de imprevistos.")

            with st.form("form_solicitar_atendimento"):
                st.markdown("#### Solicitar Atendimento à Coordenação CuidaBem")
                fc1, fc2 = st.columns(2)
                with fc1:
                    fam_nome = st.text_input("Nome completo do(a) Responsável *")
                    fam_cpf = st.text_input("CPF do(a) Responsável *", placeholder="000.000.000-00")
                with fc2:
                    fam_tel = st.text_input("WhatsApp para contato *", placeholder="(11) 99999-9999")
                    pac_nome = st.text_input("Nome do(a) Paciente *", value="Dona Helena")
                    data_ini = st.date_input("Data prevista de início *", value=date.today())

                necessidades = []
                if rotina_alzheimer:
                    necessidades.append("Apoio Alzheimer/Demência")
                if rotina_mobilidade:
                    necessidades.append("Banho/Higiene/Mobilidade")
                if rotina_medicacao_oral:
                    necessidades.append("Medicação via oral prescrita")
                obs_triagem = f"{tipo_atendimento} | " + (", ".join(necessidades) if necessidades else "Acompanhamento diário")

                if st.form_submit_button("✅ Enviar Solicitação para Alocação de Equipe", type="primary", use_container_width=True):
                    if not fam_nome or not fam_cpf or not fam_tel or not pac_nome:
                        st.error("Preencha todos os campos obrigatórios (*).")
                    else:
                        sid = criar_solicitacao(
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
                        )
                        st.success(f"Solicitação **#{sid:04d}** recebida com sucesso! Nossa coordenação já recebeu seu pedido no Back-end para indicar os {qtd_profissionais} cuidadores disponíveis.")

        st.divider()
        st.subheader("Passo 3: Acompanhamento ao Vivo (Diário & Presença na Residência)")
        solicitacoes_ativas = listar_solicitacoes()
        if solicitacoes_ativas:
            sol_sel = st.selectbox(
                "Selecione o atendimento para visualizar o diário e confirmações de chegada:",
                options=solicitacoes_ativas,
                format_func=lambda x: f"Contrato #{x['id']:04d} — Paciente: {x['paciente_nome']} ({x['status_solicitacao']})",
            )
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
# ABA 3: PORTAL DO CUIDADOR (CHECK-IN FACIAL + GPS + DIÁRIO + CADASTRO)
# ==============================================================================
with aba_cuidador:
    sub_ponto, sub_cad_cuid = st.tabs([
        "📸 Check-in / Check-out Facial & Diário (Profissional Escalado)",
        "📝 Trabalhe Conosco (Pré-Cadastro de Cuidador)",
    ])

    with sub_ponto:
        st.subheader("Registro de Presença (Biometria Facial) e Rotina do Plantão")
        st.info("Para segurança do paciente e da família, o início e o encerramento do plantão exigem **foto ao vivo pela câmera** e confirmação de localização na residência.")

        cuidadores_aprov = listar_cuidadores(status="aprovado")
        solicitacoes_todas = listar_solicitacoes()

        if cuidadores_aprov and solicitacoes_todas:
            c_p1, c_p2 = st.columns(2, gap="large")

            with c_p1:
                with st.container(border=True):
                    st.markdown("#### 1. Check-in / Check-out com Câmera ao Vivo")
                    cuidador_atual = st.selectbox(
                        "Selecione seu nome:",
                        options=cuidadores_aprov,
                        format_func=lambda x: f"{x['nome']} (CPF: {x['cpf']})",
                        key="cuid_ponto_sel",
                    )
                    sol_atual = st.selectbox(
                        "Contrato / Paciente atendido:",
                        options=solicitacoes_todas,
                        format_func=lambda x: f"#{x['id']:04d} — {x['paciente_nome']} ({x['bairro_atendimento']})",
                        key="sol_ponto_sel",
                    )
                    tipo_ponto = st.radio(
                        "Tipo de registro:",
                        ["Check-in (Início do Plantão)", "Check-out (Encerramento do Plantão)"],
                        horizontal=True,
                    )
                    gps_info = st.text_input(
                        "Localização / Endereço de referência (GPS):",
                        placeholder="Ex: Rua das Flores, 120 - Centro, Diadema (ou coordenadas GPS)",
                    )
                    obs_ponto = st.text_input("Observação de passagem de plantão:", placeholder="Ex: Paciente calmo, plantão assumido no horário.")

                    selfie_foto = st.camera_input("Tire uma selfie ao vivo no local do atendimento *")

                    if st.button("🔐 Confirmar Presença com Biometria Facial", type="primary", use_container_width=True):
                        if not selfie_foto:
                            st.error("É obrigatório capturar a selfie ao vivo pela câmera para validar o check-in/check-out.")
                        else:
                            registrar_ponto_facial(
                                solicitacao_id=sol_atual["id"],
                                cuidador_id=cuidador_atual["id"],
                                tipo_registro=tipo_ponto,
                                localizacao_gps=gps_info or f"{sol_atual['bairro_atendimento']} - {sol_atual['cidade_atendimento']}",
                                selfie_bytes=selfie_foto.getvalue(),
                                observacao=obs_ponto or "Registro confirmado dentro do horário.",
                            )
                            st.success(f"{tipo_ponto} registrado com biometria facial e enviado para auditoria da coordenação!")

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
                    if st.button("📋 Publicar no Diário do Paciente", type="primary", use_container_width=True):
                        registrar_evento_diario(
                            solicitacao_id=sol_atual["id"],
                            cuidador_id=cuidador_atual["id"],
                            paciente_nome=sol_atual["paciente_nome"],
                            evento=evento,
                            observacao=obs_diario or "Realizado conforme rotina.",
                        )
                        st.success("Atividade registrada no diário da família!")

    with sub_cad_cuid:
        st.subheader("Credenciamento na Base de Cuidadores CuidaBem")
        st.write("Cadastre seu perfil e documentos. Após aprovação da nossa equipe técnica, você ficará disponível para ser escalado nos plantões da agência.")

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
            valor_rep = st.number_input("Expectativa de repasse por plantão 12h (R$) *", min_value=80.0, max_value=500.0, value=float(cfg.get("valor_base_plantao_12h", 170)), step=5.0)
            curso = st.text_input("Formação e carga horária *", placeholder="Ex: Curso de Cuidador de Idosos - 160h")
            bio = st.text_area("Apresentação profissional *", placeholder="Descreva sua experiência com pacientes e disponibilidade de escala (12x36 dia/noite)...")

            st.markdown("**Documentação e Foto Oficial para Biometria:**")
            foto_upload = st.file_uploader("Foto de rosto nítida (servirá de base para seu check-in facial) *", type=["jpg", "jpeg", "png"])
            doc_upload = st.file_uploader("Certificado de curso / RG / Antecedentes (PDF, JPG ou PNG)", type=["pdf", "jpg", "jpeg", "png"])

            aceite_bio = st.checkbox("Concordo com a verificação documental e o uso de selfie ao vivo + localização GPS no início e fim dos plantões para segurança dos pacientes (LGPD).")

            if st.form_submit_button("Enviar Credenciamento para Curadoria", type="primary", use_container_width=True):
                if not nome or not cpf or not bairro or not curso or not bio or not aceite_bio:
                    st.error("Preencha todos os campos obrigatórios (*) e aceite o termo de verificação facial/LGPD.")
                else:
                    foto_bytes = foto_upload.read() if foto_upload else None
                    doc_bytes = doc_upload.read() if doc_upload else None
                    doc_nome = doc_upload.name if doc_upload else "Não anexado"

                    cadastrar_cuidador(
                        nome=nome,
                        cpf=cpf,
                        telefone=telefone,
                        cidade=cidade,
                        bairro=bairro,
                        experiencia_anos=int(experiencia),
                        especialidades=", ".join(especialidades),
                        valor_repasse_plantao=float(valor_rep),
                        curso_info=curso,
                        bio=bio,
                        foto_bytes=foto_bytes,
                        doc_bytes=doc_bytes,
                        doc_nome=doc_nome,
                        aceite_biometria=1,
                    )
                    st.success("Cadastro enviado! Nossa coordenação técnica avaliará seus documentos.")

# ==============================================================================
# ABA 4: BACK-END & GESTÃO DA AGÊNCIA (ADMIN)
# ==============================================================================
with aba_backend:
    st.subheader("⚙️ Back-end & Coordenação Operacional")

    if "admin_autenticado" not in st.session_state:
        st.session_state["admin_autenticado"] = False

    if not st.session_state["admin_autenticado"]:
        with st.container(border=True):
            st.markdown("#### 🔒 Acesso Restrito à Diretoria / Coordenação")
            st.caption("Senha padrão inicial: **admin123**")
            senha_digitada = st.text_input("Senha de acesso:", type="password")
            senha_correta = os.environ.get("ADMIN_PASSWORD", "admin123")
            if st.button("Entrar no Back-end", type="primary"):
                if senha_digitada == senha_correta:
                    st.session_state["admin_autenticado"] = True
                    st.rerun()
                else:
                    st.error("Senha incorreta.")
    else:
        col_top_adm1, col_top_adm2 = st.columns([4, 1])
        with col_top_adm1:
            st.success("Painel Administrativo Ativo — Gestão de Escalas, Alocação, Auditoria Facial e Financeiro.")
        with col_top_adm2:
            if st.button("Sair do Admin", use_container_width=True):
                st.session_state["admin_autenticado"] = False
                st.rerun()

        sub_alocacao, sub_biometria, sub_prof, sub_dash, sub_cms = st.tabs([
            "📅 Pedidos & Alocação de Equipe",
            "📸 Auditoria Check-in Facial",
            "🛡️ Banco de Cuidadores",
            "📊 Financeiro & Relatórios",
            "🎨 Regras & Taxas (CMS)",
        ])

        # --- SUB-ABA 1: PEDIDOS DAS FAMÍLIAS & INDICAÇÃO DE CUIDADORES ---
        with sub_alocacao:
            st.markdown("#### Solicitações de Famílias — Indique os Cuidadores Disponíveis")
            st.write("Selecione os profissionais aprovados para compor a escala de cada cliente e gere o contrato formal:")

            solicitacoes = listar_solicitacoes()
            cuidadores_disponiveis = listar_cuidadores(status="aprovado")
            mapa_cuidadores = {c["id"]: f"{c['nome']} ({c['bairro']} - {c['cidade']} | {c['especialidades']})" for c in cuidadores_disponiveis}

            if not solicitacoes:
                st.info("Nenhuma solicitação recebida ainda.")
            else:
                for sol in solicitacoes:
                    with st.container(border=True):
                        s1, s2 = st.columns([2.2, 1.5])
                        with s1:
                            st.markdown(f"### Solicitação #{sol['id']:04d} — `{sol['status_solicitacao'].upper()}`")
                            st.write(f"**Família:** {sol['familia_nome']} | **CPF:** {sol['familia_cpf']} | **WhatsApp:** {sol['familia_telefone']}")
                            st.write(f"**Paciente:** {sol['paciente_nome']} | **Local:** {sol['cidade_atendimento']} - {sol['bairro_atendimento']}")
                            st.write(f"**Plano:** {sol['modalidade']} (Início: {sol['data_inicio']})")
                            st.write(f"**Dimensionamento:** `{sol['qtd_profissionais']} cuidador(es)` | `{sol['qtd_plantoes']} plantões`")
                            st.write(f"**Financeiro:** Cliente paga **R$ {sol['valor_total_cliente']:.2f}** | Repasse equipe: **R$ {sol['valor_repasse_total']:.2f}** | **Lucro Agência: R$ {sol['taxa_agencia_valor']:.2f}**")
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

                            if st.button("💾 Salvar Alocação & Gerar Contrato PDF", key=f"btn_aloc_{sol['id']}", type="primary", use_container_width=True):
                                atualizar_alocacao_solicitacao(sol["id"], selecionados, novo_st_sol)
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
                                    use_container_width=True,
                                )

        # --- SUB-ABA 2: AUDITORIA DE CHECK-IN / CHECK-OUT FACIAL ---
        with sub_biometria:
            st.markdown("#### 📸 Auditoria de Biometria Facial & Localização GPS")
            st.write("Compare lado a lado a foto oficial do cadastro com a selfie capturada ao vivo na casa do paciente:")

            pontos_lista = listar_registros_ponto()
            if not pontos_lista:
                st.info("Nenhum registro de check-in/check-out facial realizado ainda. Teste na aba 'Portal do Cuidador'.")
            else:
                for pt in pontos_lista:
                    with st.container(border=True):
                        b_col1, b_col2, b_col3 = st.columns([1, 1, 2.5])
                        with b_col1:
                            st.caption("Foto Oficial (Cadastro)")
                            if pt.get("foto_cadastro"):
                                st.image(pt["foto_cadastro"], use_container_width=True)
                            else:
                                st.info("Sem foto base no cadastro")
                        with b_col2:
                            st.caption("Selfie ao Vivo (Plantão)")
                            if pt.get("selfie_bytes"):
                                st.image(pt["selfie_bytes"], use_container_width=True)
                            else:
                                st.warning("Sem selfie")
                        with b_col3:
                            st.markdown(f"#### {pt['tipo_registro']} — {pt.get('cuidador_nome', 'Profissional')}")
                            st.write(f"**Contrato:** #{pt['solicitacao_id']:04d} | **Paciente:** {pt.get('paciente_nome', '-')}")
                            st.write(f"🕒 **Data/Hora:** `{pt['data_hora']}`")
                            st.write(f"📍 **Localização GPS:** `{pt.get('localizacao_gps', '-')}`")
                            st.write(f"📝 **Observação:** {pt.get('observacao', '-')}")

        # --- SUB-ABA 3: BANCO DE CUIDADORES ---
        with sub_prof:
            filtro_st = st.selectbox("Filtrar por status:", ["todos", "pendente", "aprovado", "recusado"])
            lista_prof = listar_cuidadores(status=filtro_st)

            for p in lista_prof:
                with st.container(border=True):
                    c_img, c_dados, c_ctrl = st.columns([1, 2.5, 1.5])
                    with c_img:
                        if p.get("foto_bytes"):
                            st.image(p["foto_bytes"], use_container_width=True)
                        else:
                            st.info("Sem foto")
                    with c_dados:
                        st.markdown(f"#### {p['nome']} (`{p['status'].upper()}`)")
                        st.write(f"**CPF:** {p['cpf']} | **WhatsApp:** {p.get('telefone', '-')}")
                        st.write(f"**Local:** {p['cidade']} - {p['bairro']} | **Exp:** {p['experiencia_anos']} anos")
                        st.write(f"**Formação:** {p['curso_info']}")
                        st.caption(p["bio"])
                        if p.get("doc_bytes"):
                            st.download_button(
                                f"📎 Baixar Documento ({p.get('doc_nome', 'doc')})",
                                data=p["doc_bytes"],
                                file_name=p.get("doc_nome", "documento"),
                                key=f"adm_dl_{p['id']}",
                            )
                    with c_ctrl:
                        novo_st = st.selectbox(
                            "Status",
                            ["pendente", "aprovado", "recusado"],
                            index=["pendente", "aprovado", "recusado"].index(p["status"]),
                            key=f"st_{p['id']}",
                        )
                        novo_val = st.number_input("Repasse Plantão 12h (R$)", value=float(p["valor_repasse_plantao"]), step=5.0, key=f"val_{p['id']}")
                        nova_nota = st.number_input("Nota (1 a 5)", min_value=1.0, max_value=5.0, value=float(p["nota"]), step=0.1, key=f"nt_{p['id']}")
                        novo_dest = st.checkbox("Destacar na vitrine", value=bool(p.get("destaque", 0)), key=f"dst_{p['id']}")

                        b_save, b_del = st.columns(2)
                        with b_save:
                            if st.button("Salvar", key=f"sv_{p['id']}", type="primary", use_container_width=True):
                                atualizar_cuidador_admin(p["id"], novo_st, novo_val, nova_nota, novo_dest)
                                st.rerun()
                        with b_del:
                            if st.button("Excluir", key=f"dl_{p['id']}", use_container_width=True):
                                excluir_cuidador(p["id"])
                                st.rerun()

        # --- SUB-ABA 4: FINANCEIRO & RELATÓRIOS ---
        with sub_dash:
            todos_cuidadores = listar_cuidadores(status="todos")
            todas_sol = listar_solicitacoes()

            aprov_qtd = sum(1 for c in todos_cuidadores if c["status"] == "aprovado")
            pend_qtd = sum(1 for c in todos_cuidadores if c["status"] == "pendente")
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

        # --- SUB-ABA 5: CONFIGURAÇÕES DO SITE & TAXAS (CMS) ---
        with sub_cms:
            st.markdown("#### Configurações de Preço, Taxa da Agência e Textos do Site")
            st.write("Altere taxas e valores sem modificar o front-end:")

            with st.form("form_cms"):
                novo_nome_marca = st.text_input("Nome da Agência", value=cfg["nome_marca"])
                novo_aviso = st.text_input("Faixa de aviso superior", value=cfg["aviso_topo"])
                novo_slogan = st.text_input("Título principal da capa", value=cfg["slogan"])
                novo_subtitulo = st.text_area("Subtítulo da capa", value=cfg["subtitulo"])

                c_cms1, c_cms2, c_cms3 = st.columns(3)
                with c_cms1:
                    novo_whats = st.text_input("WhatsApp Central", value=cfg["whatsapp_suporte"])
                with c_cms2:
                    novo_repasse_base = st.number_input("Repasse Base Plantão 12h (R$)", min_value=80, max_value=500, value=int(float(cfg["valor_base_plantao_12h"])))
                with c_cms3:
                    nova_taxa = st.number_input("Margem / Taxa Administração (%)", min_value=5, max_value=60, value=int(float(cfg["taxa_administracao"])))

                if st.form_submit_button("💾 Salvar Regras e Atualizar Site", type="primary", use_container_width=True):
                    salvar_config("nome_marca", novo_nome_marca)
                    salvar_config("aviso_topo", novo_aviso)
                    salvar_config("slogan", novo_slogan)
                    salvar_config("subtitulo", novo_subtitulo)
                    salvar_config("whatsapp_suporte", novo_whats)
                    salvar_config("valor_base_plantao_12h", novo_repasse_base)
                    salvar_config("taxa_administracao", nova_taxa)
                    st.success("Regras e configurações atualizadas!")
                    st.rerun()
