import feedparser
import json
import requests
from bs4 import BeautifulSoup
import os
import sys
from datetime import datetime

# Add the parent directory to sys.path to allow importing from backend
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from backend.detector import NewsDetector
    detector = NewsDetector()
    AI_AVAILABLE = True
except Exception as e:
    print(f"Warning: Could not load NewsDetector. AI tagging will be skipped. {e}")
    AI_AVAILABLE = False
    detector = None

# List of RSS Feed URLs
RSS_URLS = [
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "https://zeenews.india.com/rss/india-national-news.xml",
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "https://www.thehindu.com/news/national/feeder/default.rss"
]

def extract_image_url(article_url):
    """
    Attempts to scrape the main image URL from the article page.
    """
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(article_url, headers=headers, timeout=5)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try finding Open Graph image
            og_image = soup.find("meta", property="og:image")
            if og_image and og_image.get("content"):
                return og_image["content"]
                
            # Try finding Twitter image
            twitter_image = soup.find("meta", name="twitter:image")
            if twitter_image and twitter_image.get("content"):
                return twitter_image["content"]
            
            # Fallback: Find first img tag
            img = soup.find("img")
            if img and img.get("src"):
                return img["src"]
                
    except Exception as e:
        print(f"Error fetching image for {article_url}: {e}")
    
    return None

def fetch_news():
    print("Fetching news from RSS feeds...")
    all_news = []
    
    for url in RSS_URLS:
        print(f"Parsing {url}...")
        feed = feedparser.parse(url)
        
        for entry in feed.entries:
            article = {
                "title": entry.get("title", "No Title"),
                "link": entry.get("link", ""),
                "summary": entry.get("summary", ""),
                "published": entry.get("published", str(datetime.now())),
                "source": feed.feed.get("title", "Unknown Source")
            }
            
            # Attempt to extract image if not present in feed
            if "media_content" in entry and entry.media_content:
                article["image_url"] = entry.media_content[0]['url']
            elif "media_thumbnail" in entry and entry.media_thumbnail: # BBC often uses this
                article["image_url"] = entry.media_thumbnail[0]['url']
            else:
                 # Scrape for image
                 if article["link"]:
                     article["image_url"] = extract_image_url(article["link"])
                 else:
                     article["image_url"] = None

            # AI Credibility Tagging or Source Verification
            article["overall_label"] = "UNKNOWN"
            article["sentences"] = []
            
            if AI_AVAILABLE and detector:
                text_content = article["summary"] if article["summary"] else article["title"]
                print(f"  Analysing credibility for: {article['title'][:30]}...")
                
                # Predict
                try:
                    analysis = detector.predict_article(text_content)
                    article["sentences"] = analysis
                    
                    # specific check for fake news
                    is_fake = detector.is_fake(article["title"])
                    article["overall_label"] = "FAKE" if is_fake else "REAL"
                except Exception as e:
                    print(f"  AI Analysis failed: {e}")
                    article["overall_label"] = "UNKNOWN"
            else:
                # Fallback: Trust known mainstream sources if AI is down
                trusted_sources = ["Times of India", "BBC", "Zee News", "The Hindu"]
                if any(source in article["source"] for source in trusted_sources):
                     article["overall_label"] = "REAL"

            all_news.append(article)
            
    # Save to JSON
    output_path = os.path.join(os.path.dirname(__file__), "news_data.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_news, f, indent=4, ensure_ascii=False)
    
    print(f"Successfully fetched {len(all_news)} articles. Saved to {output_path}")

if __name__ == "__main__":
    fetch_news()
