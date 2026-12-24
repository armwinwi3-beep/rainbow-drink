"""รันเทสต์ API ชุดเดิมกับ PostgreSQL จริง เมื่อตั้ง TEST_DATABASE_URL (ใช้ schema ชั่วคราวแล้วลบทิ้ง)"""
import os
import secrets
import unittest

import psycopg
from psycopg.conninfo import make_conninfo

from server.setup_db import setup
from server.store import PostgresStore

from . import test_api

URL = os.getenv("TEST_DATABASE_URL")


class OnPostgres:
    def make_store(self):
        schema = f"test_{secrets.token_hex(6)}"
        with psycopg.connect(URL, autocommit=True) as db:
            db.execute(f"create schema {schema}")
        self.addCleanup(self.drop, schema)
        url = make_conninfo(URL, options=f"-c search_path={schema}")
        self.assertTrue(setup(url))
        self.assertFalse(setup(url))
        store = PostgresStore(url)
        self.addCleanup(store.close)
        return store

    @staticmethod
    def drop(schema):
        with psycopg.connect(URL, autocommit=True) as db:
            db.execute(f"drop schema {schema} cascade")


@unittest.skipUnless(URL, "ไม่ได้ตั้ง TEST_DATABASE_URL")
class PostgresCustomerTest(OnPostgres, test_api.CustomerTest):
    pass


@unittest.skipUnless(URL, "ไม่ได้ตั้ง TEST_DATABASE_URL")
class PostgresPromptPayTest(OnPostgres, test_api.PromptPayTest):
    pass


@unittest.skipUnless(URL, "ไม่ได้ตั้ง TEST_DATABASE_URL")
class PostgresShopTest(OnPostgres, test_api.ShopTest):
    pass
