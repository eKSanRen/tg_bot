# -*- coding:utf-8 -*-
class MongodbConf:
    HOST = "54.169.104.242"
    PORT = 27017
    USER = "ZcHt5LKp"
    PASSWORD = "Xm7q9PdY5LfGkV2nE3bR"
    AUTH = "admin"
    CONNECTION = f"mongodb://{USER}:{PASSWORD}@{HOST}:{PORT}/plat?authSource={AUTH}"


class MinioConf:
    ENDPOINT = "54.169.104.242:9000"
    ACCESS_KEY = "J7kTn2Lp"
    SECRET_KEY = "Bs8qRh6tK3vPz9mN4xW5"
    SECURE = False


class DorisConf:
    HOST = "54.169.104.242"
    PORT = 9030
    USER = "pvstore"
    PASSWORD = "qH^3mVdT&7zN#b"


class Redis:
    HOST = "54.169.104.242"
    PORT = 6379
    PASSWORD = "m4Lp6Zy8V2W1"
    DB = 0
