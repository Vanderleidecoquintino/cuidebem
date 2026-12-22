# CuidaBem — v10.0.10.6

Pacote completo e organizado da versão **v10.0.10.6**.

## Alterações em relação à v10.0.10.5
- **`app.py`:**
  - **Cartões limpos:** removida a barra azul superior (`border-top: 4px solid #1B4965`) dos cartões `.pillar-card`, deixando o visual limpo igual ao cartão *Quem Somos*.
  - **Título em tamanho médio:** `.hero-title` ajustado de `2.05rem` para `1.45rem` e título do banner *"Cuidado Humanizado e Gerenciado"* ajustado para `1.35rem`.
  - **Carregamento direto das fontes:** trocado `@import` por tags `<link>` do Google Fonts (`Outfit` + `DM Sans`) para garantir aplicação real no Streamlit Cloud / celular.
  - Rótulo do menu lateral atualizado para **`v10.0.10.6`**.
- **`database.py`:** mantém `_get_conn()`, `_ph()` e migração automática de `preferencia_escala`.
- **`pdf_generator.py`:** mantido integralmente da base anterior.

## Como atualizar
1. Extraia a pasta `cuidabem_v10.0.10.6/` no mesmo diretório do seu `cuidabem.db` (o banco não está incluído para proteger os seus dados locais).
2. Envie `app.py`, `database.py` e `pdf_generator.py` para a raiz do GitHub e faça **Reboot app** no Streamlit Cloud.
3. No navegador/celular, faça um reload limpo (`Ctrl+F5` ou limpar cache) para ver o novo visual.
