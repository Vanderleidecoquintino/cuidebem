# CuidaBem — v10.0.10.8

Pacote completo e organizado da versão **v10.0.10.8**.

## Alterações em relação à v10.0.10.7
- **`app.py`:**
  - **`st.expander` nas fichas da Agenda do Cuidador:** cada dia da agenda agora inicia recolhido (`expanded=False`) mostrando data, turno e status no cabeçalho, expandindo os controles ao clicar.
  - **`st.expander` nas fichas do Espelho do Admin:** cada dia do espelho agora inicia recolhido (`expanded=False`) exibindo data, turno, valor (`R$`) e status no cabeçalho, expandindo a edição de valor, status e exclusão ao clicar.
  - Mantém o visual leve (`Outfit` + `DM Sans`, barra superior clara, cartões limpos sem barra azul superior e alinhamento do menu lateral no celular).
  - Rótulo do menu lateral atualizado para **`v10.0.10.8`**.
- **`database.py`:** mantém `_get_conn()`, `_ph()` e migração automática de `preferencia_escala`.
- **`pdf_generator.py`:** mantido integralmente da base anterior.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.8/` no mesmo diretório do seu `cuidabem.db` (o banco não está incluído para proteger os seus dados locais).
2. Envie `app.py`, `database.py` e `pdf_generator.py` para a raiz do GitHub e faça **Reboot app** no Streamlit Cloud.
3. No navegador ou celular, faça um reload limpo para conferir as fichas recolhidas.
