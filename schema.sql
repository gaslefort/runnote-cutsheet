-- =====================================================================
--  Schéma de la base de données RunNote & CutSheet (SQLite)
--  Correspond au diagramme de classes de la conception.
--  "IF NOT EXISTS" : on peut exécuter ce fichier plusieurs fois sans
--  rien casser ni effacer (les données existantes sont conservées).
-- =====================================================================

-- Fiches de route et règles (module RouteNotes)
CREATE TABLE IF NOT EXISTS route_notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL CHECK (length(trim(title)) > 0),   -- RG-01
    category   TEXT,
    content    TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Tags (chaque nom n'existe qu'une seule fois)
CREATE TABLE IF NOT EXISTS tags (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE                                   -- RG-10
);

-- Table de liaison : relie une fiche à ses tags (relation plusieurs-à-plusieurs)
CREATE TABLE IF NOT EXISTS route_note_tags (
    route_note_id INTEGER NOT NULL REFERENCES route_notes(id) ON DELETE CASCADE,
    tag_id        INTEGER NOT NULL REFERENCES tags(id)        ON DELETE CASCADE,
    PRIMARY KEY (route_note_id, tag_id)
);

-- Journal des runs (module SessionRuns)
CREATE TABLE IF NOT EXISTS runs (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    run_date TEXT NOT NULL,                                     -- RG-03
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),  -- RG-09
    time_ms  INTEGER NOT NULL CHECK (time_ms >= 0),             -- RG-03
    status   TEXT NOT NULL
             CHECK (status IN ('PB', 'RESET', 'A_ANALYSER')),   -- RG-02
    notes    TEXT
);

-- Marqueurs de montage (module EditMarkers)
CREATE TABLE IF NOT EXISTS markers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    video_project TEXT NOT NULL
                  CHECK (length(trim(video_project)) > 0),      -- RG-06
    run_id        INTEGER REFERENCES runs(id) ON DELETE SET NULL,
    timecode_ms   INTEGER NOT NULL CHECK (timecode_ms >= 0),    -- RG-07
    marker_type   TEXT NOT NULL
                  CHECK (marker_type IN ('CLIP', 'EFFET', 'TRANSITION', 'VOIX_OFF')),
    description   TEXT,
    status        TEXT NOT NULL DEFAULT 'A_FAIRE'
                  CHECK (status IN ('A_FAIRE', 'EN_COURS', 'FAIT'))   -- RG-05
);
