from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from scraper.youtube_scraper import YouTubeScraper
from services.database_service import DatabaseService
from utils.logger import setup_logger
from config.settings import Config

main_bp = Blueprint('main', __name__)
logger = setup_logger('routes')


def get_scraper():
    """Get a YouTubeScraper instance with API key from config."""
    api_key = Config.YOUTUBE_API_KEY
    return YouTubeScraper(api_key=api_key if api_key else None)

@main_bp.route('/')
def index():
    channels = DatabaseService().get_all_channels()
    return render_template('index.html', channels=channels)

@main_bp.route('/scrape_channel', methods=['POST'])
def scrape_channel():
    url = request.form.get('url')
    if not url:
        flash('Please provide a URL', 'error')
        return redirect(url_for('main.index'))

    try:
        scraper = get_scraper()
        db_service = DatabaseService()

        channel_info, videos = scraper.scrape_channel(url)

        channel = db_service.create_channel(
            channel_id=channel_info['channel_id'],
            channel_name=channel_info['channel_name'],
            channel_url=channel_info['channel_url'],
            video_count=channel_info['video_count']
        )

        for video_info in videos[:10]:
            try:
                video_details = scraper.get_video_details(video_info['video_id'])

                video = db_service.create_video(
                    channel_id=channel.id,
                    video_id=video_info['video_id'],
                    title=video_details.get('title', video_info['title']),
                    url=video_info['url'],
                    view_count=video_details.get('view_count', 0),
                    like_count=video_details.get('like_count', 0),
                    description=video_details.get('description', ''),
                    duration=video_details.get('duration', ''),
                    upload_date=video_details.get('upload_date')
                )

                comments = scraper.get_video_comments(video_info['video_id'])
                db_service.add_comments_to_video(video_info['video_id'], comments)

            except Exception as ve:
                logger.warning(f"Could not scrape video {video_info.get('video_id')}: {ve}")
                continue

        flash(f'Successfully scraped channel: {channel_info["channel_name"]}', 'success')
        return redirect(url_for('main.channel_detail', channel_id=channel.channel_id))

    except Exception as e:
        logger.error(f"Error scraping channel: {e}")
        flash(f'Error scraping channel: {str(e)}', 'error')
        return redirect(url_for('main.index'))

@main_bp.route('/scrape_video', methods=['POST'])
def scrape_video():
    url = request.form.get('url')
    if not url:
        flash('Please provide a URL', 'error')
        return redirect(url_for('main.index'))

    try:
        scraper = get_scraper()
        db_service = DatabaseService()
        video_id = scraper.extract_video_id(url)
        if not video_id:
            flash('Invalid YouTube video URL', 'error')
            return redirect(url_for('main.index'))

        video_details = scraper.get_video_details(video_id)

        if not video_details:
            flash('Could not fetch video details', 'error')
            return redirect(url_for('main.index'))

        video = db_service.create_video(
            channel_id=None,
            video_id=video_id,
            title=video_details.get('title', 'Unknown'),
            url=url,
            view_count=video_details.get('view_count', 0),
            like_count=video_details.get('like_count', 0),
            description=video_details.get('description', ''),
            duration=video_details.get('duration', ''),
            upload_date=video_details.get('upload_date')
        )

        comments = scraper.get_video_comments(video_id)
        db_service.add_comments_to_video(video_id, comments)

        flash(f'Successfully scraped video: {video_details.get("title")}', 'success')
        return redirect(url_for('main.video_detail', video_id=video_id))

    except Exception as e:
        logger.error(f"Error scraping video: {e}")
        flash(f'Error scraping video: {str(e)}', 'error')
        return redirect(url_for('main.index'))

@main_bp.route('/channel/<channel_id>')
def channel_detail(channel_id):
    db_service = DatabaseService()
    channel = db_service.get_channel_by_id(channel_id)
    if not channel:
        flash('Channel not found', 'error')
        return redirect(url_for('main.index'))

    videos = db_service.get_channel_videos(channel_id)
    return render_template('channel_detail.html', channel=channel, videos=videos)

@main_bp.route('/video/<video_id>')
def video_detail(video_id):
    db_service = DatabaseService()
    from models.database import Video
    video = Video.query.filter_by(video_id=video_id).first()
    if not video:
        flash('Video not found', 'error')
        return redirect(url_for('main.index'))

    comments = db_service.get_video_comments(video_id)
    return render_template('video_detail.html', video=video, comments=comments)

@main_bp.route('/database')
def database():
    db_service = DatabaseService()
    channels = db_service.get_all_channels()
    videos = db_service.get_all_videos()
    return render_template('database.html', channels=channels, videos=videos)

@main_bp.route('/api/channel/<channel_id>/stats')
def channel_stats(channel_id):
    db_service = DatabaseService()
    channel = db_service.get_channel_by_id(channel_id)
    if not channel:
        return jsonify({'error': 'Channel not found'}), 404

    return jsonify({
        'channel_id': channel.channel_id,
        'channel_name': channel.channel_name,
        'video_count': channel.video_count,
        'total_views': sum(v.view_count for v in channel.videos),
        'total_likes': sum(v.like_count for v in channel.videos)
    })

@main_bp.route('/api/video/<video_id>/comments')
def video_comments_api(video_id):
    db_service = DatabaseService()
    comments = db_service.get_video_comments(video_id)
    return jsonify([{
        'author_name': c.author_name,
        'comment_text': c.comment_text,
        'like_count': c.like_count,
        'published_at': c.published_at.isoformat() if c.published_at else None
    } for c in comments])