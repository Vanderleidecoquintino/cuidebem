# CuidaBem — v10.0.1

Pacote limpo e organizado da versão **v10.0.1**.

## O que está incluso nesta versão
- **Combo de Plano / Modalidade (`st.selectbox`)** no Admin e na Área da Família, incluindo **Escala Personalizada / Variável (sob medida)**.
- **Divisão automática por cuidador** (quantidade de plantões e repasse estimado por profissional).
- **Preferência de Escala / Disponibilidade** na Área do Cuidador (`preferencia_escala` salva no SQLite sem apagar dados existentes).
- **Botão `➕ Adicionar dia avulso`** direto na agenda do cuidador (para datas extras/coberturas como 31/12 e 02/01).
- **Visão resumida por dia** (ordem cronológica) no Admin e na Área do Cuidador.
- **Sincronização automática** da agenda alternada (Ímpar/Par) ao salvar a escala no Admin.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.1/` no mesmo local do seu `cuidabem.db` (o banco não está incluso neste zip para proteger seus dados locais).
2. Suba os arquivos para o GitHub ou execute:
   ```bash
   streamlit run app.py
   ```
