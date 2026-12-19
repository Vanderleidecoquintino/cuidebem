# CuidaBem — v10.0.2

Pacote limpo e organizado da versão **v10.0.2**.

## Novidades da v10.0.2
- **Ordenação cronológica automática:** `listar_agenda_plantoes` ordena sempre as datas da mais antiga para a mais nova (`30/12`, `31/12`, `01/01`, `02/01`...). Editar ou adicionar um dia encaixa ele automaticamente no lugar certo.
- **Botão `🔓 Liberar Data (remover sem marcar falta)`:** remove/libera a data direto no card do cuidador sem registrar falta e sem sujar o financeiro.
- **Gerador de Período Flexível (`Data Início → Data Fim`):** disponível tanto na Área do Cuidador quanto no Admin. Permite gerar exatamente o intervalo desejado (ex.: `01/01` a `10/01` ou `19/12` a `05/01`) em frequência `Dia sim, dia não` ou `Todos os dias seguidos`.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.2/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub ou execute:
   ```bash
   streamlit run app.py
   ```
