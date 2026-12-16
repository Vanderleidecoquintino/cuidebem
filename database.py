import sqlite3
from datetime import datetime

DB_NAME = "cuidabem.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Tabela de Configurações do Site (CMS / Regras de Negócio)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS site_config (
            chave TEXT PRIMARY KEY,
            valor TEXT NOT NULL
        )
    """)

    # Tabela de Cuidadores
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cuidadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT NOT NULL,
            telefone TEXT DEFAULT '(11) 99999-0000',
            cidade TEXT NOT NULL,
            bairro TEXT NOT NULL,
            experiencia_anos INTEGER NOT NULL,
            especialidades TEXT NOT NULL,
            valor_repasse_plantao REAL NOT NULL,
            curso_info TEXT NOT NULL,
            bio TEXT NOT NULL,
            foto_bytes BLOB,
            doc_bytes BLOB,
            doc_nome TEXT,
            aceite_biometria INTEGER DEFAULT 1,
            status TEXT DEFAULT 'pendente',
            nota REAL DEFAULT 5.0,
            destaque INTEGER DEFAULT 0
        )
    """)

    # Tabela de Solicitações / Contratos da Agência
    cur.execute("""
        CREATE TABLE IF NOT EXISTS solicitacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            familia_nome TEXT NOT NULL,
            familia_cpf TEXT NOT NULL,
            familia_telefone TEXT NOT NULL,
            cidade_atendimento TEXT NOT NULL,
            bairro_atendimento TEXT NOT NULL,
            paciente_nome TEXT NOT NULL,
            modalidade TEXT NOT NULL,
            qtd_plantoes INTEGER NOT NULL,
            qtd_profissionais INTEGER NOT NULL,
            data_inicio TEXT NOT NULL,
            valor_repasse_total REAL NOT NULL,
            taxa_agencia_valor REAL NOT NULL,
            valor_total_cliente REAL NOT NULL,
            cuidadores_alocados TEXT DEFAULT '',
            status_solicitacao TEXT DEFAULT 'Aguardando Alocação',
            observacoes_triagem TEXT,
            criado_em TEXT NOT NULL
        )
    """)

    # Tabela de Auditoria de Check-in e Check-out (Selfie ao Vivo + GPS)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS registros_ponto (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            solicitacao_id INTEGER NOT NULL,
            cuidador_id INTEGER NOT NULL,
            tipo_registro TEXT NOT NULL,
            data_hora TEXT NOT NULL,
            localizacao_gps TEXT,
            selfie_bytes BLOB,
            observacao TEXT
        )
    """)

    # Tabela de Registros do Diário de Plantão
    cur.execute("""
        CREATE TABLE IF NOT EXISTS diario_plantao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            solicitacao_id INTEGER NOT NULL,
            cuidador_id INTEGER NOT NULL,
            paciente_nome TEXT NOT NULL,
            evento TEXT NOT NULL,
            observacao TEXT,
            horario TEXT NOT NULL
        )
    """)

    # Configurações padrão do CMS
    configs_padrao = {
        "nome_marca": "CuidaBem",
        "slogan": "Cuidadores Verificados com Gestão Profissional",
        "subtitulo": "Curadoria feita por especialistas da área da saúde e enfermagem. Cuidamos da seleção, escala completa e acompanhamento em tempo real do seu familiar.",
        "taxa_administracao": "25",
        "valor_base_plantao_12h": "170",
        "whatsapp_suporte": "(11) 99999-9999",
        "aviso_topo": "Agência de Cuidado Gerenciado • Conformidade CBO 5162-10",
    }
    for k, v in configs_padrao.items():
        cur.execute("INSERT OR IGNORE INTO site_config (chave, valor) VALUES (?, ?)", (k, v))

    # Insere dados iniciais se o banco estiver vazio
    cur.execute("SELECT COUNT(*) as total FROM cuidadores")
    if cur.fetchone()["total"] == 0:
        iniciais = [
            (
                "Mariana Silva",
                "123.456.789-00",
                "(11) 98888-1111",
                "Diadema",
                "Centro",
                6,
                "Idosos, Alzheimer, Mobilidade Reduzida",
                170.00,
                "Curso de Cuidador de Idosos (160h) + Primeiros Socorros",
                "Cuidadora paciente e atenciosa, com experiência comprovada em rotina diária, higiene, alimentação e estímulo cognitivo.",
                None,
                None,
                "certificado_mariana.pdf",
                1,
                "aprovado",
                4.9,
                1,
            ),
            (
                "Carlos Eduardo Santos",
                "987.654.321-11",
                "(11) 97777-2222",
                "Diadema",
                "Eldorado",
                4,
                "Idosos, Acompanhamento Hospitalar, PcD",
                170.00,
                "Formação de Cuidador (120h) + Mobilidade Segura",
                "Foco em transferências seguras, prevenção de quedas e acompanhamento humanizado em consultas e internações.",
                None,
                None,
                "certificado_carlos.pdf",
                1,
                "aprovado",
                4.8,
                1,
            ),
            (
                "Fernanda Oliveira",
                "456.789.123-22",
                "(11) 96666-3333",
                "Diadema",
                "Serraria",
                8,
                "Idosos, Alzheimer, Pós-Operatório Leve",
                180.00,
                "Formação Completa de Cuidador (200h) + Cuidados Paliativos",
                "Dedicação integral ao bem-estar e dignidade da pessoa idosa, com excelente comunicação e pontualidade.",
                None,
                None,
                "certificado_fernanda.pdf",
                1,
                "aprovado",
                5.0,
                0,
            ),
            (
                "Roberto Almeida",
                "321.654.987-33",
                "(11) 95555-4444",
                "São Bernardo do Campo",
                "Rudge Ramos",
                5,
                "Idosos, Mobilidade Reduzida, Plantão Noturno",
                170.00,
                "Curso de Cuidador de Idosos (160h) + Prevenção de Quedas",
                "Experiência sólida em plantões noturnos, auxílio na locomoção e monitoramento de rotina prescrita.",
                None,
                None,
                "certificado_roberto.pdf",
                1,
                "aprovado",
                4.9,
                0,
            ),
        ]
        cur.executemany("""
            INSERT INTO cuidadores 
            (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_repasse_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome, aceite_biometria, status, nota, destaque)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, iniciais)

        # Solicitação exemplo já alocada para demonstrar no Diário e Check-in
        cur.execute("""
            INSERT INTO solicitacoes
            (familia_nome, familia_cpf, familia_telefone, cidade_atendimento, bairro_atendimento, paciente_nome, modalidade, qtd_plantoes, qtd_profissionais, data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente, cuidadores_alocados, status_solicitacao, observacoes_triagem, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Família Andrade (Exemplo)",
            "111.222.333-44",
            "(11) 99123-4567",
            "Diadema",
            "Centro",
            "Dona Helena",
            "Pacote Mensal Integral 30 dias / 24h (Escala 12x36 - 4 Cuidadores)",
            60,
            4,
            "01/12/2026",
            10200.00,
            3400.00,
            13600.00,
            "1,2,3,4",
            "Em Atendimento",
            "Pessoa Idosa | Apoio Alzheimer/Demência, Medicação via oral prescrita",
            "01/12/2026 08:00",
        ))

        eventos_iniciais = [
            (1, 1, "Dona Helena", "Check-in no Plantão", "Chegada pontual e conferência da rotina.", "07:00"),
            (1, 1, "Dona Helena", "Alimentação", "Café da manhã completo (boa aceitação).", "08:15"),
            (1, 1, "Dona Helena", "Medicação Oral Prescrita", "Administrada conforme receita da família.", "09:00"),
        ]
        cur.executemany("""
            INSERT INTO diario_plantao (solicitacao_id, cuidador_id, paciente_nome, evento, observacao, horario)
            VALUES (?, ?, ?, ?, ?, ?)
        """, eventos_iniciais)

    conn.commit()
    conn.close()

# --- FUNÇÕES DE CMS / CONFIGURAÇÃO DO SITE ---
def obter_configs():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT chave, valor FROM site_config")
    dados = {row["chave"]: row["valor"] for row in cur.fetchall()}
    conn.close()
    return dados

def salvar_config(chave, valor):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO site_config (chave, valor) VALUES (?, ?)", (chave, str(valor)))
    conn.commit()
    conn.close()

# --- FUNÇÕES DE CUIDADORES ---
def listar_cuidadores(status=None, cidade=None):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM cuidadores WHERE 1=1"
    params = []

    if status and status != "todos":
        query += " AND status = ?"
        params.append(status)
    if cidade:
        query += " AND LOWER(cidade) LIKE ?"
        params.append(f"%{cidade.strip().lower()}%")

    query += " ORDER BY destaque DESC, id DESC"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def obter_cuidadores_por_ids(ids_str):
    if not ids_str:
        return []
    ids = [int(x.strip()) for x in ids_str.split(",") if x.strip().isdigit()]
    if not ids:
        return []
    conn = get_connection()
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in ids)
    cur.execute(f"SELECT * FROM cuidadores WHERE id IN ({placeholders})", ids)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def cadastrar_cuidador(nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_repasse_plantao, curso_info, bio, foto_bytes=None, doc_bytes=None, doc_nome=None, aceite_biometria=1):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO cuidadores 
        (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_repasse_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome, aceite_biometria, status, nota, destaque)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pendente', 5.0, 0)
    """, (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_repasse_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome, int(aceite_biometria)))
    conn.commit()
    conn.close()

def atualizar_cuidador_admin(cuidador_id, status, valor_repasse, nota, destaque):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE cuidadores 
        SET status = ?, valor_repasse_plantao = ?, nota = ?, destaque = ?
        WHERE id = ?
    """, (status, valor_repasse, nota, int(destaque), cuidador_id))
    conn.commit()
    conn.close()

def excluir_cuidador(cuidador_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM cuidadores WHERE id = ?", (cuidador_id,))
    conn.commit()
    conn.close()

# --- FUNÇÕES DE SOLICITAÇÕES & ALOCAÇÃO DE ESCALA ---
def criar_solicitacao(familia_nome, familia_cpf, familia_telefone, cidade_atendimento, bairro_atendimento, paciente_nome, modalidade, qtd_plantoes, qtd_profissionais, data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente, observacoes_triagem):
    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    cur.execute("""
        INSERT INTO solicitacoes
        (familia_nome, familia_cpf, familia_telefone, cidade_atendimento, bairro_atendimento, paciente_nome, modalidade, qtd_plantoes, qtd_profissionais, data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente, cuidadores_alocados, status_solicitacao, observacoes_triagem, criado_em)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', 'Aguardando Alocação', ?, ?)
    """, (familia_nome, familia_cpf, familia_telefone, cidade_atendimento, bairro_atendimento, paciente_nome, modalidade, qtd_plantoes, qtd_profissionais, data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente, observacoes_triagem, agora))
    sol_id = cur.lastrowid
    conn.commit()
    conn.close()
    return sol_id

def listar_solicitacoes():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM solicitacoes ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def atualizar_alocacao_solicitacao(solicitacao_id, ids_cuidadores_lista, novo_status):
    conn = get_connection()
    cur = conn.cursor()
    ids_str = ",".join(str(i) for i in ids_cuidadores_lista)
    cur.execute("""
        UPDATE solicitacoes 
        SET cuidadores_alocados = ?, status_solicitacao = ?
        WHERE id = ?
    """, (ids_str, novo_status, solicitacao_id))
    conn.commit()
    conn.close()

# --- FUNÇÕES DE CHECK-IN / CHECK-OUT COM BIOMETRIA FACIAL + GPS ---
def registrar_ponto_facial(solicitacao_id, cuidador_id, tipo_registro, localizacao_gps, selfie_bytes, observacao):
    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")
    cur.execute("""
        INSERT INTO registros_ponto (solicitacao_id, cuidador_id, tipo_registro, data_hora, localizacao_gps, selfie_bytes, observacao)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (solicitacao_id, cuidador_id, tipo_registro, agora, localizacao_gps, selfie_bytes, observacao))
    conn.commit()
    conn.close()

def listar_registros_ponto(solicitacao_id=None):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT rp.*, c.nome as cuidador_nome, c.foto_bytes as foto_cadastro, s.paciente_nome, s.familia_nome
        FROM registros_ponto rp
        LEFT JOIN cuidadores c ON rp.cuidador_id = c.id
        LEFT JOIN solicitacoes s ON rp.solicitacao_id = s.id
    """
    params = []
    if solicitacao_id:
        query += " WHERE rp.solicitacao_id = ?"
        params.append(solicitacao_id)
    query += " ORDER BY rp.id DESC"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

# --- FUNÇÕES DO DIÁRIO ---
def listar_diario(solicitacao_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT d.*, c.nome as cuidador_nome 
        FROM diario_plantao d
        LEFT JOIN cuidadores c ON d.cuidador_id = c.id
        WHERE d.solicitacao_id = ? 
        ORDER BY d.id DESC
    """, (solicitacao_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def registrar_evento_diario(solicitacao_id, cuidador_id, paciente_nome, evento, observacao):
    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now().strftime("%d/%m %H:%M")
    cur.execute("""
        INSERT INTO diario_plantao (solicitacao_id, cuidador_id, paciente_nome, evento, observacao, horario)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (solicitacao_id, cuidador_id, paciente_nome, evento, observacao, agora))
    conn.commit()
    conn.close()
