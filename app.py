# =============================================
# Flask 主应用入口 app.py
# =============================================
import os
from flask import Flask, send_from_directory
from flask_cors import CORS
from models import db
from config import Config

# 导入各功能蓝图
from routes.auth        import auth_bp
from routes.posts       import posts_bp
from routes.friend_match import match_bp
from routes.lost_found  import lost_found_bp
from routes.exam        import exam_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 允许跨域（开发阶段）
    CORS(app)

    # 初始化数据库
    db.init_app(app)

    # ---- 注册蓝图（路由前缀） ----
    app.register_blueprint(auth_bp,        url_prefix='/api/auth')
    app.register_blueprint(posts_bp,       url_prefix='/api/posts')
    app.register_blueprint(match_bp,       url_prefix='/api/match')
    app.register_blueprint(lost_found_bp,  url_prefix='/api/lost_found')
    app.register_blueprint(exam_bp,        url_prefix='/api/exam')

    # ---- 静态文件服务（上传的图片） ----
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # ---- 健康检查 ----
    @app.route('/ping')
    def ping():
        return {'status': 'ok', 'msg': '校园墙后端运行中 🎓'}

    with app.app_context():
        db.create_all()   # 如果表不存在则自动建表

    return app


# ==== 启动 ====
if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5001, debug=True)
