-- РГР. Розширення схеми БД, створеної в лабораторній роботі № 1
-- Студент: Олійник Роман, група КВ-41
-- Атрибут is_available додано для реалізації вимоги РГР щодо пошуку
-- за логічним типом (True/False). Він позначає, чи доступна одиниця
-- спорядження для видачі в оренду.

ALTER TABLE equipment
    ADD COLUMN IF NOT EXISTS is_available BOOLEAN NOT NULL DEFAULT TRUE;

COMMENT ON COLUMN equipment.is_available IS
    'Чи доступна одиниця спорядження для видачі в оренду';
