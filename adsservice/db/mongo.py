import pymongo


class MongoDB:
    def __init__(self, url, db_name=None, col_name=None, mc_kwargs=None):
        self._url = url
        self._mc_kwargs = {} if mc_kwargs is None else mc_kwargs
        self._client = None
        self._db_name = db_name
        self._col_name = col_name
        self._codec_options = None

    def col(self, col_name=None, codec_options=None):
        if col_name is None:
            col_name = self._col_name
        if codec_options is None:
            codec_options = self._codec_options
        return self.db().get_collection(col_name, codec_options=codec_options)

    def db(self, db_name=None, codec_options=None):
        if db_name is None:
            db_name = self._db_name
        if codec_options is None:
            codec_options = self._codec_options
        return self.client.get_database(db_name, codec_options=codec_options)

    def set_db(self, name):
        self._db_name = name

    def set_col(self, name):
        self._col_name = name

    def set_codec_options(self, codec_options):
        self._codec_options = codec_options

    @property
    def client(self):
        if self._client is None:
            self._client = pymongo.MongoClient(self._url, **self._mc_kwargs)
        return self._client

