from flask import Flask, jsonify, request
from flask_cors import CORS
import feedparser
from datetime import datetime
from email.utils import parsedate_to_datetime
import os
from config import config

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configure app
config_name = os.getenv('FLASK_ENV', 'development')
app.config.from_object(config.get(config_name, config['default']))

# RSS feeds organized by region/category
REGIONAL_FEEDS = {
    'españa': [
        {'name': 'El País', 'url': 'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada'},
        {'name': 'BBC News - Mundo', 'url': 'http://feeds.bbc.co.uk/mundo/rss.xml'},
        {'name': 'RTVE.es', 'url': 'https://www.rtve.es/api/noticias/rss'},
        {'name': 'Marca.com', 'url': 'https://www.marca.com/rss/portada.xml'},
        {'name': '20minutos', 'url': 'https://www.20minutos.es/rss/'},
    ],
    'europa': [
        {'name': 'BBC News - Europe', 'url': 'http://feeds.bbc.co.uk/news/world/europe/rss.xml'},
        {'name': 'Deutsche Welle', 'url': 'https://rss.dw.com/rdf/en/rss-en-all'},
        {'name': 'France 24', 'url': 'https://www.france24.com/en/rss'},
        {'name': 'Euronews', 'url': 'https://www.euronews.com/rss?level=theme&name=news'},
    ],
    'estados-unidos': [
        {'name': 'CNN', 'url': 'http://rss.cnn.com/rss/cnn_topstories.rss'},
        {'name': 'BBC News - US', 'url': 'http://feeds.bbc.co.uk/news/world/us_and_canada/rss.xml'},
        {'name': 'NPR', 'url': 'https://feeds.npr.org/1001/rss.xml'},
        {'name': 'USA Today', 'url': 'https://www.usatoday.com/news/?source=usatodayfeeds'},
        {'name': 'The New York Times', 'url': 'https://feeds.nytimes.com/services/xml/rss/nyt/HomePage.xml'},
    ],
    'tecnología': [
        {'name': 'TechCrunch', 'url': 'http://feeds.techcrunch.com/techcrunch/'},
        {'name': 'The Verge', 'url': 'https://www.theverge.com/rss/index.xml'},
        {'name': 'Engadget', 'url': 'https://www.engadget.com/rss.xml'},
        {'name': 'Wired', 'url': 'https://www.wired.com/feed/rss'},
    ],
}

# For backward compatibility
DEFAULT_FEEDS = [
    feed for region_feeds in REGIONAL_FEEDS.values() 
    for feed in region_feeds
]

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'ok'}), 200

@app.route('/api/regions', methods=['GET'])
def get_regions():
    """Get available regions"""
    regions = list(REGIONAL_FEEDS.keys())
    return jsonify({
        'status': 'success',
        'regions': regions,
        'count': len(regions)
    }), 200

@app.route('/api/region/<region>', methods=['GET'])
def get_region_feeds(region):
    """Get news from a specific region"""
    region_lower = region.lower()
    
    if region_lower not in REGIONAL_FEEDS:
        return jsonify({
            'status': 'error',
            'message': f'Región no encontrada. Regiones disponibles: {list(REGIONAL_FEEDS.keys())}'
        }), 404
    
    try:
        all_articles = []
        feeds = REGIONAL_FEEDS[region_lower]
        
        for feed in feeds:
            articles = fetch_feed(feed['url'], feed['name'])
            all_articles.extend(articles)
        
        # Sort by publication date (newest first)
        def safe_date_key(article):
            try:
                return datetime.fromisoformat(article['published'])
            except:
                return datetime.now()
        
        all_articles.sort(key=safe_date_key, reverse=True)
        
        return jsonify({
            'status': 'success',
            'region': region_lower,
            'count': len(all_articles),
            'feeds_count': len(feeds),
            'articles': all_articles[:50]  # Return latest 50 articles
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/feeds', methods=['GET'])
def get_all_feeds():
    """Get news from all configured feeds"""
    try:
        all_articles = []
        
        for feed in DEFAULT_FEEDS:
            articles = fetch_feed(feed['url'], feed['name'])
            all_articles.extend(articles)
        
        # Sort by publication date (newest first)
        def safe_date_key(article):
            try:
                return datetime.fromisoformat(article['published'])
            except:
                return datetime.now()
        
        all_articles.sort(key=safe_date_key, reverse=True)
        
        return jsonify({
            'status': 'success',
            'count': len(all_articles),
            'articles': all_articles[:50]  # Return latest 50 articles
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/feeds/<int:start>/<int:end>', methods=['GET'])
def get_feeds_paginated(start, end):
    """Get paginated news articles"""
    try:
        all_articles = []
        
        for feed in DEFAULT_FEEDS:
            articles = fetch_feed(feed['url'], feed['name'])
            all_articles.extend(articles)
        
        all_articles.sort(key=lambda x: datetime.fromisoformat(x['published']), reverse=True)
        
        return jsonify({
            'status': 'success',
            'total': len(all_articles),
            'articles': all_articles[start:end]
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/feed/<path:url>', methods=['GET'])
def get_single_feed(url):
    """Get articles from a specific feed"""
    try:
        articles = fetch_feed(url, 'Custom Feed')
        return jsonify({
            'status': 'success',
            'count': len(articles),
            'articles': articles
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/article/<int:article_id>', methods=['GET'])
def get_article(article_id):
    """Get full article content"""
    try:
        all_articles = []
        for feed in DEFAULT_FEEDS:
            articles = fetch_feed(feed['url'], feed['name'])
            all_articles.extend(articles)
        
        if 0 <= article_id < len(all_articles):
            return jsonify({
                'status': 'success',
                'article': all_articles[article_id]
            }), 200
        else:
            return jsonify({'status': 'error', 'message': 'Article not found'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

def fetch_feed(feed_url, feed_name):
    """Fetch and parse RSS feed"""
    try:
        feed = feedparser.parse(feed_url)
        articles = []
        
        for entry in feed.entries[:20]:  # Limit to 20 articles per feed
            # Parse date safely
            published_date = datetime.now().isoformat()
            if 'published' in entry:
                try:
                    # Try ISO format first
                    parsed_date = datetime.fromisoformat(entry.get('published', ''))
                    # Convert to naive datetime if it has timezone info
                    if parsed_date.tzinfo:
                        parsed_date = parsed_date.replace(tzinfo=None)
                    published_date = parsed_date.isoformat()
                except:
                    try:
                        # Try RFC 2822 format (email format)
                        parsed_date = parsedate_to_datetime(entry.get('published', ''))
                        # Convert to naive datetime if it has timezone info
                        if parsed_date.tzinfo:
                            parsed_date = parsed_date.replace(tzinfo=None)
                        published_date = parsed_date.isoformat()
                    except:
                        # Fallback to current time if parsing fails
                        published_date = datetime.now().isoformat()
            
            article = {
                'title': entry.get('title', 'No title'),
                'description': entry.get('summary', entry.get('description', 'No description'))[:500],
                'link': entry.get('link', '#'),
                'image': extract_image(entry),
                'published': published_date,
                'source': feed_name,
                'author': entry.get('author', 'Unknown'),
                'full_content': entry.get('summary', entry.get('description', 'No content available'))
            }
            articles.append(article)
        
        return articles
    except Exception as e:
        print(f"Error fetching {feed_name}: {str(e)}")
        return []

def extract_image(entry):
    """Extract image URL from feed entry"""
    # Try to get media:content
    if 'media_content' in entry:
        return entry['media_content'][0].get('url', '')
    
    # Try to get image tag
    if 'image' in entry:
        return entry['image'].get('href', '')
    
    # Default placeholder
    return 'https://via.placeholder.com/400x300?text=News'

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
