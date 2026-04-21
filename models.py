# =============================================
# 数据库模型 models.py
# =============================================
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    """用户模型"""
    __tablename__ = 'users'

    id          = db.Column(db.Integer, primary_key=True)
    openid      = db.Column(db.String(100), unique=True, nullable=False)  # 微信openid
    nickname    = db.Column(db.String(50),  nullable=False)
    avatar_url  = db.Column(db.String(500), default='')
    school      = db.Column(db.String(100), default='')
    student_id  = db.Column(db.String(50),  default='')
    wechat_id   = db.Column(db.String(100), default='')          # 微信号（用于好友交换）
    bio         = db.Column(db.String(200), default='')
    is_matched  = db.Column(db.SmallInteger, default=0)          # 是否在匹配池
    gender      = db.Column(db.SmallInteger, default=0)          # 0未知 1男 2女
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联
    posts        = db.relationship('Post',       backref='author',   lazy='dynamic')
    lost_founds  = db.relationship('LostFound',  backref='publisher', lazy='dynamic')
    exam_posts   = db.relationship('ExamPost',   backref='poster',   lazy='dynamic')

    def to_dict(self, private=False):
        """序列化为字典；private=True 时返回敏感字段（仅本人可见）"""
        data = {
            'id':         self.id,
            'nickname':   self.nickname,
            'avatar_url': self.avatar_url,
            'school':     self.school,
            'bio':        self.bio,
            'gender':     self.gender,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
        if private:
            data['wechat_id']  = self.wechat_id
            data['student_id'] = self.student_id
            data['is_matched'] = self.is_matched
        return data


class Post(db.Model):
    """校园墙帖子模型"""
    __tablename__ = 'posts'

    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content       = db.Column(db.Text,    nullable=False)
    images        = db.Column(db.Text,    default='')      # 图片URL逗号分隔
    is_anonymous  = db.Column(db.SmallInteger, default=0)  # 1=匿名
    category      = db.Column(db.String(20),  default='general')  # general/exam/lost/found
    like_count    = db.Column(db.Integer, default=0)
    comment_count = db.Column(db.Integer, default=0)
    status        = db.Column(db.SmallInteger, default=1)  # 1正常 0删除
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联评论
    comments = db.relationship('Comment', backref='post', lazy='dynamic')

    def to_dict(self, current_user_id=None):
        author_info = None
        if not self.is_anonymous:
            author_info = {
                'id':         self.author.id,
                'nickname':   self.author.nickname,
                'avatar_url': self.author.avatar_url,
            }
        else:
            author_info = {'nickname': '匿名用户', 'avatar_url': ''}

        return {
            'id':            self.id,
            'content':       self.content,
            'images':        self.images.split(',') if self.images else [],
            'is_anonymous':  self.is_anonymous,
            'category':      self.category,
            'like_count':    self.like_count,
            'comment_count': self.comment_count,
            'author':        author_info,
            'is_mine':       (self.user_id == current_user_id),
            'created_at':    self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


class Comment(db.Model):
    """评论模型"""
    __tablename__ = 'comments'

    id           = db.Column(db.Integer, primary_key=True)
    post_id      = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    parent_id    = db.Column(db.Integer, nullable=True)   # 回复的评论ID
    content      = db.Column(db.String(500), nullable=False)
    is_anonymous = db.Column(db.SmallInteger, default=0)
    status       = db.Column(db.SmallInteger, default=1)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='comments', lazy='joined')

    def to_dict(self):
        return {
            'id':         self.id,
            'post_id':    self.post_id,
            'parent_id':  self.parent_id,
            'content':    self.content,
            'author': {
                'id':       self.user.id if not self.is_anonymous else None,
                'nickname': self.user.nickname if not self.is_anonymous else '匿名用户',
                'avatar_url': self.user.avatar_url if not self.is_anonymous else '',
            },
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


class Like(db.Model):
    """点赞模型"""
    __tablename__ = 'likes'

    id         = db.Column(db.Integer, primary_key=True)
    post_id    = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class LostFound(db.Model):
    """失物招领模型"""
    __tablename__ = 'lost_found'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type        = db.Column(db.String(10), nullable=False)    # lost=寻物 found=招领
    title       = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location    = db.Column(db.String(200), default='')
    contact     = db.Column(db.String(200), default='')
    images      = db.Column(db.Text, default='')
    reward      = db.Column(db.String(100), default='')
    status      = db.Column(db.String(20), default='active')  # active/resolved/closed
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id':          self.id,
            'type':        self.type,
            'type_label':  '寻物启事' if self.type == 'lost' else '失物招领',
            'title':       self.title,
            'description': self.description,
            'location':    self.location,
            'contact':     self.contact,
            'images':      self.images.split(',') if self.images else [],
            'reward':      self.reward,
            'status':      self.status,
            'publisher': {
                'id':       self.publisher.id,
                'nickname': self.publisher.nickname,
                'avatar_url': self.publisher.avatar_url,
            },
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


class ExamPost(db.Model):
    """考试信息模型"""
    __tablename__ = 'exam_posts'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title       = db.Column(db.String(200), nullable=False)
    course_name = db.Column(db.String(100), default='')
    exam_type   = db.Column(db.String(50),  default='')   # 期中/期末/竞赛/四六级
    exam_date   = db.Column(db.Date,  nullable=True)
    exam_time   = db.Column(db.String(50), default='')
    location    = db.Column(db.String(200), default='')
    description = db.Column(db.Text, default='')
    materials   = db.Column(db.Text, default='')          # 资料链接逗号分隔
    tags        = db.Column(db.String(200), default='')   # 标签逗号分隔
    like_count  = db.Column(db.Integer, default=0)
    status      = db.Column(db.SmallInteger, default=1)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id':          self.id,
            'title':       self.title,
            'course_name': self.course_name,
            'exam_type':   self.exam_type,
            'exam_date':   self.exam_date.strftime('%Y-%m-%d') if self.exam_date else '',
            'exam_time':   self.exam_time,
            'location':    self.location,
            'description': self.description,
            'materials':   self.materials.split(',') if self.materials else [],
            'tags':        self.tags.split(',') if self.tags else [],
            'like_count':  self.like_count,
            'poster': {
                'id':       self.poster.id,
                'nickname': self.poster.nickname,
                'avatar_url': self.poster.avatar_url,
            },
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }


class MatchRecord(db.Model):
    """随机交友匹配记录"""
    __tablename__ = 'match_records'

    id         = db.Column(db.Integer, primary_key=True)
    user_a_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user_b_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    match_type = db.Column(db.String(20), default='random')   # random/active
    status     = db.Column(db.String(20), default='pending')  # pending/accepted/rejected
    message    = db.Column(db.String(500), default='')        # 搭讪留言
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_a = db.relationship('User', foreign_keys=[user_a_id], backref='sent_matches')
    user_b = db.relationship('User', foreign_keys=[user_b_id], backref='recv_matches')

    def to_dict(self, viewer_id=None):
        """根据查看者决定显示哪方信息"""
        return {
            'id':         self.id,
            'match_type': self.match_type,
            'status':     self.status,
            'message':    self.message,
            'user_a': self.user_a.to_dict(),
            'user_b': self.user_b.to_dict(),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }
