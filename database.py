import hashlib
import os
import random
import sqlite3
from datetime import datetime

try:
    import streamlit as st
    _DATABASE_URL = st.secrets.get("DATABASE_URL", "") or os.environ.get("DATABASE_URL", "")
except Exception:
    _DATABASE_URL = os.environ.get("DATABASE_URL", "")

USE_PG = bool(_DATABASE_URL and _DATABASE_URL.startswith(("postgres://", "postgresql://")))
DB_PATH = "cuidabem.db"

if USE_PG:
    import psycopg2
    import psycopg2.extras


def _get_conn():
    if USE_PG:
        url = _DATABASE_URL.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(url)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ph():
    return "%s" if USE_PG else "?"


def _hash_senha(senha):
    return hashlib.sha256(str(senha).encode("utf-8")).hexdigest()


def _converter_blobs(d):
    """Converte qualquer coluna BYTEA (memoryview) do PostgreSQL em bytes puros."""
    if not d:
        return d
    return {k: (bytes(v) if isinstance(v, memoryview) else v) for k, v in d.items()}


def _rows_to_dicts(cursor, rows):
    if not rows:
        return []
    if USE_PG:
        cols = [desc[0] for desc in cursor.description]
        return [_converter_blobs(dict(zip(cols, r))) for r in rows]
    return [_converter_blobs(dict(r)) for r in rows]


def _row_to_dict(cursor, row):
    if not row:
        return None
    if USE_PG:
        cols = [desc[0] for desc in cursor.description]
        return _converter_blobs(dict(zip(cols, row)))
    return _converter_blobs(dict(row))


def _blob(data):
    if data is None:
        return None
    if isinstance(data, memoryview):
        data = bytes(data)
    return psycopg2.Binary(data) if USE_PG else sqlite3.Binary(data)


def _garantir_colunas_pg(cur):
    """Garante de forma segura que colunas novas existam no PostgreSQL/Supabase."""
    novas_solicitacoes = [
        ("familia_email", "TEXT DEFAULT ''"),
        ("familia_senha_hash", "TEXT DEFAULT ''"),
        ("parentesco_responsavel", "TEXT DEFAULT ''"),
        ("cep_atendimento", "TEXT DEFAULT ''"),
        ("endereco_atendimento", "TEXT DEFAULT ''"),
        ("complemento_atendimento", "TEXT DEFAULT ''"),
        ("referencia_acesso", "TEXT DEFAULT ''"),
        ("paciente_idade", "TEXT DEFAULT ''"),
        ("paciente_alergias", "TEXT DEFAULT ''"),
        ("paciente_equipamentos", "TEXT DEFAULT ''"),
        ("contato_emergencia", "TEXT DEFAULT ''"),
        ("plano_saude_ref", "TEXT DEFAULT ''"),
        ("paciente_foto_bytes", "BYTEA"),
        ("forma_pagamento", "TEXT DEFAULT 'Pix'"),
        ("status_pagamento", "TEXT DEFAULT 'Aguardando Pagamento'"),
        ("link_pagamento", "TEXT DEFAULT ''"),
        ("regra_recebimento_cuidador", "TEXT DEFAULT 'Pós-plantão'"),
        ("multa_alteracao_valor", "REAL DEFAULT 0.0"),
        ("multa_reverter_cuidadores", "INTEGER DEFAULT 1"),
        ("multa_motivo", "TEXT DEFAULT ''"),
        ("paciente_foto_url", "TEXT DEFAULT ''"),
    ]
    for col, tipo in novas_solicitacoes:
        cur.execute(f"ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS {col} {tipo}")

    novas_cuidadores = [
        ("categoria_profissional", "TEXT DEFAULT 'Cuidador (CBO 5162-10)'"),
        ("coren_numero", "TEXT DEFAULT ''"),
        ("tipo_pix", "TEXT DEFAULT 'CPF'"),
        ("chave_pix", "TEXT DEFAULT ''"),
    ]
    for col, tipo in novas_cuidadores:
        cur.execute(f"ALTER TABLE cuidadores ADD COLUMN IF NOT EXISTS {col} {tipo}")


def _garantir_colunas_sqlite(cur):
    cols_c = [r[1] for r in cur.execute("PRAGMA table_info(cuidadores)").fetchall()]
    if "categoria_profissional" not in cols_c:
        cur.execute("ALTER TABLE cuidadores ADD COLUMN categoria_profissional TEXT DEFAULT 'Cuidador (CBO 5162-10)'")
    if "coren_numero" not in cols_c:
        cur.execute("ALTER TABLE cuidadores ADD COLUMN coren_numero TEXT DEFAULT ''")
    if "tipo_pix" not in cols_c:
        cur.execute("ALTER TABLE cuidadores ADD COLUMN tipo_pix TEXT DEFAULT 'CPF'")
    if "chave_pix" not in cols_c:
        cur.execute("ALTER TABLE cuidadores ADD COLUMN chave_pix TEXT DEFAULT ''")

    cols_s = [r[1] for r in cur.execute("PRAGMA table_info(solicitacoes)").fetchall()]
    novas_s = [
        ("familia_email", "TEXT DEFAULT ''"),
        ("familia_senha_hash", "TEXT DEFAULT ''"),
        ("parentesco_responsavel", "TEXT DEFAULT ''"),
        ("cep_atendimento", "TEXT DEFAULT ''"),
        ("endereco_atendimento", "TEXT DEFAULT ''"),
        ("complemento_atendimento", "TEXT DEFAULT ''"),
        ("referencia_acesso", "TEXT DEFAULT ''"),
        ("paciente_idade", "TEXT DEFAULT ''"),
        ("paciente_alergias", "TEXT DEFAULT ''"),
        ("paciente_equipamentos", "TEXT DEFAULT ''"),
        ("contato_emergencia", "TEXT DEFAULT ''"),
        ("plano_saude_ref", "TEXT DEFAULT ''"),
        ("paciente_foto_bytes", "BLOB"),
        ("forma_pagamento", "TEXT DEFAULT 'Pix'"),
        ("status_pagamento", "TEXT DEFAULT 'Aguardando Pagamento'"),
        ("link_pagamento", "TEXT DEFAULT ''"),
        ("regra_recebimento_cuidador", "TEXT DEFAULT 'Pós-plantão'"),
        ("multa_alteracao_valor", "REAL DEFAULT 0.0"),
        ("multa_reverter_cuidadores", "INTEGER DEFAULT 1"),
        ("multa_motivo", "TEXT DEFAULT ''"),
        ("paciente_foto_url", "TEXT DEFAULT ''"),
    ]
    for col, tipo in novas_s:
        if col not in cols_s:
            cur.execute(f"ALTER TABLE solicitacoes ADD COLUMN {col} {tipo}")


def init_db():
    conn = _get_conn()
    cur = conn.cursor()

    pk = "SERIAL PRIMARY KEY" if USE_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    blob_t = "BYTEA" if USE_PG else "BLOB"

    cur.execute("""
        CREATE TABLE IF NOT EXISTS configs (
            chave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS admins (
            id {pk},
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            nivel TEXT NOT NULL DEFAULT 'subadmin',
            permissoes TEXT NOT NULL DEFAULT 'alocacao,biometria,cuidadores,espelho,relatorios,financeiro,cms',
            ativo INTEGER NOT NULL DEFAULT 1,
            criado_em TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS cuidadores (
            id {pk},
            nome TEXT NOT NULL,
            cpf TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            telefone TEXT,
            cidade TEXT,
            bairro TEXT,
            experiencia_anos INTEGER DEFAULT 0,
            especialidades TEXT,
            valor_repasse_plantao REAL DEFAULT 170.0,
            curso_info TEXT,
            bio TEXT,
            categoria_profissional TEXT DEFAULT 'Cuidador (CBO 5162-10)',
            coren_numero TEXT DEFAULT '',
            tipo_pix TEXT DEFAULT 'CPF',
            chave_pix TEXT DEFAULT '',
            foto_bytes {blob_t},
            doc_rg_bytes {blob_t},
            doc_rg_nome TEXT,
            doc_endereco_bytes {blob_t},
            doc_endereco_nome TEXT,
            doc_antecedentes_bytes {blob_t},
            doc_antecedentes_nome TEXT,
            doc_certificado_bytes {blob_t},
            doc_certificado_nome TEXT,
            aceite_biometria INTEGER DEFAULT 1,
            email_verificado INTEGER DEFAULT 0,
            codigo_verificacao TEXT,
            status TEXT DEFAULT 'pendente',
            nota REAL DEFAULT 5.0,
            destaque INTEGER DEFAULT 0,
            criado_em TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS solicitacoes (
            id {pk},
            familia_nome TEXT,
            familia_cpf TEXT,
            familia_telefone TEXT,
            familia_email TEXT DEFAULT '',
            familia_senha_hash TEXT DEFAULT '',
            parentesco_responsavel TEXT DEFAULT '',
            cidade_atendimento TEXT,
            bairro_atendimento TEXT,
            cep_atendimento TEXT DEFAULT '',
            endereco_atendimento TEXT DEFAULT '',
            complemento_atendimento TEXT DEFAULT '',
            referencia_acesso TEXT DEFAULT '',
            paciente_nome TEXT,
            paciente_idade TEXT DEFAULT '',
            paciente_alergias TEXT DEFAULT '',
            paciente_equipamentos TEXT DEFAULT '',
            contato_emergencia TEXT DEFAULT '',
            plano_saude_ref TEXT DEFAULT '',
            paciente_foto_bytes {blob_t},
            modalidade TEXT,
            qtd_plantoes INTEGER,
            qtd_profissionais INTEGER,
            data_inicio TEXT,
            valor_repasse_total REAL,
            taxa_agencia_valor REAL,
            valor_total_cliente REAL,
            observacoes_triagem TEXT,
            cuidadores_alocados TEXT DEFAULT '',
            status_solicitacao TEXT DEFAULT 'Aguardando Alocação',
            criado_em TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS registros_ponto (
            id {pk},
            solicitacao_id INTEGER,
            cuidador_id INTEGER,
            tipo_registro TEXT,
            localizacao_gps TEXT,
            selfie_bytes {blob_t},
            observacao TEXT,
            data_hora TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS ocorrencias_plantao (
            id {pk},
            solicitacao_id INTEGER,
            cuidador_id INTEGER,
            cuidador_nome TEXT,
            tipo_ocorrencia TEXT,
            ajuste_valor REAL DEFAULT 0.0,
            justificativa TEXT,
            criado_em TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS agenda_plantoes (
            id {pk},
            solicitacao_id INTEGER,
            cuidador_id INTEGER,
            data_plantao TEXT,
            horario_previsto TEXT,
            valor_plantao REAL DEFAULT 0.0,
            status_dia TEXT DEFAULT 'Previsto',
            origem_marcacao TEXT DEFAULT 'Manual',
            atualizado_em TEXT
        )
    """)

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS diario_plantao (
            id {pk},
            solicitacao_id INTEGER,
            cuidador_id INTEGER,
            paciente_nome TEXT,
            evento TEXT,
            observacao TEXT,
            horario TEXT
        )
    """)

    if USE_PG:
        _garantir_colunas_pg(cur)
    else:
        _garantir_colunas_sqlite(cur)

    defaults = {
        "nome_marca": "CuidaBem",
        "aviso_topo": "Cuidadores Verificados & Enfermagem Domiciliar",
        "slogan": "Cuidado humanizado e seguro para quem você mais ama",
        "subtitulo": "Selecionamos, escalamos e acompanhamos profissionais de confiança com check-in facial, GPS e diário de plantão em tempo real.",
        "whatsapp_suporte": "(11) 99999-9999",
        "valor_base_plantao_12h": "170",
        "taxa_administracao": "25",
        "quem_somos": "A CuidaBem nasceu com o propósito de oferecer cuidado domiciliar humanizado, seguro e transparente. Nossa seleção e acompanhamento operacional são conduzidos por profissionais com vivência prática na área do cuidado e enfermagem, garantindo triagem documental rigorosa, check-in facial com GPS e suporte próximo às famílias.",
        "chave_pix": "contato@cuidabem.com.br",
        "titular_pix": "CuidaBem Gestão de Cuidadores",
    }
    p = _ph()
    for k, v in defaults.items():
        if USE_PG:
            cur.execute(
                f"INSERT INTO configs (chave, valor) VALUES ({p}, {p}) ON CONFLICT (chave) DO NOTHING",
                (k, v),
            )
        else:
            cur.execute(
                f"INSERT OR IGNORE INTO configs (chave, valor) VALUES ({p}, {p})",
                (k, v),
            )

    cur.execute("SELECT COUNT(*) FROM cuidadores")
    total = cur.fetchone()[0]
    if total == 0:
        agora = datetime.now().strftime("%d/%m/%Y %H:%M")
        seeds = [
            (
                "Mariana Silva", "123.456.789-00", "mariana@cuidabem.com", _hash_senha("123456"),
                "(11) 98888-1111", "Diadema", "Centro", 5, "Idosos, Alzheimer / Demência",
                170.0, "Curso de Cuidador de Idosos (160h)",
                "Especialista em rotina de pacientes com demência e acompanhamento diário.",
                "Cuidador (CBO 5162-10)", "", 1, 1, "aprovado", 4.9, 1, agora,
            ),
            (
                "Carlos Eduardo Santos", "987.654.321-11", "carlos@cuidabem.com", _hash_senha("123456"),
                "(11) 98888-2222", "Diadema", "Serraria", 4, "Mobilidade Reduzida, Acompanhamento Hospitalar",
                170.0, "Formação de Cuidador (120h) + Mobilidade Segura",
                "Experiência com transferências seguras e acompanhamento hospitalar.",
                "Cuidador (CBO 5162-10)", "", 1, 1, "aprovado", 4.8, 0, agora,
            ),
        ]
        for s in seeds:
            cur.execute(f"""
                INSERT INTO cuidadores (
                    nome, cpf, email, senha_hash, telefone, cidade, bairro, experiencia_anos,
                    especialidades, valor_repasse_plantao, curso_info, bio, categoria_profissional,
                    coren_numero, aceite_biometria, email_verificado, status, nota, destaque, criado_em
                ) VALUES ({', '.join([p]*20)})
            """, s)

    conn.commit()
    conn.close()


def obter_configs():
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT chave, valor FROM configs")
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return {r["chave"]: r["valor"] for r in rows}


def salvar_config(chave, valor):
    conn = _get_conn()
    cur = conn.cursor()
    p = _ph()
    if USE_PG:
        cur.execute(
            f"""INSERT INTO configs (chave, valor) VALUES ({p}, {p})
                ON CONFLICT (chave) DO UPDATE SET valor = EXCLUDED.valor""",
            (chave, str(valor)),
        )
    else:
        cur.execute(
            f"INSERT OR REPLACE INTO configs (chave, valor) VALUES ({p}, {p})",
            (chave, str(valor)),
        )
    conn.commit()
    conn.close()


# ==============================================================================
# GESTÃO DE ADMINS (GLOBAL & SUBADMINS)
# ==============================================================================
TODAS_PERMISSOES_ADMIN = "alocacao,biometria,cuidadores,espelho,relatorios,financeiro,cms"


def autenticar_admin(email, senha):
    email_norm = (email or "").strip().lower()
    senha_txt = str(senha or "")
    senha_mestra = os.environ.get("ADMIN_PASSWORD", "admin123")

    if not email_norm and senha_txt == senha_mestra:
        return {
            "id": 0,
            "nome": "Admin Global",
            "email": "admin@cuidabem.com",
            "nivel": "global",
            "permissoes": TODAS_PERMISSOES_ADMIN,
            "ativo": 1,
        }, "OK"

    if email_norm in ("admin", "admin@cuidabem.com") and senha_txt == senha_mestra:
        return {
            "id": 0,
            "nome": "Admin Global",
            "email": "admin@cuidabem.com",
            "nivel": "global",
            "permissoes": TODAS_PERMISSOES_ADMIN,
            "ativo": 1,
        }, "OK"

    if not email_norm or not senha_txt:
        return None, "Informe e-mail e senha."

    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM admins WHERE LOWER(email) = {p}", (email_norm,))
    row = _row_to_dict(cur, cur.fetchone())
    conn.close()
    if not row:
        return None, "E-mail ou senha de administrador incorretos."
    if not row.get("ativo"):
        return None, "Esta conta de subadmin está desativada."
    if row["senha_hash"] != _hash_senha(senha_txt):
        return None, "E-mail ou senha de administrador incorretos."
    return row, "OK"


def listar_admins():
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, nome, email, nivel, permissoes, ativo, criado_em FROM admins ORDER BY id ASC")
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()

    def _chave_data(r):
        ds = str(r.get("data_plantao") or "").strip()
        try:
            return (datetime.strptime(ds, "%d/%m/%Y"), int(r.get("id") or 0))
        except Exception:
            return (datetime.max, int(r.get("id") or 0))

    rows.sort(key=_chave_data)
    return rows


def criar_subadmin(nome, email, senha, permissoes_lista=None, nivel="subadmin"):
    email_norm = (email or "").strip().lower()
    if not nome or not email_norm or not senha:
        return False, "Preencha nome, e-mail e senha."
    if len(senha) < 6:
        return False, "A senha do subadmin deve ter pelo menos 6 caracteres."
    perms_csv = ",".join(permissoes_lista) if permissoes_lista is not None else TODAS_PERMISSOES_ADMIN
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    try:
        cur.execute(f"""
            INSERT INTO admins (nome, email, senha_hash, nivel, permissoes, ativo, criado_em)
            VALUES ({', '.join([p]*7)})
        """, (nome.strip(), email_norm, _hash_senha(senha), nivel, perms_csv, 1, agora))
        conn.commit()
        return True, "Subadmin criado com sucesso!"
    except Exception as e:
        conn.rollback()
        if "unique" in str(e).lower() or "duplicate" in str(e).lower():
            return False, "Já existe um admin/subadmin com este e-mail."
        return False, f"Erro ao criar subadmin: {e}"
    finally:
        conn.close()


def atualizar_permissoes_admin(admin_id, permissoes_lista, ativo=1, nova_senha=None):
    p = _ph()
    perms_csv = ",".join(permissoes_lista)
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE admins SET permissoes = {p}, ativo = {p} WHERE id = {p}",
        (perms_csv, 1 if ativo else 0, int(admin_id)),
    )
    if nova_senha and len(str(nova_senha)) >= 6:
        cur.execute(
            f"UPDATE admins SET senha_hash = {p} WHERE id = {p}",
            (_hash_senha(nova_senha), int(admin_id)),
        )
    conn.commit()
    conn.close()


def excluir_admin(admin_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM admins WHERE id = {p}", (int(admin_id),))
    conn.commit()
    conn.close()


def redefinir_senha_cuidador_admin(cuidador_id, nova_senha):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE cuidadores SET senha_hash = {p} WHERE id = {p}",
        (_hash_senha(nova_senha), int(cuidador_id)),
    )
    conn.commit()
    conn.close()


def registrar_ponto_manual_admin(solicitacao_id, cuidador_id, tipo_registro, data_hora, localizacao_gps, observacao, selfie_bytes=None):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        INSERT INTO registros_ponto (
            solicitacao_id, cuidador_id, tipo_registro, localizacao_gps, selfie_bytes, observacao, data_hora
        ) VALUES ({', '.join([p]*7)})
    """, (
        int(solicitacao_id),
        int(cuidador_id),
        str(tipo_registro),
        str(localizacao_gps or "Lançado pelo Admin"),
        _blob(selfie_bytes),
        str(observacao or "Registro lançado/corrigido manualmente pelo Admin."),
        str(data_hora or datetime.now().strftime("%d/%m/%Y %H:%M:%S")),
    ))
    conn.commit()
    conn.close()


def registrar_conta_cuidador(
    nome, cpf, email, senha, telefone, cidade, bairro, experiencia_anos,
    especialidades, valor_repasse_plantao, curso_info, bio,
    foto_bytes=None, doc_rg_bytes=None, doc_rg_nome=None,
    doc_endereco_bytes=None, doc_endereco_nome=None,
    doc_antecedentes_bytes=None, doc_antecedentes_nome=None,
    doc_certificado_bytes=None, doc_certificado_nome=None,
    aceite_biometria=1, categoria_profissional="Cuidador (CBO 5162-10)", coren_numero="",
):
    email_norm = email.strip().lower()
    codigo = f"{random.randint(100000, 999999)}"
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    p = _ph()

    conn = _get_conn()
    cur = conn.cursor()
    try:
        cur.execute(f"""
            INSERT INTO cuidadores (
                nome, cpf, email, senha_hash, telefone, cidade, bairro, experiencia_anos,
                especialidades, valor_repasse_plantao, curso_info, bio,
                categoria_profissional, coren_numero,
                foto_bytes, doc_rg_bytes, doc_rg_nome,
                doc_endereco_bytes, doc_endereco_nome,
                doc_antecedentes_bytes, doc_antecedentes_nome,
                doc_certificado_bytes, doc_certificado_nome,
                aceite_biometria, email_verificado, codigo_verificacao, status, nota, destaque, criado_em
            ) VALUES ({', '.join([p]*30)})
        """, (
            nome, cpf, email_norm, _hash_senha(senha), telefone, cidade, bairro, experiencia_anos,
            especialidades, valor_repasse_plantao, curso_info, bio,
            categoria_profissional, coren_numero,
            _blob(foto_bytes), _blob(doc_rg_bytes), doc_rg_nome,
            _blob(doc_endereco_bytes), doc_endereco_nome,
            _blob(doc_antecedentes_bytes), doc_antecedentes_nome,
            _blob(doc_certificado_bytes), doc_certificado_nome,
            aceite_biometria, 0, codigo, "pendente", 5.0, 0, agora,
        ))
        conn.commit()
        return True, "Cadastro enviado com sucesso!", codigo
    except Exception as e:
        conn.rollback()
        if "unique" in str(e).lower() or "duplicate" in str(e).lower():
            return False, "Este e-mail já está cadastrado na plataforma.", None
        return False, f"Erro ao cadastrar: {e}", None
    finally:
        conn.close()


def confirmar_codigo_email(email, codigo):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT id, codigo_verificacao FROM cuidadores WHERE email = {p}", (email.strip().lower(),))
    row = _row_to_dict(cur, cur.fetchone())
    if not row:
        conn.close()
        return False, "E-mail não encontrado."
    if str(row["codigo_verificacao"]).strip() != str(codigo).strip():
        conn.close()
        return False, "Código inválido. Confira os 6 dígitos e tente novamente."
    cur.execute(f"UPDATE cuidadores SET email_verificado = 1 WHERE id = {p}", (row["id"],))
    conn.commit()
    conn.close()
    return True, "E-mail verificado com sucesso! Agora você já pode fazer login."


def ativar_email_manual_admin(cuidador_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"UPDATE cuidadores SET email_verificado = 1 WHERE id = {p}", (cuidador_id,))
    conn.commit()
    conn.close()


def autenticar_cuidador(email, senha):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM cuidadores WHERE email = {p}", (email.strip().lower(),))
    row = _row_to_dict(cur, cur.fetchone())
    conn.close()
    if not row:
        return None, "E-mail ou senha incorretos."
    if row["senha_hash"] != _hash_senha(senha):
        return None, "E-mail ou senha incorretos."
    if not row.get("email_verificado"):
        return None, "EMAIL_NAO_VERIFICADO"
    return row, "OK"


def obter_cuidador_por_id(cid):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM cuidadores WHERE id = {p}", (cid,))
    row = _row_to_dict(cur, cur.fetchone())
    conn.close()
    return row


def listar_cuidadores(status="todos"):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    if status == "todos":
        cur.execute("SELECT * FROM cuidadores ORDER BY destaque DESC, id DESC")
    else:
        cur.execute(f"SELECT * FROM cuidadores WHERE status = {p} ORDER BY destaque DESC, id DESC", (status,))
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def obter_cuidadores_por_ids(ids_csv):
    ids = [int(x) for x in str(ids_csv or "").split(",") if x.strip().isdigit()]
    if not ids:
        return []
    p = _ph()
    placeholders = ", ".join([p] * len(ids))
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM cuidadores WHERE id IN ({placeholders})", tuple(ids))
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def atualizar_cuidador_completo_admin(
    cuidador_id, nome, telefone, cidade, bairro, experiencia_anos,
    especialidades, curso_info, bio, status, valor_repasse, nota, destaque,
    nova_foto_bytes=None, novo_rg=None, novo_endereco=None,
    novo_antecedentes=None, novo_certificado=None,
    categoria_profissional=None, coren_numero=None,
    email_verificado=None,
):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        UPDATE cuidadores SET
            nome = {p}, telefone = {p}, cidade = {p}, bairro = {p},
            experiencia_anos = {p}, especialidades = {p}, curso_info = {p},
            bio = {p}, status = {p}, valor_repasse_plantao = {p},
            nota = {p}, destaque = {p}
        WHERE id = {p}
    """, (
        nome, telefone, cidade, bairro, experiencia_anos,
        especialidades, curso_info, bio, status, valor_repasse,
        nota, 1 if destaque else 0, cuidador_id,
    ))
    if categoria_profissional is not None:
        cur.execute(f"UPDATE cuidadores SET categoria_profissional = {p} WHERE id = {p}", (categoria_profissional, cuidador_id))
    if coren_numero is not None:
        cur.execute(f"UPDATE cuidadores SET coren_numero = {p} WHERE id = {p}", (coren_numero, cuidador_id))
    if email_verificado is not None:
        cur.execute(f"UPDATE cuidadores SET email_verificado = {p} WHERE id = {p}", (1 if email_verificado else 0, cuidador_id))
    if nova_foto_bytes:
        cur.execute(f"UPDATE cuidadores SET foto_bytes = {p} WHERE id = {p}", (_blob(nova_foto_bytes), cuidador_id))
    if novo_rg:
        cur.execute(f"UPDATE cuidadores SET doc_rg_bytes = {p}, doc_rg_nome = {p} WHERE id = {p}", (_blob(novo_rg[0]), novo_rg[1], cuidador_id))
    if novo_endereco:
        cur.execute(f"UPDATE cuidadores SET doc_endereco_bytes = {p}, doc_endereco_nome = {p} WHERE id = {p}", (_blob(novo_endereco[0]), novo_endereco[1], cuidador_id))
    if novo_antecedentes:
        cur.execute(f"UPDATE cuidadores SET doc_antecedentes_bytes = {p}, doc_antecedentes_nome = {p} WHERE id = {p}", (_blob(novo_antecedentes[0]), novo_antecedentes[1], cuidador_id))
    if novo_certificado:
        cur.execute(f"UPDATE cuidadores SET doc_certificado_bytes = {p}, doc_certificado_nome = {p} WHERE id = {p}", (_blob(novo_certificado[0]), novo_certificado[1], cuidador_id))
    conn.commit()
    conn.close()


def excluir_cuidador(cuidador_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM cuidadores WHERE id = {p}", (cuidador_id,))
    conn.commit()
    conn.close()


def criar_solicitacao(
    familia_nome, familia_cpf, familia_telefone, cidade_atendimento,
    bairro_atendimento, paciente_nome, modalidade, qtd_plantoes,
    qtd_profissionais, data_inicio, valor_repasse_total,
    taxa_agencia_valor, valor_total_cliente, observacoes_triagem,
    familia_email="", familia_senha="", parentesco_responsavel="",
    cep_atendimento="", endereco_atendimento="", complemento_atendimento="",
    referencia_acesso="", paciente_idade="", paciente_alergias="",
    paciente_equipamentos="", contato_emergencia="", plano_saude_ref="",
    paciente_foto_bytes=None,
):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    email_norm = (familia_email or "").strip().lower()
    senha_hash = _hash_senha(familia_senha) if familia_senha else ""
    conn = _get_conn()
    cur = conn.cursor()
    valores = (
        familia_nome, familia_cpf, familia_telefone, email_norm, senha_hash,
        parentesco_responsavel, cidade_atendimento, bairro_atendimento,
        cep_atendimento, endereco_atendimento, complemento_atendimento,
        referencia_acesso, paciente_nome, paciente_idade, paciente_alergias,
        paciente_equipamentos, contato_emergencia, plano_saude_ref,
        _blob(paciente_foto_bytes), modalidade, qtd_plantoes, qtd_profissionais,
        data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente,
        observacoes_triagem, agora,
    )
    sql_cols = """
        familia_nome, familia_cpf, familia_telefone, familia_email, familia_senha_hash,
        parentesco_responsavel, cidade_atendimento, bairro_atendimento,
        cep_atendimento, endereco_atendimento, complemento_atendimento,
        referencia_acesso, paciente_nome, paciente_idade, paciente_alergias,
        paciente_equipamentos, contato_emergencia, plano_saude_ref,
        paciente_foto_bytes, modalidade, qtd_plantoes, qtd_profissionais,
        data_inicio, valor_repasse_total, taxa_agencia_valor, valor_total_cliente,
        observacoes_triagem, criado_em
    """
    if USE_PG:
        cur.execute(f"""
            INSERT INTO solicitacoes ({sql_cols})
            VALUES ({', '.join([p]*len(valores))}) RETURNING id
        """, valores)
        sid = cur.fetchone()[0]
    else:
        cur.execute(f"""
            INSERT INTO solicitacoes ({sql_cols})
            VALUES ({', '.join([p]*len(valores))})
        """, valores)
        sid = cur.lastrowid
    conn.commit()
    conn.close()
    return sid


def autenticar_familia(email, senha):
    email_norm = (email or "").strip().lower()
    if not email_norm or not senha:
        return [], "Informe e-mail e senha."
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"SELECT * FROM solicitacoes WHERE LOWER(familia_email) = {p} ORDER BY id DESC",
        (email_norm,),
    )
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    if not rows:
        return [], "Nenhuma conta/solicitação encontrada para este e-mail."
    h = _hash_senha(senha)
    validas = [r for r in rows if r.get("familia_senha_hash") == h]
    if not validas:
        return [], "Senha incorreta para este e-mail."
    return validas, "OK"


def listar_solicitacoes():
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM solicitacoes ORDER BY id DESC")
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def listar_solicitacoes_por_email(email):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"SELECT * FROM solicitacoes WHERE LOWER(familia_email) = {p} ORDER BY id DESC",
        ((email or "").strip().lower(),),
    )
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def listar_solicitacoes_do_cuidador(cuidador_id):
    todas = listar_solicitacoes()
    cid_str = str(cuidador_id)
    return [
        s for s in todas
        if cid_str in [x.strip() for x in str(s.get("cuidadores_alocados", "")).split(",") if x.strip()]
    ]


def atualizar_alocacao_solicitacao(solicitacao_id, ids_lista, novo_status):
    p = _ph()
    ids_csv = ",".join(str(i) for i in ids_lista)
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE solicitacoes SET cuidadores_alocados = {p}, status_solicitacao = {p} WHERE id = {p}",
        (ids_csv, novo_status, solicitacao_id),
    )
    conn.commit()
    conn.close()


def registrar_ponto_facial(solicitacao_id, cuidador_id, tipo_registro, localizacao_gps, selfie_bytes, observacao, selfie_url=""):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    conn = _get_conn()
    cur = conn.cursor()
    try:
        if USE_PG:
            cur.execute("ALTER TABLE registros_ponto ADD COLUMN IF NOT EXISTS selfie_url TEXT DEFAULT ''")
        else:
            cols_r = [r[1] for r in cur.execute("PRAGMA table_info(registros_ponto)").fetchall()]
            if "selfie_url" not in cols_r:
                cur.execute("ALTER TABLE registros_ponto ADD COLUMN selfie_url TEXT DEFAULT ''")
    except Exception:
        pass
    cur.execute(f"""
        INSERT INTO registros_ponto (
            solicitacao_id, cuidador_id, tipo_registro, localizacao_gps, selfie_bytes, observacao, data_hora, selfie_url
        ) VALUES ({', '.join([p]*8)})
    """, (solicitacao_id, cuidador_id, tipo_registro, localizacao_gps, _blob(selfie_bytes), observacao, agora, str(selfie_url or "")))
    conn.commit()
    conn.close()


def listar_registros_ponto(solicitacao_id=None):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    if solicitacao_id:
        cur.execute(f"""
            SELECT r.*, c.nome AS cuidador_nome, c.foto_bytes AS foto_cadastro, s.paciente_nome
            FROM registros_ponto r
            LEFT JOIN cuidadores c ON r.cuidador_id = c.id
            LEFT JOIN solicitacoes s ON r.solicitacao_id = s.id
            WHERE r.solicitacao_id = {p}
            ORDER BY r.id DESC
        """, (solicitacao_id,))
    else:
        cur.execute("""
            SELECT r.*, c.nome AS cuidador_nome, c.foto_bytes AS foto_cadastro, s.paciente_nome
            FROM registros_ponto r
            LEFT JOIN cuidadores c ON r.cuidador_id = c.id
            LEFT JOIN solicitacoes s ON r.solicitacao_id = s.id
            ORDER BY r.id DESC
        """)
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def registrar_evento_diario(solicitacao_id, cuidador_id, paciente_nome, evento, observacao):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        INSERT INTO diario_plantao (solicitacao_id, cuidador_id, paciente_nome, evento, observacao, horario)
        VALUES ({', '.join([p]*6)})
    """, (solicitacao_id, cuidador_id, paciente_nome, evento, observacao, agora))
    conn.commit()
    conn.close()


def listar_diario(solicitacao_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        SELECT d.*, c.nome AS cuidador_nome
        FROM diario_plantao d
        LEFT JOIN cuidadores c ON d.cuidador_id = c.id
        WHERE d.solicitacao_id = {p}
        ORDER BY d.id DESC
    """, (solicitacao_id,))
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def listar_relatorio_escalas(incluir_sem_alocacao=False):
    """Faz o cruzamento (INNER/LEFT JOIN) entre solicitações e cuidadores alocados."""
    sols = listar_solicitacoes()
    cuidadores = {c["id"]: c for c in listar_cuidadores(status="todos")}
    linhas = []

    for s in sols:
        ids_csv = str(s.get("cuidadores_alocados") or "")
        ids = [int(x.strip()) for x in ids_csv.split(",") if x.strip().isdigit()]

        if not ids:
            if incluir_sem_alocacao:
                linhas.append({
                    "contrato_id": s["id"],
                    "paciente_nome": s.get("paciente_nome") or "",
                    "familia_nome": s.get("familia_nome") or "",
                    "status_solicitacao": s.get("status_solicitacao") or "",
                    "modalidade": s.get("modalidade") or "",
                    "data_inicio": s.get("data_inicio") or "",
                    "cuidador_id": None,
                    "cuidador_nome": "Aguardando Alocação",
                    "cuidador_whatsapp": "-",
                    "categoria_profissional": "-",
                })
            continue

        for cid in ids:
            c = cuidadores.get(cid)
            if not c:
                continue
            linhas.append({
                "contrato_id": s["id"],
                "paciente_nome": s.get("paciente_nome") or "",
                "familia_nome": s.get("familia_nome") or "",
                "status_solicitacao": s.get("status_solicitacao") or "",
                "modalidade": s.get("modalidade") or "",
                "data_inicio": s.get("data_inicio") or "",
                "cuidador_id": c["id"],
                "cuidador_nome": c.get("nome") or "",
                "cuidador_whatsapp": c.get("telefone") or "-",
                "categoria_profissional": c.get("categoria_profissional") or "Cuidador (CBO 5162-10)",
            })
    return linhas


def listar_relatorio_turnos():
    """Faz o INNER JOIN de registros_ponto com solicitacoes e cuidadores."""
    p_list = listar_registros_ponto()
    linhas = []
    for r in p_list:
        data_hora = str(r.get("data_hora") or "")
        turno = "Não identificado"
        if " " in data_hora and ":" in data_hora:
            try:
                hora = int(data_hora.split(" ")[1].split(":")[0])
                turno = "Diurno (06h–18h)" if 6 <= hora < 18 else "Noturno (18h–06h)"
            except Exception:
                pass
        linhas.append({
            "contrato_id": r.get("solicitacao_id"),
            "paciente_nome": r.get("paciente_nome") or "-",
            "cuidador_nome": r.get("cuidador_nome") or "-",
            "tipo_registro": r.get("tipo_registro") or "-",
            "turno": turno,
            "data_hora": data_hora,
            "localizacao_gps": r.get("localizacao_gps") or "-",
        })
    return linhas


def atualizar_solicitacao_admin(
    solicitacao_id,
    familia_nome,
    familia_telefone,
    paciente_nome,
    endereco_atendimento,
    bairro_atendimento,
    cidade_atendimento,
    data_inicio,
    status_solicitacao,
    forma_pagamento,
    status_pagamento,
    link_pagamento,
):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        UPDATE solicitacoes SET
            familia_nome = {p},
            familia_telefone = {p},
            paciente_nome = {p},
            endereco_atendimento = {p},
            bairro_atendimento = {p},
            cidade_atendimento = {p},
            data_inicio = {p},
            status_solicitacao = {p},
            forma_pagamento = {p},
            status_pagamento = {p},
            link_pagamento = {p}
        WHERE id = {p}
    """, (
        familia_nome,
        familia_telefone,
        paciente_nome,
        endereco_atendimento,
        bairro_atendimento,
        cidade_atendimento,
        data_inicio,
        status_solicitacao,
        forma_pagamento,
        status_pagamento,
        link_pagamento,
        solicitacao_id,
    ))
    conn.commit()
    conn.close()


def excluir_solicitacao(solicitacao_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM registros_ponto WHERE solicitacao_id = {p}", (solicitacao_id,))
    cur.execute(f"DELETE FROM diario_plantao WHERE solicitacao_id = {p}", (solicitacao_id,))
    cur.execute(f"DELETE FROM solicitacoes WHERE id = {p}", (solicitacao_id,))
    conn.commit()
    conn.close()


def excluir_registro_ponto(registro_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM registros_ponto WHERE id = {p}", (registro_id,))
    conn.commit()
    conn.close()


def atualizar_preferencia_escala_cuidador(cuidador_id, preferencia_escala):
    conn = _conn()
    cur = conn.cursor()
    try:
        cur.execute("ALTER TABLE cuidadores ADD COLUMN preferencia_escala TEXT DEFAULT ''")
    except Exception:
        pass
    cur.execute(
        "UPDATE cuidadores SET preferencia_escala = ? WHERE id = ?",
        (str(preferencia_escala or "").strip(), int(cuidador_id)),
    )
    conn.commit()
    conn.close()


def atualizar_pix_cuidador(cuidador_id, tipo_pix, chave_pix):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE cuidadores SET tipo_pix = {p}, chave_pix = {p} WHERE id = {p}",
        (tipo_pix, chave_pix, cuidador_id),
    )
    conn.commit()
    conn.close()


def atualizar_regra_recebimento_solicitacao(solicitacao_id, regra_recebimento):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE solicitacoes SET regra_recebimento_cuidador = {p} WHERE id = {p}",
        (regra_recebimento, solicitacao_id),
    )
    conn.commit()
    conn.close()


def atualizar_escala_financeiro_admin(
    solicitacao_id,
    modalidade,
    qtd_profissionais,
    qtd_plantoes,
    valor_total_cliente,
    valor_repasse_total,
    taxa_agencia_valor,
    multa_alteracao_valor=0.0,
    multa_reverter_cuidadores=1,
    multa_motivo="",
):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        UPDATE solicitacoes SET
            modalidade = {p},
            qtd_profissionais = {p},
            qtd_plantoes = {p},
            valor_total_cliente = {p},
            valor_repasse_total = {p},
            taxa_agencia_valor = {p},
            multa_alteracao_valor = {p},
            multa_reverter_cuidadores = {p},
            multa_motivo = {p}
        WHERE id = {p}
    """, (
        modalidade,
        int(qtd_profissionais),
        int(qtd_plantoes),
        float(valor_total_cliente),
        float(valor_repasse_total),
        float(taxa_agencia_valor),
        float(multa_alteracao_valor),
        1 if multa_reverter_cuidadores else 0,
        multa_motivo,
        solicitacao_id,
    ))
    conn.commit()
    conn.close()


def registrar_ocorrencia_plantao(
    solicitacao_id,
    cuidador_id,
    cuidador_nome,
    tipo_ocorrencia,
    ajuste_valor,
    justificativa,
):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        INSERT INTO ocorrencias_plantao (
            solicitacao_id, cuidador_id, cuidador_nome,
            tipo_ocorrencia, ajuste_valor, justificativa, criado_em
        ) VALUES ({', '.join([p]*7)})
    """, (
        solicitacao_id,
        cuidador_id,
        cuidador_nome,
        tipo_ocorrencia,
        float(ajuste_valor),
        justificativa,
        agora,
    ))
    conn.commit()
    conn.close()


def listar_ocorrencias_plantao(solicitacao_id=None):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    if solicitacao_id is not None:
        cur.execute(
            f"SELECT * FROM ocorrencias_plantao WHERE solicitacao_id = {p} ORDER BY id DESC",
            (solicitacao_id,),
        )
    else:
        cur.execute("SELECT * FROM ocorrencias_plantao ORDER BY id DESC")
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()
    return rows


def excluir_ocorrencia_plantao(ocorrencia_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM ocorrencias_plantao WHERE id = {p}", (ocorrencia_id,))
    conn.commit()
    conn.close()


def gerar_agenda_plantoes_contrato(
    solicitacao_id,
    cuidador_id,
    data_inicio_str,
    modalidade,
    qtd_plantoes_cuidador=15,
    valor_plantao=170.0,
    sobrescrever=False,
    offset_dias=0,
):
    """Gera automaticamente a agenda de plantões (dia sim, dia não) para escalas 12x36 ou 24x24."""
    from datetime import timedelta
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()

    cur.execute(
        f"SELECT COUNT(*) FROM agenda_plantoes WHERE solicitacao_id = {p} AND cuidador_id = {p}",
        (solicitacao_id, cuidador_id),
    )
    existente = cur.fetchone()[0]
    if existente > 0 and not sobrescrever:
        conn.close()
        return existente

    if sobrescrever:
        cur.execute(
            f"DELETE FROM agenda_plantoes WHERE solicitacao_id = {p} AND cuidador_id = {p}",
            (solicitacao_id, cuidador_id),
        )

    try:
        dt_base = datetime.strptime(str(data_inicio_str).strip(), "%d/%m/%Y")
    except Exception:
        dt_base = datetime.now()

    mod_txt = str(modalidade or "")
    if "24x24" in mod_txt:
        horario_prev = "24h seguidas (Escala 24x24)"
        passo_dias = 2
    elif "Noturno" in mod_txt:
        horario_prev = "19h00 – 07h00 (12x36 Noturno)"
        passo_dias = 2
    elif "Diurno" in mod_txt:
        horario_prev = "07h00 – 19h00 (12x36 Diurno)"
        passo_dias = 2
    elif "12x36" in mod_txt or "24h" in mod_txt:
        horario_prev = "12h (Escala 12x36)"
        passo_dias = 2
    else:
        horario_prev = "12h (Plantão Avulso)"
        passo_dias = 1

    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    for i in range(int(qtd_plantoes_cuidador)):
        dt_p = dt_base + timedelta(days=int(offset_dias) + (i * passo_dias))
        data_fmt = dt_p.strftime("%d/%m/%Y")
        cur.execute(f"""
            INSERT INTO agenda_plantoes (
                solicitacao_id, cuidador_id, data_plantao, horario_previsto,
                valor_plantao, status_dia, origem_marcacao, atualizado_em
            ) VALUES ({', '.join([p]*8)})
        """, (
            solicitacao_id,
            cuidador_id,
            data_fmt,
            horario_prev,
            float(valor_plantao),
            "Previsto",
            "Gerado",
            agora,
        ))

    conn.commit()
    conn.close()
    return int(qtd_plantoes_cuidador)


def listar_agenda_plantoes(solicitacao_id, cuidador_id=None):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    if cuidador_id is not None:
        cur.execute(
            f"SELECT * FROM agenda_plantoes WHERE solicitacao_id = {p} AND cuidador_id = {p} ORDER BY id ASC",
            (solicitacao_id, cuidador_id),
        )
    else:
        cur.execute(
            f"SELECT * FROM agenda_plantoes WHERE solicitacao_id = {p} ORDER BY cuidador_id ASC, id ASC",
            (solicitacao_id,),
        )
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()

    def _chave_data(r):
        ds = str(r.get("data_plantao") or "").strip()
        try:
            return (datetime.strptime(ds, "%d/%m/%Y"), int(r.get("id") or 0))
        except Exception:
            try:
                return (datetime.strptime(ds, "%Y-%m-%d"), int(r.get("id") or 0))
            except Exception:
                return (datetime.max, int(r.get("id") or 0))

    rows.sort(key=_chave_data)
    return rows


def atualizar_status_dia_agenda(agenda_id, novo_status, origem="Manual"):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE agenda_plantoes SET status_dia = {p}, origem_marcacao = {p}, atualizado_em = {p} WHERE id = {p}",
        (novo_status, origem, agora, agenda_id),
    )
    conn.commit()
    conn.close()


def marcar_checkout_na_agenda(solicitacao_id, cuidador_id, data_str=None):
    """Ao fazer Check-out Facial, risca automaticamente o dia na agenda (ou o próximo dia 'Previsto')."""
    p = _ph()
    if not data_str:
        data_str = datetime.now().strftime("%d/%m/%Y")
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"SELECT id FROM agenda_plantoes WHERE solicitacao_id = {p} AND cuidador_id = {p} AND data_plantao = {p} LIMIT 1",
        (solicitacao_id, cuidador_id, data_str),
    )
    row = cur.fetchone()
    if not row:
        cur.execute(
            f"SELECT id FROM agenda_plantoes WHERE solicitacao_id = {p} AND cuidador_id = {p} AND status_dia = 'Previsto' ORDER BY id ASC LIMIT 1",
            (solicitacao_id, cuidador_id),
        )
        row = cur.fetchone()
    marcado = False
    if row:
        cur.execute(
            f"UPDATE agenda_plantoes SET status_dia = 'Cumprido', origem_marcacao = 'Check-out Facial', atualizado_em = {p} WHERE id = {p}",
            (agora, row[0]),
        )
        marcado = True
    conn.commit()
    conn.close()
    return marcado


def verificar_conflito_horario_cuidador(cuidador_id, data_plantao, turno_ou_horario, excluir_solicitacao_id=None):
    """Retorna o registro de agenda conflitante caso o cuidador já esteja alocado na mesma data/turno."""
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"SELECT * FROM agenda_plantoes WHERE cuidador_id = {p} AND data_plantao = {p} AND status_dia != 'Falta'",
        (int(cuidador_id), str(data_plantao).strip()),
    )
    rows = _rows_to_dicts(cur, cur.fetchall())
    conn.close()

    alvo = str(turno_ou_horario or "").lower().strip()
    alvo_24 = "24h" in alvo or "24x24" in alvo
    if "diurno" in alvo:
        alvo_diu, alvo_not = True, False
    elif "noturno" in alvo:
        alvo_diu, alvo_not = False, True
    else:
        alvo_diu = alvo.startswith(("06h", "07h", "08h"))
        alvo_not = alvo.startswith(("18h", "19h", "20h"))

    for r in rows:
        if excluir_solicitacao_id is not None and int(r.get("solicitacao_id") or 0) == int(excluir_solicitacao_id):
            continue
        hr = str(r.get("horario_previsto") or "").lower().strip()
        hr_24 = "24h" in hr or "24x24" in hr
        if "diurno" in hr:
            hr_diu, hr_not = True, False
        elif "noturno" in hr:
            hr_diu, hr_not = False, True
        else:
            hr_diu = hr.startswith(("06h", "07h", "08h"))
            hr_not = hr.startswith(("18h", "19h", "20h"))

        if alvo_24 or hr_24:
            return r
        if (alvo_diu and hr_diu) or (alvo_not and hr_not):
            return r
        if hr == alvo and alvo != "":
            return r
    return None


def adicionar_dia_agenda_livre(solicitacao_id, cuidador_id, data_plantao, horario_previsto, valor_plantao=170.0, origem="Reserva Livre (Cuidador)"):
    """Adiciona uma data/turno livre na agenda de um contrato."""
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        INSERT INTO agenda_plantoes (
            solicitacao_id, cuidador_id, data_plantao, horario_previsto,
            valor_plantao, status_dia, origem_marcacao, atualizado_em
        ) VALUES ({', '.join([p]*8)})
    """, (
        int(solicitacao_id),
        int(cuidador_id),
        str(data_plantao).strip(),
        str(horario_previsto).strip(),
        float(valor_plantao),
        "Previsto",
        origem,
        agora,
    ))
    conn.commit()
    conn.close()


def atualizar_horario_dia_agenda(agenda_id, novo_horario, origem="Editado (Admin)"):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        f"UPDATE agenda_plantoes SET horario_previsto = {p}, origem_marcacao = {p}, atualizado_em = {p} WHERE id = {p}",
        (str(novo_horario).strip(), origem, agora, int(agenda_id)),
    )
    conn.commit()
    conn.close()


def gerar_agenda_periodo(
    solicitacao_id,
    cuidador_id,
    data_inicio_str,
    data_fim_str,
    horario_previsto,
    passo_dias=2,
    valor_plantao=170.0,
    origem="Período Flexível",
):
    """Gera plantões exatamente no intervalo [data_inicio, data_fim] com o passo escolhido (1=todos os dias, 2=dia sim/dia não)."""
    from datetime import timedelta

    dt_ini = datetime.strptime(str(data_inicio_str).strip(), "%d/%m/%Y")
    dt_fim = datetime.strptime(str(data_fim_str).strip(), "%d/%m/%Y")
    if dt_fim < dt_ini:
        dt_ini, dt_fim = dt_fim, dt_ini
    passo = max(1, int(passo_dias or 1))
    existentes = {
        str(r.get("data_plantao") or "").strip()
        for r in listar_agenda_plantoes(solicitacao_id, cuidador_id)
    }
    criados = 0
    atual = dt_ini
    while atual <= dt_fim:
        ds = atual.strftime("%d/%m/%Y")
        if ds not in existentes:
            adicionar_dia_agenda_livre(
                solicitacao_id,
                cuidador_id,
                ds,
                horario_previsto,
                valor_plantao=float(valor_plantao or 0.0),
                origem=origem,
            )
            criados += 1
        atual += timedelta(days=passo)
    return criados


def atualizar_valor_dia_agenda(agenda_id, novo_valor, origem="Editado (Admin)"):
    p = _ph()
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    conn = _get_conn()
    cur = conn.cursor()
    try:
        _nv = float(novo_valor)
        if _nv != _nv or _nv in (float("inf"), float("-inf")):
            _nv = 0.0
    except (TypeError, ValueError):
        _nv = 0.0
    cur.execute(
        f"UPDATE agenda_plantoes SET valor_plantao = {p}, origem_marcacao = {p}, atualizado_em = {p} WHERE id = {p}",
        (_nv, origem, agora, agenda_id),
    )
    conn.commit()
    conn.close()


def excluir_dia_agenda(agenda_id):
    p = _ph()
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM agenda_plantoes WHERE id = {p}", (int(agenda_id),))
    conn.commit()
    conn.close()
