# =============================================
# 工具函数 utils/helpers.py
# =============================================
import jwt
import time
import os
import uuid
from functools import wraps
from flask import request, jsonify, current_app
from models import User


def success(data=None, msg='成功', code=200):
    """统一成功响应"""
    return jsonify({'code': code, 'msg': msg, 'data': data}), 200


def fail(msg='失败', code=400):
    """统一失败响应"""
    return jsonify({'code': code, 'msg': msg, 'data': None}), 200


def generate_token(user_id: int) -> str:
    """生成 JWT token"""
    payload = {
        'user_id': user_id,
        'exp':     int(time.time()) + current_app.config['TOKEN_EXPIRE_DAYS'] * 86400,
        'iat':     int(time.time()),
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')


def decode_token(token: str):
    """解码 JWT token，返回 payload 或 None"""
    try:
        payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def login_required(f):
    """登录校验装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return fail('请先登录', 401)
        payload = decode_token(token)
        if not payload:
            return fail('登录已过期，请重新登录', 401)
        # 将 user_id 注入到 request 中
        request.current_user_id = payload['user_id']
        request.current_user = User.query.get(payload['user_id'])
        if not request.current_user:
            return fail('用户不存在', 401)
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename: str) -> bool:
    """校验上传文件类型"""
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower()
            in current_app.config['ALLOWED_EXTENSIONS'])


def save_uploaded_file(file) -> str:
    """保存上传文件，返回可访问的URL路径"""
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        upload_dir = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_dir, exist_ok=True)
        file.save(os.path.join(upload_dir, filename))
        return f"/uploads/{filename}"
    return ''
