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

    # Tabela de Configurações do Site (CMS / Back-end)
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
            valor_plantao REAL NOT NULL,
            curso_info TEXT NOT NULL,
            bio TEXT NOT NULL,
            foto_bytes BLOB,
            doc_bytes BLOB,
            doc_nome TEXT,
            status TEXT DEFAULT 'pendente',
            nota REAL DEFAULT 5.0,
            destaque INTEGER DEFAULT 0
        )
    """)

    # Tabela de Solicitações / Plantões Contratados
    cur.execute("""
        CREATE TABLE IF NOT EXISTS plantoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cuidador_id INTEGER NOT NULL,
            familia_nome TEXT NOT NULL,
            familia_cpf TEXT NOT NULL,
            familia_telefone TEXT DEFAULT '',
            paciente_nome TEXT NOT NULL,
            turno TEXT NOT NULL,
            data_inicio TEXT NOT NULL,
            valor_total REAL NOT NULL,
            taxa_plataforma REAL DEFAULT 0.0,
            status_plantao TEXT DEFAULT 'Confirmado',
            observacoes_triagem TEXT,
            criado_em TEXT NOT NULL
        )
    """)

    # Tabela de Registros do Diário de Plantão
    cur.execute("""
        CREATE TABLE IF NOT EXISTS diario_plantao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
        "slogan": "Encontre Cuidadores Verificados com Segurança",
        "subtitulo": "Curadoria técnica feita por profissionais da área do cuidado e enfermagem. Acompanhe a rotina e o plantão do seu familiar em tempo real.",
        "taxa_percentual": "15",
        "whatsapp_suporte": "(11) 99999-9999",
        "aviso_topo": "Atendimento com curadoria técnica especializada • Conformidade CBO 5162-10",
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
                180.00,
                "Curso de Cuidador de Idosos (160h) + Primeiros Socorros",
                "Cuidadora paciente e atenciosa, com experiência comprovada em rotina diária, higiene, alimentação e estímulo cognitivo.",
                None,
                None,
                "certificado_mariana.pdf",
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
                165.00,
                "Formação de Cuidador (120h) + Mobilidade Segura",
                "Foco em transferências seguras, prevenção de quedas e acompanhamento humanizado em consultas e internações.",
                None,
                None,
                "certificado_carlos.pdf",
                "aprovado",
                4.8,
                1,
            ),
            (
                "Fernanda Oliveira",
                "456.789.123-22",
                "(11) 96666-3333",
                "São Bernardo do Campo",
                "Rudge Ramos",
                8,
                "Idosos, Alzheimer, Pós-Operatório Leve",
                200.00,
                "Formação Completa de Cuidador (200h) + Cuidados Paliativos",
                "Dedicação integral ao bem-estar e dignidade da pessoa idosa, com excelente comunicação com familiares.",
                None,
                None,
                "certificado_fernanda.pdf",
                "aprovado",
                5.0,
                0,
            ),
        ]
        cur.executemany("""
            INSERT INTO cuidadores 
            (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome, status, nota, destaque)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, iniciais)

        eventos_iniciais = [
            (1, "Dona Helena", "Check-in no Plantão", "Chegada pontual e conferência da rotina.", "07:00"),
            (1, "Dona Helena", "Alimentação", "Café da manhã completo (boa aceitação).", "08:15"),
            (1, "Dona Helena", "Medicação Oral Prescrita", "Administrada conforme receita da família.", "09:00"),
        ]
        cur.executemany("""
            INSERT INTO diario_plantao (cuidador_id, paciente_nome, evento, observacao, horario)
            VALUES (?, ?, ?, ?, ?)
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

def cadastrar_cuidador(nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_plantao, curso_info, bio, foto_bytes=None, doc_bytes=None, doc_nome=None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO cuidadores 
        (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome, status, nota, destaque)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pendente', 5.0, 0)
    """, (nome, cpf, telefone, cidade, bairro, experiencia_anos, especialidades, valor_plantao, curso_info, bio, foto_bytes, doc_bytes, doc_nome))
    conn.commit()
    conn.close()

def atualizar_cuidador_admin(cuidador_id, status, valor_plantao, nota, destaque):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE cuidadores 
        SET status = ?, valor_plantao = ?, nota = ?, destaque = ?
        WHERE id = ?
    """, (status, valor_plantao, nota, int(destaque), cuidador_id))
    conn.commit()
    conn.close()

def excluir_cuidador(cuidador_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM cuidadores WHERE id = ?", (cuidador_id,))
    conn.commit()
    conn.close()

# --- FUNÇÕES DE PLANTÕES E FINANCEIRO ---
def registrar_plantao(cuidador_id, familia_nome, familia_cpf, familia_telefone, paciente_nome, turno, data_inicio, valor_total, taxa_percentual, observacoes_triagem):
    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    taxa_valor = round(float(valor_total) * (float(taxa_percentual) / 100.0), 2)
    cur.execute("""
        INSERT INTO plantoes
        (cuidador_id, familia_nome, familia_cpf, familia_telefone, paciente_nome, turno, data_inicio, valor_total, taxa_plataforma, status_plantao, observacoes_triagem, criado_em)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmado', ?, ?)
    """, (cuidador_id, familia_nome, familia_cpf, familia_telefone, paciente_nome, turno, data_inicio, valor_total, taxa_valor, observacoes_triagem, agora))
    plantao_id = cur.lastrowid
    conn.commit()
    conn.close()
    return plantao_id

def listar_plantoes():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.*, c.nome as cuidador_nome 
        FROM plantoes p
        LEFT JOIN cuidadores c ON p.cuidador_id = c.id
        ORDER BY p.id DESC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def atualizar_status_plantao(plantao_id, novo_status):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE plantoes SET status_plantao = ? WHERE id = ?", (novo_status, plantao_id))
    conn.commit()
    conn.close()

# --- FUNÇÕES DO DIÁRIO ---
def listar_diario(cuidador_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM diario_plantao 
        WHERE cuidador_id = ? 
        ORDER BY id DESC
    """, (cuidador_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def registrar_evento_diario(cuidador_id, paciente_nome, evento, observacao):
    conn = get_connection()
    cur = conn.cursor()
    agora = datetime.now().strftime("%H:%M")
    cur.execute("""
        INSERT INTO diario_plantao (cuidador_id, paciente_nome, evento, observacao, horario)
        VALUES (?, ?, ?, ?, ?)
    """, (cuidador_id, paciente_nome, evento, observacao, agora))
    conn.commit()
    conn.close()
