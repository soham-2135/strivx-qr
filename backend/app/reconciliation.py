"""Small timer; recovery and accounting remain atomic in PostgreSQL."""

import asyncio
import logging

from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.cleanup import cleanup
from app.db import engine


def reconcile_once() -> None:
    with Session(engine()) as session, session.begin():
        cleanup(session)


async def reconcile_loop() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            await run_in_threadpool(reconcile_once)
        except Exception:
            logging.getLogger("strivx").warning('{"event":"reconciliation_failed"}')
