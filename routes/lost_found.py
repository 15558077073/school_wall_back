# =============================================
# 失物招领路由 routes/lost_found.py
# 支持：寻物启事（lost）和 失物招领（found）
# =============================================
from flask import Blueprint, request
from models import db, LostFound
from utils.helpers import success, fail, login_required

lost_found_bp = Blueprint('lost_found', __name__)


@lost_found_bp.route('/', methods=['GET'])
@login_required
def get_list():
    """
    获取失物招领列表
    查询参数：
      type    - lost（寻物）/ found（招领）/ all（默认全部）
      status  - active（进行中）/ resolved / all（默认active）
      keyword - 搜索关键词（匹配标题/描述）
      page    - 页码
    """
    page    = int(request.args.get('page', 1))
    type_   = request.args.get('type', 'all')
    status  = request.args.get('status', 'active')
    keyword = request.args.get('keyword', '').strip()

    query = LostFound.query

    if type_ in ('lost', 'found'):
        query = query.filter_by(type=type_)

    if status != 'all':
        query = query.filter_by(status=status)

    if keyword:
        query = query.filter(
            (LostFound.title.like(f'%{keyword}%')) |
            (LostFound.description.like(f'%{keyword}%')) |
            (LostFound.location.like(f'%{keyword}%'))
        )

    pagination = query.order_by(LostFound.created_at.desc()).paginate(
        page=page, per_page=15, error_out=False
    )

    return success({
        'list':     [item.to_dict() for item in pagination.items],
        'total':    pagination.total,
        'pages':    pagination.pages,
        'has_next': pagination.has_next,
    })


@lost_found_bp.route('/', methods=['POST'])
@login_required
def create():
    """
    发布失物 / 寻物信息
    Body JSON:
      type        - lost（我丢了东西/寻物）/ found（我捡到了东西/招领）
      title       - 标题（必填）
      description - 描述（必填）
      location    - 丢失/发现地点
      contact     - 联系方式（默认展示微信号）
      images      - 图片URL列表
      reward      - 酬谢信息（可选）
    """
    data = request.get_json() or {}

    type_  = data.get('type', '')
    if type_ not in ('lost', 'found'):
        return fail('type 必须为 lost 或 found')

    title = data.get('title', '').strip()
    desc  = data.get('description', '').strip()
    if not title:
        return fail('标题不能为空')
    if not desc:
        return fail('描述不能为空')

    images_list = data.get('images', [])

    item = LostFound(
        user_id     = request.current_user_id,
        type        = type_,
        title       = title,
        description = desc,
        location    = data.get('location', '').strip(),
        contact     = data.get('contact', '').strip(),
        images      = ','.join(images_list),
        reward      = data.get('reward', '').strip(),
    )
    db.session.add(item)
    db.session.commit()

    label = '寻物启事' if type_ == 'lost' else '失物招领'
    return success(item.to_dict(), msg=f'{label}发布成功')


@lost_found_bp.route('/<int:item_id>', methods=['GET'])
@login_required
def get_detail(item_id):
    """获取失物招领详情"""
    item = LostFound.query.get(item_id)
    if not item:
        return fail('记录不存在')
    return success(item.to_dict())


@lost_found_bp.route('/<int:item_id>/status', methods=['PUT'])
@login_required
def update_status(item_id):
    """
    更新状态（仅发布者可操作）
    Body JSON:
      status - resolved（已找到/已归还）/ closed（关闭）
    """
    item = LostFound.query.get(item_id)
    if not item:
        return fail('记录不存在')
    if item.user_id != request.current_user_id:
        return fail('无权操作他人的记录', 403)

    data   = request.get_json() or {}
    status = data.get('status', '')
    if status not in ('active', 'resolved', 'closed'):
        return fail('状态值无效')

    item.status = status
    db.session.commit()

    status_labels = {'active': '重新激活', 'resolved': '已解决', 'closed': '已关闭'}
    return success({'status': item.status}, msg=f'状态已更新为：{status_labels[status]}')


@lost_found_bp.route('/<int:item_id>', methods=['DELETE'])
@login_required
def delete(item_id):
    """删除自己的记录"""
    item = LostFound.query.get(item_id)
    if not item:
        return fail('记录不存在')
    if item.user_id != request.current_user_id:
        return fail('无权删除他人的记录', 403)

    db.session.delete(item)
    db.session.commit()
    return success(msg='删除成功')
