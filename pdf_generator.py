from datetime import datetime
from fpdf import FPDF


def _limpar_texto(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def gerar_contrato_agencia_pdf(solicitacao, cuidadores_escalados):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_fill_color(27, 73, 101)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_y(7)
    pdf.cell(
        0,
        7,
        _limpar_texto("CUIDABEM - CONTRATO DE GESTÃO E INTERMEDIAÇÃO DE CUIDADO"),
        ln=True,
        align="C",
    )
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(
        0,
        6,
        _limpar_texto(
            f"Contrato Nº #{solicitacao['id']:04d} | Emitido em"
            f" {datetime.now().strftime('%d/%m/%Y às %H:%M')}"
        ),
        ln=True,
        align="C",
    )

    pdf.set_text_color(30, 41, 59)
    pdf.set_y(35)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _limpar_texto("1. IDENTIFICAÇÃO DAS PARTES"), ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        6,
        _limpar_texto(f"""CONTRATADA / GESTORA: CuidaBem Curadoria e Gestão de Cuidadores
CONTRATANTE (Família): {solicitacao['familia_nome']} | CPF: {solicitacao['familia_cpf']} | Tel: {solicitacao['familia_telefone']}
PESSOA ASSISTIDA (Paciente): {solicitacao['paciente_nome']}
LOCAL DO ATENDIMENTO: {solicitacao['cidade_atendimento']} - {solicitacao['bairro_atendimento']}"""),
    )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _limpar_texto("2. MODALIDADE, ESCALA E INVESTIMENTO"), ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        6,
        _limpar_texto(f"""Modalidade Contratada: {solicitacao['modalidade']}
Data de Início: {solicitacao['data_inicio']} | Total de Plantões (12h): {solicitacao['qtd_plantoes']} plantões
Equipe Dimensionada: {solicitacao['qtd_profissionais']} profissional(is) em revezamento seguro (escala 12x36)
Investimento Total do Pacote: R$ {solicitacao['valor_total_cliente']:.2f} (inclui curadoria, gestão de escala e garantia de cobertura)
Necessidades da Triagem: {solicitacao['observacoes_triagem'] or 'Acompanhamento geral de rotina diária.'}"""),
    )
    pdf.ln(4)

    tem_enfermagem = False
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(
        0,
        8,
        _limpar_texto("3. EQUIPE DE PROFISSIONAIS DESIGNADOS PELA CUIDABEM"),
        ln=True,
    )
    pdf.set_font("Helvetica", "", 9.5)
    if cuidadores_escalados:
        for idx, c in enumerate(cuidadores_escalados, start=1):
            categoria = (c.get("categoria_profissional") or "Cuidador (CBO 5162-10)").strip()
            coren = (c.get("coren_numero") or "").strip()
            if "enferm" in categoria.lower() or coren:
                tem_enfermagem = True
            doc_reg = f" | COREN: {coren}" if coren else ""
            linha = (
                f"Profissional {idx}: {c['nome']} | CPF: {c['cpf']} | Categoria:"
                f" {categoria}{doc_reg} | Formação: {c['curso_info']}"
            )
            pdf.multi_cell(0, 6, _limpar_texto(linha))
            pdf.ln(1)
    else:
        pdf.multi_cell(
            0,
            5.5,
            _limpar_texto(
                "Equipe em fase final de alocação pela diretoria técnica da CuidaBem."
            ),
        )
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    if tem_enfermagem:
        pdf.cell(
            0,
            8,
            _limpar_texto("4. ESCOPO DE ATUAÇÃO E SEGURANÇA CLÍNICA (LEI Nº 7.498/1986)"),
            ln=True,
        )
        pdf.set_font("Helvetica", "", 9.5)
        texto_escopo = """4.1. A equipe designada inclui profissional de Enfermagem regularmente inscrito no COREN, habilitado a executar procedimentos técnicos prescritos (como cuidados com GTT, SNE, BiPAP, traqueostomia, ostomias, curativos e medicações), respeitando os limites da Lei nº 7.498/1986.
4.2. Os profissionais na categoria Cuidador (CBO 5162-10) limitam-se a companhia, auxílio na alimentação, hidratação, higiene pessoal, mobilidade, conforto e administração de medicações por via oral previamente prescritas por médico.
4.3. Todos os profissionais designados realizam validação de presença no início e término de cada plantão por meio de registro fotográfico ao vivo e geolocalização para segurança da família."""
    else:
        pdf.cell(
            0,
            8,
            _limpar_texto("4. ESCOPO DE ATUAÇÃO E SEGURANÇA CLÍNICA (CBO 5162-10)"),
            ln=True,
        )
        pdf.set_font("Helvetica", "", 9.5)
        texto_escopo = """4.1. O atendimento contratado abrange exclusivamente atividades de cuidador (CBO 5162-10): companhia, auxílio na alimentação, hidratação, higiene pessoal, mobilidade, conforto e administração de medicamentos exclusivamente por via oral previamente prescritos por médico.
4.2. Em conformidade com a Lei nº 7.498/1986, é expressamente vedada ao cuidador a realização de procedimentos privativos da Enfermagem (curativos complexos, sondas, aspiração invasiva ou medicações injetáveis).
4.3. Todos os profissionais designados realizam validação de presença no início e término de cada plantão por meio de registro fotográfico ao vivo e geolocalização para segurança da família."""
    pdf.multi_cell(0, 5.5, _limpar_texto(texto_escopo))
    pdf.ln(12)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(90, 6, "________________________________________", align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "________________________________________", ln=True, align="C")
    pdf.cell(90, 6, _limpar_texto(f"Contratante: {solicitacao['familia_nome']}"), align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, _limpar_texto("Diretoria Técnica — CuidaBem"), ln=True, align="C")

    return bytes(pdf.output())
