-- WalkScore15 - date inițiale
-- Categoriile și parametrii algoritmului (documentație: "Calcularea scorului de accesibilitate").
-- Punctaj categorie = Pondere × min(Număr obiective / Prag, 1); suma ponderilor = 100.

INSERT INTO categories (id, name, weight, target_count) VALUES
    (1, 'Educație',         20, 2),
    (2, 'Comerț',           20, 3),
    (3, 'Recreere',         20, 1),
    (4, 'Sănătate',         20, 2),
    (5, 'Transport public', 20, 3)
ON CONFLICT (id) DO UPDATE
    SET name = EXCLUDED.name,
        weight = EXCLUDED.weight,
        target_count = EXCLUDED.target_count;

-- Câteva puncte de interes de test (centrul Bucureștiului), marcate cu source = 'seed'.
-- Sunt înlocuite de importul OSM: python -m scripts.import_osm (T14, docs/M2-implementare.md).
INSERT INTO points_of_interest (category_id, name, address, location, source)
SELECT * FROM (VALUES
    (1, 'Universitatea din București', 'Bd. Regina Elisabeta 4-12', ST_SetSRID(ST_MakePoint(26.1013, 44.4355), 4326), 'seed'),
    (1, 'Universitatea Politehnica din București', 'Splaiul Independenței 313', ST_SetSRID(ST_MakePoint(26.0494, 44.4387), 4326), 'seed'),
    (2, 'Mega Image Universitate',     'Bd. Nicolae Bălcescu',      ST_SetSRID(ST_MakePoint(26.1030, 44.4370), 4326), 'seed'),
    (3, 'Grădina Cișmigiu',            'Bd. Regina Elisabeta',      ST_SetSRID(ST_MakePoint(26.0905, 44.4365), 4326), 'seed'),
    (4, 'Spitalul Colțea',             'Bd. I. C. Brătianu 1',      ST_SetSRID(ST_MakePoint(26.1040, 44.4335), 4326), 'seed'),
    (5, 'Metrou Universitate',         'Piața Universității',       ST_SetSRID(ST_MakePoint(26.1020, 44.4352), 4326), 'seed')
) AS v(category_id, name, address, location, source)
WHERE NOT EXISTS (
    SELECT 1 FROM points_of_interest p WHERE p.source = 'seed' AND p.name = v.name
);
