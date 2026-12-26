
from datetime import date
from decimal import Decimal, InvalidOperation

import psycopg2
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash

from config import Config


app = Flask(__name__)
app.secret_key = Config.SECRET_KEY


def get_db_connection():
    return psycopg2.connect(
        **Config.get_db_config(),
        cursor_factory=RealDictCursor
    )


# ============================================================
# ГЛАВНАЯ СТРАНИЦА
# ============================================================

@app.route("/")
def index():
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM visitors
            """)
            visitors_count = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM computers
            """)
            computers_count = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM sessions
                WHERE status = 'active'
            """)
            active_sessions = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COALESCE(SUM(total_cost), 0) AS revenue
                FROM sessions
                WHERE status = 'completed'
            """)
            revenue = cursor.fetchone()["revenue"]

        return render_template(
            "index.html",
            visitors_count=visitors_count,
            computers_count=computers_count,
            active_sessions=active_sessions,
            revenue=revenue
        )

    finally:
        conn.close()


# ============================================================
# ПОСЕТИТЕЛИ
# ============================================================

@app.route("/visitors")
def visitors():
    search_query = request.args.get("q", "").strip()
    search_pattern = f"%{search_query}%"

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    v.visitor_id,
                    v.full_name,
                    v.phone,
                    a.account_id,
                    a.login,
                    a.status
                FROM visitors v
                LEFT JOIN accounts a
                    ON a.visitor_id = v.visitor_id
                WHERE
                    v.full_name ILIKE %s
                    OR COALESCE(a.login, '') ILIKE %s
                ORDER BY v.visitor_id
            """, (search_pattern, search_pattern))

            data = cursor.fetchall()

        return render_template(
            "visitors.html",
            visitors=data,
            search_query=search_query
        )

    finally:
        conn.close()


@app.route("/visitors/add", methods=["POST"])
def add_visitor():
    full_name = request.form.get("full_name", "").strip()
    birth_date = request.form.get("birth_date") or None
    phone = request.form.get("phone", "").strip() or None
    login = request.form.get("login", "").strip()
    password = request.form.get("password", "")

    if not full_name or not login or len(password) < 8:
        flash(
            "Заполните обязательные поля. "
            "Пароль должен содержать минимум 8 символов.",
            "error"
        )
        return redirect(url_for("visitors"))

    password_hash = generate_password_hash(password)
    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO visitors (
                        full_name,
                        birth_date,
                        phone
                    )
                    VALUES (%s, %s, %s)
                    RETURNING visitor_id
                """, (full_name, birth_date, phone))

                visitor_id = cursor.fetchone()["visitor_id"]

                cursor.execute("""
                    INSERT INTO accounts (
                        visitor_id,
                        login,
                        password_hash
                    )
                    VALUES (%s, %s, %s)
                """, (visitor_id, login, password_hash))

        flash(
            "Посетитель и его аккаунт успешно добавлены!",
            "success"
        )

    except psycopg2.IntegrityError:
        flash(
            "Не удалось добавить посетителя. "
            "Возможно, такой логин уже существует.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("visitors"))


@app.route("/accounts/toggle/<int:account_id>", methods=["POST"])
def toggle_account(account_id):
    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE accounts
                    SET status = CASE
                        WHEN status = 'active' THEN 'blocked'
                        ELSE 'active'
                    END
                    WHERE account_id = %s
                    RETURNING status
                """, (account_id,))

                account = cursor.fetchone()

                if account:
                    if account["status"] == "blocked":
                        flash("Аккаунт заблокирован.", "success")
                    else:
                        flash("Аккаунт разблокирован.", "success")
                else:
                    flash("Аккаунт не найден.", "error")

    finally:
        conn.close()

    return redirect(url_for("visitors"))


# ============================================================
# КОМПЬЮТЕРЫ
# ============================================================

@app.route("/computers")
def computers():
    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()

    allowed_statuses = {
        "available",
        "occupied",
        "maintenance",
        "faulty"
    }

    if selected_status not in allowed_statuses:
        selected_status = ""

    search_pattern = f"%{search_query}%"

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    c.*,
                    CASE
                        WHEN c.status = 'maintenance'
                            THEN 'maintenance'
                        WHEN c.status = 'faulty'
                            THEN 'faulty'
                        WHEN EXISTS (
                            SELECT 1
                            FROM sessions s
                            WHERE s.computer_id = c.computer_id
                              AND s.status = 'active'
                        )
                            THEN 'occupied'
                        ELSE 'available'
                    END AS availability
                FROM computers c
                WHERE
                    (
                        c.computer_name ILIKE %s
                        OR c.inventory_number ILIKE %s
                    )
                    AND (
                        %s = ''
                        OR (
                            %s = 'available'
                            AND c.status = 'working'
                            AND NOT EXISTS (
                                SELECT 1
                                FROM sessions s
                                WHERE s.computer_id = c.computer_id
                                  AND s.status = 'active'
                            )
                        )
                        OR (
                            %s = 'occupied'
                            AND c.status = 'working'
                            AND EXISTS (
                                SELECT 1
                                FROM sessions s
                                WHERE s.computer_id = c.computer_id
                                  AND s.status = 'active'
                            )
                        )
                        OR (
                            %s = 'maintenance'
                            AND c.status = 'maintenance'
                        )
                        OR (
                            %s = 'faulty'
                            AND c.status = 'faulty'
                        )
                    )
                ORDER BY c.computer_id
            """, (
                search_pattern,
                search_pattern,
                selected_status,
                selected_status,
                selected_status,
                selected_status,
                selected_status
            ))

            data = cursor.fetchall()

        return render_template(
            "computers.html",
            computers=data,
            search_query=search_query,
            selected_status=selected_status
        )

    finally:
        conn.close()
@app.route("/computers/edit/<int:computer_id>", methods=["GET", "POST"])
def edit_computer(computer_id):
    conn = get_db_connection()

    try:
        if request.method == "POST":
            inventory_number = request.form.get("inventory_number", "").strip()
            computer_name = request.form.get("computer_name", "").strip()
            processor = request.form.get("processor", "").strip()
            video_card = request.form.get("video_card", "").strip()
            ram_value = request.form.get("ram", "").strip()
            status = request.form.get("status", "").strip()

            if not all([
                inventory_number,
                computer_name,
                processor,
                video_card,
                ram_value
            ]):
                flash("Заполните все поля.", "error")
                return redirect(url_for("edit_computer", computer_id=computer_id))

            try:
                ram = int(ram_value)
                if ram <= 0:
                    raise ValueError
            except ValueError:
                flash("Объём оперативной памяти должен быть положительным целым числом.", "error")
                return redirect(url_for("edit_computer", computer_id=computer_id))

            if status not in ("working", "maintenance", "faulty"):
                flash("Выбрано недопустимое техническое состояние.", "error")
                return redirect(url_for("edit_computer", computer_id=computer_id))

            with conn:
                with conn.cursor() as cursor:
                    # Блокируем компьютер на время проверки и обновления.
                    cursor.execute("""
                        SELECT computer_id
                        FROM computers
                        WHERE computer_id = %s
                        FOR UPDATE
                    """, (computer_id,))

                    computer = cursor.fetchone()

                    if not computer:
                        flash("Компьютер не найден.", "error")
                        return redirect(url_for("computers"))

                    # Не разрешаем менять компьютер во время активного сеанса.
                    cursor.execute("""
                        SELECT session_id
                        FROM sessions
                        WHERE computer_id = %s
                          AND status = 'active'
                        LIMIT 1
                    """, (computer_id,))

                    active_session = cursor.fetchone()

                    if active_session:
                        flash(
                            "Нельзя редактировать компьютер, пока на нём идёт активный сеанс.",
                            "error"
                        )
                        return redirect(url_for("computers"))

                    cursor.execute("""
                        UPDATE computers
                        SET
                            inventory_number = %s,
                            computer_name = %s,
                            processor = %s,
                            video_card = %s,
                            ram = %s,
                            status = %s
                        WHERE computer_id = %s
                    """, (
                        inventory_number,
                        computer_name,
                        processor,
                        video_card,
                        ram,
                        status,
                        computer_id
                    ))

                flash("Данные компьютера успешно обновлены.", "success")

            return redirect(url_for("computers"))

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM computers
                WHERE computer_id = %s
            """, (computer_id,))

            computer = cursor.fetchone()

        if not computer:
            flash("Компьютер не найден.", "error")
            return redirect(url_for("computers"))

        return render_template(
            "edit_computer.html",
            computer=computer
        )

    except psycopg2.IntegrityError:
        conn.rollback()
        flash(
            "Такой инвентарный номер уже используется.",
            "error"
        )
        return redirect(url_for("edit_computer", computer_id=computer_id))

    finally:
        conn.close()

@app.route("/computers/add", methods=["POST"])
def add_computer():
    inventory_number = request.form.get("inventory_number", "").strip()
    computer_name = request.form.get("computer_name", "").strip()
    processor = request.form.get("processor", "").strip()
    video_card = request.form.get("video_card", "").strip()
    ram_value = request.form.get("ram", "").strip()
    status = request.form.get("status", "working").strip()

    if not all([
        inventory_number,
        computer_name,
        processor,
        video_card,
        ram_value
    ]):
        flash("Заполните все поля.", "error")
        return redirect(url_for("computers"))

    try:
        ram = int(ram_value)
        if ram <= 0:
            raise ValueError
    except ValueError:
        flash("Объём оперативной памяти должен быть положительным числом.", "error")
        return redirect(url_for("computers"))

    if status not in ("working", "maintenance", "faulty"):
        flash("Выбрано недопустимое техническое состояние.", "error")
        return redirect(url_for("computers"))

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO computers (
                        inventory_number,
                        computer_name,
                        processor,
                        video_card,
                        ram,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    inventory_number,
                    computer_name,
                    processor,
                    video_card,
                    ram,
                    status
                ))

        flash("Компьютер успешно добавлен!", "success")

    except psycopg2.IntegrityError:
        flash(
            "Не удалось добавить компьютер. "
            "Возможно, такой инвентарный номер уже существует.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("computers"))
# ============================================================
# СОТРУДНИКИ
# ============================================================

@app.route("/employees")
def employees():
    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "active").strip()

    if selected_status not in ("active", "archived", "all"):
        selected_status = "active"

    search_pattern = f"%{search_query}%"

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    e.employee_id,
                    e.full_name,
                    e.phone,
                    e.employment_date,
                    e.position_id,
                    e.is_active,
                    p.position_name
                FROM employees e
                JOIN positions p
                    ON p.position_id = e.position_id
                WHERE
                    e.full_name ILIKE %s
                    AND (
                        %s = 'all'
                        OR (%s = 'active' AND e.is_active = TRUE)
                        OR (%s = 'archived' AND e.is_active = FALSE)
                    )
                ORDER BY e.is_active DESC, e.full_name
            """, (
                search_pattern,
                selected_status,
                selected_status,
                selected_status
            ))

            employees_list = cursor.fetchall()

            cursor.execute("""
                SELECT position_id, position_name
                FROM positions
                ORDER BY position_name
            """)
            positions_list = cursor.fetchall()

        return render_template(
            "employees.html",
            employees=employees_list,
            positions=positions_list,
            search_query=search_query,
            selected_status=selected_status
        )

    finally:
        conn.close()


@app.route("/employees/add", methods=["POST"])
def add_employee():
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip() or None
    employment_date = request.form.get("employment_date", "").strip()
    position_id = request.form.get("position_id", "").strip()

    if not full_name or not employment_date or not position_id:
        flash(
            "Заполните ФИО, дату трудоустройства и должность.",
            "error"
        )
        return redirect(url_for("employees"))

    try:
        date.fromisoformat(employment_date)
        position_id = int(position_id)

        if position_id <= 0:
            raise ValueError

    except ValueError:
        flash("Проверьте дату трудоустройства и выбранную должность.", "error")
        return redirect(url_for("employees"))

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO employees (
                        full_name,
                        phone,
                        employment_date,
                        position_id,
                        is_active
                    )
                    VALUES (%s, %s, %s, %s, TRUE)
                """, (
                    full_name,
                    phone,
                    employment_date,
                    position_id
                ))

        flash("Сотрудник успешно добавлен.", "success")

    except psycopg2.IntegrityError:
        flash(
            "Не удалось добавить сотрудника. "
            "Проверьте выбранную должность.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("employees"))


@app.route(
    "/employees/archive/<int:employee_id>",
    methods=["POST"]
)
def archive_employee(employee_id):
    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE employees
                    SET is_active = FALSE
                    WHERE employee_id = %s
                      AND is_active = TRUE
                    RETURNING employee_id
                """, (employee_id,))

                result = cursor.fetchone()

                if result:
                    flash(
                        "Сотрудник перемещён в архив. "
                        "История его сеансов сохранена.",
                        "success"
                    )
                else:
                    flash(
                        "Активный сотрудник не найден.",
                        "error"
                    )

    finally:
        conn.close()

    return redirect(url_for("employees"))


@app.route(
    "/employees/restore/<int:employee_id>",
    methods=["POST"]
)
def restore_employee(employee_id):
    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE employees
                    SET is_active = TRUE
                    WHERE employee_id = %s
                      AND is_active = FALSE
                    RETURNING employee_id
                """, (employee_id,))

                result = cursor.fetchone()

                if result:
                    flash("Сотрудник восстановлен.", "success")
                else:
                    flash(
                        "Архивный сотрудник не найден.",
                        "error"
                    )

    finally:
        conn.close()

    return redirect(url_for("employees"))


# ============================================================
# ТАРИФЫ
# ============================================================

@app.route("/tariffs")
def tariffs():
    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "all").strip()

    if selected_status not in ("all", "active", "inactive"):
        selected_status = "all"

    search_pattern = f"%{search_query}%"

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    tariff_id,
                    tariff_name,
                    price_per_hour,
                    description,
                    is_active
                FROM tariffs
                WHERE
                    tariff_name ILIKE %s
                    AND (
                        %s = 'all'
                        OR (%s = 'active' AND is_active = TRUE)
                        OR (%s = 'inactive' AND is_active = FALSE)
                    )
                ORDER BY tariff_id
            """, (
                search_pattern,
                selected_status,
                selected_status,
                selected_status
            ))

            tariffs_list = cursor.fetchall()

        return render_template(
            "tariffs.html",
            tariffs=tariffs_list,
            search_query=search_query,
            selected_status=selected_status
        )

    finally:
        conn.close()


@app.route("/tariffs/add", methods=["POST"])
def add_tariff():
    tariff_name = request.form.get("tariff_name", "").strip()
    price_per_hour = request.form.get("price_per_hour", "").strip()
    description = request.form.get("description", "").strip()

    if not tariff_name or not price_per_hour:
        flash("Заполните название и стоимость тарифа.", "error")
        return redirect(url_for("tariffs"))

    try:
        price = Decimal(price_per_hour.replace(",", "."))

        if not price.is_finite() or price <= 0:
            raise InvalidOperation

    except InvalidOperation:
        flash("Стоимость должна быть положительным числом.", "error")
        return redirect(url_for("tariffs"))

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO tariffs (
                        tariff_name,
                        price_per_hour,
                        description,
                        is_active
                    )
                    VALUES (%s, %s, %s, TRUE)
                """, (
                    tariff_name,
                    price,
                    description or None
                ))

        flash("Тариф успешно добавлен.", "success")

    except psycopg2.IntegrityError:
        flash(
            "Не удалось добавить тариф. Возможно, такое название уже существует.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("tariffs"))

@app.route('/tariffs/edit/<int:tariff_id>', methods=['GET', 'POST'])
def edit_tariff(tariff_id):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        if request.method == 'POST':
            tariff_name = request.form.get('tariff_name', '').strip()
            price_value = request.form.get('price_per_hour', '').strip()
            description = request.form.get('description', '').strip()

            if not tariff_name:
                flash('Введите название тарифа.', 'error')
                return redirect(url_for('edit_tariff', tariff_id=tariff_id))

            if len(tariff_name) > 80:
                flash('Название тарифа не должно превышать 80 символов.', 'error')
                return redirect(url_for('edit_tariff', tariff_id=tariff_id))

            try:
                price_per_hour = Decimal(price_value.replace(',', '.'))
            except (InvalidOperation, ValueError):
                flash('Введите корректную стоимость тарифа.', 'error')
                return redirect(url_for('edit_tariff', tariff_id=tariff_id))

            if not price_per_hour.is_finite() or price_per_hour <= 0:
                flash('Стоимость тарифа должна быть положительным числом.', 'error')
                return redirect(url_for('edit_tariff', tariff_id=tariff_id))

            cursor.execute("""
                UPDATE tariffs
                SET tariff_name = %s,
                    price_per_hour = %s,
                    description = %s
                WHERE tariff_id = %s
            """, (tariff_name, price_per_hour, description, tariff_id))

            if cursor.rowcount == 0:
                conn.rollback()
                flash('Тариф не найден.', 'error')
                return redirect(url_for('tariffs'))

            conn.commit()
            flash('Тариф успешно обновлён.', 'success')
            return redirect(url_for('tariffs'))

        cursor.execute("""
            SELECT tariff_id, tariff_name, price_per_hour,
                   description, is_active
            FROM tariffs
            WHERE tariff_id = %s
        """, (tariff_id,))

        tariff = cursor.fetchone()

        if tariff is None:
            flash('Тариф не найден.', 'error')
            return redirect(url_for('tariffs'))

        return render_template('edit_tariff.html', tariff=tariff)

    except psycopg2.IntegrityError:
        conn.rollback()
        flash('Тариф с таким названием уже существует.', 'error')
        return redirect(url_for('edit_tariff', tariff_id=tariff_id))

    finally:
        cursor.close()
        conn.close()


@app.route('/tariffs/toggle/<int:tariff_id>', methods=['POST'])
def toggle_tariff(tariff_id):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        cursor.execute("""
            UPDATE tariffs
            SET is_active = NOT is_active
            WHERE tariff_id = %s
            RETURNING is_active
        """, (tariff_id,))

        result = cursor.fetchone()

        if result is None:
            conn.rollback()
            flash('Тариф не найден.', 'error')
        else:
            conn.commit()

            if result['is_active']:
                flash('Тариф успешно активирован.', 'success')
            else:
                flash('Тариф деактивирован.', 'success')

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('tariffs'))

# ============================================================
# СЕАНСЫ
# ============================================================

@app.route("/sessions")
def sessions():
    search_query = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()

    allowed_statuses = {"active", "completed", "cancelled"}

    if selected_status not in allowed_statuses:
        selected_status = ""

    search_pattern = f"%{search_query}%"

    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            # История сеансов.
            # Архивные сотрудники остаются видны в истории.
            cursor.execute("""
                SELECT
                    s.session_id,
                    a.login,
                    v.full_name AS visitor_name,
                    c.computer_name,
                    e.full_name AS employee_name,
                    t.tariff_name,
                    s.started_at,
                    s.ended_at,
                    s.total_cost,
                    s.status
                FROM sessions s
                JOIN accounts a
                    ON a.account_id = s.account_id
                JOIN visitors v
                    ON v.visitor_id = a.visitor_id
                JOIN computers c
                    ON c.computer_id = s.computer_id
                JOIN employees e
                    ON e.employee_id = s.employee_id
                JOIN tariffs t
                    ON t.tariff_id = s.tariff_id
                WHERE
                    (
                        v.full_name ILIKE %s
                        OR a.login ILIKE %s
                    )
                    AND (
                        %s = ''
                        OR s.status = %s
                    )
                ORDER BY s.started_at DESC
            """, (
                search_pattern,
                search_pattern,
                selected_status,
                selected_status
            ))

            data = cursor.fetchall()

            # Доступные аккаунты.
            cursor.execute("""
                SELECT
                    a.account_id,
                    a.login,
                    v.full_name
                FROM accounts a
                JOIN visitors v
                    ON v.visitor_id = a.visitor_id
                WHERE a.status = 'active'
                ORDER BY v.full_name
            """)
            accounts = cursor.fetchall()

            # Свободные компьютеры.
            cursor.execute("""
                SELECT
                    c.computer_id,
                    c.computer_name
                FROM computers c
                WHERE c.status = 'working'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM sessions s
                      WHERE s.computer_id = c.computer_id
                        AND s.status = 'active'
                  )
                ORDER BY c.computer_id
            """)
            available_computers = cursor.fetchall()

            # Только действующие сотрудники.
            cursor.execute("""
                SELECT employee_id, full_name
                FROM employees
                WHERE is_active = TRUE
                ORDER BY full_name
            """)
            active_employees = cursor.fetchall()

            # Действующие тарифы.
            cursor.execute("""
                SELECT
                    tariff_id,
                    tariff_name,
                    price_per_hour
                FROM tariffs
                WHERE is_active = TRUE
                ORDER BY tariff_name
            """)
            active_tariffs = cursor.fetchall()

        return render_template(
            "sessions.html",
            sessions=data,
            accounts=accounts,
            computers=available_computers,
            employees=active_employees,
            tariffs=active_tariffs,
            search_query=search_query,
            selected_status=selected_status
        )

    finally:
        conn.close()


@app.route("/sessions/start", methods=["POST"])
def start_session():
    account_id = request.form.get("account_id")
    computer_id = request.form.get("computer_id")
    employee_id = request.form.get("employee_id")
    tariff_id = request.form.get("tariff_id")

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                # Проверяем аккаунт.
                cursor.execute("""
                    SELECT status
                    FROM accounts
                    WHERE account_id = %s
                    FOR UPDATE
                """, (account_id,))

                account = cursor.fetchone()

                if not account or account["status"] != "active":
                    flash(
                        "Аккаунт не найден или заблокирован.",
                        "error"
                    )
                    return redirect(url_for("sessions"))

                # Проверяем компьютер.
                cursor.execute("""
                    SELECT status
                    FROM computers
                    WHERE computer_id = %s
                    FOR UPDATE
                """, (computer_id,))

                computer = cursor.fetchone()

                if not computer or computer["status"] != "working":
                    flash(
                        "Компьютер неисправен или недоступен.",
                        "error"
                    )
                    return redirect(url_for("sessions"))

                # Проверяем сотрудника.
                cursor.execute("""
                    SELECT employee_id
                    FROM employees
                    WHERE employee_id = %s
                      AND is_active = TRUE
                """, (employee_id,))

                employee = cursor.fetchone()

                if not employee:
                    flash(
                        "Сотрудник не найден или находится в архиве.",
                        "error"
                    )
                    return redirect(url_for("sessions"))

                # Проверяем тариф.
                cursor.execute("""
                    SELECT price_per_hour
                    FROM tariffs
                    WHERE tariff_id = %s
                      AND is_active = TRUE
                """, (tariff_id,))

                tariff = cursor.fetchone()

                if not tariff:
                    flash(
                        "Выбранный тариф недоступен.",
                        "error"
                    )
                    return redirect(url_for("sessions"))

                # Создаём сеанс.
                cursor.execute("""
                    INSERT INTO sessions (
                        account_id,
                        computer_id,
                        employee_id,
                        tariff_id,
                        price_per_hour,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, 'active')
                """, (
                    account_id,
                    computer_id,
                    employee_id,
                    tariff_id,
                    tariff["price_per_hour"]
                ))

        flash("Сеанс успешно запущен!", "success")

    except psycopg2.IntegrityError:
        flash(
            "Этот аккаунт или компьютер уже используется "
            "в другом активном сеансе.",
            "error"
        )

    finally:
        conn.close()

    return redirect(url_for("sessions"))


@app.route("/sessions/finish/<int:session_id>", methods=["POST"])
def finish_session(session_id):
    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE sessions
                    SET
                        ended_at = CURRENT_TIMESTAMP,
                        total_cost = ROUND(
                            (
                                EXTRACT(
                                    EPOCH FROM (
                                        CURRENT_TIMESTAMP - started_at
                                    )
                                ) / 3600 * price_per_hour
                            )::numeric,
                            2
                        ),
                        status = 'completed'
                    WHERE session_id = %s
                      AND status = 'active'
                    RETURNING total_cost
                """, (session_id,))

                result = cursor.fetchone()

                if result:
                    flash(
                        f"Сеанс завершён. "
                        f"Стоимость: {result['total_cost']} руб.",
                        "success"
                    )
                else:
                    flash(
                        "Активный сеанс не найден.",
                        "error"
                    )

    finally:
        conn.close()

    return redirect(url_for("sessions"))


# ============================================================
# СТАТИСТИКА
# ============================================================

@app.route("/statistics")
def statistics():
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            # Общая выручка.
            cursor.execute("""
                SELECT COALESCE(SUM(total_cost), 0) AS total_revenue
                FROM sessions
                WHERE status = 'completed'
            """)
            total_revenue = cursor.fetchone()["total_revenue"]

            # Выручка за текущий день.
            cursor.execute("""
                SELECT COALESCE(SUM(total_cost), 0) AS today_revenue
                FROM sessions
                WHERE status = 'completed'
                  AND ended_at::date = CURRENT_DATE
            """)
            today_revenue = cursor.fetchone()["today_revenue"]

            # Количество завершённых сеансов.
            cursor.execute("""
                SELECT COUNT(*) AS completed_sessions
                FROM sessions
                WHERE status = 'completed'
            """)
            completed_sessions = cursor.fetchone()["completed_sessions"]

            # Средняя стоимость завершённого сеанса.
            cursor.execute("""
                SELECT COALESCE(AVG(total_cost), 0) AS average_cost
                FROM sessions
                WHERE status = 'completed'
            """)
            average_cost = cursor.fetchone()["average_cost"]

            # Популярность тарифов.
            cursor.execute("""
                SELECT
                    t.tariff_name,
                    COUNT(s.session_id) AS sessions_count,
                    COALESCE(SUM(s.total_cost), 0) AS revenue
                FROM tariffs t
                LEFT JOIN sessions s
                    ON s.tariff_id = t.tariff_id
                AND s.status = 'completed'
                GROUP BY t.tariff_id, t.tariff_name
                ORDER BY sessions_count DESC, t.tariff_name
            """)
            tariff_stats = cursor.fetchall()

            # Загрузка компьютеров за текущий день.
            cursor.execute("""
                SELECT
                    c.computer_name,
                    c.status,
                    COUNT(s.session_id) AS sessions_count,
                    COALESCE(
                        SUM(
                            EXTRACT(
                                EPOCH FROM (
                                    COALESCE(s.ended_at, CURRENT_TIMESTAMP)
                                    - s.started_at
                                )
                            ) / 3600
                        ),
                        0
                    ) AS usage_hours
                FROM computers c
                LEFT JOIN sessions s
                    ON s.computer_id = c.computer_id
                AND s.started_at::date = CURRENT_DATE
                GROUP BY c.computer_id, c.computer_name, c.status
                ORDER BY sessions_count DESC, c.computer_name
            """)
            computer_stats = cursor.fetchall()

        return render_template(
            "statistics.html",
            total_revenue=total_revenue,
            today_revenue=today_revenue,
            completed_sessions=completed_sessions,
            average_cost=average_cost,
            tariff_stats=tariff_stats,
            computer_stats=computer_stats
        )

    finally:
        conn.close()


# ============================================================
# ЗАПУСК ПРИЛОЖЕНИЯ
# ============================================================

if __name__ == "__main__":
    app.run(debug=Config.DEBUG)
