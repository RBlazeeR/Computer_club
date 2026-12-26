-- ВНИМАНИЕ: скрипт рассчитан на первое заполнение пустых таблиц.
-- При повторном запуске могут появиться дубликаты.

-- 1. Должности
INSERT INTO positions (position_name, description) VALUES
('Администратор', 'Управление деятельностью компьютерного клуба'),
('Оператор', 'Обслуживание посетителей и контроль сеансов');

-- 2. Посетители
INSERT INTO visitors (full_name, birth_date, phone) VALUES
('Иванов Иван Иванович', '2002-04-15', '+79990000001'),
('Петров Пётр Сергеевич', '2001-08-20', '+79990000002'),
('Сидоров Алексей Андреевич', '2003-01-10', '+79990000003'),
('Смирнова Анна Олеговна', '2004-06-25', '+79990000004');

-- 3. Аккаунты
-- Значения password_hash демонстрационные, не являются реальными хешами паролей.
INSERT INTO accounts (visitor_id, login, password_hash, status) VALUES
(1, 'ivanov_01', 'demo_hash_001', 'active'),
(2, 'petrov_02', 'demo_hash_002', 'active'),
(3, 'sidorov_03', 'demo_hash_003', 'blocked'),
(4, 'smirnova_04', 'demo_hash_004', 'active');

-- 4. Сотрудники
INSERT INTO employees (full_name, phone, employment_date, position_id) VALUES
('Кузнецов Дмитрий Олегович', '+79991110001', '2024-03-01', 1),
('Васильев Максим Игоревич', '+79991110002', '2024-06-15', 2);

-- 5. Компьютеры
INSERT INTO computers
(inventory_number, computer_name, processor, video_card, ram, status)
VALUES
('PC-001', 'Игровой компьютер 1', 'AMD Ryzen 5 5600', 'NVIDIA GeForce RTX 3060', 16, 'working'),
('PC-002', 'Игровой компьютер 2', 'AMD Ryzen 5 5600', 'NVIDIA GeForce RTX 3060', 16, 'working'),
('PC-003', 'Игровой компьютер 3', 'Intel Core i5-12400F', 'NVIDIA GeForce RTX 4060', 32, 'working'),
('PC-004', 'Игровой компьютер 4', 'AMD Ryzen 5 3600', 'NVIDIA GeForce GTX 1660', 16, 'maintenance');

-- 6. Тарифы
INSERT INTO tariffs (tariff_name, price_per_hour, description) VALUES
('Стандарт', 100.00, 'Стандартный тариф'),
('Ночной', 80.00, 'Тариф для ночных посещений'),
('VIP', 150.00, 'Тариф для компьютеров повышенной производительности');

-- 7. Сеансы
-- Два завершённых сеанса и один активный.
INSERT INTO sessions
(account_id, computer_id, employee_id, tariff_id,
 started_at, ended_at, price_per_hour, total_cost, status)
VALUES
(2, 2, 2, 1,
 CURRENT_TIMESTAMP - INTERVAL '5 hours',
 CURRENT_TIMESTAMP - INTERVAL '3 hours',
 100.00, 200.00, 'completed'),

(4, 3, 1, 3,
 CURRENT_TIMESTAMP - INTERVAL '4 hours',
 CURRENT_TIMESTAMP - INTERVAL '2 hours',
 150.00, 300.00, 'completed'),

(1, 1, 2, 1,
 CURRENT_TIMESTAMP - INTERVAL '45 minutes',
 NULL,
 100.00, NULL, 'active');