
-- 1. Должности сотрудников
CREATE TABLE positions (
    position_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    position_name VARCHAR(80) NOT NULL UNIQUE,
    description TEXT
);

-- 2. Посетители
CREATE TABLE visitors (
    visitor_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    birth_date DATE,
    phone VARCHAR(20),
    registration_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Аккаунты посетителей
CREATE TABLE accounts (
    account_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    visitor_id INTEGER NOT NULL UNIQUE
        REFERENCES visitors(visitor_id) ON DELETE RESTRICT,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    creation_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'blocked'))
);

-- 4. Сотрудники
CREATE TABLE employees (
    employee_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20),
    employment_date DATE NOT NULL,
    position_id INTEGER NOT NULL
        REFERENCES positions(position_id) ON DELETE RESTRICT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 5. Компьютеры клуба
CREATE TABLE computers (
    computer_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inventory_number VARCHAR(30) NOT NULL UNIQUE,
    computer_name VARCHAR(50) NOT NULL,
    processor VARCHAR(100) NOT NULL,
    video_card VARCHAR(100) NOT NULL,
    ram INTEGER NOT NULL CHECK (ram > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'working'
        CHECK (status IN ('working', 'maintenance', 'faulty'))
);

-- 6. Тарифы
CREATE TABLE tariffs (
    tariff_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tariff_name VARCHAR(80) NOT NULL UNIQUE,
    price_per_hour NUMERIC(10,2) NOT NULL CHECK (price_per_hour >= 0),
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 7. Сеансы
CREATE TABLE sessions (
    session_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id INTEGER NOT NULL
        REFERENCES accounts(account_id) ON DELETE RESTRICT,
    computer_id INTEGER NOT NULL
        REFERENCES computers(computer_id) ON DELETE RESTRICT,
    employee_id INTEGER NOT NULL
        REFERENCES employees(employee_id) ON DELETE RESTRICT,
    tariff_id INTEGER NOT NULL
        REFERENCES tariffs(tariff_id) ON DELETE RESTRICT,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    price_per_hour NUMERIC(10,2) NOT NULL CHECK (price_per_hour >= 0),
    total_cost NUMERIC(10,2) CHECK (total_cost >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'cancelled')),

    CONSTRAINT session_time_check
        CHECK (ended_at IS NULL OR ended_at >= started_at),

    CONSTRAINT session_status_check
        CHECK (
            (status = 'active' AND ended_at IS NULL AND total_cost IS NULL)
            OR
            (status = 'completed' AND ended_at IS NOT NULL AND total_cost IS NOT NULL)
            OR
            (status = 'cancelled' AND ended_at IS NOT NULL)
        )
);

-- Один компьютер не может иметь два активных сеанса
CREATE UNIQUE INDEX one_active_session_per_computer
ON sessions(computer_id)
WHERE status = 'active';

-- Один аккаунт не может иметь два активных сеанса
CREATE UNIQUE INDEX one_active_session_per_account
ON sessions(account_id)
WHERE status = 'active';
