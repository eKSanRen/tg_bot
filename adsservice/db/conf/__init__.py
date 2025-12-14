# -*- coding: utf-8 -*-
import logging
import os


class Env:
    DEV = "dev"
    TEST = "test"
    PRE = "pre"
    PROD = "prod"
    ALL = [DEV, PROD, TEST, TEST]


env = os.getenv("w_env", Env.PROD)
if env not in Env.ALL:
    env = Env.DEV

if env == Env.DEV:
    from db.conf.dev_conf import *
elif env == Env.TEST:
    from db.conf.test_conf import *
elif env == Env.PRE:
    from db.conf.pre_conf import *
elif env == Env.PROD:
    from db.conf.prod_conf import *
logging.warning(f"w_env:[{env}]")

l_name = os.getenv("l_name", Env.PROD)