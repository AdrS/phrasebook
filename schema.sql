
CREATE TABLE IF NOT EXISTS templates (
    template_id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS template_sections (
    section_id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id INTEGER NOT NULL,
    section_name TEXT NOT NULL,
    FOREIGN KEY (template_id) REFERENCES templates (template_id)
);

CREATE TABLE IF NOT EXISTS template_phrases (
    phrase_id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    phrase TEXT NOT NULL,
    FOREIGN KEY (section_id) REFERENCES template_sections (section_id)
);

CREATE TABLE IF NOT EXISTS phrasebooks (
    phrasebook_id INTEGER PRIMARY KEY AUTOINCREMENT,
    language_code TEXT NOT NULL,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS phrasebook_sections (
    section_id INTEGER PRIMARY KEY AUTOINCREMENT,
    phrasebook_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    FOREIGN KEY (phrasebook_id) REFERENCES phrasebooks (phrasebook_id)
);

CREATE TABLE IF NOT EXISTS phrasebook_phrases (
    phrase_id INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    phrase TEXT NOT NULL,
    translation TEXT,
    romanized_translation TEXT,
    audio_path TEXT,
    FOREIGN KEY (section_id) REFERENCES phrasebook_sections (section_id)
);
