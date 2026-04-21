# =============================================
# 认证路由 routes/auth.py
# 负责：微信登录、注册完善信息、获取个人信息
# =============================================
import requests
from flask import Blueprint, request
from models import db, User
from utils.helpers import success, fail, generate_token, login_required

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/wx_login', methods=['POST'])
def wx_login():
    """
    微信小程序登录
    前端传入 wx.login() 获得的 code，后端换取 openid
    新用户自动注册，老用户直接返回 token
    """
    data = request.get_json() or {}
    code     = data.get('code', '').strip()
    nickname = data.get('nickname', '').strip()
    avatar   = data.get('avatar_url', '')

    if not code:
        return fail('缺少 code 参数')

    from flask import current_app
    cfg = current_app.config

    # 调用微信接口换取 openid 和 session_key
    wx_resp = requests.get(cfg['WX_LOGIN_URL'], params={
        'appid':      cfg['WX_APPID'],
        'secret':     cfg['WX_SECRET'],
        'js_code':    code,
        'grant_type': 'authorization_code',
    }, timeout=5).json()

    openid = wx_resp.get('openid')
    if not openid:
        return fail(f"微信登录失败: {wx_resp.get('errmsg', 'unknown')}")

    # 查找或创建用户
    user = User.query.filter_by(openid=openid).first()
    is_new = False

    if not user:
        # 新用户：创建记录
        user = User(
            openid     = openid,
            nickname   = nickname or f'用户{openid[-6:]}',
            avatar_url = avatar or '',
        )
        db.session.add(user)
        db.session.commit()
        is_new = True
    else:
        # 老用户：可选更新昵称/头像
        if nickname:
            user.nickname = nickname
        if avatar:
            user.avatar_url = avatar
        db.session.commit()

    token = generate_token(user.id)
    return success({
        'token':   token,
        'is_new':  is_new,
        'user':    user.to_dict(private=True),
    }, msg='登录成功')


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """获取当前登录用户的个人信息"""
    user = request.current_user
    return success(user.to_dict(private=True))


@auth_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """
    完善/更新个人信息
    支持字段：nickname, bio, school, student_id, wechat_id, gender
    """
    user = request.current_user
    data = request.get_json() or {}

    # 逐字段更新（只更新前端传来的字段）
    fields = ['nickname', 'bio', 'school', 'student_id', 'wechat_id', 'gender', 'avatar_url']
    for field in fields:
        if field in data:
            setattr(user, field, data[field])

    db.session.commit()
    return success(user.to_dict(private=True), msg='更新成功')


@auth_bp.route('/set_match_status', methods=['POST'])
@login_required
def set_match_status():
    """
    设置是否加入随机交友池
    请求体：{ "is_matched": 1 }  // 1=加入 0=退出
    注意：加入前必须先填写微信号
    """
    user = request.current_user
    data = request.get_json() or {}
    is_matched = int(data.get('is_matched', 0))

    # 加入匹配池前校验微信号是否已填
    if is_matched == 1 and not user.wechat_id:
        return fail('请先在个人信息中填写您的微信号，才能加入交友池')

    user.is_matched = is_matched
    db.session.commit()
    msg = '已加入随机交友池，等待匹配' if is_matched else '已退出随机交友池'
    return success({'is_matched': is_matched}, msg=msg)
