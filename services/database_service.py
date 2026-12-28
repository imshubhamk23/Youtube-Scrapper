from youtube_scrapper import db
from models.database import Channel, Video, Comment, ScraperJob
from utils.logger import setup_logger
from datetime import datetime

class DatabaseService:
    """Service class for database operations."""

    def __init__(self, app=None):
        self.logger = setup_logger('database_service')
        if app is not None:
            with app.app_context():
                self._init_db()

    def _init_db(self):
        """Initialize database tables."""
        try:
            db.create_all()
            self.logger.info("Database tables created successfully")
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
            raise

    def create_channel(self, channel_id, channel_name, channel_url, video_count=0):
        """Create a new channel record."""
        try:
            existing = Channel.query.filter_by(channel_id=channel_id).first()
            if existing:
                self.logger.info(f"Channel {channel_id} already exists")
                return existing

            channel = Channel(
                channel_id=channel_id,
                channel_name=channel_name,
                channel_url=channel_url,
                video_count=video_count
            )
            db.session.add(channel)
            db.session.commit()
            self.logger.info(f"Created channel: {channel_name}")
            return channel

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error creating channel: {e}")
            raise

    def update_channel_video_count(self, channel_id, video_count):
        """Update video count for a channel."""
        try:
            channel = Channel.query.filter_by(channel_id=channel_id).first()
            if channel:
                channel.video_count = video_count
                channel.updated_at = datetime.utcnow()
                db.session.commit()
                return True
            return False
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error updating channel: {e}")
            raise

    def create_video(self, channel_id, video_id, title, url, **kwargs):
        """Create or update a video record."""
        try:
            existing = Video.query.filter_by(video_id=video_id).first()
            if existing:
                # Update existing video with new data
                existing.channel_id = channel_id if channel_id else existing.channel_id
                existing.title = title
                existing.url = url
                for key, value in kwargs.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                db.session.commit()
                self.logger.info(f"Updated video: {title}")
                return existing

            video = Video(
                channel_id=channel_id,
                video_id=video_id,
                title=title,
                url=url,
                **kwargs
            )
            db.session.add(video)
            db.session.commit()
            self.logger.info(f"Created video: {title}")
            return video

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error creating video: {e}")
            raise

    def create_comment(self, video_id, author_name, comment_text, like_count=0, **kwargs):
        """Create a new comment record."""
        try:
            comment = Comment(
                video_id=video_id,
                author_name=author_name,
                comment_text=comment_text,
                like_count=like_count,
                **kwargs
            )
            db.session.add(comment)
            db.session.commit()
            return comment

        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error creating comment: {e}")
            raise

    def add_comments_to_video(self, youtube_video_id, comments):
        """Add multiple comments to a video using YouTube video ID."""
        try:
            # First, find the video record by its YouTube video_id
            from models.database import Video
            video = Video.query.filter_by(video_id=youtube_video_id).first()
            if not video:
                self.logger.warning(f"Video not found for ID: {youtube_video_id}")
                return False

            for comment_data in comments:
                self.create_comment(
                    video_id=video.id,  # Use the database video record's integer ID
                    author_name=comment_data.get('author_name', 'Unknown'),
                    comment_text=comment_data.get('comment_text', ''),
                    like_count=comment_data.get('like_count', 0),
                    author_channel_id=comment_data.get('author_channel_id'),
                    published_at=comment_data.get('published_at')
                )

            self.logger.info(f"Added {len(comments)} comments to video {youtube_video_id}")
            return True

        except Exception as e:
            self.logger.error(f"Error adding comments: {e}")
            raise

    def get_channel_by_id(self, channel_id):
        """Retrieve a channel by its ID."""
        return Channel.query.filter_by(channel_id=channel_id).first()

    def get_channel_videos(self, channel_id):
        """Get all videos for a channel."""
        channel = Channel.query.filter_by(channel_id=channel_id).first()
        if channel:
            return channel.videos
        return []

    def get_video_comments(self, youtube_video_id):
        """Get all comments for a video using YouTube video ID."""
        video = Video.query.filter_by(video_id=youtube_video_id).first()
        if video:
            return video.comments
        return []

    def get_all_channels(self):
        """Get all channels."""
        return Channel.query.all()

    def get_all_videos(self):
        """Get all videos."""
        return Video.query.all()

    def create_scraper_job(self, url_type, url):
        """Create a new scraper job record."""
        try:
            job = ScraperJob(url_type=url_type, url=url, status='pending')
            db.session.add(job)
            db.session.commit()
            self.logger.info(f"Created scraper job: {url_type} - {url}")
            return job
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error creating scraper job: {e}")
            raise

    def update_job_status(self, job_id, status, result=None, error_message=None):
        """Update a scraper job status."""
        try:
            job = ScraperJob.query.filter_by(id=job_id).first()
            if job:
                job.status = status
                job.completed_at = datetime.utcnow()
                if result:
                    job.result = result
                if error_message:
                    job.error_message = error_message
                db.session.commit()
                return True
            return False
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Error updating job status: {e}")
            raise

    def get_scraper_jobs(self, status=None):
        """Get scraper jobs by status."""
        query = ScraperJob.query
        if status:
            query = query.filter_by(status=status)
        return query.order_by(ScraperJob.created_at.desc()).all()