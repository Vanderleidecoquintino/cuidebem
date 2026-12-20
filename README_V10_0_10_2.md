# CuidaBem — v10.0.10.2

Pacote limpo e organizado da versão **v10.0.10.2**.

## Melhorias da v10.0.10.2
- **Card `Valor por Plantão` no Portal da Cuidadora mostra o repasse real:**
  - Em vez de exibir o valor bruto do contrato (ex.: R$ 350,00), agora lê os valores ativos reais em `agenda_plantoes` dessa cuidadora.
  - Se todos os plantões tiverem o mesmo valor, exibe esse valor (ex.: `R$ 160.00`). Se houver valores mistos (ex.: diária e 24h), exibe a faixa real (ex.: `R$ 160.00 – R$ 350.00`).
- **Valor de repasse exibido ao lado de cada turno no resumo da escala:**
  - Na `🗓️ Visão resumida da escala do contrato (por dia)`, cada linha agora traz o valor correspondente ao turno (ex.: `19/12 – Adriana (24h — R$ 350.00 ⏳)`).
- Mantém todas as correções da **v10.0.10.1** (valor `0.00` respeitado na planilha, filtro pela equipe atual `cuidadores_alocados`, botão de limpeza de registros órfãos, blindagem contra `R$ nan` e calendários sincronizados com as datas reais da agenda).

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.2/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub ou execute:
   ```bash
   streamlit run app.py
   ```
