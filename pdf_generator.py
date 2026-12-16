from fpdf import FPDF
from datetime import datetime

def _limpar_texto(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")

def gerar_contrato_pdf(plantao_id, familia_nome, familia_cpf, paciente_nome, cuidador, turno, data_inicio, valor_total, observacoes):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Cabeçalho Institucional
    pdf.set_fill_color(27, 73, 101)
    pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_y(7)
    pdf.cell(0, 7, _limpar_texto("CUIDABEM - TERMO DE INTERMEDIAÇÃO DE CUIDADO"), ln=True, align="C")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(0, 6, _limpar_texto(f"Documento Oficial Nº #{plantao_id:04d} | Emitido em {datetime.now().strftime('%d/%m/%Y às %H:%M')}"), ln=True, align="C")

    pdf.set_text_color(30, 41, 59)
    pdf.set_y(35)

    # Bloco 1: Partes
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _limpar_texto("1. IDENTIFICAÇÃO DAS PARTES"), ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _limpar_texto(
        f"CONTRATANTE (Família): {familia_nome} | CPF: {familia_cpf}
"
        f"PESSOA ASSISTIDA (Paciente): {paciente_nome}
"
        f"PROFISSIONAL CUIDADOR(A): {cuidador['nome']} | CPF: {cuidador['cpf']}
"
        f"FORMAÇÃO VALIDADA: {cuidador['curso_info']} ({cuidador['cidade']} - {cuidador['bairro']})"
    ))
    pdf.ln(4)

    # Bloco 2: Detalhes do Plantão
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _limpar_texto("2. DETALHES DO PLANTÃO CONTRATADO"), ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _limpar_texto(
        f"Data de Início: {data_inicio}
"
        f"Modalidade / Turno: {turno}
"
        f"Valor Acordado do Plantão: R$ {valor_total:.2f}
"
        f"Necessidades informadas na triagem: {observacoes or 'Acompanhamento geral de rotina diária.'}"
    ))
    pdf.ln(4)

    # Bloco 3: Escopo Legal
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _limpar_texto("3. ESCOPO DE ATUAÇÃO E SEGURANÇA CLÍNICA (CBO 5162-10)"), ln=True)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5.5, _limpar_texto(
        "3.1. O presente atendimento refere-se exclusivamente às atividades de cuidador (CBO 5162-10): "
        "companhia, auxílio na alimentação, hidratação, higiene pessoal, mobilidade, conforto e administração "
        "de medicamentos exclusivamente por via oral previamente prescritos por médico.
"
        "3.2. Em conformidade com a Lei nº 7.498/1986, é expressamente vedada ao cuidador a realização de "
        "procedimentos privativos da Enfermagem, tais como curativos complexos, manuseio de sondas, aspiração "
        "invasiva ou aplicação de medicações injetáveis/intravenosas.
"
        "3.3. A plataforma CuidaBem atua como intermediadora digital e curadora documental, sem vínculo "
        "empregatício entre a plataforma e o profissional autônomo."
    ))
    pdf.ln(14)

    # Assinaturas
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(90, 6, "________________________________________", align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "________________________________________", ln=True, align="C")
    pdf.cell(90, 6, _limpar_texto(f"Contratante: {familia_nome}"), align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, _limpar_texto(f"Cuidador(a): {cuidador['nome']}"), ln=True, align="C")

    return bytes(pdf.output())
