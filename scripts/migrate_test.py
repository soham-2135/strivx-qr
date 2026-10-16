"""Migrate only the separately named disposable test database; never production."""

import os

from alembic import command
from alembic.config import Config
from dotenv import dotenv_values

configured = os.environ.get("DATABASE_URL") or dotenv_values("../.env")["DATABASE_URL"]
assert configured
test_url = configured.rsplit("/", 1)[0] + "/strivx_test"
assert test_url.endswith("/strivx_test")
os.environ["DATABASE_URL"] = test_url
config = Config("alembic.ini")
command.upgrade(config, "head")
command.downgrade(config, "base")
command.upgrade(config, "head")
command.check(config)
print("PostgreSQL test migration upgrade/downgrade/upgrade and metadata check passed")
