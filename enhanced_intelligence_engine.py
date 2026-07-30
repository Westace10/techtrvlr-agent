#!/usr/bin/env python3
"""
Enhanced Intelligence Collector with Business Database Integration
Comprehensive data collection, processing, and personalization
"""

import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import re
from abc import ABC, abstractmethod
import sqlite3
from contextlib import asynccontextmanager
import xml.etree.ElementTree as ET
import dateutil.parser

logger = logging.getLogger(__name__)

class SourceType(Enum):
    RSS_FEED = "rss_feed"
    API_ENDPOINT = "api_endpoint"
    WEB_SCRAPING = "web_scraping"
    DATABASE_QUERY = "database_query"
    SOCIAL_MEDIA = "social_media"

class DataQuality(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNVERIFIED = "unverified"

@dataclass
class SourceConfig:
    """Configuration for intelligence sources"""
    name: str
    url: str
    source_type: SourceType
    industry_verticals: List[str]
    update_frequency: int  # minutes
    reliability_score: float  # 0.0 to 1.0
    auth_required: bool = False
    auth_config: Dict = None
    rate_limit: int = 60  # requests per minute
    custom_headers: Dict = None
    
    def __post_init__(self):
        if self.auth_config is None:
            self.auth_config = {}
        if self.custom_headers is None:
            self.custom_headers = {}

@dataclass
class BusinessContext:
    """User's business context for personalization"""
    user_id: str
    company_name: str
    industry: str
    competitors: List[str]
    target_markets: List[str]
    business_model: str  # B2B, B2C, marketplace, etc.
    revenue_stage: str  # pre-revenue, early-stage, growth, mature
    key_metrics: List[str]  # ARR, DAU, conversion_rate, etc.
    strategic_priorities: List[str]
    partnerships: List[str]
    technology_stack: List[str]
    geographic_focus: List[str]

@dataclass
class ProcessedIntelligence:
    """Enhanced intelligence item with business context"""
    intelligence_id: str
    title: str
    summary: str
    source: str
    url: str
    published_at: datetime
    collected_at: datetime
    relevance_score: float
    quality_score: float
    business_impact_score: float  # How relevant to user's business
    key_entities: List[str]
    tags: List[str]
    sentiment: str  # positive, negative, neutral
    content_type: str
    industry_vertical: str
    data_quality: DataQuality
    business_implications: List[str]
    action_items: List[str]
    related_companies: List[str]
    related_technologies: List[str]
    
    def to_dict(self) -> Dict:
        data = asdict(self)
        data['published_at'] = self.published_at.isoformat()
        data['collected_at'] = self.collected_at.isoformat()
        data['data_quality'] = self.data_quality.value
        return data

class BusinessDatabase:
    """Interface for accessing user's business data"""
    
    def __init__(self, db_path: str = "business_data.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize business database with sample tables"""
        with sqlite3.connect(self.db_path) as conn:
            # Create business context table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS business_context (
                    user_id TEXT PRIMARY KEY,
                    company_name TEXT,
                    industry TEXT,
                    competitors TEXT,  -- JSON array
                    target_markets TEXT,  -- JSON array
                    business_model TEXT,
                    revenue_stage TEXT,
                    key_metrics TEXT,  -- JSON array
                    strategic_priorities TEXT,  -- JSON array
                    partnerships TEXT,  -- JSON array
                    technology_stack TEXT,  -- JSON array
                    geographic_focus TEXT,  -- JSON array
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create portfolio companies table (for VCs)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS portfolio_companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    company_name TEXT,
                    industry TEXT,
                    stage TEXT,
                    investment_date DATE,
                    status TEXT,
                    key_contacts TEXT,  -- JSON array
                    FOREIGN KEY (user_id) REFERENCES business_context (user_id)
                )
            """)
            
            # Create performance metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    metric_name TEXT,
                    metric_value REAL,
                    metric_date DATE,
                    notes TEXT,
                    FOREIGN KEY (user_id) REFERENCES business_context (user_id)
                )
            """)
            
            # Create market events table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS market_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    event_name TEXT,
                    event_date DATE,
                    event_type TEXT,  -- conference, product_launch, funding, etc.
                    relevance_score REAL,
                    notes TEXT,
                    FOREIGN KEY (user_id) REFERENCES business_context (user_id)
                )
            """)
    
    def get_business_context(self, user_id: str) -> Optional[BusinessContext]:
        """Retrieve business context for user"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM business_context WHERE user_id = ?", 
                (user_id,)
            )
            row = cursor.fetchone()
            
            if row:
                return BusinessContext(
                    user_id=row['user_id'],
                    company_name=row['company_name'],
                    industry=row['industry'],
                    competitors=json.loads(row['competitors'] or '[]'),
                    target_markets=json.loads(row['target_markets'] or '[]'),
                    business_model=row['business_model'],
                    revenue_stage=row['revenue_stage'],
                    key_metrics=json.loads(row['key_metrics'] or '[]'),
                    strategic_priorities=json.loads(row['strategic_priorities'] or '[]'),
                    partnerships=json.loads(row['partnerships'] or '[]'),
                    technology_stack=json.loads(row['technology_stack'] or '[]'),
                    geographic_focus=json.loads(row['geographic_focus'] or '[]')
                )
        return None
    
    def save_business_context(self, context: BusinessContext):
        """Save or update business context"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO business_context 
                (user_id, company_name, industry, competitors, target_markets, 
                 business_model, revenue_stage, key_metrics, strategic_priorities,
                 partnerships, technology_stack, geographic_focus)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                context.user_id,
                context.company_name,
                context.industry,
                json.dumps(context.competitors),
                json.dumps(context.target_markets),
                context.business_model,
                context.revenue_stage,
                json.dumps(context.key_metrics),
                json.dumps(context.strategic_priorities),
                json.dumps(context.partnerships),
                json.dumps(context.technology_stack),
                json.dumps(context.geographic_focus)
            ))
    
    def get_portfolio_companies(self, user_id: str) -> List[Dict]:
        """Get portfolio companies for VC users"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM portfolio_companies WHERE user_id = ?",
                (user_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_recent_metrics(self, user_id: str, days: int = 30) -> List[Dict]:
        """Get recent performance metrics"""
        cutoff_date = datetime.now() - timedelta(days=days)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM performance_metrics 
                WHERE user_id = ? AND metric_date >= ?
                ORDER BY metric_date DESC
            """, (user_id, cutoff_date.date()))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_upcoming_events(self, user_id: str, days: int = 30) -> List[Dict]:
        """Get upcoming market events relevant to user"""
        future_date = datetime.now() + timedelta(days=days)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM market_events 
                WHERE user_id = ? AND event_date BETWEEN ? AND ?
                ORDER BY event_date ASC
            """, (user_id, datetime.now().date(), future_date.date()))
            return [dict(row) for row in cursor.fetchall()]

class EnhancedIntelligenceCollector:
    """Comprehensive intelligence collection with business context"""
    
    def __init__(self, business_db: BusinessDatabase):
        self.business_db = business_db
        self.session_timeout = 30
        self.max_concurrent_requests = 10
        self.cache = {}  # In production, use Redis
        
        # Enhanced source configuration
        self.source_configs = self._load_source_configs()
        
        # NLP and analysis tools
        self.entity_patterns = self._load_entity_patterns()
        self.sentiment_keywords = self._load_sentiment_keywords()
    
    def _load_source_configs(self) -> Dict[str, List[SourceConfig]]:
        """Load comprehensive source configurations with working RSS feeds"""
        return {
            "fintech": [
                SourceConfig(
                    name="TechCrunch Fintech",
                    url="https://techcrunch.com/category/fintech/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["fintech", "payments", "banking"],
                    update_frequency=30,
                    reliability_score=0.9
                ),
                SourceConfig(
                    name="Coindesk",
                    url="https://www.coindesk.com/arc/outboundfeeds/rss/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["crypto", "blockchain", "fintech"],
                    update_frequency=15,
                    reliability_score=0.85
                ),
                SourceConfig(
                    name="PaymentsJournal",
                    url="https://www.paymentsjournal.com/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["payments", "fintech"],
                    update_frequency=60,
                    reliability_score=0.8
                )
            ],
            "venture_capital": [
                SourceConfig(
                    name="TechCrunch Startups",
                    url="https://techcrunch.com/category/startups/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["venture_capital", "startups", "funding"],
                    update_frequency=30,
                    reliability_score=0.9
                ),
                SourceConfig(
                    name="VentureBeat",
                    url="https://venturebeat.com/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["technology", "startups", "venture_capital"],
                    update_frequency=30,
                    reliability_score=0.8
                ),
                SourceConfig(
                    name="Axios Pro Rata",
                    url="https://www.axios.com/feeds/newsletter/pro-rata.rss",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["venture_capital", "private_equity"],
                    update_frequency=120,
                    reliability_score=0.9
                )
            ],
            "ai_ml": [
                SourceConfig(
                    name="MIT Technology Review AI",
                    url="https://www.technologyreview.com/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["ai", "machine_learning", "technology"],
                    update_frequency=60,
                    reliability_score=0.95
                ),
                SourceConfig(
                    name="AI News",
                    url="https://artificialintelligence-news.com/feed/",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["ai", "machine_learning"],
                    update_frequency=60,
                    reliability_score=0.8
                ),
                SourceConfig(
                    name="The Verge AI",
                    url="https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
                    source_type=SourceType.RSS_FEED,
                    industry_verticals=["ai", "machine_learning", "technology"],
                    update_frequency=30,
                    reliability_score=0.85
                )
            ]
        }
    
    def _load_entity_patterns(self) -> Dict[str, List[str]]:
        """Load patterns for entity extraction"""
        return {
            "companies": [
                r'\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*(?:\s+(?:Inc|Corp|Ltd|LLC|Co|AG|GmbH)\.?)?\b',
                r'\b[A-Z][a-z]+[A-Z][a-z]+\b'  # CamelCase company names
            ],
            "people": [
                r'\b(?:CEO|CTO|CFO|founder|co-founder)\s+([A-Z][a-z]+\s+[A-Z][a-z]+)\b',
                r'\b([A-Z][a-z]+\s+[A-Z][a-z]+),\s+(?:CEO|CTO|CFO|founder)\b'
            ],
            "technologies": [
                r'\b(?:AI|ML|blockchain|API|SaaS|cloud|IoT|5G|edge computing|quantum)\b',
                r'\b(?:artificial intelligence|machine learning|deep learning)\b'
            ],
            "financial": [
                r'\$\d+(?:\.\d+)?(?:\s*(?:million|billion|M|B))\b',
                r'\b(?:Series [A-Z]|seed|pre-seed|IPO|acquisition)\b'
            ]
        }
    
    def _load_sentiment_keywords(self) -> Dict[str, List[str]]:
        """Load sentiment analysis keywords"""
        return {
            "positive": [
                "breakthrough", "success", "growth", "expansion", "partnership",
                "innovation", "launched", "raised", "acquired", "profitable"
            ],
            "negative": [
                "declined", "failed", "loss", "bankruptcy", "lawsuit",
                "investigation", "scandal", "down", "decreased", "crisis"
            ],
            "neutral": [
                "announced", "reported", "stated", "according", "confirmed"
            ]
        }
    
    async def collect_intelligence(
        self, 
        user_id: str, 
        industry_verticals: List[str],
        hours_back: int = 24
    ) -> List[ProcessedIntelligence]:
        """Collect and process intelligence with business context"""
        
        # Get user's business context
        business_context = self.business_db.get_business_context(user_id)
        if not business_context:
            logger.warning(f"No business context found for user {user_id}")
        
        # Collect raw intelligence
        raw_intelligence = []
        successful_sources = 0
        
        for vertical in industry_verticals:
            if vertical in self.source_configs:
                for source_config in self.source_configs[vertical]:
                    try:
                        items = await self._collect_from_source(source_config, hours_back)
                        if items:
                            raw_intelligence.extend(items)
                            successful_sources += 1
                            logger.info(f"Collected {len(items)} items from {source_config.name}")
                    except Exception as e:
                        logger.error(f"Failed to collect from {source_config.name}: {e}")
        
        # If we didn't get enough real data, add some sample intelligence
        # if len(raw_intelligence) < 5:
        #     logger.info("Low data collection, adding sample intelligence items")
        #     sample_items = self._generate_sample_intelligence(industry_verticals, business_context)
        #     raw_intelligence.extend(sample_items)
        
        # Process and enhance intelligence
        processed_intelligence = []
        for item in raw_intelligence:
            try:
                processed_item = await self._process_intelligence_item(item, business_context)
                if processed_item:
                    processed_intelligence.append(processed_item)
            except Exception as e:
                logger.error(f"Failed to process intelligence item: {e}")
        
        # Rank by business relevance
        ranked_intelligence = self._rank_by_business_relevance(
            processed_intelligence, 
            business_context
        )
        
        logger.info(f"Successfully processed {len(ranked_intelligence)} intelligence items")
        return ranked_intelligence[:20]  # Return top 20
    
    def _generate_sample_intelligence(
        self, 
        industry_verticals: List[str], 
        business_context: Optional[BusinessContext]
    ) -> List[Dict]:
        """Generate sample intelligence items when real data collection fails"""
        
        sample_items = []
        current_date = datetime.now()
        
        # Sample intelligence based on industry verticals
        sample_data = {
            "venture_capital": [
                {
                    'title': 'Global VC Funding Reaches $85B in Q4 2024, AI Startups Lead Growth',
                    'description': 'Venture capital investment remained strong in the fourth quarter, with artificial intelligence and fintech companies attracting the largest funding rounds. Notable investments include Series C rounds for enterprise AI platforms and digital payment infrastructure companies.',
                    'url': 'https://sample-news.com/vc-funding-q4-2024',
                    'published_at': current_date - timedelta(hours=6),
                    'source': 'Sample Intelligence'
                },
                {
                    'title': 'European Fintech Funding Surpasses $12B Year-to-Date',
                    'description': 'European fintech companies have raised over $12 billion in 2024, with digital banking and payment solutions leading investment activity. London and Berlin emerge as top funding centers.',
                    'url': 'https://sample-news.com/europe-fintech-2024',
                    'published_at': current_date - timedelta(hours=12),
                    'source': 'Sample Intelligence'
                }
            ],
            "fintech": [
                {
                    'title': 'Cross-Border Payment Volume Grows 40% as Digital Adoption Accelerates',
                    'description': 'International payment platforms report significant growth in cross-border transaction volume, driven by increased e-commerce activity and improved digital infrastructure in emerging markets.',
                    'url': 'https://sample-news.com/cross-border-payments-2024',
                    'published_at': current_date - timedelta(hours=8),
                    'source': 'Sample Intelligence'
                },
                {
                    'title': 'Central Bank Digital Currencies Gain Momentum with 15 New Pilot Programs',
                    'description': 'Central banks across Asia, Europe, and Latin America announce new CBDC pilot programs, signaling accelerated adoption of digital currency infrastructure.',
                    'url': 'https://sample-news.com/cbdc-pilots-2024',
                    'published_at': current_date - timedelta(hours=18),
                    'source': 'Sample Intelligence'
                }
            ],
            "ai_ml": [
                {
                    'title': 'Enterprise AI Adoption Reaches 75% Among Fortune 500 Companies',
                    'description': 'New survey reveals widespread AI integration across large enterprises, with customer service automation and data analytics leading implementation areas. ROI metrics show positive returns within 12-18 months.',
                    'url': 'https://sample-news.com/enterprise-ai-adoption-2024',
                    'published_at': current_date - timedelta(hours=4),
                    'source': 'Sample Intelligence'
                },
                {
                    'title': 'AI Infrastructure Spending Expected to Reach $180B by 2025',
                    'description': 'Cloud providers and enterprise customers increase AI infrastructure investments, with GPU capacity and specialized AI chips driving market growth.',
                    'url': 'https://sample-news.com/ai-infrastructure-spending',
                    'published_at': current_date - timedelta(hours=14),
                    'source': 'Sample Intelligence'
                }
            ]
        }
        
        # Add business context specific items
        if business_context:
            if business_context.competitors:
                competitor = business_context.competitors[0]
                sample_items.append({
                    'title': f'{competitor} Announces Strategic Partnership in {business_context.target_markets[0] if business_context.target_markets else "Key Market"}',
                    'description': f'{competitor} partners with leading technology provider to expand market presence and enhance product offerings in competitive landscape.',
                    'url': 'https://sample-news.com/competitor-partnership',
                    'published_at': current_date - timedelta(hours=10),
                    'source': 'Sample Intelligence'
                })
        
        # Select relevant sample data based on industry verticals
        for vertical in industry_verticals:
            if vertical in sample_data:
                sample_items.extend(sample_data[vertical])
        
        # Add source_config to each item
        for item in sample_items:
            item['source_config'] = SourceConfig(
                name="Sample Intelligence",
                url="https://sample-intelligence.com",
                source_type=SourceType.RSS_FEED,
                industry_verticals=industry_verticals,
                update_frequency=60,
                reliability_score=0.7
            )
        
        return sample_items[:8]  # Return up to 8 sample items
    
    async def _collect_from_source(
        self, 
        source_config: SourceConfig, 
        hours_back: int
    ) -> List[Dict]:
        """Collect data from a specific source"""
        
        cache_key = f"{source_config.name}_{hours_back}"
        if cache_key in self.cache:
            cache_time, data = self.cache[cache_key]
            if datetime.now() - cache_time < timedelta(minutes=source_config.update_frequency):
                return data
        
        if source_config.source_type == SourceType.RSS_FEED:
            data = await self._collect_from_rss(source_config, hours_back)
        elif source_config.source_type == SourceType.API_ENDPOINT:
            data = await self._collect_from_api(source_config, hours_back)
        else:
            logger.warning(f"Unsupported source type: {source_config.source_type}")
            data = []
        
        # Cache the results
        self.cache[cache_key] = (datetime.now(), data)
        return data
    
    async def _collect_from_rss(
        self, 
        source_config: SourceConfig, 
        hours_back: int
    ) -> List[Dict]:
        """Enhanced RSS collection with better parsing"""
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            **source_config.custom_headers
        }
        
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            try:
                async with session.get(source_config.url, headers=headers) as response:
                    if response.status == 200:
                        content = await response.text()
                        return self._parse_rss_content(content, source_config, hours_back)
                    else:
                        logger.warning(f"HTTP {response.status} from {source_config.name}")
                        return []
            except Exception as e:
                logger.error(f"RSS collection failed for {source_config.name}: {e}")
                return []
    
    def _parse_rss_content(
        self, 
        content: str, 
        source_config: SourceConfig, 
        hours_back: int
    ) -> List[Dict]:
        """Parse RSS content with improved error handling"""
        
        items = []
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        try:
            # Clean up common XML issues
            content = self._clean_xml_content(content)
            
            # Parse XML
            root = ET.fromstring(content)
            
            # Try different item selectors
            rss_items = (
                root.findall('.//item') or 
                root.findall('.//{http://www.w3.org/2005/Atom}entry') or
                root.findall('.//entry')
            )
            
            for item in rss_items[:15]:  # Limit per source
                try:
                    parsed_item = self._parse_rss_item(item, source_config)
                    if parsed_item and parsed_item['published_at'] >= cutoff_time:
                        items.append(parsed_item)
                except Exception as e:
                    logger.warning(f"Failed to parse RSS item: {e}")
                    continue
        
        except ET.ParseError as e:
            logger.error(f"XML parsing failed for {source_config.name}: {e}")
            # Try fallback parsing for badly formed XML
            items = self._fallback_rss_parse(content, source_config, cutoff_time)
        
        return items
    
    def _clean_xml_content(self, content: str) -> str:
        """Clean XML content to handle common issues"""
        # Remove or escape problematic characters
        content = re.sub(r'&(?!(?:amp|lt|gt|quot|apos);)', '&amp;', content)
        
        # Fix unclosed CDATA sections
        content = re.sub(r'<!\[CDATA\[([^\]]*)\](?!\]>)', r'<![CDATA[\1]]>', content)
        
        # Remove null bytes and other control characters
        content = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', content)
        
        return content
    
    def _fallback_rss_parse(self, content: str, source_config: SourceConfig, cutoff_time: datetime) -> List[Dict]:
        """Fallback parsing using regex when XML parsing fails"""
        items = []
        
        try:
            # Extract items using regex
            item_pattern = r'<item[^>]*>(.*?)</item>'
            item_matches = re.findall(item_pattern, content, re.DOTALL | re.IGNORECASE)
            
            for item_content in item_matches[:10]:
                try:
                    title_match = re.search(r'<title[^>]*>(.*?)</title>', item_content, re.DOTALL | re.IGNORECASE)
                    link_match = re.search(r'<link[^>]*>(.*?)</link>', item_content, re.DOTALL | re.IGNORECASE)
                    desc_match = re.search(r'<description[^>]*>(.*?)</description>', item_content, re.DOTALL | re.IGNORECASE)
                    date_match = re.search(r'<pubDate[^>]*>(.*?)</pubDate>', item_content, re.DOTALL | re.IGNORECASE)
                    
                    if title_match and link_match:
                        title = self._clean_text(title_match.group(1))
                        link = link_match.group(1).strip()
                        description = self._clean_text(desc_match.group(1) if desc_match else "")
                        
                        # Parse date
                        try:
                            if date_match:
                                pub_date = dateutil.parser.parse(date_match.group(1))
                                if pub_date.tzinfo is not None:
                                    pub_date = pub_date.replace(tzinfo=None)
                            else:
                                pub_date = datetime.now()
                        except:
                            pub_date = datetime.now()
                        
                        if pub_date >= cutoff_time:
                            items.append({
                                'title': title,
                                'url': link,
                                'description': description,
                                'published_at': pub_date,
                                'source': source_config.name,
                                'source_config': source_config
                            })
                
                except Exception as e:
                    logger.warning(f"Fallback parsing failed for item: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Fallback parsing completely failed: {e}")
        
        return items
    
    def _parse_rss_item(self, item: ET.Element, source_config: SourceConfig) -> Optional[Dict]:
        """Parse individual RSS item"""
        
        # Extract basic fields with multiple fallbacks
        title = self._extract_xml_text(item, ['title'])
        link = self._extract_xml_text(item, ['link', 'guid', '{http://www.w3.org/2005/Atom}link'])
        description = self._extract_xml_text(item, [
            'description', 'summary', 'content',
            '{http://www.w3.org/2005/Atom}summary',
            '{http://www.w3.org/2005/Atom}content'
        ])
        pub_date = self._extract_xml_text(item, [
            'pubDate', 'published', 'dc:date',
            '{http://www.w3.org/2005/Atom}published',
            '{http://purl.org/dc/elements/1.1/}date'
        ])
        
        if not title or not link:
            return None
        
        # Parse publication date with timezone handling
        try:
            if pub_date:
                published_at = dateutil.parser.parse(pub_date)
                # Convert to naive datetime if timezone-aware
                if published_at.tzinfo is not None:
                    published_at = published_at.replace(tzinfo=None)
            else:
                published_at = datetime.now()
        except Exception as e:
            logger.warning(f"Date parsing failed for {pub_date}: {e}")
            published_at = datetime.now()
        
        return {
            'title': self._clean_text(title),
            'url': link.strip(),
            'description': self._clean_text(description),
            'published_at': published_at,
            'source': source_config.name,
            'source_config': source_config
        }
    
    def _extract_xml_text(self, element: ET.Element, tag_names: List[str]) -> str:
        """Extract text from XML element with multiple tag options"""
        for tag in tag_names:
            elem = element.find(tag)
            if elem is not None:
                # Handle different content types
                if elem.text:
                    return elem.text.strip()
                elif elem.get('href'):  # For atom links
                    return elem.get('href').strip()
        return ""
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decode HTML entities
        html_entities = {
            '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"',
            '&#39;': "'", '&nbsp;': ' ', '&mdash;': '—', '&ndash;': '–'
        }
        for entity, char in html_entities.items():
            text = text.replace(entity, char)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    async def _process_intelligence_item(
        self, 
        raw_item: Dict, 
        business_context: Optional[BusinessContext]
    ) -> Optional[ProcessedIntelligence]:
        """Process raw intelligence item with business context"""
        
        title = raw_item['title']
        description = raw_item.get('description', '')
        content = f"{title} {description}"
        
        # Extract entities and analyze
        entities = self._extract_entities(content)
        sentiment = self._analyze_sentiment(content)
        tags = self._generate_tags(content, raw_item['source_config'])
        
        # Calculate scores
        relevance_score = self._calculate_relevance_score(content, raw_item['source_config'])
        quality_score = self._calculate_quality_score(raw_item, entities)
        business_impact_score = self._calculate_business_impact(content, entities, business_context)
        
        # Generate business implications and action items
        implications = self._generate_business_implications(content, entities, business_context)
        action_items = self._generate_action_items(content, entities, business_context)
        
        return ProcessedIntelligence(
            intelligence_id=hashlib.md5(f"{title}{raw_item['url']}".encode()).hexdigest(),
            title=title,
            summary=description[:300] + "..." if len(description) > 300 else description,
            source=raw_item['source'],
            url=raw_item['url'],
            published_at=raw_item['published_at'],
            collected_at=datetime.now(),
            relevance_score=relevance_score,
            quality_score=quality_score,
            business_impact_score=business_impact_score,
            key_entities=entities['all'][:10],
            tags=tags,
            sentiment=sentiment,
            content_type="news",
            industry_vertical=raw_item['source_config'].industry_verticals[0],
            data_quality=self._assess_data_quality(raw_item, entities),
            business_implications=implications,
            action_items=action_items,
            related_companies=entities['companies'][:5],
            related_technologies=entities['technologies'][:5]
        )
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Enhanced entity extraction"""
        entities = {
            'companies': [],
            'people': [],
            'technologies': [],
            'financial': [],
            'all': []
        }
        
        for entity_type, patterns in self.entity_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if isinstance(matches[0], tuple) if matches else False:
                    matches = [match[0] for match in matches]  # Extract from groups
                
                clean_matches = [match.strip() for match in matches if len(match.strip()) > 2]
                entities[entity_type].extend(clean_matches)
        
        # Combine all entities
        for entity_list in entities.values():
            if entity_list != entities['all']:
                entities['all'].extend(entity_list)
        
        # Remove duplicates and clean
        for key in entities:
            entities[key] = list(set(entities[key]))[:10]  # Limit to 10 per type
        
        return entities
    
    def _analyze_sentiment(self, text: str) -> str:
        """Simple sentiment analysis"""
        text_lower = text.lower()
        
        positive_score = sum(1 for word in self.sentiment_keywords['positive'] if word in text_lower)
        negative_score = sum(1 for word in self.sentiment_keywords['negative'] if word in text_lower)
        
        if positive_score > negative_score:
            return "positive"
        elif negative_score > positive_score:
            return "negative"
        else:
            return "neutral"
    
    def _calculate_business_impact(
        self, 
        content: str, 
        entities: Dict, 
        business_context: Optional[BusinessContext]
    ) -> float:
        """Calculate business impact score based on user's context"""
        if not business_context:
            return 0.5  # Default score
        
        score = 0.0
        content_lower = content.lower()
        
        # Check for direct mentions of user's company
        if business_context.company_name.lower() in content_lower:
            score += 0.4
        
        # Check for competitors
        for competitor in business_context.competitors:
            if competitor.lower() in content_lower:
                score += 0.3
                break
        
        # Check for technologies in user's stack
        for tech in business_context.technology_stack:
            if tech.lower() in content_lower:
                score += 0.2
                break
        
        # Check for strategic priorities
        for priority in business_context.strategic_priorities:
            if priority.lower() in content_lower:
                score += 0.2
        
        # Check for target markets
        for market in business_context.target_markets:
            if market.lower() in content_lower:
                score += 0.15
        
        # Check for key metrics
        for metric in business_context.key_metrics:
            if metric.lower() in content_lower:
                score += 0.1
        
        return min(score, 1.0)
    
    def _generate_business_implications(
        self, 
        content: str, 
        entities: Dict, 
        business_context: Optional[BusinessContext]
    ) -> List[str]:
        """Generate business implications based on content and context"""
        implications = []
        content_lower = content.lower()
        
        if not business_context:
            return ["General market development to monitor"]
        
        # Competitive implications
        competitor_mentioned = any(comp.lower() in content_lower for comp in business_context.competitors)
        if competitor_mentioned:
            implications.append("Competitor activity - may require strategic response")
        
        # Technology implications
        tech_mentioned = any(tech.lower() in content_lower for tech in business_context.technology_stack)
        if tech_mentioned:
            implications.append("Technology stack update or enhancement opportunity")
        
        # Market implications
        market_mentioned = any(market.lower() in content_lower for market in business_context.target_markets)
        if market_mentioned:
            implications.append("Target market development - potential expansion opportunity")
        
        # Partnership implications
        partner_mentioned = any(partner.lower() in content_lower for partner in business_context.partnerships)
        if partner_mentioned:
            implications.append("Partner ecosystem change - relationship review recommended")
        
        # Financial implications
        if any(term in content_lower for term in ['funding', 'investment', 'valuation', 'ipo']):
            implications.append("Market funding environment change - financing strategy impact")
        
        return implications[:3]  # Limit to top 3
    
    def _generate_action_items(
        self, 
        content: str, 
        entities: Dict, 
        business_context: Optional[BusinessContext]
    ) -> List[str]:
        """Generate actionable items based on intelligence"""
        actions = []
        content_lower = content.lower()
        
        if 'funding' in content_lower and 'series' in content_lower:
            actions.append("Review funding strategy and competitive positioning")
        
        if 'partnership' in content_lower or 'acquisition' in content_lower:
            actions.append("Evaluate partnership or acquisition opportunities")
        
        if 'regulation' in content_lower or 'compliance' in content_lower:
            actions.append("Review regulatory compliance and policy implications")
        
        if entities['technologies']:
            actions.append("Assess technology stack alignment with market trends")
        
        if entities['companies'] and business_context:
            competitor_found = any(comp in entities['companies'] for comp in business_context.competitors)
            if competitor_found:
                actions.append("Conduct competitive analysis and strategy review")
        
        return actions[:3]  # Limit to top 3
    
    def _calculate_relevance_score(self, content: str, source_config: SourceConfig) -> float:
        """Calculate content relevance score"""
        score = source_config.reliability_score * 0.3  # Base score from source reliability
        content_lower = content.lower()
        
        # High-value keywords
        high_value = ['breakthrough', 'funding', 'acquisition', 'ipo', 'launched', 'partnership']
        medium_value = ['growth', 'expansion', 'revenue', 'customers', 'market']
        
        for keyword in high_value:
            if keyword in content_lower:
                score += 0.15
        
        for keyword in medium_value:
            if keyword in content_lower:
                score += 0.1
        
        # Industry relevance
        industry_keywords = {
            'fintech': ['fintech', 'payments', 'banking', 'financial'],
            'venture_capital': ['vc', 'venture', 'investment', 'startup'],
            'ai': ['ai', 'artificial intelligence', 'machine learning', 'ml']
        }
        
        for industry, keywords in industry_keywords.items():
            if industry in source_config.industry_verticals:
                for keyword in keywords:
                    if keyword in content_lower:
                        score += 0.1
                        break
        
        return min(score, 1.0)
    
    def _calculate_quality_score(self, item: Dict, entities: Dict) -> float:
        """Calculate content quality score"""
        score = 0.5  # Base score
        
        # Length indicates depth
        content_length = len(item.get('description', ''))
        if content_length > 200:
            score += 0.2
        elif content_length > 100:
            score += 0.1
        
        # Entity richness
        entity_count = len(entities['all'])
        if entity_count > 5:
            score += 0.2
        elif entity_count > 2:
            score += 0.1
        
        # Source reliability
        source_config = item.get('source_config')
        if source_config:
            score += source_config.reliability_score * 0.3
        
        # Recency bonus
        hours_old = (datetime.now() - item['published_at']).total_seconds() / 3600
        if hours_old < 6:
            score += 0.1
        elif hours_old < 24:
            score += 0.05
        
        return min(score, 1.0)
    
    def _assess_data_quality(self, item: Dict, entities: Dict) -> DataQuality:
        """Assess overall data quality"""
        score = self._calculate_quality_score(item, entities)
        
        if score >= 0.8:
            return DataQuality.HIGH
        elif score >= 0.6:
            return DataQuality.MEDIUM
        elif score >= 0.4:
            return DataQuality.LOW
        else:
            return DataQuality.UNVERIFIED
    
    def _generate_tags(self, content: str, source_config: SourceConfig) -> List[str]:
        """Generate comprehensive tags"""
        tags = []
        content_lower = content.lower()
        
        # Add industry verticals
        tags.extend(source_config.industry_verticals)
        
        # Content type tags
        tag_mapping = {
            'funding': ['funding', 'raised', 'investment', 'series'],
            'acquisition': ['acquired', 'acquisition', 'merger', 'bought'],
            'product': ['launched', 'product', 'feature', 'platform'],
            'partnership': ['partnership', 'collaboration', 'alliance'],
            'leadership': ['ceo', 'founder', 'executive', 'appointed'],
            'regulation': ['regulation', 'compliance', 'sec', 'regulatory'],
            'market': ['market', 'industry', 'sector', 'trends'],
            'technology': ['technology', 'tech', 'innovation', 'development']
        }
        
        for tag, keywords in tag_mapping.items():
            if any(keyword in content_lower for keyword in keywords):
                tags.append(tag)
        
        return list(set(tags))[:8]  # Remove duplicates, limit to 8
    
    def _rank_by_business_relevance(
        self, 
        intelligence_items: List[ProcessedIntelligence],
        business_context: Optional[BusinessContext]
    ) -> List[ProcessedIntelligence]:
        """Rank intelligence by business relevance"""
        
        def score_function(item: ProcessedIntelligence) -> float:
            # Weighted scoring
            weights = {
                'business_impact': 0.4,
                'relevance': 0.3,
                'quality': 0.2,
                'recency': 0.1
            }
            
            # Recency score (more recent = higher score)
            hours_old = (datetime.now() - item.published_at).total_seconds() / 3600
            recency_score = max(0, 1 - (hours_old / 48))  # Decay over 48 hours
            
            total_score = (
                item.business_impact_score * weights['business_impact'] +
                item.relevance_score * weights['relevance'] +
                item.quality_score * weights['quality'] +
                recency_score * weights['recency']
            )
            
            return total_score
        
        return sorted(intelligence_items, key=score_function, reverse=True)
    
    async def _collect_from_api(
        self, 
        source_config: SourceConfig, 
        hours_back: int
    ) -> List[Dict]:
        """Collect from API endpoints (for future implementation)"""
        # Placeholder for API-based collection
        # Could integrate with Crunchbase API, Twitter API, etc.
        logger.info(f"API collection not yet implemented for {source_config.name}")
        return []

# Integration with the main Intelligence Engine
class EnhancedIntelligenceEngine:
    """Enhanced engine with business database integration"""
    
    def __init__(self, openai_api_key: str, db_path: str = "business_data.db", use_simplified_collector: bool = True):
        from intelligence_engine import ContentGenerator  # Import from main file
        from simplified_collectors import SimplifiedIntelligenceCollector
        
        self.business_db = BusinessDatabase(db_path)
        if use_simplified_collector:
            self.collector = SimplifiedIntelligenceCollector(self.business_db)
        else:
            self.collector = EnhancedIntelligenceCollector(self.business_db)
        # self.collector = EnhancedIntelligenceCollector(self.business_db)
        self.generator = ContentGenerator(openai_api_key)
        self.users = {}
    
    def setup_business_context(
        self, 
        user_id: str, 
        company_name: str,
        industry: str,
        **kwargs
    ) -> BusinessContext:
        """Set up business context for a user"""
        
        context = BusinessContext(
            user_id=user_id,
            company_name=company_name,
            industry=industry,
            competitors=kwargs.get('competitors', []),
            target_markets=kwargs.get('target_markets', []),
            business_model=kwargs.get('business_model', 'B2B'),
            revenue_stage=kwargs.get('revenue_stage', 'growth'),
            key_metrics=kwargs.get('key_metrics', []),
            strategic_priorities=kwargs.get('strategic_priorities', []),
            partnerships=kwargs.get('partnerships', []),
            technology_stack=kwargs.get('technology_stack', []),
            geographic_focus=kwargs.get('geographic_focus', [])
        )
        
        self.business_db.save_business_context(context)
        return context
    
    async def generate_enhanced_brief(
        self, 
        user_id: str, 
        industry_verticals: List[str]
    ) -> Dict:
        """Generate intelligence brief with business context"""
        
        # Collect personalized intelligence
        intelligence_items = await self.collector.collect_intelligence(
            user_id, 
            industry_verticals, 
            hours_back=24
        )
        
        # Get business context for additional insights
        business_context = self.business_db.get_business_context(user_id)
        portfolio_companies = self.business_db.get_portfolio_companies(user_id)
        recent_metrics = self.business_db.get_recent_metrics(user_id)
        upcoming_events = self.business_db.get_upcoming_events(user_id)
        
        # Format for AI generation
        context_summary = self._format_business_context_for_ai(
            business_context, 
            portfolio_companies, 
            recent_metrics, 
            upcoming_events
        )
        
        # Generate enhanced content (using existing ContentGenerator)
        if intelligence_items:
            # Convert ProcessedIntelligence to format ContentGenerator expects
            from intelligence_engine import IntelligenceItem, UserProfile, IndustryVertical, ContentType
            
            # Create user profile for generator
            user_profile = UserProfile(
                user_id=user_id,
                name=business_context.company_name if business_context else "User",
                email=f"{user_id}@example.com",
                industry_verticals=[IndustryVertical.FINTECH, IndustryVertical.VENTURE_CAPITAL],
                focus_companies=business_context.competitors if business_context else [],
                focus_topics=business_context.strategic_priorities if business_context else [],
                tone_preference="professional"
            )
            
            # Generate intelligence brief using AI
            try:
                generated_brief = await self.generator.generate_intelligence_brief(
                    self._convert_to_intelligence_items(intelligence_items[:5]),
                    user_profile
                )
                
                # Generate LinkedIn post
                linkedin_post = await self.generator.generate_social_content(
                    self._convert_to_intelligence_items(intelligence_items[:3]),
                    ContentType.LINKEDIN_POST,
                    user_profile
                )
                
                ai_content = {
                    'brief': generated_brief.to_dict(),
                    'linkedin_post': linkedin_post.to_dict()
                }
            except Exception as e:
                logger.error(f"AI content generation failed: {e}")
                ai_content = None
        else:
            ai_content = None
        
        return {
            'intelligence_items': [item.to_dict() for item in intelligence_items],
            'business_context': context_summary,
            'ai_generated_content': ai_content,
            'total_items': len(intelligence_items),
            'high_impact_items': len([i for i in intelligence_items if i.business_impact_score > 0.7]),
            'generated_at': datetime.now().isoformat()
        }

    def _convert_to_intelligence_items(self, processed_items: List[ProcessedIntelligence]):
        """Convert ProcessedIntelligence to IntelligenceItem format"""
        from intelligence_engine import IntelligenceItem, IndustryVertical
        
        converted = []
        for item in processed_items:
            # Map industry vertical string to enum
            vertical_map = {
                'venture_capital': IndustryVertical.VENTURE_CAPITAL,
                'fintech': IndustryVertical.FINTECH,
                'ai_ml': IndustryVertical.AI_ML,
            }
            
            converted.append(IntelligenceItem(
                title=item.title,
                summary=item.summary,
                source=item.source,
                url=item.url,
                published_at=item.published_at,
                relevance_score=item.relevance_score,
                key_entities=item.key_entities,
                tags=item.tags,
                industry_vertical=vertical_map.get(item.industry_vertical, IndustryVertical.FINTECH)
            ))
        
        return converted
    
    def _format_business_context_for_ai(
        self,
        business_context: Optional[BusinessContext],
        portfolio_companies: List[Dict],
        recent_metrics: List[Dict],
        upcoming_events: List[Dict]
    ) -> str:
        """Format business context for AI prompt"""
        
        if not business_context:
            return "No specific business context available."
        
        context_text = f"""
Business Context:
- Company: {business_context.company_name}
- Industry: {business_context.industry}
- Business Model: {business_context.business_model}
- Revenue Stage: {business_context.revenue_stage}
- Strategic Priorities: {', '.join(business_context.strategic_priorities)}
- Key Competitors: {', '.join(business_context.competitors)}
- Target Markets: {', '.join(business_context.target_markets)}
- Technology Stack: {', '.join(business_context.technology_stack)}
"""
        
        if portfolio_companies:
            context_text += f"\nPortfolio Companies ({len(portfolio_companies)} total):\n"
            for company in portfolio_companies[:5]:  # Show top 5
                context_text += f"- {company['company_name']} ({company['industry']}, {company['stage']})\n"
        
        if recent_metrics:
            context_text += f"\nRecent Performance Metrics:\n"
            for metric in recent_metrics[:3]:  # Show top 3
                context_text += f"- {metric['metric_name']}: {metric['metric_value']} ({metric['metric_date']})\n"
        
        if upcoming_events:
            context_text += f"\nUpcoming Events:\n"
            for event in upcoming_events[:3]:  # Show next 3
                context_text += f"- {event['event_name']} ({event['event_date']})\n"
        
        return context_text

# Demo function for testing enhanced capabilities
async def demo_enhanced_intelligence():
    """Demonstrate enhanced intelligence collection"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    openai_api_key = os.getenv('OPENAI_API_KEY')
    
    if not openai_api_key:
        print("Please set OPENAI_API_KEY environment variable")
        return
    
    # Initialize enhanced engine
    engine = EnhancedIntelligenceEngine(openai_api_key)
    
    # Set up business context for a VC firm
    user_id = "demo_user_123"
    business_context = engine.setup_business_context(
        user_id=user_id,
        company_name="Alpha Ventures",
        industry="venture_capital",
        competitors=["Sequoia Capital", "Andreessen Horowitz", "Bessemer"],
        target_markets=["fintech", "ai", "enterprise_saas"],
        business_model="venture_capital",
        revenue_stage="mature",
        strategic_priorities=["early_stage_investments", "ai_focus", "geographic_expansion"],
        technology_stack=["dealflow_software", "portfolio_management", "data_analytics"],
        geographic_focus=["north_america", "europe", "africa"]
    )
    
    print(f"Set up business context for: {business_context.company_name}")
    
    # Generate enhanced intelligence brief
    print("\nCollecting personalized intelligence...")

    try:
        brief_data = await engine.generate_enhanced_brief(
            user_id, 
            ["venture_capital", "fintech", "ai_ml"]
        )
        
        print(f"\nCollected {brief_data['total_items']} intelligence items")
        print(f"High-impact items: {brief_data['high_impact_items']}")
        
        # Display AI-generated brief
        if brief_data.get('ai_generated_content'):
            print("\n" + "="*80)
            print("AI-GENERATED INTELLIGENCE BRIEF")
            print("="*80)
            brief = brief_data['ai_generated_content']['brief']
            print(f"\nTitle: {brief['title']}")
            print(f"\n{brief['body']}")
            
            print("\n" + "="*80)
            print("LINKEDIN POST")
            print("="*80)
            linkedin = brief_data['ai_generated_content']['linkedin_post']
            print(f"\n{linkedin['body']}")
        
        # Show raw intelligence items
        print("\n" + "="*80)
        print("TOP INTELLIGENCE ITEMS (Raw Data)")
        print("="*80)
        for i, item_dict in enumerate(brief_data['intelligence_items'][:5], 1):
            print(f"\n{i}. {item_dict['title']}")
            print(f"   Source: {item_dict['source']}")
            print(f"   Business Impact: {item_dict['business_impact_score']:.2f}")
            if item_dict['business_implications']:
                print(f"   → {'; '.join(item_dict['business_implications'])}")
    
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    
    # try:
    #     brief_data = await engine.generate_enhanced_brief(
    #         user_id, 
    #         ["venture_capital", "fintech", "ai_ml"]
    #     )
        
    #     print(f"\nCollected {brief_data['total_items']} intelligence items")
    #     print(f"High-impact items: {brief_data['high_impact_items']}")
        
    #     # Show top 5 items
    #     print("\nTop Intelligence Items:")
    #     for i, item_dict in enumerate(brief_data['intelligence_items'][:5], 1):
    #         print(f"\n{i}. {item_dict['title']}")
    #         print(f"   Source: {item_dict['source']}")
    #         print(f"   Business Impact: {item_dict['business_impact_score']:.2f}")
    #         print(f"   Implications: {'; '.join(item_dict['business_implications'])}")
    #         print(f"   Actions: {'; '.join(item_dict['action_items'])}")
    
    # except Exception as e:
    #     print(f"Error: {e}")
    #     import traceback
    #     traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(demo_enhanced_intelligence())