from datetime import timezone, timedelta

from bson import CodecOptions

from db.mongo import MongoDB
from db.mysql import Mysql

from db.conf import DorisConf, MongodbConf

mysql_client = Mysql(
    DorisConf.HOST, DorisConf.USER, DorisConf.PASSWORD, "ad", DorisConf.PORT, charset=""
)
mongo_client = MongoDB(MongodbConf.CONNECTION)
tz_cst = timezone(timedelta(hours=8))
codec_options = CodecOptions(tz_aware=True, tzinfo=tz_cst)
mongo_client.set_codec_options(codec_options)
mongo_client.set_db("plat")



