# =============================================
# 随机交友匹配路由 routes/friend_match.py
# 核心功能：随机从匹配池抽一个人 → 交换微信号
# =============================================
import random
from flask import Blueprint, request
from models import db, User, MatchRecord
from utils.helpers import success, fail, login_required

match_bp = Blueprint('match', __name__)


@match_bp.route('/pool', methods=['GET'])
@login_required
def get_pool_count():
    """获取当前匹配池人数（不暴露具体用户）"""
    count = User.query.filter_by(is_matched=1).count()
    return success({'count': count, 'desc': f'当前有 {count} 人在等待匹配'})


@match_bp.route('/random', methods=['POST'])
@login_required
def random_match():
    """
    随机匹配一个人
    逻辑：
      1. 从 is_matched=1 的用户中随机选一个（排除自己和已匹配过的人）
      2. 创建 match_record
      3. 返回对方的公开信息；若对方同意，再返回微信号

    Body JSON（可选）：
      message - 搭讪留言（最多100字）
    """
    uid  = request.current_user_id
    user = request.current_user

    # 校验：自己是否在匹配池（也可以不在池中主动发起匹配）
    data    = request.get_json() or {}
    message = data.get('message', '').strip()[:100]

    # 获取已匹配过的用户ID（避免重复匹配）
    already_matched_ids = {
        r.user_b_id for r in MatchRecord.query.filter_by(user_a_id=uid).all()
    } | {
        r.user_a_id for r in MatchRecord.query.filter_by(user_b_id=uid).all()
    }
    already_matched_ids.add(uid)  # 排除自己

    # 从匹配池中随机抽取（排除已匹配过的）
    candidates = (User.query
                  .filter_by(is_matched=1)
                  .filter(User.id.notin_(already_matched_ids))
                  .all())

    if not candidates:
        return fail('当前没有合适的人可以匹配，请稍后再试 😢')

    target: User = random.choice(candidates)

    # 创建匹配记录
    record = MatchRecord(
        user_a_id  = uid,
        user_b_id  = target.id,
        match_type = 'random',
        status     = 'pending',
        message    = message,
    )
    db.session.add(record)
    db.session.commit()

    return success({
        'match_id':    record.id,
        'status':      'pending',
        'target_info': target.to_dict(),          # 公开信息（不含微信号）
        'message':     '已发出匹配请求，等待对方接受',
        'tip':         '对方接受后，双方可以看到彼此的微信号',
    }, msg='匹配请求已发出 🎉')


@match_bp.route('/respond', methods=['POST'])
@login_required
def respond_match():
    """
    回应别人的匹配请求（接受 / 拒绝）
    Body JSON:
      match_id - 匹配记录ID
      action   - accept / reject
    """
    uid  = request.current_user_id
    data = request.get_json() or {}

    match_id = data.get('match_id')
    action   = data.get('action', '')

    if action not in ('accept', 'reject'):
        return fail('action 只能是 accept 或 reject')

    record = MatchRecord.query.get(match_id)
    if not record:
        return fail('匹配记录不存在')
    if record.user_b_id != uid:
        return fail('这条匹配不是发给你的')
    if record.status != 'pending':
        return fail('该匹配已处理过')

    record.status = 'accepted' if action == 'accept' else 'rejected'
    db.session.commit()

    if action == 'accept':
        # 双方互换微信号
        user_a = User.query.get(record.user_a_id)
        user_b = User.query.get(record.user_b_id)
        return success({
            'status':    'accepted',
            'wechat_a':  user_a.wechat_id,   # 对方（发起者）微信号
            'wechat_b':  user_b.wechat_id,   # 你的微信号
            'nickname_a': user_a.nickname,
            'nickname_b': user_b.nickname,
            'tip': '去微信搜索对方微信号，加个好友吧 🎊',
        }, msg='已接受匹配，微信号已互换')
    else:
        return success({'status': 'rejected'}, msg='已拒绝匹配')


@match_bp.route('/my_matches', methods=['GET'])
@login_required
def my_matches():
    """
    查看自己的匹配记录（发出的 + 收到的）
    查询参数：
      direction - sent（发出）/ received（收到）/ all（全部，默认）
      status    - pending / accepted / rejected / all（默认all）
    """
    uid       = request.current_user_id
    direction = request.args.get('direction', 'all')
    status    = request.args.get('status', 'all')

    sent_q = MatchRecord.query.filter_by(user_a_id=uid)
    recv_q = MatchRecord.query.filter_by(user_b_id=uid)

    if status != 'all':
        sent_q = sent_q.filter_by(status=status)
        recv_q = recv_q.filter_by(status=status)

    result = []
    if direction in ('sent', 'all'):
        for r in sent_q.order_by(MatchRecord.created_at.desc()).limit(30):
            d = r.to_dict(viewer_id=uid)
            d['direction'] = 'sent'
            # 只有接受状态才能看到微信号
            if r.status == 'accepted':
                d['wechat_id'] = r.user_b.wechat_id
            result.append(d)

    if direction in ('received', 'all'):
        for r in recv_q.order_by(MatchRecord.created_at.desc()).limit(30):
            d = r.to_dict(viewer_id=uid)
            d['direction'] = 'received'
            if r.status == 'accepted':
                d['wechat_id'] = r.user_a.wechat_id
            result.append(d)

    return success(result)
