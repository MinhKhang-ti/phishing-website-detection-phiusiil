PRAGMA foreign_keys = ON;

-- Rebuild only the derived study database. Do not store clickable URLs.
CREATE TABLE cases (
    id INTEGER PRIMARY KEY,
    split TEXT NOT NULL CHECK(split IN ('train','val','test')),
    domain_id INTEGER NOT NULL,
    is_web_app INTEGER NOT NULL CHECK(is_web_app IN (0,1)),
    homepage INTEGER NOT NULL CHECK(homepage IN (0,1)),
    short_html INTEGER NOT NULL CHECK(short_html IN (0,1)),
    similarity100 INTEGER NOT NULL CHECK(similarity100 IN (0,1)),
    url_length INTEGER NOT NULL,
    target INTEGER NOT NULL CHECK(target IN (0,1))
);
CREATE INDEX idx_cases_domain ON cases(domain_id, split);
CREATE INDEX idx_cases_split ON cases(split, target, homepage);

CREATE TABLE variants (
    name TEXT PRIMARY KEY,
    threshold REAL NOT NULL CHECK(threshold BETWEEN 0 AND 1),
    features TEXT NOT NULL
);
CREATE TABLE predictions (
    model TEXT NOT NULL REFERENCES variants(name),
    case_id INTEGER NOT NULL REFERENCES cases(id),
    score REAL NOT NULL CHECK(score BETWEEN 0 AND 1),
    PRIMARY KEY(model, case_id)
);
CREATE TABLE recommendations (
    query_id INTEGER NOT NULL REFERENCES cases(id),
    in_sample INTEGER NOT NULL CHECK(in_sample IN (0,1)),
    rank INTEGER NOT NULL CHECK(rank BETWEEN 1 AND 5),
    reference_id INTEGER NOT NULL REFERENCES cases(id),
    cosine REAL NOT NULL,
    PRIMARY KEY(query_id, rank),
    UNIQUE(query_id, reference_id)
);

CREATE VIEW test_scores AS
SELECT p.model, c.*, p.score, (p.score >= v.threshold) AS predicted
FROM predictions p JOIN variants v ON p.model = v.name
JOIN cases c ON c.id = p.case_id
WHERE c.split = 'test';
