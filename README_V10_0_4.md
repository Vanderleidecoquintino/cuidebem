# CuidaBem — v10.0.4

Pacote limpo e organizado da versão **v10.0.4**.

## Novidades da v10.0.4
- **Visão resumida completa (Área do Cuidador e Admin):** agora exibe em ordem cronológica, além da data e do primeiro nome do cuidador, o **turno** (`Diurno`, `Noturno`, `24h` ou personalizado) e o **ícone de status** (`✅` Cumprido, `❌` Falta, `⏳` Previsto), por exemplo: **`30/12`** – Adriana (Diurno ✅).
- Mantém todas as melhorias da **v10.0.3**: ordenação cronológica em `listar_agenda_plantoes`, botão **`🔓 Liberar Data (remover sem marcar falta)`** e **Gerador de Período Flexível (`Data Início → Data Fim`)**.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.4/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub ou execute:
   ```bash
   streamlit run app.py
   ```
