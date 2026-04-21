
# =============================================
# 配置文件 config.py
# =============================================
import os

class Config:
    # ---- 数据库配置 ----
    MYSQL_HOST     = os.getenv('MYSQL_HOST', '101.43.11.168')
    MYSQL_PORT     = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER     = os.getenv('MYSQL_USER', 'linux_mysql')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '123456')
    MYSQL_DB       = os.getenv('MYSQL_DB', 'campus_wall')
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
        f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---- JWT / Token ----
    SECRET_KEY     = os.getenv('SECRET_KEY', 'campus_wall_secret_2024')
    TOKEN_EXPIRE_DAYS = 30          # token有效期（天）

    # ---- 微信小程序配置 ----
    WX_APPID       = os.getenv('WX_APPID', 'wx9d13ee0672b96a3d')
    WX_SECRET      = os.getenv('WX_SECRET', 'e1d54386b259b9887eb39bd7daa76f43')
    WX_LOGIN_URL   = 'https://api.weixin.qq.com/sns/jscode2session'

    # ---- 文件上传 ----
    UPLOAD_FOLDER  = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024   # 最大 10MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # ---- 分页 ----
    PAGE_SIZE = 15
