import importlib.util
import sqlite3
from pathlib import Path

import pytest
from dotenv import dotenv_values

script = Path(__file__).resolve().parents[2] / "deploy" / "prepare-limited-launch.py"
spec = importlib.util.spec_from_file_location("limited_setup", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_prepare_preserves_data_backs_up_and_reuses_key(tmp_path):
    database = tmp_path / "backend" / "data" / "printeze_shop.db"
    database.parent.mkdir(parents=True)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE catalogue (name TEXT)")
        connection.execute("INSERT INTO catalogue VALUES ('Mug')")
    env = tmp_path / ".env"
    env.write_text("SECRET_KEY=weak\nCUSTOM_SETTING=keep\n")
    module.prepare(tmp_path)
    first = dotenv_values(env)
    assert len(first["SECRET_KEY"]) >= 40
    assert first["LIMITED_LAUNCH"] == "true"
    assert first["CUSTOM_SETTING"] == "keep"
    backups = list((tmp_path / ".deployment-backups").glob("*/database.sqlite3"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as connection:
        assert connection.execute("SELECT name FROM catalogue").fetchone() == ("Mug",)
    module.prepare(tmp_path)
    assert dotenv_values(env)["SECRET_KEY"] == first["SECRET_KEY"]


def test_prepare_refuses_to_invalidate_encrypted_records(tmp_path):
    database = tmp_path / "backend" / "data" / "printeze_shop.db"
    database.parent.mkdir(parents=True)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE email_deliveries (ciphertext TEXT)")
        connection.execute("INSERT INTO email_deliveries VALUES ('existing')")
    env = tmp_path / ".env"
    env.write_text("SECRET_KEY=weak\n")
    with pytest.raises(RuntimeError, match="Key migration"):
        module.prepare(tmp_path)
    assert env.read_text() == "SECRET_KEY=weak\n"
