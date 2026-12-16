# CuidaBem MVP (Python + Streamlit)

Protótipo funcional de plataforma de intermediação e curadoria técnica de cuidadores (CBO 5162-10).

## Funcionalidades incluídas
- **Triagem Inteligente com Trava Clínica:** Bloqueia solicitações de procedimentos privativos da enfermagem (Lei nº 7.498/1986).
- **Cadastro de Cuidadores com Upload:** Envio de foto de perfil e certificado/documento armazenados no SQLite.
- **Painel de Curadoria Técnica (Admin):** Visualização da foto, download do documento anexado e aprovação/recusa.
- **Geração de Termo / Contrato em PDF:** Emissão imediata do comprovante de intermediação com cláusulas de escopo legal.
- **Diário do Plantão em Tempo Real:** Registro de rotina pelo cuidador e visualização pela família.

## Como rodar
```bash
pip install -r requirements.txt
streamlit run app.py
```
