# -*- coding:utf-8 -*-
import datetime
import logging
import threading
from contextlib import contextmanager
from functools import wraps
from urllib.parse import quote_plus

import pymysql
from pymysql.cursors import DictCursor


class LazyImport:
    def __init__(self, module_name):
        self.module_name = module_name
        self.module = None

    def __getattr__(self, name):
        if self.module is None:
            self.module = __import__(self.module_name)
        return getattr(self.module, name)


mutex = threading.Lock()


def reconnect(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        mutex.acquire()
        try:
            self.conn.ping(reconnect=True)
            result = func(self, *args, **kwargs)
            return result
        finally:
            mutex.release()

    return wrapper


def with_transaction(func):
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            result = func(self, *args, **kwargs)
            return result
        except Exception as e:
            self.conn.rollback()
            logging.error(f"执行SQL失败，已回滚: {e}")
            raise

    return wrapper


class Mysql:
    def __init__(self, host, user, password, database, port, charset="utf8mb4"):
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._database = database
        self._charset = charset
        self._conn = None
        self._engine = None

    def __del__(self):
        if self._conn is not None:
            self._conn.close()
        if self._engine is not None:
            self._engine.dispose()

    @property
    def engine(self):
        if self._engine is None:
            create_engine = LazyImport("sqlalchemy").create_engine
            charset = f"?charset={self._charset}" if self._charset else ""
            self._engine = create_engine(
                f"mysql+pymysql://{self._user}:{quote_plus(self._password)}@"
                f"{self._host}:{self._port}/{self._database}{charset}",
            )
        return self._engine

    @property
    def conn(self):
        if self._conn is None:
            self._conn = pymysql.connect(
                host=self._host,
                port=self._port,
                user=self._user,
                password=self._password,
                database=self._database,
                charset=self._charset,
                autocommit=True,
                connect_timeout=20,
            )
        return self._conn

    @contextmanager
    def cursor_ctx(self, as_dict=False):
        cursor = self.conn.cursor(DictCursor if as_dict else None)
        try:
            yield cursor
        finally:
            cursor.close()

    @reconnect
    def read(self, sql, as_dict=False):
        with self.cursor_ctx(as_dict) as cursor:
            cursor.execute(sql)
            return cursor.fetchall()

    @reconnect
    @with_transaction
    def execute(self, sql, as_dict=False):
        with self.cursor_ctx(as_dict) as cursor:
            return cursor.execute(sql)

    @reconnect
    @with_transaction
    def execute_many(self, sql, data, as_dict=False):
        with self.cursor_ctx(as_dict) as cursor:
            return cursor.executemany(sql, data)

    def read_df(self, sql):
        import pandas as pd

        return pd.read_sql(sql, self.engine)

    def write_df(self, df, table: str):
        return df.to_sql(table, self.engine, if_exists="append", index=False)

    @staticmethod
    def construct_insert_sql(table, columns):
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({('%s, ' * len(columns))[:-2]})"
        return sql

    @staticmethod
    def generate_insert_sql(table, data_dict):
        columns = ", ".join(data_dict.keys())

        # 格式化值
        values = ", ".join([
            f"'{value}'" if isinstance(value, str) else
            f"'{value.strftime('%Y-%m-%d %H:%M:%S')}'" if isinstance(value, datetime.datetime) else
            str(value)
            for value in data_dict.values()
        ])

        sql_query = f"""
        INSERT INTO {table} ({columns})
        VALUES ({values});
        """
        return sql_query