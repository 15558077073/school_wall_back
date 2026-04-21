# =============================================
# 校园墙帖子路由 routes/posts.py
# 负责：发帖、帖子列表、详情、评论、点赞
# =============================================
from flask import Blueprint, request
from models import db, Post, Comment, Like
from utils.helpers import success, fail, login_required, save_uploaded_file

posts_bp = Blueprint('posts', __name__)


@posts_bp.route('/', methods=['GET'])
@login_required
def get_posts():
    """
    获取校园墙帖子列表
    查询参数:
      - page: 页码（默认1）
      - category: 分类筛选（general/exam/lost/found，默认全部）
      - keyword: 搜索关键词
    """
    page     = int(request.args.get('page', 1))
    per_page = 15
    category = request.args.get('category', '')
    keyword  = request.args.get('keyword', '').strip()
    uid      = request.current_user_id

    query = Post.query.filter_by(status=1)

    if category:
        query = query.filter_by(category=category)

    if keyword:
        query = query.filter(Post.content.like(f'%{keyword}%'))

    # 按时间倒序分页
    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    # 查询当前用户点赞过的帖子ID
    liked_ids = {
        l.post_id for l in Like.query.filter_by(user_id=uid).all()
    }

    items = []
    for p in pagination.items:
        d = p.to_dict(current_user_id=uid)
        d['is_liked'] = p.id in liked_ids
        items.append(d)

    return success({
        'list':     items,
        'total':    pagination.total,
        'pages':    pagination.pages,
        'current':  page,
        'has_next': pagination.has_next,
    })


@posts_bp.route('/', methods=['POST'])
@login_required
def create_post():
    """
    发布帖子
    Body JSON:
      content      - 帖子内容（必填）
      images       - 图片URL列表（可选，数组）
      is_anonymous - 是否匿名（0/1）
      category     - 分类（general/exam/lost/found）
    """
    data = request.get_json() or {}

    content = data.get('content', '').strip()
    if not content:
        return fail('帖子内容不能为空')
    if len(content) > 2000:
        return fail('内容不能超过2000字')

    images_list = data.get('images', [])
    images_str  = ','.join(images_list) if images_list else ''

    post = Post(
        user_id      = request.current_user_id,
        content      = content,
        images       = images_str,
        is_anonymous = int(data.get('is_anonymous', 0)),
        category     = data.get('category', 'general'),
    )
    db.session.add(post)
    db.session.commit()
    return success(post.to_dict(current_user_id=request.current_user_id), msg='发布成功')


@posts_bp.route('/<int:post_id>', methods=['GET'])
@login_required
def get_post_detail(post_id):
    """获取帖子详情，附带最新评论"""
    uid  = request.current_user_id
    post = Post.query.filter_by(id=post_id, status=1).first()
    if not post:
        return fail('帖子不存在')

    d = post.to_dict(current_user_id=uid)

    # 获取前 50 条评论
    comments = (Comment.query
                .filter_by(post_id=post_id, status=1)
                .order_by(Comment.created_at.asc())
                .limit(50).all())
    d['comments'] = [c.to_dict() for c in comments]

    # 是否已点赞
    d['is_liked'] = Like.query.filter_by(post_id=post_id, user_id=uid).first() is not None

    return success(d)


@posts_bp.route('/<int:post_id>', methods=['DELETE'])
@login_required
def delete_post(post_id):
    """删除自己的帖子（软删除）"""
    post = Post.query.filter_by(id=post_id, status=1).first()
    if not post:
        return fail('帖子不存在')
    if post.user_id != request.current_user_id:
        return fail('无权删除他人帖子', 403)

    post.status = 0
    db.session.commit()
    return success(msg='删除成功')


# ---- 评论 ----

@posts_bp.route('/<int:post_id>/comments', methods=['POST'])
@login_required
def add_comment(post_id):
    """
    发表评论
    Body JSON:
      content   - 评论内容（必填）
      parent_id - 回复的评论ID（可选，用于楼中楼）
      is_anonymous - 匿名（0/1）
    """
    post = Post.query.filter_by(id=post_id, status=1).first()
    if not post:
        return fail('帖子不存在')

    data    = request.get_json() or {}
    content = data.get('content', '').strip()
    if not content:
        return fail('评论内容不能为空')

    comment = Comment(
        post_id      = post_id,
        user_id      = request.current_user_id,
        parent_id    = data.get('parent_id'),
        content      = content,
        is_anonymous = int(data.get('is_anonymous', 0)),
    )
    db.session.add(comment)

    # 帖子评论数 +1
    post.comment_count += 1
    db.session.commit()

    return success(comment.to_dict(), msg='评论成功')


# ---- 点赞/取消点赞 ----

@posts_bp.route('/<int:post_id>/like', methods=['POST'])
@login_required
def toggle_like(post_id):
    """
    点赞 / 取消点赞（幂等操作）
    返回当前点赞状态和总数
    """
    uid  = request.current_user_id
    post = Post.query.filter_by(id=post_id, status=1).first()
    if not post:
        return fail('帖子不存在')

    existing = Like.query.filter_by(post_id=post_id, user_id=uid).first()
    if existing:
        # 已点赞 → 取消
        db.session.delete(existing)
        post.like_count = max(0, post.like_count - 1)
        is_liked = False
    else:
        # 未点赞 → 点赞
        db.session.add(Like(post_id=post_id, user_id=uid))
        post.like_count += 1
        is_liked = True

    db.session.commit()
    return success({'is_liked': is_liked, 'like_count': post.like_count})


# ---- 图片上传 ----

@posts_bp.route('/upload_image', methods=['POST'])
@login_required
def upload_image():
    """上传帖子图片，返回可访问的URL"""
    file = request.files.get('file')
    if not file:
        return fail('未选择文件')
    url = save_uploaded_file(file)
    if not url:
        return fail('文件类型不支持，请上传 jpg/png/gif/webp 格式')
    return success({'url': url}, msg='上传成功')
