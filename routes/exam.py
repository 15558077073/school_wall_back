# =============================================
# 考试信息路由 routes/exam.py
# 负责：发布考试通知、复习资料、考试时间等
# =============================================
from datetime import datetime
from flask import Blueprint, request
from models import db, ExamPost
from utils.helpers import success, fail, login_required

exam_bp = Blueprint('exam', __name__)


@exam_bp.route('/', methods=['GET'])
@login_required
def get_list():
    """
    获取考试信息列表
    查询参数：
      page      - 页码
      exam_type - 考试类型筛选（期中/期末/四六级/竞赛 等）
      keyword   - 搜索（课程名/标题/标签）
      upcoming  - 1=只看未来的考试
    """
    page      = int(request.args.get('page', 1))
    exam_type = request.args.get('exam_type', '').strip()
    keyword   = request.args.get('keyword', '').strip()
    upcoming  = request.args.get('upcoming', '0')

    query = ExamPost.query.filter_by(status=1)

    if exam_type:
        query = query.filter_by(exam_type=exam_type)

    if keyword:
        query = query.filter(
            (ExamPost.title.like(f'%{keyword}%')) |
            (ExamPost.course_name.like(f'%{keyword}%')) |
            (ExamPost.tags.like(f'%{keyword}%'))
        )

    if upcoming == '1':
        # 只显示今天及未来的考试（exam_date >= 今天）
        today = datetime.now().date()
        query = query.filter(ExamPost.exam_date >= today)
        query = query.order_by(ExamPost.exam_date.asc())
    else:
        query = query.order_by(ExamPost.created_at.desc())

    pagination = query.paginate(page=page, per_page=15, error_out=False)

    return success({
        'list':     [item.to_dict() for item in pagination.items],
        'total':    pagination.total,
        'pages':    pagination.pages,
        'has_next': pagination.has_next,
    })


@exam_bp.route('/', methods=['POST'])
@login_required
def create():
    """
    发布考试信息
    Body JSON:
      title       - 标题（必填）
      course_name - 课程名称
      exam_type   - 类型（期中/期末/竞赛/四六级/考研 等）
      exam_date   - 考试日期（格式：YYYY-MM-DD）
      exam_time   - 考试时间段（如：09:00-11:00）
      location    - 考试地点
      description - 相关说明、复习要点
      materials   - 复习资料链接列表（数组）
      tags        - 标签列表（数组，如：['高数','期末','重点']）
    """
    data = request.get_json() or {}

    title = data.get('title', '').strip()
    if not title:
        return fail('考试标题不能为空')

    # 处理考试日期
    exam_date = None
    date_str  = data.get('exam_date', '').strip()
    if date_str:
        try:
            exam_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return fail('日期格式不正确，请使用 YYYY-MM-DD')

    # 处理列表字段
    materials_list = data.get('materials', [])
    tags_list      = data.get('tags', [])

    exam = ExamPost(
        user_id     = request.current_user_id,
        title       = title,
        course_name = data.get('course_name', '').strip(),
        exam_type   = data.get('exam_type', '').strip(),
        exam_date   = exam_date,
        exam_time   = data.get('exam_time', '').strip(),
        location    = data.get('location', '').strip(),
        description = data.get('description', '').strip(),
        materials   = ','.join(materials_list),
        tags        = ','.join(tags_list),
    )
    db.session.add(exam)
    db.session.commit()
    return success(exam.to_dict(), msg='考试信息发布成功')


@exam_bp.route('/<int:exam_id>', methods=['GET'])
@login_required
def get_detail(exam_id):
    """获取考试信息详情"""
    exam = ExamPost.query.filter_by(id=exam_id, status=1).first()
    if not exam:
        return fail('考试信息不存在')
    return success(exam.to_dict())


@exam_bp.route('/<int:exam_id>', methods=['PUT'])
@login_required
def update(exam_id):
    """更新考试信息（仅发布者）"""
    exam = ExamPost.query.filter_by(id=exam_id, status=1).first()
    if not exam:
        return fail('考试信息不存在')
    if exam.user_id != request.current_user_id:
        return fail('无权修改他人发布的考试信息', 403)

    data = request.get_json() or {}
    fields = ['title', 'course_name', 'exam_type', 'exam_time', 'location', 'description']
    for f in fields:
        if f in data:
            setattr(exam, f, data[f])

    if 'exam_date' in data and data['exam_date']:
        try:
            exam.exam_date = datetime.strptime(data['exam_date'], '%Y-%m-%d').date()
        except ValueError:
            return fail('日期格式错误')

    if 'materials' in data:
        exam.materials = ','.join(data['materials'])
    if 'tags' in data:
        exam.tags = ','.join(data['tags'])

    db.session.commit()
    return success(exam.to_dict(), msg='更新成功')


@exam_bp.route('/<int:exam_id>', methods=['DELETE'])
@login_required
def delete(exam_id):
    """删除考试信息（仅发布者，软删除）"""
    exam = ExamPost.query.filter_by(id=exam_id, status=1).first()
    if not exam:
        return fail('不存在')
    if exam.user_id != request.current_user_id:
        return fail('无权删除', 403)
    exam.status = 0
    db.session.commit()
    return success(msg='删除成功')


@exam_bp.route('/<int:exam_id>/like', methods=['POST'])
@login_required
def like_exam(exam_id):
    """收藏/点赞考试信息（简单版，无去重）"""
    exam = ExamPost.query.filter_by(id=exam_id, status=1).first()
    if not exam:
        return fail('不存在')
    exam.like_count += 1
    db.session.commit()
    return success({'like_count': exam.like_count})
