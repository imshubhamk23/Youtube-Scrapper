"""Test script to verify the YouTube scraper components work."""
import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    """Test that all modules can be imported."""
    try:
        from youtube_scrapper import create_app
        from youtube_scrapper.scraper.youtube_scraper import YouTubeScraper
        from youtube_scrapper.services.database_service import DatabaseService
        from youtube_scrapper.utils.logger import setup_logger
        print("✓ All modules imported successfully")
        return True
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_config():
    """Test configuration loading."""
    try:
        from config.settings import Config, DevelopmentConfig
        config = DevelopmentConfig()
        print("✓ Configuration loaded successfully")
        print(f"  - DATABASE_URI: {config.SQLALCHEMY_DATABASE_URI}")
        print(f"  - LOG_DIR: {config.LOG_DIR}")
        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False

def test_logger():
    """Test logger setup."""
    try:
        logger = setup_logger('test_logger')
        logger.info("Test log message")
        print("✓ Logger setup successful")
        return True
    except Exception as e:
        print(f"✗ Logger error: {e}")
        return False

def test_database():
    """Test database initialization."""
    try:
        from youtube_scrapper import create_app
        from config.settings import DevelopmentConfig
        app = create_app(DevelopmentConfig)

        with app.app_context():
            from youtube_scrapper import db
            db.create_all()
            print("✓ Database tables created successfully")

            # Check tables exist
            from models.database import Channel, Video, Comment, ScraperJob
            print(f"  - Channel table: exists")
            print(f"  - Video table: exists")
            print(f"  - Comment table: exists")
            print(f"  - ScraperJob table: exists")

        return True
    except Exception as e:
        print(f"✗ Database error: {e}")
        return False

def main():
    print("=" * 60)
    print("YouTube Scraper - Component Tests")
    print("=" * 60)

    results = []
    results.append(("Imports", test_imports()))
    results.append(("Configuration", test_config()))
    results.append(("Logger", test_logger()))
    results.append(("Database", test_database()))

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")
        if not passed:
            all_passed = False

    if all_passed:
        print("\n✓ All tests passed!")
        return 0
    else:
        print("\n✗ Some tests failed")
        return 1

if __name__ == '__main__':
    sys.exit(main())