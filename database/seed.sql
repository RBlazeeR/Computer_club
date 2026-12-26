
-- ============================================================
-- ДЕМОНСТРАЦИОННОЕ НАПОЛНЕНИЕ БАЗЫ COMPUTER_CLUB
-- Период истории посещений: 2025–2026 годы
-- Скрипт рассчитан на пустую базу данных.
-- ============================================================

-- 1. Должности
INSERT INTO positions (position_name, description) VALUES
('Администратор', 'Управление деятельностью компьютерного клуба'),
('Оператор', 'Обслуживание посетителей и контроль сеансов');

-- 2. Посетители
INSERT INTO visitors (full_name, birth_date, phone, registration_date) VALUES
('Иванов Иван Иванович',       '2002-04-15', '+79990000001', '2025-01-10'),
('Петров Пётр Сергеевич',      '2001-08-20', '+79990000002', '2025-01-15'),
('Сидоров Алексей Андреевич',  '2003-01-10', '+79990000003', '2025-02-05'),
('Смирнова Анна Олеговна',     '2004-06-25', '+79990000004', '2025-02-18'),
('Кузнецов Дмитрий Павлович',  '2000-11-12', '+79990000005', '2025-03-03'),
('Попова Екатерина Игоревна',  '2002-09-08', '+79990000006', '2025-04-12'),
('Васильев Максим Романович',  '2001-03-22', '+79990000007', '2025-06-20'),
('Новикова Мария Сергеевна',   '2005-07-14', '+79990000008', '2025-09-11'),
('Морозов Артём Евгеньевич',   '2003-12-02', '+79990000009', '2026-01-17'),
('Волкова Дарья Андреевна',    '2004-02-19', '+79990000010', '2026-03-08'),
('Фёдоров Никита Олегович',    '2002-05-30', '+79990000011', '2026-06-14'),
('Алексеева Софья Дмитриевна', '2005-10-21', '+79990000012', '2026-09-02');

-- 3. Аккаунты
-- Хеши демонстрационные: для реального входа не предназначены.
INSERT INTO accounts (visitor_id, login, password_hash, status)
SELECT
    v.visitor_id,
    d.login,
    d.password_hash,
    d.status
FROM (
    VALUES
    ('Иванов Иван Иванович',       'ivanov_01',   'demo_hash_001', 'active'),
    ('Петров Пётр Сергеевич',      'petrov_02',   'demo_hash_002', 'active'),
    ('Сидоров Алексей Андреевич',  'sidorov_03',  'demo_hash_003', 'active'),
    ('Смирнова Анна Олеговна',     'smirnova_04', 'demo_hash_004', 'active'),
    ('Кузнецов Дмитрий Павлович',  'kuznetsov_05','demo_hash_005', 'active'),
    ('Попова Екатерина Игоревна',  'popova_06',   'demo_hash_006', 'active'),
    ('Васильев Максим Романович',  'vasiliev_07', 'demo_hash_007', 'active'),
    ('Новикова Мария Сергеевна',   'novikova_08', 'demo_hash_008', 'active'),
    ('Морозов Артём Евгеньевич',   'morozov_09',  'demo_hash_009', 'active'),
    ('Волкова Дарья Андреевна',    'volkova_10',  'demo_hash_010', 'active'),
    ('Фёдоров Никита Олегович',    'fedorov_11',  'demo_hash_011', 'blocked'),
    ('Алексеева Софья Дмитриевна', 'alekseeva_12','demo_hash_012', 'active')
) AS d(full_name, login, password_hash, status)
JOIN visitors v ON v.full_name = d.full_name;

-- 4. Сотрудники
INSERT INTO employees (full_name, phone, employment_date, position_id)
SELECT
    d.full_name,
    d.phone,
    d.employment_date,
    p.position_id
FROM (
    VALUES
    ('Кузнецов Дмитрий Олегович', '+79991110001', DATE '2024-03-01', 'Администратор'),
    ('Васильев Максим Игоревич',  '+79991110002', DATE '2024-06-15', 'Оператор')
) AS d(full_name, phone, employment_date, position_name)
JOIN positions p ON p.position_name = d.position_name;

-- 5. Компьютеры
INSERT INTO computers
(inventory_number, computer_name, processor, video_card, ram, status)
VALUES
('PC-001', 'Игровой компьютер 1', 'AMD Ryzen 5 5600', 'NVIDIA GeForce RTX 3060', 16, 'working'),
('PC-002', 'Игровой компьютер 2', 'AMD Ryzen 5 5600', 'NVIDIA GeForce RTX 3060', 16, 'working'),
('PC-003', 'Игровой компьютер 3', 'Intel Core i5-12400F', 'NVIDIA GeForce RTX 4060', 32, 'working'),
('PC-004', 'Игровой компьютер 4', 'AMD Ryzen 5 3600', 'NVIDIA GeForce GTX 1660', 16, 'maintenance');

-- 6. Тарифы
INSERT INTO tariffs (tariff_name, price_per_hour, description, is_active) VALUES
('Стандарт', 100.00, 'Стандартный тариф', TRUE),
('Ночной', 80.00, 'Тариф для ночных посещений', TRUE),
('VIP', 150.00, 'Тариф для компьютеров повышенной производительности', TRUE);

-- 7. История сеансов за 2025–2026 годы
-- Все сеансы завершены.
-- Данные связываются по логинам, инвентарным номерам,
-- ФИО сотрудников и названиям тарифов, а не по ID.

WITH demo_sessions (
    login,
    inventory_number,
    employee_name,
    tariff_name,
    started_at,
    duration_hours
) AS (
    VALUES
    ('ivanov_01',   'PC-001', 'Васильев Максим Игоревич',  'Стандарт', TIMESTAMP '2025-01-18 15:00:00', 2),
    ('petrov_02',   'PC-002', 'Кузнецов Дмитрий Олегович', 'VIP',      TIMESTAMP '2025-02-09 18:00:00', 3),
    ('sidorov_03',  'PC-003', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2025-03-14 22:00:00', 4),
    ('smirnova_04', 'PC-001', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2025-04-21 12:00:00', 2),
    ('kuznetsov_05','PC-002', 'Васильев Максим Игоревич',  'VIP',      TIMESTAMP '2025-05-17 16:00:00', 3),
    ('popova_06',   'PC-003', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2025-06-08 14:00:00', 2),
    ('vasiliev_07', 'PC-001', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2025-07-19 23:00:00', 5),
    ('novikova_08', 'PC-002', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2025-08-11 17:00:00', 3),
    ('ivanov_01',   'PC-003', 'Васильев Максим Игоревич',  'VIP',      TIMESTAMP '2025-09-23 19:00:00', 2),
    ('petrov_02',   'PC-001', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2025-10-12 13:00:00', 4),
    ('sidorov_03',  'PC-002', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2025-11-15 22:00:00', 3),
    ('smirnova_04', 'PC-003', 'Кузнецов Дмитрий Олегович', 'VIP',      TIMESTAMP '2025-12-20 16:00:00', 2),

    ('kuznetsov_05','PC-001', 'Васильев Максим Игоревич',  'Стандарт', TIMESTAMP '2026-01-13 15:00:00', 3),
    ('popova_06',   'PC-002', 'Кузнецов Дмитрий Олегович', 'VIP',      TIMESTAMP '2026-02-22 18:00:00', 2),
    ('vasiliev_07', 'PC-003', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2026-03-16 23:00:00', 4),
    ('novikova_08', 'PC-001', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2026-04-09 14:00:00', 2),
    ('morozov_09',  'PC-002', 'Васильев Максим Игоревич',  'VIP',      TIMESTAMP '2026-05-18 17:00:00', 3),
    ('volkova_10',  'PC-003', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2026-06-27 12:00:00', 4),
    ('fedorov_11',  'PC-001', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2026-07-11 22:00:00', 3),
    ('alekseeva_12','PC-002', 'Кузнецов Дмитрий Олегович', 'VIP',      TIMESTAMP '2026-08-20 19:00:00', 2),
    ('ivanov_01',   'PC-003', 'Васильев Максим Игоревич',  'Стандарт', TIMESTAMP '2026-09-14 16:00:00', 3),
    ('petrov_02',   'PC-001', 'Кузнецов Дмитрий Олегович', 'VIP',      TIMESTAMP '2026-10-18 18:00:00', 2),
    ('morozov_09',  'PC-002', 'Васильев Максим Игоревич',  'Ночной',   TIMESTAMP '2026-11-07 23:00:00', 4),
    ('volkova_10',  'PC-003', 'Кузнецов Дмитрий Олегович', 'Стандарт', TIMESTAMP '2026-12-12 15:00:00', 3)
)

INSERT INTO sessions (
    account_id,
    computer_id,
    employee_id,
    tariff_id,
    started_at,
    ended_at,
    price_per_hour,
    total_cost,
    status
)
SELECT
    a.account_id,
    c.computer_id,
    e.employee_id,
    t.tariff_id,
    d.started_at,
    d.started_at + d.duration_hours * INTERVAL '1 hour',
    t.price_per_hour,
    d.duration_hours * t.price_per_hour,
    'completed'
FROM demo_sessions d
JOIN accounts a ON a.login = d.login
JOIN computers c ON c.inventory_number = d.inventory_number
JOIN employees e ON e.full_name = d.employee_name
JOIN tariffs t ON t.tariff_name = d.tariff_name;
-- ============================================================
-- 8. Дополнительные сеансы
-- ============================================================

-- 8.1. Активный сеанс: посетитель сейчас играет.
INSERT INTO sessions (
    account_id,
    computer_id,
    employee_id,
    tariff_id,
    started_at,
    ended_at,
    price_per_hour,
    total_cost,
    status
)
SELECT
    a.account_id,
    c.computer_id,
    e.employee_id,
    t.tariff_id,
    CURRENT_TIMESTAMP - INTERVAL '45 minutes',
    NULL,
    t.price_per_hour,
    NULL,
    'active'
FROM accounts a
JOIN computers c ON c.inventory_number = 'PC-001'
JOIN employees e ON e.full_name = 'Васильев Максим Игоревич'
JOIN tariffs t ON t.tariff_name = 'Стандарт'
WHERE a.login = 'alekseeva_12';

-- 8.2. Завершённый сеанс продолжительностью ровно 3 часа.
INSERT INTO sessions (
    account_id,
    computer_id,
    employee_id,
    tariff_id,
    started_at,
    ended_at,
    price_per_hour,
    total_cost,
    status
)
SELECT
    a.account_id,
    c.computer_id,
    e.employee_id,
    t.tariff_id,
    CURRENT_TIMESTAMP - INTERVAL '4 hours',
    CURRENT_TIMESTAMP - INTERVAL '1 hour',
    t.price_per_hour,
    t.price_per_hour * 3,
    'completed'
FROM accounts a
JOIN computers c ON c.inventory_number = 'PC-002'
JOIN employees e ON e.full_name = 'Кузнецов Дмитрий Олегович'
JOIN tariffs t ON t.tariff_name = 'VIP'
WHERE a.login = 'morozov_09';
