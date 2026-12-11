-- Bitacora append-only. Ver docs/02-evento-custodia.md.
-- BORRADOR SIN PROBAR: no se ha ejecutado contra PostgreSQL. La base de datos por si
-- sola no verifica el hash ni el enlace: eso lo hace el repositorio (por construir)
-- dentro de una transaccion, y verify_events al leer.

CREATE TABLE custody_events (
    case_id     TEXT        NOT NULL CHECK (case_id <> ''),
    seq         BIGINT      NOT NULL CHECK (seq >= 1),
    prev_hash   TEXT        NOT NULL CHECK (prev_hash  ~ '^[0-9a-f]{64}$'),
    event_hash  TEXT        NOT NULL CHECK (event_hash ~ '^[0-9a-f]{64}$'),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload     JSONB       NOT NULL,   -- evento completo en forma canonica
    PRIMARY KEY (case_id, seq),
    UNIQUE (case_id, event_hash),
    UNIQUE (case_id, prev_hash),        -- impide bifurcar la cadena
    CHECK (payload->>'case_id' = case_id),
    CHECK ((payload->>'seq')::BIGINT = seq),
    CHECK (payload->>'prev_hash' = prev_hash),
    CHECK (payload->>'event_hash' = event_hash),
    CHECK ((seq = 1) = (prev_hash = repeat('0', 64)))
);

CREATE FUNCTION custody_events_no_mutation() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'custody_events es solo-anadir';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER custody_events_block_update
    BEFORE UPDATE OR DELETE ON custody_events
    FOR EACH ROW EXECUTE FUNCTION custody_events_no_mutation();

CREATE TRIGGER custody_events_block_truncate
    BEFORE TRUNCATE ON custody_events
    FOR EACH STATEMENT EXECUTE FUNCTION custody_events_no_mutation();

-- El enlace con el evento anterior se impone al insertar.
CREATE FUNCTION custody_events_check_link() RETURNS trigger AS $$
DECLARE
    head custody_events%ROWTYPE;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(NEW.case_id, 0));
    SELECT * INTO head FROM custody_events
        WHERE case_id = NEW.case_id ORDER BY seq DESC LIMIT 1;
    IF NOT FOUND THEN
        IF NEW.seq <> 1 THEN RAISE EXCEPTION 'el primer evento debe tener seq 1'; END IF;
    ELSIF NEW.seq <> head.seq + 1 OR NEW.prev_hash <> head.event_hash THEN
        RAISE EXCEPTION 'el evento no enlaza con la cabeza de la cadena';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER custody_events_link
    BEFORE INSERT ON custody_events
    FOR EACH ROW EXECUTE FUNCTION custody_events_check_link();

-- PENDIENTE (no son comentarios decorativos, hay que implementarlo y probarlo):
--   * rol de aplicacion con solo INSERT y SELECT; nunca dueno de la tabla ni superusuario;
--   * verificacion del event_hash en el repositorio antes de insertar;
--   * pruebas de concurrencia multiproceso y de migracion en PostgreSQL real.
