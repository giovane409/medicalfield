-- 02_dados_iniciais.sql: dados para testar o login e o GET /medicamento
-- Rodar depois do 01_esquema.sql:
--   psql -h localhost -U medicalfield -d medicalfield -f banco/02_dados_iniciais.sql
--
-- Um profissional de cada tipo (D6). A senha dos três é: senha123
-- Os três hashes são diferentes mesmo com a mesma senha, porque o BCrypt sorteia um "sal"
-- novo a cada hash e guarda esse sal dentro do próprio hash (a parte depois de $2a$10$).
-- Esses hashes foram gerados com custo 10, o padrão do jBCrypt usado no Java.

INSERT INTO profissional (id, registro, tipo, nome, senha_hash) VALUES
  ('11111111-1111-1111-1111-111111111111', 'CRM-12345',  'CRM',        'Ana Souza',
   '$2a$10$gvLMvbBUqYaWKEPPsJpx0ewFhPo18DaRoxStUcrpYkjefgkjiCmQG'),
  ('22222222-2222-2222-2222-222222222222', 'COREN-9876', 'COREN',      'Bruno Lima',
   '$2a$10$Job0aZdjv6zU/aOqjxpHGuh.m1Va3kzR8ezlEjWsvQi9d6lJk.h4q'),
  ('33333333-3333-3333-3333-333333333333', 'SOC-0042',   'SOCORRISTA', 'Carla Mendes',
   '$2a$10$ShGBIDLgrMK.6j6mff9Anuk7kmHEEwQHjtD.aDpyOpn4BbZWW1Buq');

-- gen_random_uuid() já vem no PostgreSQL 13 ou mais novo.
INSERT INTO medicamento (id, nome, apresentacao) VALUES
  (gen_random_uuid(), 'Adrenalina',         'ampola 1 mg/ml'),
  (gen_random_uuid(), 'Dipirona',           'ampola 500 mg/ml'),
  (gen_random_uuid(), 'Morfina',            'ampola 10 mg/ml'),
  (gen_random_uuid(), 'Soro fisiológico',   'frasco 0,9% 500 ml'),
  (gen_random_uuid(), 'Glicose 50%',        'ampola 10 ml');
