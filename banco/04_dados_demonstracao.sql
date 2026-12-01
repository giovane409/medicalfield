-- 04_dados_demonstracao.sql: dados fictícios para a apresentação não começar com a base vazia
-- Rodar depois dos arquivos 01, 02 e 03:
--   psql -h localhost -U medicalfield -d medicalfield -f banco/04_dados_demonstracao.sql
--
-- Todas as pessoas e números são inventados.
-- Os ids são fixos e todo INSERT tem ON CONFLICT DO NOTHING: rodar duas vezes não duplica nada.
-- Os medicamentos dados em cada atendimento são achados pelo nome (os do 02 têm id sorteado).
-- created_at/updated_at ficam com a hora em que o script roda; assim o cliente recebe tudo no próximo "Receber dados".

-- ============ Medicamentos (além dos 5 do 02_dados_iniciais.sql) ============
INSERT INTO medicamento (id, nome, apresentacao) VALUES
  ('a0000000-0000-0000-0000-000000000001', 'Diazepam',        'ampola 5 mg/ml'),
  ('a0000000-0000-0000-0000-000000000002', 'Midazolam',       'ampola 5 mg/ml'),
  ('a0000000-0000-0000-0000-000000000003', 'Ondansetrona',    'ampola 2 mg/ml'),
  ('a0000000-0000-0000-0000-000000000004', 'Salbutamol',      'spray 100 mcg/dose'),
  ('a0000000-0000-0000-0000-000000000005', 'AAS',             'comprimido 100 mg'),
  ('a0000000-0000-0000-0000-000000000006', 'Atropina',        'ampola 0,25 mg/ml'),
  ('a0000000-0000-0000-0000-000000000007', 'Amiodarona',      'ampola 50 mg/ml'),
  ('a0000000-0000-0000-0000-000000000008', 'Furosemida',      'ampola 10 mg/ml'),
  ('a0000000-0000-0000-0000-000000000009', 'Naloxona',        'ampola 0,4 mg/ml'),
  ('a0000000-0000-0000-0000-000000000010', 'Cetoprofeno',     'ampola 100 mg/2 ml')
ON CONFLICT (id) DO NOTHING;

-- ============ Pessoas (pacientes) ============
-- profissional_id: quem cadastrou (ids fixos do 02: 1111 = Ana/CRM, 2222 = Bruno/COREN, 3333 = Carla/SOC)
INSERT INTO pessoa (id, nome, cpf, data_nascimento, sexo, telefone, email, profissional_id) VALUES
  ('b0000000-0000-0000-0000-000000000001', 'Marta Regina Klein',    '123.456.789-01', '1958-04-12', 'F', '(51) 99812-3344', NULL,                         '33333333-3333-3333-3333-333333333333'),
  ('b0000000-0000-0000-0000-000000000002', 'Rafael Dornelles',      '987.654.321-00', '1994-09-30', 'M', '(51) 98444-1020', 'rafael.dornelles@exemplo.com', '33333333-3333-3333-3333-333333333333'),
  ('b0000000-0000-0000-0000-000000000003', 'Luiza Fontana Becker',  NULL,             '2011-02-05', 'F', '(51) 99700-5566', NULL,                         '22222222-2222-2222-2222-222222222222'),
  ('b0000000-0000-0000-0000-000000000004', 'Osvaldo Petry',         '456.123.789-55', '1947-11-23', 'M', NULL,              NULL,                         '33333333-3333-3333-3333-333333333333'),
  ('b0000000-0000-0000-0000-000000000005', 'Vítima não identificada', NULL,           NULL,         'M', NULL,              NULL,                         '33333333-3333-3333-3333-333333333333'),
  ('b0000000-0000-0000-0000-000000000006', 'Camila Schneider',      '321.654.987-12', '1988-07-17', 'F', '(51) 99123-8899', 'camila.schneider@exemplo.com', '11111111-1111-1111-1111-111111111111')
ON CONFLICT (id) DO NOTHING;

-- ============ Prontuários (um por pessoa) ============
INSERT INTO prontuario (id, pessoa_id, tipo_sanguineo, alergias, comorbidades, observacoes, profissional_id) VALUES
  ('c0000000-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000001', 'A+',  'Dipirona',       'Hipertensão, diabetes tipo 2', 'Usa insulina NPH',                 '33333333-3333-3333-3333-333333333333'),
  ('c0000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', 'O+',  NULL,             NULL,                            NULL,                               '33333333-3333-3333-3333-333333333333'),
  ('c0000000-0000-0000-0000-000000000003', 'b0000000-0000-0000-0000-000000000003', 'B-',  'Penicilina',     'Asma',                          'Responsável: mãe, (51) 99700-5566', '22222222-2222-2222-2222-222222222222'),
  ('c0000000-0000-0000-0000-000000000004', 'b0000000-0000-0000-0000-000000000004', 'AB+', NULL,             'Insuficiência cardíaca',        'Marcapasso desde 2019',            '33333333-3333-3333-3333-333333333333'),
  ('c0000000-0000-0000-0000-000000000005', 'b0000000-0000-0000-0000-000000000005', NULL,  NULL,             NULL,                            'Sem documentos no local',          '33333333-3333-3333-3333-333333333333'),
  ('c0000000-0000-0000-0000-000000000006', 'b0000000-0000-0000-0000-000000000006', 'O-',  'Frutos do mar',  NULL,                            'Gestante, 28 semanas',             '11111111-1111-1111-1111-111111111111')
ON CONFLICT (id) DO NOTHING;

-- ============ Atendimentos ============
INSERT INTO atendimento (id, pessoa_id, data_hora, local,
                         pa_sistolica, pa_diastolica, freq_cardiaca, freq_respiratoria, temperatura, saturacao_o2, glicemia,
                         glasgow_ocular, glasgow_verbal, glasgow_motora, glasgow_total,
                         manchester, start, observacoes, profissional_id) VALUES
  ('d0000000-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000001', '2026-11-20 08:15-03', 'Rua Júlio de Castilhos, 410 - Lajeado',
   92, 60, 118, 24, 36.2, 94, 48,   3, 4, 6, 13,  'LARANJA', NULL,      'Hipoglicemia em casa. Glicose IV, melhora do nível de consciência.', '33333333-3333-3333-3333-333333333333'),
  ('d0000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', '2026-11-22 23:40-03', 'BR-386, km 350',
   130, 85, 104, 22, 36.5, 96, 110, 4, 5, 6, 15,  'AMARELO', 'AMARELO', 'Colisão moto x carro. Escoriações e dor em perna direita, imobilizado.', '33333333-3333-3333-3333-333333333333'),
  ('d0000000-0000-0000-0000-000000000003', 'b0000000-0000-0000-0000-000000000003', '2026-11-25 14:05-03', 'Escola Estadual, pátio - Estrela',
   110, 70, 128, 32, 36.8, 89, 95,  4, 5, 6, 15,  'LARANJA', NULL,      'Crise de asma durante educação física. Salbutamol com melhora da saturação.', '22222222-2222-2222-2222-222222222222'),
  ('d0000000-0000-0000-0000-000000000004', 'b0000000-0000-0000-0000-000000000004', '2026-11-27 06:50-03', 'Av. Benjamin Constant, 1200 - Lajeado',
   168, 102, 46, 20, 36.0, 91, 132, 3, 4, 5, 12,  'VERMELHO', NULL,     'Bradicardia e tontura. Atropina, monitorizado, levado ao hospital.', '33333333-3333-3333-3333-333333333333'),
  ('d0000000-0000-0000-0000-000000000005', 'b0000000-0000-0000-0000-000000000005', '2026-11-28 19:30-03', 'Enchente, bairro Navegantes - Arroio do Meio',
   100, 60, 112, 26, 35.1, 92, 88,  2, 3, 5, 10,  'VERMELHO', 'VERMELHO', 'Resgatado da água, hipotermia leve. Aquecido e encaminhado.', '33333333-3333-3333-3333-333333333333'),
  ('d0000000-0000-0000-0000-000000000006', 'b0000000-0000-0000-0000-000000000006', '2026-11-29 10:20-03', 'Supermercado, Centro - Lajeado',
   140, 90, 98, 18, 36.7, 98, 101,  4, 5, 6, 15,  'AMARELO', NULL,      'Mal-estar e náusea. Gestante, sem sangramento. Encaminhada à maternidade.', '11111111-1111-1111-1111-111111111111')
ON CONFLICT (id) DO NOTHING;

-- ============ Medicamentos dados em cada atendimento ============
INSERT INTO atendimento_medicamento (id, atendimento_id, medicamento_id, dose, via, horario) VALUES
  ('e0000000-0000-0000-0000-000000000001', 'd0000000-0000-0000-0000-000000000001',
   (SELECT id FROM medicamento WHERE nome = 'Glicose 50%' ORDER BY created_at LIMIT 1), '40 ml', 'intravenosa', '2026-11-20 08:25-03'),
  ('e0000000-0000-0000-0000-000000000002', 'd0000000-0000-0000-0000-000000000002',
   (SELECT id FROM medicamento WHERE nome = 'Cetoprofeno' ORDER BY created_at LIMIT 1), '100 mg', 'intravenosa', '2026-11-22 23:55-03'),
  ('e0000000-0000-0000-0000-000000000003', 'd0000000-0000-0000-0000-000000000002',
   (SELECT id FROM medicamento WHERE nome = 'Soro fisiológico' ORDER BY created_at LIMIT 1), '500 ml', 'intravenosa', '2026-11-22 23:50-03'),
  ('e0000000-0000-0000-0000-000000000004', 'd0000000-0000-0000-0000-000000000003',
   (SELECT id FROM medicamento WHERE nome = 'Salbutamol' ORDER BY created_at LIMIT 1), '4 jatos', 'inalatória', '2026-11-25 14:12-03'),
  ('e0000000-0000-0000-0000-000000000005', 'd0000000-0000-0000-0000-000000000004',
   (SELECT id FROM medicamento WHERE nome = 'Atropina' ORDER BY created_at LIMIT 1), '0,5 mg', 'intravenosa', '2026-11-27 07:00-03'),
  ('e0000000-0000-0000-0000-000000000006', 'd0000000-0000-0000-0000-000000000005',
   (SELECT id FROM medicamento WHERE nome = 'Soro fisiológico' ORDER BY created_at LIMIT 1), '500 ml aquecido', 'intravenosa', '2026-11-28 19:45-03'),
  ('e0000000-0000-0000-0000-000000000007', 'd0000000-0000-0000-0000-000000000006',
   (SELECT id FROM medicamento WHERE nome = 'Ondansetrona' ORDER BY created_at LIMIT 1), '4 mg', 'intravenosa', '2026-11-29 10:35-03')
ON CONFLICT (id) DO NOTHING;
