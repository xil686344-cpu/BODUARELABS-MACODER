"""DB: schema, log, run, settings su :memory:."""
from app.storage import db as dbmod


def test_db_roundtrip():
    c = dbmod.connect(":memory:")
    dbmod.log(c, "chat", "ciao")
    assert len(dbmod.history(c)) == 1
    rid = dbmod.new_run(c, "/tmp/repo", "fai X")
    dbmod.add_files_read(c, rid, ["a.py", "b.py"])
    dbmod.set_run(c, rid, '{"summary":"ok"}', "done")
    rows = c.execute("SELECT status,plan FROM runs WHERE id=?", (rid,)).fetchone()
    assert rows[0] == "done"
    dbmod.set_setting(c, "model", "mio-modello")
    assert dbmod.get_setting(c, "model") == "mio-modello"
    assert dbmod.get_setting(c, "assente", "d") == "d"
