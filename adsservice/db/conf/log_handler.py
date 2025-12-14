# -*- coding: utf-8 -*-
import os
import time
from logging.handlers import TimedRotatingFileHandler


class MyTimeRotatingFileHandler(TimedRotatingFileHandler):
    """
    自定义的时间轮转日志处理器
    扩展 TimedRotatingFileHandler，支持自定义后缀格式
    """
    def __init__(self, filename, when='h', interval=1, backupCount=0,
                 encoding=None, delay=False, utc=False, atTime=None, **kwargs):
        # 获取自定义后缀，默认为标准格式
        self.suffix = kwargs.get('.', {}).get('suffix', '%Y-%m-%d_%H-%M-%S.log')
        super().__init__(filename, when, interval, backupCount,
                         encoding, delay, utc, atTime)

    def doRollover(self):
        """
        执行日志轮转
        """
        if self.stream:
            self.stream.close()
            self.stream = None
        # 获取当前时间
        current_time = int(time.time())
        dst_now = time.localtime(current_time)[-1]
        
        # 生成新文件名
        t = self.rolloverAt - self.interval
        if self.utc:
            time_tuple = time.gmtime(t)
        else:
            time_tuple = time.localtime(t)
            dst_then = time_tuple[-1]
            if dst_now != dst_then:
                if dst_now:
                    addend = 3600
                else:
                    addend = -3600
                time_tuple = time.localtime(t + addend)
        
        # 使用自定义后缀格式
        dfn = self.rotation_filename(self.baseFilename + "." +
                                    time.strftime(self.suffix, time_tuple))
        
        if os.path.exists(dfn):
            os.remove(dfn)
        
        self.rotate(self.baseFilename, dfn)
        
        if self.backupCount > 0:
            # 删除旧日志文件
            for s in self.getFilesToDelete():
                os.remove(s)
        
        if not self.delay:
            self.stream = self._open()
        
        new_rollover_at = self.computeRollover(current_time)
        while new_rollover_at <= current_time:
            new_rollover_at = new_rollover_at + self.interval
        
        self.rolloverAt = new_rollover_at