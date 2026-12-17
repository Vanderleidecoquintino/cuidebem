-- Script de migração segura para Supabase (PostgreSQL) — CuidaBem v8.3
-- Rode no SQL Editor do Supabase caso já tenha dados salvos (não apaga nada).

ALTER TABLE cuidadores ADD COLUMN IF NOT EXISTS categoria_profissional TEXT DEFAULT 'Cuidador (CBO 5162-10)';
ALTER TABLE cuidadores ADD COLUMN IF NOT EXISTS coren_numero TEXT DEFAULT '';

ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS familia_email TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS familia_senha_hash TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS parentesco_responsavel TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS cep_atendimento TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS endereco_atendimento TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS complemento_atendimento TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS referencia_acesso TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS paciente_idade TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS paciente_alergias TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS paciente_equipamentos TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS contato_emergencia TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS plano_saude_ref TEXT DEFAULT '';
ALTER TABLE solicitacoes ADD COLUMN IF NOT EXISTS paciente_foto_bytes BYTEA;
