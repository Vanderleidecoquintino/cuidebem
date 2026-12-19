# CuidaBem — v10.0.5

Pacote limpo e organizado da versão **v10.0.5**.

## Novidades da v10.0.5
- **Calendários direto na Escala Personalizada / Variável (Admin):** em **`1. Editar Escala & Valores do Contrato`**, ao selecionar **`Escala Personalizada / Variável`**, agora aparecem diretamente os dois calendários **`📅 Data de início (entrada)`** e **`📅 Data de fim (saída)`**, a escolha de **frequência** (`Dia sim, dia não` ou `Todos os dias seguidos`) e o **turno** (`Diurno`, `Noturno` ou `24h seguidas`).
- **Cálculo automático de plantões & alocação da equipe:** o sistema calcula automaticamente a `Qtd. Plantões` do período e, ao clicar em **`💾 Salvar Escala & Multa`**, já aloca todas as datas em ordem cronológica para os cuidadores da equipe (alternando automaticamente quando em `Dia sim, dia não`).
- Mantém todas as melhorias da **v10.0.4**: visão resumida completa com turno e status (`✅`, `❌`, `⏳`), ordenação cronológica em `listar_agenda_plantoes` e botão **`🔓 Liberar Data (remover sem marcar falta)`**.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.5/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub ou execute:
   ```bash
   streamlit run app.py
   ```
