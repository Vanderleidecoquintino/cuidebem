import os
from typing import Optional
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel

from database import (
    init_db,
    criar_solicitacao,
    listar_solicitacoes,
    listar_diario,
    listar_registros_ponto,
    obter_cuidadores_por_ids,
)

# Garante que o banco (SQLite ou PostgreSQL/Supabase) está inicializado
init_db()

app = FastAPI(
    title="CuidaBem - API Ponte MV (Interoperabilidade)",
    description=(
        "Camada REST/JSON para integração entre a plataforma CuidaBem e "
        "sistemas hospitalares (ex.: Soul MV / MVPEP)."
    ),
    version="1.0.0",
)

# Em produção, defina MV_API_KEY nas variáveis de ambiente / Secrets
API_KEY_MV = os.environ.get("MV_API_KEY", "cuidabem-mv-homolog-2026")


def verificar_api_key(x_api_key: str = Header(..., description="Chave de integração")):
    if x_api_key != API_KEY_MV:
        raise HTTPException(status_code=401, detail="API Key inválida ou não autorizada.")
    return x_api_key


# ------------------------------------------------------------------------------
# SCHEMAS (Padrão de entrada JSON que o MV / Home Care enviaria)
# ------------------------------------------------------------------------------
class NovoAtendimentoMV(BaseModel):
    mv_cd_paciente: str
    mv_cd_atendimento: str
    familia_nome: str
    familia_cpf: str
    familia_telefone: str
    paciente_nome: str
    paciente_idade: Optional[str] = ""
    paciente_alergias: Optional[str] = ""
    cidade_atendimento: str = "Diadema"
    bairro_atendimento: str = "Centro"
    endereco_atendimento: str = ""
    modalidade: str = "Pacote Mensal 30 dias / 12h (Escala 12x36 - 2 Cuidadores)"
    qtd_plantoes: int = 30
    qtd_profissionais: int = 2
    data_inicio: str = "01/01/2027"
    observacoes_triagem: Optional[str] = "Alta hospitalar via integração MV"


def _buscar_contrato_por_id(contrato_id: int):
    for s in listar_solicitacoes():
        if int(s.get("id") or 0) == int(contrato_id):
            return s
    raise HTTPException(status_code=404, detail=f"Contrato #{contrato_id} não encontrado.")


# ------------------------------------------------------------------------------
# ROTAS PRINCIPAIS
# ------------------------------------------------------------------------------
@app.get("/health")
def health_check():
    return {"status": "online", "servico": "CuidaBem API Ponte MV"}


@app.post("/api/v1/mv/atendimentos", dependencies=[Depends(verificar_api_key)])
def receber_alta_mv(dados: NovoAtendimentoMV):
    """Recebe uma solicitação/alta do MV e cria o contrato pendente no painel CuidaBem."""
    obs = (
        f"[MV] Paciente: {dados.mv_cd_paciente} | "
        f"Atendimento: {dados.mv_cd_atendimento} | {dados.observacoes_triagem}"
    )
    contrato_id = criar_solicitacao(
        familia_nome=dados.familia_nome,
        familia_cpf=dados.familia_cpf,
        familia_telefone=dados.familia_telefone,
        cidade_atendimento=dados.cidade_atendimento,
        bairro_atendimento=dados.bairro_atendimento,
        paciente_nome=dados.paciente_nome,
        modalidade=dados.modalidade,
        qtd_plantoes=dados.qtd_plantoes,
        qtd_profissionais=dados.qtd_profissionais,
        data_inicio=dados.data_inicio,
        valor_repasse_total=0.0,
        taxa_agencia_valor=0.0,
        valor_total_cliente=0.0,
        observacoes_triagem=obs,
        endereco_atendimento=dados.endereco_atendimento,
        paciente_idade=dados.paciente_idade or "",
        paciente_alergias=dados.paciente_alergias or "",
    )
    return {
        "status": "criado",
        "cuidabem_contrato_id": contrato_id,
        "mv_cd_atendimento": dados.mv_cd_atendimento,
        "mensagem": "Atendimento enviado para a fila de alocação da CuidaBem.",
    }


@app.get("/api/v1/mv/contratos/{contrato_id}/diario", dependencies=[Depends(verificar_api_key)])
def consultar_diario_mv(contrato_id: int):
    """Devolve o Diário de Cuidados estruturado (separado de evolução clínica)."""
    sol = _buscar_contrato_por_id(contrato_id)
    registros = listar_diario(contrato_id)
    return {
        "cuidabem_contrato_id": contrato_id,
        "paciente_nome": sol.get("paciente_nome"),
        "alergias": sol.get("paciente_alergias") or "",
        "total_registros": len(registros),
        "registros": [
            {
                "id": r.get("id"),
                "horario": r.get("horario"),
                "evento": r.get("evento"),
                "observacao": r.get("observacao"),
                "profissional": r.get("cuidador_nome") or "Cuidador",
                "escopo": "Apoio à Vida Diária (CBO 5162-10)",
            }
            for r in registros
        ],
    }


@app.get("/api/v1/mv/contratos/{contrato_id}/presenca", dependencies=[Depends(verificar_api_key)])
def consultar_presenca_mv(contrato_id: int):
    """Devolve os check-ins/check-outs (sem expor a foto/selfie binária)."""
    sol = _buscar_contrato_por_id(contrato_id)
    pontos = listar_registros_ponto(contrato_id)
    return {
        "cuidabem_contrato_id": contrato_id,
        "paciente_nome": sol.get("paciente_nome"),
        "total_registros": len(pontos),
        "registros": [
            {
                "id": p.get("id"),
                "tipo": p.get("tipo_registro"),
                "data_hora": p.get("data_hora"),
                "profissional": p.get("cuidador_nome"),
                "localizacao_gps": p.get("localizacao_gps"),
                "observacao": p.get("observacao"),
                "possui_biometria_facial": bool(p.get("selfie_bytes")),
            }
            for p in pontos
        ],
    }


@app.get("/api/v1/mv/contratos/{contrato_id}/passagem-plantao", dependencies=[Depends(verificar_api_key)])
def consultar_passagem_plantao_mv(contrato_id: int):
    """Resumo consolidado para passagem de plantão (equivalente ao botão do app)."""
    sol = _buscar_contrato_por_id(contrato_id)
    equipe = obter_cuidadores_por_ids(sol.get("cuidadores_alocados", ""))
    diario = listar_diario(contrato_id)[:5]
    return {
        "cuidabem_contrato_id": contrato_id,
        "paciente_nome": sol.get("paciente_nome"),
        "status_contrato": sol.get("status_solicitacao"),
        "alergias": sol.get("paciente_alergias") or "Nenhuma informada",
        "equipe_alocada": [
            {
                "id": c.get("id"),
                "nome": c.get("nome"),
                "categoria": c.get("categoria_profissional") or "Cuidador (CBO 5162-10)",
                "coren": c.get("coren_numero") or "",
            }
            for c in equipe
        ],
        "ultimos_registros_diario": [
            {
                "horario": r.get("horario"),
                "evento": r.get("evento"),
                "observacao": r.get("observacao"),
                "profissional": r.get("cuidador_nome"),
            }
            for r in diario
        ],
    }
