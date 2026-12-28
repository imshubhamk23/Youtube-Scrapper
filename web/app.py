from youtube_scrapper import create_app
from config.settings import DevelopmentConfig, ProductionConfig, TestingConfig

app = create_app(DevelopmentConfig)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)