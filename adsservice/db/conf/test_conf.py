# -*- coding:utf-8 -*-
# @Time : 2023/04/25
# @Author : York
class MongodbConf:
    HOST = "192.168.1.181"
    PORT = 27017
    USER = ""
    PASSWORD = ""
    AUTH = "admin"
    CONNECTION = f"mongodb://{HOST}:{PORT}"


class DorisConf:
    HOST = ""
    PORT = 1
    USER = ""
    PASSWORD = ""


class Redis:
    HOST = "192.168.1.181"
    PORT = 6379
    DB = 15
