# YouTube Scraper

A comprehensive YouTube scraping dashboard built with Python, Flask, and MySQL. Scrape video details, channel statistics, and comments using the YouTube Data API v3, store everything in a relational database, and visualize results through a Bootstrap-powered web interface.

## Features

- **Channel Video Count**: Get total video count for any YouTube channel (supports `/c/`, `/channel/`, `/@`, and custom URLs)
- **Video Details**: Scrape title, description, view count, like count, duration, and upload date
- **Comments**: Retrieve up to 100 comments per video with author names and like counts
- **MySQL Database**: Store channels, videos, and comments with relational schema
- **Dashboard**: Bootstrap 5 web interface at `localhost:5000`
- **Database Browser**: Built-in page to browse all stored channels and videos
- **Export Data**: Export channels, videos, and comments as CSV or JSON files
- **Logging**: Comprehensive logging throughout the application
- **Exception Handling**: Robust error handling at every layer
- **Modular Architecture**: Separated scraper, database service, models, and routes

## Project Structure

```
Youtube-Scrapper/
├── .env.example                  # Environment configuration template (sanitized - no real credentials)
├── .gitignore                    # Git ignore rules
├── README.md                     # This file
├── requirements.txt              # Python dependencies
├── run.py                        # Application entry point
├── web/app.py                    # Flask app factory
├── config/settings.py            # Configuration classes
├── scraper/youtube_scraper.py    # YouTube scraper class
├── services/database_service.py  # Database service layer
├── models/database.py            # SQLAlchemy models
├── utils/logger.py               # Logging utility
├── web/routes.py                 # Flask route handlers
├── test_components.py            # Component tests
└── web/templates/                # HTML templates
    ├── base.html                 # Base template
    ├── index.html                # Dashboard homepage
    ├── channel_detail.html       # Channel details page
    ├── video_detail.html         # Video details page
    └── database.html             # Database browser page
```

## Prerequisites

- Python 3.8+
- MySQL database server
- YouTube Data API v3 key ([Get one here](https://console.cloud.google.com/apis/credentials))

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/imshubhamk23/Youtube-Scrapper.git
   cd Youtube-Scrapper
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   Copy `.env.example` to `.env` and fill in your values:
   ```bash
   cp .env.example .env
   ```

   Update `.env` with your MySQL credentials and YouTube API key:
   ```env
   DATABASE_URI=mysql+mysqlconnector://username:password@localhost:3306/youtube_scraper
   YOUTUBE_API_KEY=your-youtube-api-key-here
   ```

4. **Create the MySQL database**
   ```sql
   CREATE DATABASE youtube_scraper;
   ```

5. **Run the application**
   ```bash
   python run.py
   ```

   Open your browser at **http://localhost:5000**

## Usage

### Scrape a Channel

1. Click **Scrape Channel**
2. Enter a YouTube channel URL (e.g., `https://www.youtube.com/c/amittechie`)
3. Click **Go**
4. View the channel details and list of scraped videos

### Scrape a Video

1. Click **Scrape Video**
2. Enter a YouTube video URL (e.g., `https://www.youtube.com/watch?v=VIDEO_ID`)
3. Click **Go**
4. View video details including views, likes, duration, and comments

### Browse the Database

1. Click **View Database** on the homepage
2. Browse all stored channels and videos
3. Click into any channel to see its videos
4. Click into any video to see its comments

### Export Data

1. Click **View Database** to open the database browser
2. Click the export buttons to download data:
   - **Export Channels CSV/JSON** - Export all channel records
   - **Export Videos CSV/JSON** - Export all video records with views, likes, comment counts
   - **Export Comments CSV/JSON** - Export all comments with video context and author info

3. Files will download automatically in the chosen format

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard homepage |
| `/scrape_channel` | POST | Scrape a YouTube channel |
| `/scrape_video` | POST | Scrape a YouTube video |
| `/channel/<channel_id>` | GET | Channel details page |
| `/video/<video_id>` | GET | Video details page with comments |
| `/database` | GET | Database browser (channels & videos) |
| `/api/channel/<channel_id>/stats` | GET | Channel statistics JSON |
| `/api/video/<video_id>/comments` | GET | Video comments JSON |

## Export Formats

- **CSV** - Comma-separated values, openable in Excel/Google Sheets
- **JSON** - JavaScript Object Notation, importable into databases or scripts

### Example CSV Output (channels.csv):
```
Channel ID,Channel Name,Channel URL,Video Count,Created At
UCgnr2Lkl1LZf0IOKRDAoJ2g,Amit Thinks,https://www.youtube.com/c/amittechie,2955,2024-01-15T10:30:00
```

### Example JSON Output (videos.json):
```json
[
  {
    "video_id": "dQw4w9WgXcQ",
    "title": "Rick Astley - Never Gonna Give You Up",
    "channel_id": "UC123456789",
    "view_count": 1850789752,
    "like_count": 19604973,
    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "duration": "",
    "upload_date": "2009-10-25T09:51:13",
    "comment_count": 100
  }
]
```

## Database Schema

### Channels Table
- `channel_id` — YouTube channel ID (unique)
- `channel_name` — Channel display name
- `channel_url` — Channel URL
- `video_count` — Total video count
- `created_at`, `updated_at` — Timestamps

### Videos Table
- `video_id` — YouTube video ID (unique)
- `channel_id` — Foreign key to channels
- `title` — Video title
- `description` — Video description
- `view_count` — Number of views
- `like_count` — Number of likes
- `duration` — Video duration
- `upload_date` — Upload date

### Comments Table
- `video_id` — Foreign key to videos
- `author_name` — Comment author
- `comment_text` — Comment content
- `like_count` — Comment likes
- `published_at` — Comment publication time
- `created_at` — Database creation timestamp

## Technologies Used

- **Flask** — Web framework
- **Flask-SQLAlchemy** — ORM for database operations
- **YouTube Data API v3** — Official YouTube data source
- **MySQL** — Relational database
- **Bootstrap 5** — Frontend UI framework
- **python-dotenv** — Environment variable management

## Testing

Run component tests:
```bash
python test_components.py
```

## License

This project is for educational and personal use. YouTube Data API usage is subject to Google's API Terms of Service.

---

Built with Python, Flask, MySQL, and YouTube Data API v3.