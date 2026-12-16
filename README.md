# CuidaBem v2 — Plataforma Institucional + Back-end Administrativo

Versão com visual institucional formal, imagem de capa e painel administrativo completo (CMS, Curadoria, Financeiro e Gestão de Plantões).

## Estrutura do Projeto
- `.streamlit/config.toml`: Paleta institucional azul-marinho (`#1B4965`) e fundo claro (`#F8FAFC`).
- `app.py`: Aplicação principal com capa institucional, área da família, área do cuidador e back-end protegido por senha.
- `database.py`: Banco SQLite com tabelas de configurações (`site_config`), `cuidadores`, `plantoes` e `diario_plantao`.
- `pdf_generator.py`: Emissão de Termo de Intermediação em PDF com cabeçalho institucional.
- `assets/`: Coloque a imagem de capa gerada com o nome `capa.jpg` dentro desta pasta para exibi-la automaticamente na página inicial.

## Acesso ao Back-end
- Senha padrão inicial: `admin123` (recomenda-se configurar a variável de ambiente `ADMIN_PASSWORD` no Streamlit Cloud).
