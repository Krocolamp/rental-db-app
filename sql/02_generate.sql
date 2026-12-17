-- =====================================================================
-- РГР, пункт 2. Пакетна генерація псевдовипадкових даних засобами SQL
-- ---------------------------------------------------------------------
-- Дані генеруються виключно запитами PostgreSQL (generate_series,
-- random(), unnest), а не мовою програмування. Кількість записів
-- передається параметром %(n)s, який вводить користувач.
--
-- Дотримання обмежень цілісності:
--   * UNIQUE  — унікальні значення формуються з порядкового номера i
--               (serial_number, phone, email);
--   * FK      — значення зовнішніх ключів добираються вибіркою з
--               батьківських таблиць;
--   * CHECK   — діапазони random() підібрано так, щоб суми були
--               додатними, а return_date >= rent_date;
--   * NOT NULL— усі обов'язкові стовпці заповнюються.
-- =====================================================================

-- ---------------------------------------------------------------------
-- [gen_category] Категорії спорядження
-- ---------------------------------------------------------------------
INSERT INTO category (name, deposit_amount)
SELECT
    nm.name || CASE WHEN s.i > 24 THEN ' ' || ((s.i - 1) / 24 + 1)::text
                    ELSE '' END,
    round((500 + random() * 4500)::numeric, 2)
FROM generate_series(1, %(n)s) AS s(i)
CROSS JOIN LATERAL (
    SELECT (ARRAY[
        'Гірські лижі','Бігові лижі','Сноуборди','Ковзани',
        'Велосипеди гірські','Велосипеди шосейні','Велосипеди міські',
        'Самокати','Ролики','Намети','Спальні мішки','Рюкзаки туристичні',
        'Каяки','Байдарки','Сапборди','Гідрокостюми',
        'Спорядження для скелелазіння','Трекінгові палиці','Рибальські снасті',
        'Пневматичні човни','Мангали туристичні','Пальники газові',
        'Налобні ліхтарі','Навігатори GPS'])[((s.i - 1) %% 24) + 1] AS name
) AS nm
ON CONFLICT (name) DO NOTHING;

-- [gen_client] Клієнти
-- ---------------------------------------------------------------------
INSERT INTO client (last_name, first_name, phone, email)
SELECT
    (ARRAY['Олійник','Коваленко','Шевчук','Мельник','Бондаренко','Ткаченко',
           'Кравчук','Поліщук','Савченко','Руденко','Марченко','Лисенко'])
        [1 + floor(random() * 12)::int],
    (ARRAY['Роман','Ірина','Андрій','Ольга','Сергій','Наталія',
           'Віктор','Оксана','Дмитро','Юлія','Павло','Тетяна'])
        [1 + floor(random() * 12)::int],
    '+3806' || lpad((i %% 100000000)::text, 8, '0'),
    'client' || i || '@example.com'
FROM generate_series(1, %(n)s) AS s(i)
ON CONFLICT (phone) DO NOTHING;

-- ---------------------------------------------------------------------
-- [gen_equipment] Одиниці спорядження (FK -> category)
-- ---------------------------------------------------------------------
WITH cat AS (
    SELECT category_id, (row_number() OVER (ORDER BY category_id) - 1) AS rn
    FROM category
),
ncat AS (SELECT count(*) AS c FROM cat)
INSERT INTO equipment (category_id, model, serial_number, price_per_day, is_available)
SELECT
    cat.category_id,
    (ARRAY['Atomic','Head','Salomon','Trek','Giant','Cube','Burton',
           'Nitro','Tramp','Naturehike','Fischer','Rossignol'])
        [1 + floor(random() * 12)::int]
        || ' ' ||
    (ARRAY['Pro','Sport','Lite','Max','Classic','Elite','Comfort','Tour'])
        [1 + floor(random() * 8)::int]
        || ' ' || (100 + floor(random() * 900))::int,
    'SN-' || lpad(i::text, 9, '0'),
    round((100 + random() * 900)::numeric, 2),
    (random() < 0.8)
FROM generate_series(1, %(n)s) AS s(i)
CROSS JOIN ncat
JOIN cat ON cat.rn = (s.i - 1) %% ncat.c
ON CONFLICT (serial_number) DO NOTHING;

-- [gen_rental] Оренди (FK -> client, equipment)
-- ---------------------------------------------------------------------
-- Клієнт, одиниця спорядження та дата видачі добираються псевдовипадково
-- за допомогою random(): номер рядка батьківської таблиці обчислюється як
-- floor(random() * кількість_рядків). Обмеження
-- UNIQUE (client_id, equipment_id, rent_date) забезпечується
-- конструкцією ON CONFLICT DO NOTHING; простір комбінацій
-- (клієнти × спорядження × 730 днів) на кілька порядків перевищує
-- кількість записів, тому втрати на колізіях незначні, а застосунок
-- за потреби добирає різницю повторним викликом.
-- ---------------------------------------------------------------------
WITH
cl AS (
    SELECT client_id, (row_number() OVER (ORDER BY client_id) - 1) AS rn
      FROM client
),
eq AS (
    SELECT equipment_id, price_per_day,
           (row_number() OVER (ORDER BY equipment_id) - 1) AS rn
      FROM equipment
),
dims AS (
    SELECT (SELECT count(*) FROM cl) AS c,
           (SELECT count(*) FROM eq) AS e
),
src AS (
    SELECT floor(random() * d.c)::bigint AS cl_rn,
           floor(random() * d.e)::bigint AS eq_rn,
           floor(random() * 730)::int    AS day_off,
           (random() < 0.85)             AS closed,
           (1 + floor(random() * 14))::int AS days
      FROM generate_series(1, %(n)s) AS s(i), dims d
)
INSERT INTO rental (client_id, equipment_id, rent_date, return_date, total_cost)
SELECT
    cl.client_id,
    eq.equipment_id,
    (DATE '2024-01-01' + src.day_off)::date,
    CASE WHEN src.closed
         THEN (DATE '2024-01-01' + src.day_off + src.days)::date END,
    CASE WHEN src.closed
         THEN round((eq.price_per_day * src.days)::numeric, 2) END
FROM src
JOIN cl ON cl.rn = src.cl_rn
JOIN eq ON eq.rn = src.eq_rn
ON CONFLICT ON CONSTRAINT uq_rental_client_equipment_date DO NOTHING;
