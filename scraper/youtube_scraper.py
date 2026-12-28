import re
import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs
from googleapiclient.discovery import build
from utils.logger import setup_logger

YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"


class YouTubeScraper:
    """YouTube video and channel scraper class.

    Uses YouTube Data API v3 as primary source, with web scraping fallback.
    """

    BASE_URL = "https://www.youtube.com"

    def __init__(self, api_key=None, timeout=10):
        self.logger = setup_logger('scraper')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })

        self.api_key = api_key or None
        try:
            self.youtube = build(
                YOUTUBE_API_SERVICE_NAME,
                YOUTUBE_API_VERSION,
                developerKey=self.api_key
            )
            self.logger.info("YouTube Data API v3 client initialized")
        except Exception as e:
            self.logger.warning(f"YouTube API client initialization failed: {e}")
            self.youtube = None

    def extract_channel_id(self, url):
        """Extract channel ID from various YouTube URL formats."""
        try:
            parsed = urlparse(url)

            if 'youtube.com' not in parsed.netloc and 'youtu.be' not in parsed.netloc:
                raise ValueError("Invalid YouTube URL")

            if parsed.path == '/watch':
                video_id = parse_qs(parsed.query).get('v')
                if video_id:
                    return None, video_id[0]

            if '/c/' in parsed.path or '/channel/' in parsed.path:
                parts = parsed.path.split('/')
                for i, part in enumerate(parts):
                    if part in ['c', 'channel'] and i + 1 < len(parts):
                        return parts[i + 1], None

            if 'YouTube' in parsed.netloc or parsed.netloc.startswith('www.youtube'):
                if '/@' in parsed.path:
                    custom_url = parsed.path.split('/@')[1].split('/')[0]
                    return f"@{custom_url}", None

            return None, None
        except Exception as e:
            self.logger.error(f"Error extracting channel/video ID: {e}")
            raise

    def extract_video_id(self, url):
        """Extract video ID from YouTube URL."""
        try:
            parsed = urlparse(url)

            if parsed.path == '/watch':
                video_id = parse_qs(parsed.query).get('v')
                return video_id[0] if video_id else None

            if 'youtu.be' in parsed.netloc:
                return parsed.path.lstrip('/')

            if '/embed/' in parsed.path:
                return parsed.path.split('/embed/')[1].split('?')[0]

            parts = parsed.path.split('/')
            if len(parts) >= 3 and parts[1] == 'embed':
                return parts[2].split('?')[0]

            return None
        except Exception as e:
            self.logger.error(f"Error extracting video ID: {e}")
            return None

    def get_video_comments(self, video_id, max_comments=100):
        """Get video comments from YouTube Data API."""
        try:
            comments = []

            # Step 1: Try YouTube Data API (most reliable)
            if self.youtube:
                try:
                    request = self.youtube.commentThreads().list(
                        part='snippet',
                        videoId=video_id,
                        maxResults=min(max_comments, 100),
                        textFormat='plainText'
                    )
                    response = request.execute()

                    for item in response.get('items', []):
                        snippet = item.get('snippet', {})
                        top_comment = snippet.get('topLevelComment', {}).get('snippet', {})

                        # Parse ISO datetime to Python datetime object
                        published_at = top_comment.get('publishedAt')
                        if published_at:
                            from datetime import datetime
                            try:
                                published_at = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                            except:
                                published_at = None

                        comments.append({
                            'author_name': top_comment.get('authorDisplayName', 'Unknown'),
                            'comment_text': top_comment.get('textDisplay', ''),
                            'like_count': int(top_comment.get('likeCount', 0)),
                            'published_at': published_at,
                            'author_channel_id': top_comment.get('authorChannelId', {}).get('value')
                        })

                    if comments:
                        self.logger.info(f"Found {len(comments)} comments for video {video_id}")
                        return comments
                except Exception as e:
                    self.logger.warning(f"YouTube API comment fetch failed: {e}")

            # Step 2: Fallback to HTML scraping (less reliable, may not work with current YouTube structure)
            try:
                url = f"{self.BASE_URL}/watch?v={video_id}"
                response = self.session.get(url, timeout=self.timeout)

                if response.status_code != 200:
                    return comments

                soup = BeautifulSoup(response.text, 'lxml')

                comment_containers = soup.find_all('div', {'id': 'content-text'})
                author_containers = soup.find_all('div', class_='author-text')

                for i, container in enumerate(comment_containers[:max_comments]):
                    comment_text = container.get_text(strip=True)

                    author = "Unknown"
                    if i < len(author_containers):
                        author_elem = author_containers[i].find('a')
                        if author_elem:
                            author = author_elem.get_text(strip=True)
                        else:
                            author = author_containers[i].get_text(strip=True)

                    like_count = 0
                    like_button = container.find_parent('div', {'class': 'like-button-like'})
                    if like_button:
                        like_span = like_button.find('span')
                        if like_span and like_span.get_text().strip().isdigit():
                            like_count = int(like_span.get_text().strip())

                    comments.append({
                        'author_name': author,
                        'comment_text': comment_text,
                        'like_count': like_count
                    })
            except Exception as e:
                self.logger.warning(f"HTML comment scraping failed: {e}")

            self.logger.info(f"Found {len(comments)} comments for video {video_id}")
            return comments

        except Exception as e:
            self.logger.error(f"Error getting video comments: {e}")
            return []

    def get_video_details(self, video_id):
        """Get video details from YouTube page."""
        try:
            url = f"{self.BASE_URL}/watch?v={video_id}"
            response = self.session.get(url, timeout=self.timeout)

            if response.status_code != 200:
                raise Exception(f"Failed to fetch video page: {response.status_code}")

            soup = BeautifulSoup(response.text, 'lxml')

            title_tag = soup.find('h1', {'ytid': 'title'})
            if not title_tag:
                title_tag = soup.find('title')
            title = title_tag.get_text(strip=True).replace(' - YouTube', '') if title_tag else "Unknown"

            description_tag = soup.find('div', {'id': 'description'})
            if not description_tag:
                meta_desc = soup.find('meta', {'name': 'description'})
                description = meta_desc['content'] if meta_desc else ""
            else:
                description = description_tag.get_text(strip=True)
            description = description[:5000] if description else ""

            view_count = 0
            like_count = 0

            # Step 1: Try YouTube Data API first (most reliable)
            if self.youtube:
                try:
                    request = self.youtube.videos().list(
                        part='statistics,snippet',
                        id=video_id
                    )
                    api_response = request.execute()
                    if api_response.get('items'):
                        item = api_response['items'][0]
                        statistics = item.get('statistics', {})
                        view_count = int(statistics.get('viewCount', 0) or 0)
                        like_count = int(statistics.get('likeCount', 0) or 0)
                except Exception as e:
                    self.logger.warning(f"YouTube API failed: {e}")

            # Step 2: Try ytInitialData from the page (JavaScript-rendered data)
            if view_count == 0 or like_count == 0:
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string and 'var ytInitialData' in script.string:
                        try:
                            start = script.string.find('var ytInitialData = ')
                            if start >= 0:
                                start += len('var ytInitialData = ')
                                end = script.string.find(';', start)
                                if end == -1:
                                    end = len(script.string)
                                data_str = script.string[start:end]
                                data = json.loads(data_str)

                                contents = data.get('contents', {})
                                nxt = contents.get('twoColumnWatchNextResults', {})
                                results = nxt.get('results', {})
                                inner_results = results.get('results', [])

                                for r in inner_results:
                                    if isinstance(r, dict):
                                        for key, val in r.items():
                                            if isinstance(val, dict):
                                                vr = val.get('videoRenderer', {})
                                                if vr:
                                                    view_count_text = vr.get('viewCountText', {})
                                                    if view_count_text:
                                                        simple = view_count_text.get('simpleText', '')
                                                        if simple:
                                                            view_count = self._parse_count(simple)

                                                    agg = vr.get('aggregationStatistics', {})
                                                    if agg:
                                                        like_str = agg.get('likeCount', '0')
                                                        like_count = int(like_str) if str(like_str).isdigit() else 0

                                                    break
                                        if view_count > 0 or like_count > 0:
                                            break
                                if view_count > 0 or like_count > 0:
                                    break
                        except Exception as e:
                            self.logger.warning(f"ytInitialData extraction failed: {e}")

            # Step 3: Try JSON-LD structured data
            if view_count == 0 or like_count == 0:
                scripts = soup.find_all('script', type='application/ld+json')
                for script in scripts:
                    try:
                        data = json.loads(script.string)
                        if data.get('@type') == 'VideoObject':
                            if 'viewCount' in data:
                                view_count = data.get('viewCount', 0) or 0
                            if 'interactionCount' in data:
                                like_count = data.get('interactionCount', 0) or 0
                            break
                    except (json.JSONDecodeError, TypeError):
                        continue

            # Step 4: Fallback - extract from HTML elements
            if view_count == 0:
                view_selectors = [
                    soup.find('span', {'class': 'view-count'}),
                    soup.find('div', {'id': 'view-count'}),
                ]
                for view_tag in view_selectors:
                    if view_tag:
                        view_text = view_tag.get_text()
                        match = re.search(r'([\d,]+)', view_text)
                        if match:
                            view_count = int(match.group(1).replace(',', ''))
                            break

            if like_count == 0:
                like_selectors = [
                    soup.find('button', {'id': 'like-button'}),
                    soup.find('span', {'class': 'like-button'}),
                ]
                for like_tag in like_selectors:
                    if like_tag:
                        like_span = like_tag.find('span')
                        if like_span:
                            text = like_span.get_text().strip().replace(',', '')
                            if text.isdigit():
                                like_count = int(text)
                            else:
                                like_count = self._parse_count(text)

            duration = ''
            upload_date = None

            scripts = soup.find_all('script', type='application/ld+json')
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if data.get('@type') == 'VideoObject':
                        duration = data.get('duration', '') or ''
                        date_str = data.get('uploadDate', '')
                        if date_str:
                            from datetime import datetime
                            try:
                                upload_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                            except:
                                upload_date = None
                        break
                except (json.JSONDecodeError, TypeError, ValueError):
                    continue

            return {
                'title': title,
                'description': description,
                'view_count': view_count,
                'like_count': like_count,
                'duration': duration,
                'upload_date': upload_date
            }

        except Exception as e:
            self.logger.error(f"Error getting video details: {e}")
            raise

    def _parse_count(self, text):
        """Parse view/like count text, handling K/M suffixes."""
        if not text:
            return 0
        text = text.strip().replace(',', '')

        if text.upper().endswith('K'):
            try:
                return int(float(text[:-1]) * 1000)
            except:
                pass

        if text.upper().endswith('M'):
            try:
                return int(float(text[:-1]) * 1000000)
            except:
                pass

        try:
            return int(text)
        except:
            try:
                return float(text)
            except:
                return 0

    def get_channel_video_count(self, channel_url):
        """Get video count from channel page or YouTube API."""
        try:
            if self.youtube:
                try:
                    parsed = urlparse(channel_url)
                    custom_name = None

                    if '/c/' in parsed.path:
                        custom_name = parsed.path.split('/c/')[1].split('/')[0]
                    elif '/@' in parsed.path:
                        custom_name = parsed.path.split('/@')[1].split('/')[0]

                    if custom_name:
                        # Try direct channel lookup first
                        request = self.youtube.channels().list(
                            part='id,snippet,statistics',
                            forUsername=custom_name
                        )
                        response = request.execute()
                        if response.get('items'):
                            item = response['items'][0]
                            return {
                                'channel_id': item['id'],
                                'channel_name': item['snippet']['title'],
                                'channel_url': channel_url,
                                'video_count': int(item['statistics'].get('videoCount', 0))
                            }

                        # Try search with multiple query variations
                        # For custom names that might map to "Name Thinks", try that variation

                        # Convert camelCase or concatenated names to spaced words
                        spaced = re.sub(r'([a-z])([A-Z])', r'\1 \2', custom_name)
                        spaced_words = spaced.replace('-', ' ').split()
                        spaced = ' '.join(w.capitalize() for w in spaced_words)

                        search_queries = [
                            custom_name,
                            f"{custom_name} tech",
                            custom_name.title(),
                            f"{custom_name.title()} Thinks",
                            f"{custom_name.title()} Code",
                        ]

                        # For lowercase names without spaces, add "Thinks" suffix
                        # e.g., "amittechie" -> "Amit Thinks"
                        if custom_name.islower() and ' ' not in custom_name:
                            search_queries.extend([
                                f"{custom_name.title()[:6]} Thinks",
                                f"{custom_name.title()[:-3]} Thinks" if len(custom_name) > 6 else None,
                            ])
                            # Remove None values
                            search_queries = [q for q in search_queries if q]
                        found_channel = None

                        for query in search_queries:
                            if found_channel:
                                break
                            try:
                                request = self.youtube.search().list(
                                    part='snippet',
                                    q=query,
                                    type='channel',
                                    maxResults=50
                                )
                                response = request.execute()

                                if response.get('items'):
                                    for item in response['items']:
                                        title = item.get('snippet', {}).get('title', '').lower()
                                        search_channel_id = item['id'].get('channelId')
                                        if not search_channel_id:
                                            continue

                                        # Try exact match first
                                        if title == query.lower():
                                            found_channel = {'id': search_channel_id, 'title': title}
                                            break

                                        # Check if the search query matches the title reasonably
                                        query_words = set(query.lower().replace('-', ' ').split())
                                        title_words = set(title.split())
                                        common_words = query_words & title_words

                                        # If more than half the query words are in the title, consider it a match
                                        if len(query_words) > 0 and len(common_words) / len(query_words) >= 0.5:
                                            found_channel = {'id': search_channel_id, 'title': title}
                                            break

                                        # Get video count to validate matches
                                        try:
                                            stats_req = self.youtube.channels().list(part='statistics', id=search_channel_id)
                                            stats_resp = stats_req.execute()
                                            if stats_resp.get('items'):
                                                video_count = int(stats_resp['items'][0]['statistics'].get('videoCount', 0))
                                            else:
                                                video_count = 0
                                        except:
                                            video_count = 0

                                        # If video count is very high (>100), it's likely a valid content creator
                                        if video_count > 100:
                                            found_channel = {'id': search_channel_id, 'title': title, 'video_count': video_count}
                                            break
                                    break
                            except Exception:
                                continue

                        if found_channel:
                            request = self.youtube.channels().list(
                                part='id,snippet,statistics',
                                id=found_channel['id']
                            )
                            full_response = request.execute()
                            if full_response.get('items'):
                                ch = full_response['items'][0]
                                return {
                                    'channel_id': ch['id'],
                                    'channel_name': ch['snippet']['title'],
                                    'channel_url': channel_url,
                                    'video_count': int(ch['statistics'].get('videoCount', 0))
                                }
                except Exception as e:
                    self.logger.warning(f"API channel lookup failed: {e}")

            # Fallback to HTML scraping with ytInitialData extraction
            if '/channel/' not in channel_url and '/c/' not in channel_url and '/@' not in channel_url:
                raise ValueError("Invalid channel URL format")

            response = self.session.get(channel_url, timeout=self.timeout)

            if response.status_code != 200:
                raise Exception(f"Failed to fetch channel page: {response.status_code}")

            soup = BeautifulSoup(response.text, 'lxml')

            channel_name = "Unknown Channel"
            channel_id = None
            video_count = 0

            # Use ytInitialData for more reliable info
            for script in soup.find_all('script'):
                if script.string and 'ytInitialData' in script.string:
                    try:
                        start = script.string.find('var ytInitialData = ')
                        if start >= 0:
                            start += len('var ytInitialData = ')
                            end = script.string.find(';', start)
                            data_str = script.string[start:end]
                            data = json.loads(data_str)

                            header = data.get('metadata', {}).get('channelMetadataRenderer', {})
                            if header:
                                channel_name = header.get('title', 'Unknown Channel')
                                channel_id = header.get('externalId')

                                # If we have channel_id, get video count from API
                                if channel_id and self.youtube:
                                    request = self.youtube.channels().list(
                                        part='statistics',
                                        id=channel_id
                                    )
                                    stats_response = request.execute()
                                    if stats_response.get('items'):
                                        video_count = int(stats_response['items'][0]['statistics'].get('videoCount', 0))
                                        return {
                                            'channel_id': channel_id,
                                            'channel_name': channel_name,
                                            'channel_url': channel_url,
                                            'video_count': video_count
                                        }
                                    break
                    except Exception as e:
                        self.logger.warning(f"ytInitialData extraction failed: {e}")

            # Fallback: extract from title tag and HTML
            title_tag = soup.find('title')
            if title_tag:
                channel_name = title_tag.get_text().replace(' - YouTube', '').strip()

            # Try to extract video count from page text
            count_elements = soup.find_all(string=re.compile(r'videos|uploads', re.I))
            for text in count_elements:
                match = re.search(r'([\d,]+)\s*(?:videos|uploads)', text, re.I)
                if match:
                    video_count = int(match.group(1).replace(',', ''))
                    break

            if not channel_id:
                channel_id_match = re.search(r'channel/([^/?]+)', channel_url)
                if channel_id_match:
                    channel_id = channel_id_match.group(1)
                else:
                    channel_id = channel_url.rstrip('/').split('/')[-1]

            return {
                'channel_id': channel_id,
                'channel_name': channel_name,
                'channel_url': channel_url,
                'video_count': video_count
            }

        except Exception as e:
            self.logger.error(f"Error getting channel info: {e}")
            raise

    def scrape_channel(self, channel_url):
        """Get a sample of videos from a channel using YouTube Data API."""
        try:
            channel_info = self.get_channel_video_count(channel_url)

            videos = []

            # Step 1: Try to get channel ID from the URL
            channel_id = channel_info.get('channel_id')

            # Step 2: Get videos from the channel using API
            if channel_id and self.youtube:
                try:
                    # Use search to get videos from the channel
                    request = self.youtube.search().list(
                        part='snippet',
                        channelId=channel_id if channel_id.startswith('UC') else None,
                        q=None,  # Will be set below for custom URL lookup
                        type='video',
                        maxResults=10
                    )

                    # If channel_id is not a proper ID, we need to find it first
                    if not channel_id or not channel_id.startswith('UC'):
                        # Use custom name search
                        parsed = urlparse(channel_url)
                        if '/c/' in parsed.path:
                            custom_name = parsed.path.split('/c/')[1].split('/')[0]
                            request = self.youtube.search().list(
                                part='snippet',
                                q=custom_name,
                                type='video',
                                maxResults=10
                            )
                        elif '/@' in parsed.path:
                            custom_name = parsed.path.split('/@')[1].split('/')[0]
                            request = self.youtube.search().list(
                                part='snippet',
                                q=custom_name,
                                type='video',
                                maxResults=10
                            )

                    response = request.execute()

                    for item in response.get('items', []):
                        video_id = item['id'].get('videoId')
                        snippet = item.get('snippet', {})

                        if video_id:
                            videos.append({
                                'video_id': video_id,
                                'title': snippet.get('title', 'Unknown'),
                                'url': f"{self.BASE_URL}/watch?v={video_id}"
                            })

                    if videos:
                        self.logger.info(f"Found {len(videos)} videos for channel {channel_info['channel_name']} via API")
                        return channel_info, videos
                except Exception as e:
                    self.logger.warning(f"API videos fetch failed: {e}")

            # Step 3: Fallback to HTML scraping (may not work with current YouTube structure)
            videos_url = f"{channel_url.rstrip('/')}/videos"
            if '/c/' in channel_url:
                parsed = urlparse(channel_url)
                custom_name = parsed.path.split('/c/')[1].split('/')[0]
                videos_url = f"{self.BASE_URL}/c/{custom_name}/videos"

            response = self.session.get(videos_url, timeout=self.timeout)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')

                video_links = soup.find_all('a', href=re.compile(r'/watch\?v='))

                seen_videos = set()
                for link in video_links:
                    href = link.get('href', '')
                    video_id_match = re.search(r'v=([^&]+)', href)
                    if video_id_match:
                        video_id = video_id_match.group(1)
                        if video_id not in seen_videos:
                            seen_videos.add(video_id)
                            title = link.get('title', 'Unknown')
                            videos.append({
                                'video_id': video_id,
                                'title': title,
                                'url': f"{self.BASE_URL}/watch?v={video_id}"
                            })

            self.logger.info(f"Found {len(videos)} videos for channel {channel_info['channel_name']}")
            return channel_info, videos

        except Exception as e:
            self.logger.error(f"Error scraping channel: {e}")
            raise