-- =====================================================================
-- Лабораторна робота № 2, пункт 3. Тригер PostgreSQL
-- Варіант 12: AFTER UPDATE, INSERT
-- Студент: Олійник Роман, група КВ-41
-- ---------------------------------------------------------------------
-- Реалізоване правило предметної області:
--   1) супровід ознаки доступності спорядження equipment.is_available —
--      видача робить одиницю недоступною, повернення повертає її в обіг;
--   2) підтримання зведених показників клієнта у таблиці client_stat
--      (кількість оренд, кількість незакритих, сума витрат, остання дата);
--   3) протоколювання кожної зміни у таблиці rental_audit.
-- Жодна з цих дій не зводиться до дублювання наявних CHECK або FOREIGN KEY.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Допоміжні таблиці
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rental_audit (
    audit_id   SERIAL       PRIMARY KEY,
    rental_id  INTEGER      NOT NULL,
    operation  VARCHAR(10)  NOT NULL,
    severity   VARCHAR(8)   NOT NULL DEFAULT 'INFO',
    changed_at TIMESTAMP    NOT NULL DEFAULT now(),
    note       TEXT
);

CREATE TABLE IF NOT EXISTS client_stat (
    client_id      INTEGER       PRIMARY KEY
                                 REFERENCES client (client_id)
                                 ON UPDATE CASCADE ON DELETE CASCADE,
    rentals_count  INTEGER       NOT NULL DEFAULT 0,
    open_count     INTEGER       NOT NULL DEFAULT 0,
    total_spent    NUMERIC(12,2) NOT NULL DEFAULT 0,
    last_rent_date DATE,
    updated_at     TIMESTAMP     NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Тригерна функція
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_rental_after_iu() RETURNS trigger AS $$
DECLARE
    -- курсор з параметром: усі оренди клієнта, якого стосується подія
    cur_rentals CURSOR (p_client INTEGER) FOR
        SELECT total_cost, return_date, rent_date
          FROM rental
         WHERE client_id = p_client;

    rec        RECORD;
    v_count    INTEGER       := 0;
    v_open     INTEGER       := 0;
    v_sum      NUMERIC(12,2) := 0;
    v_last     DATE;
    v_note     TEXT          := '';
    v_severity VARCHAR(8)    := 'INFO';

    c_credit_limit CONSTANT NUMERIC := 100000;
BEGIN
    -- =================================================================
    -- Крок 1. Супровід ознаки доступності спорядження.
    --         Використано TG_OP, NEW та OLD, умовні конструкції IF і CASE.
    -- =================================================================
    IF TG_OP = 'INSERT' THEN
        IF NEW.return_date IS NULL THEN
            UPDATE equipment
               SET is_available = FALSE
             WHERE equipment_id = NEW.equipment_id;
            v_note := 'видано спорядження, позначено як недоступне';
        ELSE
            v_note := 'оренду внесено вже закритою, доступність не змінено';
        END IF;

    ELSIF TG_OP = 'UPDATE' THEN
        CASE
            WHEN OLD.return_date IS NULL AND NEW.return_date IS NOT NULL THEN
                UPDATE equipment SET is_available = TRUE
                 WHERE equipment_id = NEW.equipment_id;
                v_note := 'оренду закрито, спорядження повернено до обігу';

            WHEN OLD.return_date IS NOT NULL AND NEW.return_date IS NULL THEN
                UPDATE equipment SET is_available = FALSE
                 WHERE equipment_id = NEW.equipment_id;
                v_note := 'оренду повторно відкрито';

            WHEN OLD.equipment_id <> NEW.equipment_id THEN
                UPDATE equipment SET is_available = TRUE
                 WHERE equipment_id = OLD.equipment_id;
                UPDATE equipment SET is_available = FALSE
                 WHERE equipment_id = NEW.equipment_id;
                v_note := format('замінено одиницю спорядження %s на %s',
                                 OLD.equipment_id, NEW.equipment_id);

            ELSE
                v_note := 'оновлено реквізити оренди без зміни доступності';
        END CASE;
    END IF;

    -- =================================================================
    -- Крок 2. Перерахунок зведених показників клієнта курсорним циклом.
    --         Увесь блок захищено обробником виняткових ситуацій: збій
    --         статистики не повинен скасовувати саму операцію оренди.
    -- =================================================================
    BEGIN
        OPEN cur_rentals(NEW.client_id);
        LOOP
            FETCH cur_rentals INTO rec;
            EXIT WHEN NOT FOUND;

            v_count := v_count + 1;
            IF rec.return_date IS NULL THEN
                v_open := v_open + 1;
            END IF;
            v_sum := v_sum + COALESCE(rec.total_cost, 0);
            IF v_last IS NULL OR rec.rent_date > v_last THEN
                v_last := rec.rent_date;
            END IF;
        END LOOP;
        CLOSE cur_rentals;

        -- Контроль кредитного ліміту: перевищення не скасовує оренду,
        -- але має бути зафіксоване у протоколі як попередження.
        IF v_sum > c_credit_limit THEN
            RAISE EXCEPTION
                'сукупні витрати клієнта % перевищили ліміт %: %',
                NEW.client_id, c_credit_limit, v_sum
                USING ERRCODE = 'P0001';
        END IF;

        INSERT INTO client_stat AS cs (client_id, rentals_count, open_count,
                                       total_spent, last_rent_date, updated_at)
        VALUES (NEW.client_id, v_count, v_open, v_sum, v_last, now())
        ON CONFLICT (client_id) DO UPDATE
           SET rentals_count  = EXCLUDED.rentals_count,
               open_count     = EXCLUDED.open_count,
               total_spent    = EXCLUDED.total_spent,
               last_rent_date = EXCLUDED.last_rent_date,
               updated_at     = now();

    EXCEPTION
        WHEN raise_exception THEN
            v_severity := 'WARN';
            v_note := v_note || '; УВАГА: ' || SQLERRM;

        WHEN numeric_value_out_of_range THEN
            v_severity := 'WARN';
            v_note := v_note || '; сума не вміщується у розрядність поля, '
                             || 'статистику не оновлено';

        WHEN OTHERS THEN
            v_severity := 'ERROR';
            v_note := v_note || '; не вдалося оновити статистику: ' || SQLERRM;
    END;

    -- =================================================================
    -- Крок 3. Протоколювання події.
    -- =================================================================
    INSERT INTO rental_audit (rental_id, operation, severity, note)
    VALUES (NEW.rental_id, TG_OP, v_severity, v_note);

    -- AFTER-тригер рівня рядка: повернене значення ігнорується, зміна
    -- NEW тут уже не вплинула б на записаний рядок.
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------------
-- Тригер для обох подій варіанта
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_rental_after_iu ON rental;

CREATE TRIGGER trg_rental_after_iu
    AFTER INSERT OR UPDATE ON rental
    FOR EACH ROW
    EXECUTE FUNCTION trg_rental_after_iu();
