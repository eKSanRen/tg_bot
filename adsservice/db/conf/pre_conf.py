# -*- coding:utf-8 -*-
# @Time : 2023/06/05
# @Author : York
class MongodbConf:
    HOST = ""
    PORT = 27017
    USER = "admin"
    PASSWORD = "admin"
    AUTH = "admin"
    CONNECTION = f"mongodb://{USER}:{PASSWORD}@{HOST}:{PORT}/database?authSource={AUTH}&authMechanism=SCRAM-SHA-1"


class DorisConf:
    HOST = "1"
    PORT = 3306
    USER = "root"
    PASSWORD = "root"


class Redis:
    HOST = "1"
    PORT = 6379
    DB = 15
