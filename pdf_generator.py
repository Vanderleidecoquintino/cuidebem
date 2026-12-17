from datetime import datetime
from fpdf import FPDF


def _txt(texto):
    """Converte strings para latin-1 de forma segura para o FPDF."""
    if texto is None:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


class ContratoPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(27, 73, 101)
        self.cell(0, 8, _txt("CuidaBem - Contrato de Intermediacao e Prestacao de Servicos"), align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, _txt("Cuidadores Verificados & Enfermagem Domiciliar"), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(4)
        self.set_draw_color(27, 73, 101)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        agora = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(0, 10, _txt(f"Gerado por CuidaBem em {agora} | Pagina {self.page_no()}"), align="C")


def gerar_contrato_agencia_pdf(solicitacao, cuidadores_escalados):
    pdf = ContratoPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Dados da Solicitação / Família
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(27, 73, 101)
    pdf.cell(0, 7, _txt("1. DADOS DA CONTRATANTE (FAMILIA) E DO PACIENTE"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)

    sid = solicitacao.get("id", "-")
    pdf.multi_cell(0, 6, _txt(
        f"Protocolo: #{sid}\n"
        f"Contratante: {solicitacao.get('familia_nome', '-')} | CPF: {solicitacao.get('familia_cpf', '-')}\n"
        f"Telefone/WhatsApp: {solicitacao.get('familia_telefone', '-')}\n"
        f"Paciente: {solicitacao.get('paciente_nome', '-')}\n"
        f"Local de Atendimento: {solicitacao.get('bairro_atendimento', '-')}, {solicitacao.get('cidade_atendimento', '-')}\n"
        f"Modalidade: {solicitacao.get('modalidade', '-')} | Inicio: {solicitacao.get('data_inicio', '-')}\n"
        f"Quantidade de Plantoes: {solicitacao.get('qtd_plantoes', 1)} | Profissionais Escalados: {solicitacao.get('qtd_profissionais', 1)}"
    ))
    pdf.ln(3)

    # Observações de Triagem
    obs = solicitacao.get("observacoes_triagem")
    if obs:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, _txt("Observacoes da Triagem:"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, _txt(obs))
        pdf.ln(3)

    # Profissionais Alocados (com Categoria e COREN)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(27, 73, 101)
    pdf.cell(0, 7, _txt("2. PROFISSIONAIS ESCALADOS"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)

    if not cuidadores_escalados:
        pdf.cell(0, 6, _txt("Nenhum profissional alocado ate o momento."), new_x="LMARGIN", new_y="NEXT")
    else:
        for idx, c in enumerate(cuidadores_escalados, start=1):
            categoria = c.get("categoria_profissional") or "Cuidador (CBO 5162-10)"
            coren = (c.get("coren_numero") or "").strip()
            coren_txt = f" | COREN: {coren}" if coren else ""
            pdf.multi_cell(0, 6, _txt(
                f"{idx}. {c.get('nome', '-')} | CPF: {c.get('cpf', '-')}\n"
                f"   Categoria: {categoria}{coren_txt}\n"
                f"   Contato: {c.get('telefone', '-')} | Formacao: {c.get('curso_info', '-')}"
            ))
            pdf.ln(2)

    pdf.ln(2)

    # Valores
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(27, 73, 101)
    pdf.cell(0, 7, _txt("3. CONDICOES FINANCEIRAS"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)

    repasse = float(solicitacao.get("valor_repasse_total") or 0)
    taxa = float(solicitacao.get("taxa_agencia_valor") or 0)
    total = float(solicitacao.get("valor_total_cliente") or 0)

    pdf.multi_cell(0, 6, _txt(
        f"Valor total de repasse aos profissionais: R$ {repasse:,.2f}\n"
        f"Taxa de intermediacao e gestao CuidaBem: R$ {taxa:,.2f}\n"
        f"VALOR TOTAL DO CONTRATO: R$ {total:,.2f}"
    ))
    pdf.ln(4)

    # Cláusulas Básicas
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(27, 73, 101)
    pdf.cell(0, 7, _txt("4. DISPOSICOES GERAIS"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(50, 50, 50)
    pdf.multi_cell(0, 5, _txt(
        "4.1. A CuidaBem atua como plataforma de intermediacao, selecao, escala e acompanhamento "
        "operacional (check-in/check-out facial, GPS e diario de plantao), nao estabelecendo vinculo "
        "empregaticio direto com as partes.\n"
        "4.2. Os profissionais categorizados como Cuidador (CBO 5162-10) atuam exclusivamente em "
        "cuidados de apoio, higiene, alimentacao, mobilidade e acompanhamento, sendo procedimentos "
        "tecnicos invasivos restritos a profissionais de Enfermagem com registro ativo no COREN.\n"
        "4.3. Eventuais cancelamentos ou alteracoes de escala devem ser comunicados com antecedencia "
        "minima de 12 horas pelo canal oficial de atendimento."
    ))
    pdf.ln(12)

    # Assinaturas
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(90, 6, _txt("____________________________________"), align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, _txt("____________________________________"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(90, 6, _txt("Contratante (Familia)"), align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, _txt("CuidaBem - Intermediacao"), align="C", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())

