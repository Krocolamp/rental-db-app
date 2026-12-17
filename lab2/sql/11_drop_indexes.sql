-- Вилучення індексів для вимірювання "до індексування"
DROP INDEX IF EXISTS idx_rental_rent_date;
DROP INDEX IF EXISTS idx_equipment_model_fts;
ANALYZE rental;
ANALYZE equipment;
