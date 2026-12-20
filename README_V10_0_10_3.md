# CuidaBem — v10.0.10.3

Pacote limpo e organizado da versão **v10.0.10.3**.

## Melhorias da v10.0.10.3
- **Espelho do Admin com privilégio total em cada plantão:**
  - Agora exibe o **valor real de repasse (`R$`)** ao lado da data e turno, assim como no Portal da Cuidadora.
  - Permite **editar e salvar o valor (`💾`)** diretamente no card (inclusive `R$ 0,00`), gravando direto em `agenda_plantoes` com `origem="Admin Espelho"`.
  - Adiciona o botão **`🗑️ Excluir`** em cada dia para remover linhas erradas ou duplicadas com 1 clique, sem precisar sair do espelho.
- Mantém todas as melhorias da **v10.0.10.2** (card `Valor por Plantão` com repasse real, resumo da escala com valor ao lado de cada turno, valor `0.00` respeitado na planilha, filtro pela equipe atual `cuidadores_alocados`, limpeza de órfãos e blindagem contra `R$ nan`).

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.3/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub (substituindo o `app.py` da raiz) e dê **Reboot app** no Streamlit Cloud, ou execute:
   ```bash
   streamlit run app.py
   ```
