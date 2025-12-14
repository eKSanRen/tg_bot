from routes import *
from flask import Flask
from db.log_conf import *
from service import AdNotifyService
import time

app = Flask(__name__)
app.register_blueprint(process_bp, url_prefix='')

# 添加server变量，使Flask CLI命令能正确找到应用
server = app

# 健康检查端点
@app.route('/health')
def health_check():
    """健康检查端点"""
    return {"status": "healthy", "timestamp": int(time.time())}, 200

# 初始化
notify_service = AdNotifyService()
notify_service.go()

if __name__ == "__main__":
    init_log(f'{l_name}_adsservice_notify')
    app.run(host='0.0.0.0', port=7003)

