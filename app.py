import streamlit as st
from datetime import date
from database import (
    init_db,
    listar_cuidadores,
    cadastrar_cuidador,
    atualizar_status_cuidador,
    registrar_plantao,
    listar_diario,
    registrar_evento_diario,
)
from pdf_generator import gerar_contrato_pdf

st.set_page_config(
    page_title="CuidaBem | Cuidado Profissional e Transparente",
    page_icon="🩺",
    layout="wide",
)

# Inicializa o banco SQLite
init_db()

# Cabeçalho principal
st.title("🩺 CuidaBem — Plataforma de Cuidadores Verificados")
st.caption("Curadoria feita por profissionais da área do cuidado e enfermagem • Transparência do início ao fim do plantão")

aba_inicio, aba_familia, aba_cuidador, aba_admin = st.tabs([
    "🏠 Início",
    "👨‍👩‍👧 Sou Família (Buscar & Contratar)",
    "🤝 Sou Cuidador (Cadastro & Plantão)",
    "🛡️ Curadoria Técnica (Admin)",
])

# ==============================================================================
# ABA 1: INÍCIO
# ==============================================================================
with aba_inicio:
    st.subheader("Conectando famílias a cuidadores qualificados com segurança real")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.info("### 1. Triagem Inteligente\nSeparamos demandas de cuidado diário (CBO 5162-10) de procedimentos clínicos de enfermagem antes da contratação.")
    with col2:
        st.success("### 2. Validação Técnica\nTodo cuidador envia foto e certificado/documentos para análise da nossa equipe técnica antes de entrar na vitrine.")
    with col3:
        st.warning("### 3. Contrato PDF & Diário\nGeração imediata de Termo de Intermediação em PDF e acompanhamento do plantão em tempo real.")

    st.divider()
    aprovados = listar_cuidadores(status="aprovado")
    pendentes = listar_cuidadores(status="pendente")
    m1, m2, m3 = st.columns(3)
    m1.metric("Cuidadores Verificados Ativos", len(aprovados))
    m2.metric("Cadastros em Análise Técnica", len(pendentes))
    m3.metric("Protocolo de Segurança", "Ativo (CBO 5162-10)")

# ==============================================================================
# ABA 2: ÁREA DA FAMÍLIA
# ==============================================================================
with aba_familia:
    st.subheader("Passo 1: Triagem Rápida de Necessidades")
    st.write("Responda abaixo para filtrarmos o perfil ideal e garantirmos a segurança do atendimento:")

    c1, c2 = st.columns(2)
    with c1:
        cidade_busca = st.text_input("Cidade do atendimento", value="Diadema")
        tipo_atendimento = st.selectbox(
            "Perfil de quem receberá o cuidado",
            ["Pessoa Idosa", "Acompanhamento Hospitalar", "Pessoa com Deficiência (PcD)", "Criança"],
        )
        turno = st.selectbox("Turno desejado", ["Diurno (12h)", "Noturno (12h)", "Plantão 24h", "Avulso (6h)"])

    with c2:
        st.markdown("**Rotina necessária:**")
        rotina_alzheimer = st.checkbox("Apoio para Alzheimer / Demência")
        rotina_mobilidade = st.checkbox("Auxílio para banho, troca e mobilidade reduzida")
        rotina_medicacao_oral = st.checkbox("Lembrete de medicação via oral já prescrita")
        exige_enfermagem = st.checkbox(
            "⚠️ O paciente precisa de curativos complexos, sondas, aspiração ou medicação injetável/venosa"
        )

    if exige_enfermagem:
        st.error(
            "🚨 **Alerta de Segurança Clínica (COREN / Lei nº 7.498/1986):**\n\n"
            "Procedimentos invasivos, sondas, curativos complexos e medicações injetáveis **não podem ser realizados por cuidadores** — "
            "exigem profissional de Enfermagem sob supervisão de Enfermeiro.\n\n"
            "Desmarque a opção clínica acima se desejar contratar um cuidador apenas para acompanhamento, higiene e rotina diária."
        )
    else:
        st.divider()
        st.subheader("Passo 2: Cuidadores Verificados Disponíveis")
        cuidadores = listar_cuidadores(status="aprovado", cidade=cidade_busca)

        if not cuidadores:
            st.warning(f"Nenhum cuidador aprovado encontrado para '{cidade_busca}'. Tente limpar o filtro de cidade.")
        else:
            for c in cuidadores:
                with st.container(border=True):
                    col_foto, col_info, col_acao = st.columns([1, 3, 1.3])
                    with col_foto:
                        if c.get("foto_bytes"):
                            st.image(c["foto_bytes"], use_container_width=True)
                        else:
                            st.markdown("### 👤")
                            st.caption("Foto validada")
                    with col_info:
                        st.markdown(f"### {c['nome']}  `🛡️ Verificado pela Equipe Técnica`")
                        st.write(f"📍 **{c['cidade']} - {c['bairro']}** | ⭐ **{c['nota']}** | 💼 **{c['experiencia_anos']} anos de experiência**")
                        st.write(f"**Especialidades:** {c['especialidades']}")
                        st.write(f"**Formação validada:** {c['curso_info']}")
                        st.caption(c["bio"])
                    with col_acao:
                        st.metric("Plantão (12h)", f"R$ {c['valor_plantao']:.2f}")
                        if st.button("Selecionar para Contrato", key=f"sel_{c['id']}", use_container_width=True):
                            st.session_state["cuidador_contrato"] = c

            # Formulário de contratação e geração de PDF
            if "cuidador_contrato" in st.session_state:
                c_sel = st.session_state["cuidador_contrato"]
                st.divider()
                st.subheader(f"📄 Gerar Contrato / Comprovante de Plantão — {c_sel['nome']}")
                with st.form("form_contrato_pdf"):
                    fc1, fc2 = st.columns(2)
                    with fc1:
                        fam_nome = st.text_input("Nome completo do(a) Contratante *")
                        fam_cpf = st.text_input("CPF do(a) Contratante *", placeholder="000.000.000-00")
                    with fc2:
                        pac_nome = st.text_input("Nome do(a) Paciente *", value="Dona Helena")
                        data_ini = st.date_input("Data de início do plantão *", value=date.today())

                    necessidades = []
                    if rotina_alzheimer:
                        necessidades.append("Apoio Alzheimer/Demência")
                    if rotina_mobilidade:
                        necessidades.append("Banho/Higiene/Mobilidade")
                    if rotina_medicacao_oral:
                        necessidades.append("Medicação via oral prescrita")
                    obs_triagem = f"{tipo_atendimento} | " + (", ".join(necessidades) if necessidades else "Acompanhamento diário")

                    gerar_btn = st.form_submit_button("✅ Confirmar Plantão e Gerar Termo em PDF", use_container_width=True)
                    if gerar_btn:
                        if not fam_nome or not fam_cpf or not pac_nome:
                            st.error("Preencha nome, CPF e nome do paciente para emitir o documento.")
                        else:
                            pid = registrar_plantao(
                                cuidador_id=c_sel["id"],
                                familia_nome=fam_nome,
                                familia_cpf=fam_cpf,
                                paciente_nome=pac_nome,
                                turno=turno,
                                data_inicio=data_ini.strftime("%d/%m/%Y"),
                                valor_total=c_sel["valor_plantao"],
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
                            st.success("Plantão registrado e Termo de Intermediação gerado com sucesso!")

                if "ultimo_pdf" in st.session_state:
                    st.download_button(
                        label="⬇️ Baixar Termo / Contrato em PDF",
                        data=st.session_state["ultimo_pdf"],
                        file_name=st.session_state["ultimo_pdf_nome"],
                        mime="application/pdf",
                        use_container_width=True,
                    )

        st.divider()
        st.subheader("Passo 3: Diário do Plantão em Tempo Real (Visão da Família)")
        if cuidadores:
            cuidador_escolhido = st.selectbox(
                "Selecione o cuidador em plantão para ver os registros:",
                options=cuidadores,
                format_func=lambda x: f"{x['nome']} ({x['bairro']})",
            )
            registros = listar_diario(cuidador_escolhido["id"])
            if not registros:
                st.info("Nenhum registro lançado neste plantão ainda.")
            else:
                for reg in registros:
                    st.markdown(f"- **[{reg['horario']}] {reg['evento']}** — *Paciente: {reg['paciente_nome']}* | {reg['observacao']}")

# ==============================================================================
# ABA 3: ÁREA DO CUIDADOR
# ==============================================================================
with aba_cuidador:
    col_cad, col_plantao = st.columns(2)

    with col_cad:
        st.subheader("Pré-Cadastro com Envio de Documentos")
        st.write("Envie seus dados, foto de perfil e certificado para validação da nossa equipe técnica.")

        with st.form("form_cadastro_cuidador", clear_on_submit=True):
            nome = st.text_input("Nome completo *")
            cpf = st.text_input("CPF *", placeholder="000.000.000-00")
            c_loc1, c_loc2 = st.columns(2)
            with c_loc1:
                cidade = st.text_input("Cidade *", value="Diadema")
            with c_loc2:
                bairro = st.text_input("Bairro *")

            experiencia = st.number_input("Anos de experiência como cuidador *", min_value=0, max_value=40, value=2)
            especialidades = st.multiselect(
                "Especialidades *",
                ["Idosos", "Alzheimer / Demência", "Mobilidade Reduzida", "Acompanhamento Hospitalar", "PcD", "Infantil"],
                default=["Idosos"],
            )
            valor = st.number_input("Valor pretendido por plantão 12h (R$) *", min_value=80.0, max_value=600.0, value=170.0, step=5.0)
            curso = st.text_input("Curso de formação e carga horária *", placeholder="Ex: Curso de Cuidador de Idosos - 160h")
            bio = st.text_area("Resumo da sua experiência *", placeholder="Conte um pouco sobre sua vivência com pacientes...")

            st.markdown("**Anexos para Verificação Técnica:**")
            foto_upload = st.file_uploader("Foto de perfil (JPG ou PNG)", type=["jpg", "jpeg", "png"])
            doc_upload = st.file_uploader("Certificado do curso ou RG/Antecedentes (PDF, JPG ou PNG)", type=["pdf", "jpg", "jpeg", "png"])

            enviado = st.form_submit_button("Enviar Cadastro e Documentos", use_container_width=True)
            if enviado:
                if not nome or not cpf or not bairro or not curso or not bio:
                    st.error("Preencha todos os campos obrigatórios marcados com *.")
                else:
                    foto_bytes = foto_upload.read() if foto_upload else None
                    doc_bytes = doc_upload.read() if doc_upload else None
                    doc_nome = doc_upload.name if doc_upload else "Não anexado"

                    cadastrar_cuidador(
                        nome=nome,
                        cpf=cpf,
                        cidade=cidade,
                        bairro=bairro,
                        experiencia_anos=int(experiencia),
                        especialidades=", ".join(especialidades),
                        valor_plantao=float(valor),
                        curso_info=curso,
                        bio=bio,
                        foto_bytes=foto_bytes,
                        doc_bytes=doc_bytes,
                        doc_nome=doc_nome,
                    )
                    st.success("Cadastro e documentos enviados! Acesse a aba 'Curadoria Técnica (Admin)' para revisar e aprovar.")

    with col_plantao:
        st.subheader("Checklist Rápido do Plantão Ativo")
        st.write("Registre as atividades para notificar a família em tempo real:")

        cuidadores_ativos = listar_cuidadores(status="aprovado")
        if cuidadores_ativos:
            cuidador_logado = st.selectbox(
                "Seu perfil ativo:",
                options=cuidadores_ativos,
                format_func=lambda x: x["nome"],
                key="select_cuidador_plantao",
            )
            paciente_nome = st.text_input("Nome do paciente", value="Dona Helena")
            evento = st.selectbox(
                "Atividade realizada",
                [
                    "Check-in no Plantão",
                    "Alimentação",
                    "Hidratação (Água/Suco)",
                    "Banho e Higiene",
                    "Medicação Oral Prescrita",
                    "Troca / Conforto",
                    "Observação Geral",
                    "Check-out do Plantão",
                ],
            )
            obs = st.text_input("Observação rápida", placeholder="Ex: Aceitou bem o almoço, sem intercorrências.")

            if st.button("Registrar no Diário da Família", use_container_width=True):
                registrar_evento_diario(cuidador_logado["id"], paciente_nome, evento, obs or "Realizado conforme rotina.")
                st.success("Atividade registrada! Já aparece na aba da Família.")

# ==============================================================================
# ABA 4: PAINEL CURADORIA TÉCNICA (ADMIN)
# ==============================================================================
with aba_admin:
    st.subheader("🛡️ Painel da Equipe Técnica — Validação de Profissionais e Documentos")
    st.write("Confira a foto, os dados e baixe o certificado/documento anexado antes de liberar o perfil na vitrine.")

    pendentes_lista = listar_cuidadores(status="pendente")
    if not pendentes_lista:
        st.info("Nenhum cadastro pendente na fila no momento. Cadastre um novo cuidador na aba 'Sou Cuidador' para testar.")
    else:
        for p in pendentes_lista:
            with st.container(border=True):
                col_f, col_d = st.columns([1, 3])
                with col_f:
                    if p.get("foto_bytes"):
                        st.image(p["foto_bytes"], caption="Foto enviada", use_container_width=True)
                    else:
                        st.info("Sem foto anexada")
                with col_d:
                    st.markdown(f"### {p['nome']} — CPF: {p['cpf']}")
                    st.write(f"📍 **{p['cidade']} ({p['bairro']})** | 💼 **{p['experiencia_anos']} anos** | 💰 **R$ {p['valor_plantao']:.2f}**")
                    st.write(f"**Especialidades:** {p['especialidades']}")
                    st.write(f"**Certificado informado:** {p['curso_info']}")
                    st.write(f"**Biografia:** {p['bio']}")

                    if p.get("doc_bytes"):
                        st.download_button(
                            label=f"📎 Baixar Documento Anexado ({p.get('doc_nome', 'documento')})",
                            data=p["doc_bytes"],
                            file_name=p.get("doc_nome", "documento_cuidador"),
                            key=f"dl_doc_{p['id']}",
                        )
                    else:
                        st.caption("📎 Nenhum arquivo documental anexado neste teste.")

                b1, b2, _ = st.columns([1, 1, 3])
                with b1:
                    if st.button("✅ Aprovar Perfil", key=f"aprovar_{p['id']}", use_container_width=True):
                        atualizar_status_cuidador(p["id"], "aprovado")
                        st.rerun()
                with b2:
                    if st.button("❌ Recusar", key=f"recusar_{p['id']}", use_container_width=True):
                        atualizar_status_cuidador(p["id"], "recusado")
                        st.rerun()
