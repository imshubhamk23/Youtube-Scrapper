from youtube_scrapper import db
from datetime import datetime

class Channel(db.Model):
    __tablename__ = 'channels'

    id = db.Column(db.Integer, primary_key=True)
    channel_id = db.Column(db.String(100), unique=True, nullable=False)
    channel_name = db.Column(db.String(255), nullable=False)
    channel_url = db.Column(db.String(500), nullable=False)
    video_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    videos = db.relationship('Video', backref='channel_obj', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Channel {self.channel_name}>'

class Video(db.Model):
    __tablename__ = 'videos'

    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(100), unique=True, nullable=False)
    channel_id = db.Column(db.Integer, db.ForeignKey('channels.id'), nullable=True)
    title = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text)
    url = db.Column(db.String(500), nullable=False)
    view_count = db.Column(db.Integer, default=0)
    like_count = db.Column(db.Integer, default=0)
    dislike_count = db.Column(db.Integer, default=0)
    comment_count = db.Column(db.Integer, default=0)
    duration = db.Column(db.String(50))
    thumbnail_url = db.Column(db.String(500))
    upload_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    comments = db.relationship('Comment', backref='video_obj', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Video {self.title}>'

class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False)
    author_name = db.Column(db.String(255), nullable=False)
    author_channel_id = db.Column(db.String(100))
    comment_text = db.Column(db.Text, nullable=False)
    like_count = db.Column(db.Integer, default=0)
    published_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Comment by {self.author_name}>'

class ScraperJob(db.Model):
    __tablename__ = 'scraper_jobs'

    id = db.Column(db.Integer, primary_key=True)
    url_type = db.Column(db.Enum('channel', 'video'), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    status = db.Column(db.Enum('pending', 'processing', 'completed', 'failed'), default='pending')
    result = db.Column(db.Text)
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)

    def __repr__(self):
        return f'<ScraperJob {self.url} - {self.status}>'