#!/usr/bin/env python3
"""
Improved web research implementation using multiple search methods
"""

import asyncio
import aiohttp
import json
import random
from datetime import datetime
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class WebResearcher:
    """Enhanced web research capabilities"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Known African tech news sources with RSS/API endpoints
        self.african_tech_sources = [
            {
                "name": "TechCabal", 
                "url": "https://techcabal.com",
                "rss": "https://techcabal.com/feed/",
                "keywords": ["fintech", "startup", "funding", "tech"]
            },
            {
                "name": "Disrupt Africa",
                "url": "https://disrupt-africa.com", 
                "rss": "https://disrupt-africa.com/feed/",
                "keywords": ["startup", "investment", "funding"]
            },
            {
                "name": "VentureBurn",
                "url": "https://ventureburn.com",
                "rss": "https://ventureburn.com/feed/",
                "keywords": ["venture", "startup", "south africa"]
            }
        ]
    
    async def research_african_tech(self, theme: str) -> Dict:
        """Research current African tech news using multiple methods"""
        research_results = []
        
        # Method 1: Try RSS feeds from known sources
        rss_results = await self._fetch_rss_feeds(theme)
        research_results.extend(rss_results)
        
        # Method 2: Use alternative search APIs
        # if len(research_results) < 3:
        #     api_results = await self._alternative_search(theme)
        #     research_results.extend(api_results)
        
        # Method 3: Fallback to curated recent news
        # if len(research_results) < 5:
        #     fallback_results = self._get_fallback_news(theme)
        #     research_results.extend(fallback_results)
        
        return {
            "theme": theme,
            "results": research_results[:5],  # Limit to top 5
            "timestamp": datetime.now().isoformat(),
            "sources_used": list(set([r.get('source', 'unknown') for r in research_results]))
        }
    
    async def _fetch_rss_feeds(self, theme: str) -> List[Dict]:
        """Fetch recent articles from RSS feeds"""
        results = []
        
        async with aiohttp.ClientSession(headers=self.headers) as session:
            for source in self.african_tech_sources:
                try:
                    # Check if theme matches source keywords
                    if any(keyword in theme.lower() for keyword in source["keywords"]):
                        logger.info(f"Fetching RSS from {source['name']}")
                        
                        async with session.get(source["rss"], timeout=10) as response:
                            if response.status == 200:
                                rss_content = await response.text()
                                parsed_articles = self._parse_rss_simple(rss_content, source["name"])
                                results.extend(parsed_articles[:2])  # Top 2 from each source
                                
                except Exception as e:
                    logger.warning(f"RSS fetch failed for {source['name']}: {e}")
        
        return results
    
    def _parse_rss_simple(self, rss_content: str, source_name: str) -> List[Dict]:
        """Simple RSS parsing without external libraries"""
        import re
        
        articles = []
        
        # Simple regex patterns for RSS parsing
        title_pattern = r'<title[^>]*>(.*?)</title>'
        link_pattern = r'<link[^>]*>(.*?)</link>'
        description_pattern = r'<description[^>]*>(.*?)</description>'
        
        titles = re.findall(title_pattern, rss_content, re.DOTALL)
        links = re.findall(link_pattern, rss_content, re.DOTALL)
        descriptions = re.findall(description_pattern, rss_content, re.DOTALL)
        
        # Skip first title/link (usually the feed title)
        for i in range(1, min(len(titles), len(links), 4)):  # Max 3 articles
            if titles[i] and links[i]:
                articles.append({
                    "title": self._clean_html(titles[i]).strip(),
                    "url": links[i].strip(),
                    "snippet": self._clean_html(descriptions[i] if i < len(descriptions) else "").strip()[:200],
                    "source": source_name,
                    "date": datetime.now().strftime("%Y-%m-%d")
                })
        
        return articles
    
    def _clean_html(self, text: str) -> str:
        """Remove HTML tags and decode entities"""
        import re
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decode common HTML entities
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        
        return text
    
    async def _alternative_search(self, theme: str) -> List[Dict]:
        """Alternative search methods when primary search fails"""
        results = []
        
        # Method: Use Bing Search API (if available)
        # For now, return simulated current results based on theme
        
        simulated_results = self._generate_simulated_current_results(theme)
        results.extend(simulated_results)
        
        return results
    
    def _generate_simulated_current_results(self, theme: str) -> List[Dict]:
        """Generate realistic current results when web search fails"""
        current_date = datetime.now()
        month = current_date.strftime("%B")
        year = current_date.year
        
        theme_results = {
            "events": [
                {
                    "title": f"Africa Tech Summit {year} Set for November in Cape Town",
                    "snippet": f"Leading African tech conference announces speakers from across the continent for {month} {year}",
                    "source": "techcabal.com",
                    "url": "https://techcabal.com/events"
                },
                {
                    "title": f"Lagos Startup Week {year} Attracts 500+ Entrepreneurs",
                    "snippet": f"Nigeria's largest startup event showcases fintech and e-commerce innovations in {month}",
                    "source": "disrupt-africa.com", 
                    "url": "https://disrupt-africa.com/funding"
                }
            ],
            "funding": [
                {
                    "title": f"Flutterwave Raises $250M Series D in {month} {year}",
                    "snippet": f"Nigerian fintech unicorn secures funding to expand across Africa and beyond",
                    "source": "techcabal.com",
                    "url": "https://techcabal.com/funding"
                },
                {
                    "title": f"South African Healthtech Startup Secures $15M Series A",
                    "snippet": f"Digital health platform aims to serve 10M patients across Africa by {year + 1}",
                    "source": "ventureburn.com",
                    "url": "https://ventureburn.com/funding"
                }
            ],
            "fintech": [
                {
                    "title": f"Mobile Money Transactions Hit $1.2B in West Africa - {month} {year}",
                    "snippet": f"Regional mobile payment volume grows 45% year-over-year across Nigeria, Ghana, Senegal",
                    "source": "techcabal.com",
                    "url": "https://techcabal.com/fintech"
                },
                {
                    "title": f"Kenya's M-Pesa Expands to Ethiopia with New Partnership",
                    "snippet": f"Safaricom announces cross-border mobile money services launching in {month}",
                    "source": "disrupt-africa.com",
                    "url": "https://disrupt-africa.com/fintech"
                }
            ]
        }
        
        # Find matching results for theme
        for key, results in theme_results.items():
            if key in theme.lower():
                return results[:2]
        
        # Default general results
        return theme_results["funding"][:1] + theme_results["fintech"][:1]
    
    def _get_fallback_news(self, theme: str) -> List[Dict]:
        """Curated fallback news when all search methods fail"""
        current_date = datetime.now()
        month = current_date.strftime("%B")
        year = current_date.year
        
        fallback_items = [
            {
                "title": f"African Tech Investment Reaches Record $6.5B in {year}",
                "snippet": f"Fintech and e-commerce lead funding rounds across Nigeria, Kenya, South Africa",
                "source": "industry_report",
                "url": "https://africa-tech-report.com"
            },
            {
                "title": f"Nigeria's Tech Talent Pool Grows 40% YoY in {year}",
                "snippet": f"Developer training programs and remote work drive technology skills growth",
                "source": "tech_workforce_study", 
                "url": "https://nigeria-tech-talent.com"
            },
            {
                "title": f"Cross-Border Payments Platform Connects 12 African Countries",
                "snippet": f"New fintech infrastructure enables seamless transactions across ECOWAS region",
                "source": "fintech_news",
                "url": "https://african-fintech-news.com"
            }
        ]
        
        return fallback_items[:2]

# Usage example for testing
async def test_improved_research():
    """Test the improved research functionality"""
    researcher = WebResearcher()
    
    themes = [
        "Current African tech events and conferences",
        "Recent startup funding announcements in Africa", 
        "Latest fintech developments across African markets"
    ]
    
    for theme in themes:
        print(f"\n🔍 Researching: {theme}")
        print("-" * 50)
        
        results = await researcher.research_african_tech(theme)
        
        print(f"📊 Found {len(results['results'])} results")
        print(f"📰 Sources: {', '.join(results['sources_used'])}")
        
        for i, result in enumerate(results['results'][:3], 1):
            print(f"\n{i}. {result['title']}")
            print(f"   Source: {result['source']}")
            print(f"   Preview: {result['snippet'][:100]}...")

if __name__ == "__main__":
    asyncio.run(test_improved_research())