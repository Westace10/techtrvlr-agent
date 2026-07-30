#!/usr/bin/env python3
"""
Industry Intelligence Engine
AI-powered research and content generation for knowledge workers
"""

import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import openai
from abc import ABC, abstractmethod
import uuid
import hashlib
from contextlib import asynccontextmanager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class IndustryVertical(Enum):
    FINTECH = "fintech"
    VENTURE_CAPITAL = "venture_capital"
    AI_ML = "ai_ml"
    CLIMATE_TECH = "climate_tech"
    HEALTHCARE_TECH = "healthcare_tech"
    CRYPTO = "crypto"
    ECOMMERCE = "ecommerce"
    ENTERPRISE_SAAS = "enterprise_saas"

class ContentType(Enum):
    INTELLIGENCE_BRIEF = "intelligence_brief"
    LINKEDIN_POST = "linkedin_post"
    TWITTER_THREAD = "twitter_thread"
    EMAIL_UPDATE = "email_update"
    MARKET_ANALYSIS = "market_analysis"
    TREND_ALERT = "trend_alert"

@dataclass
class IntelligenceItem:
    """Core data structure for intelligence findings"""
    title: str
    summary: str
    source: str
    url: str
    published_at: datetime
    relevance_score: float
    key_entities: List[str]
    tags: List[str]
    industry_vertical: IndustryVertical
    content_type: str = "news"
    
    def to_dict(self) -> Dict:
        data = asdict(self)
        data['published_at'] = self.published_at.isoformat()
        data['industry_vertical'] = self.industry_vertical.value
        return data

@dataclass
class GeneratedContent:
    """Structure for AI-generated content"""
    content_id: str
    content_type: ContentType
    title: str
    body: str
    key_points: List[str]
    source_intelligence: List[str]  # IDs of intelligence items used
    generated_at: datetime
    user_id: str
    industry_vertical: IndustryVertical
    
    def to_dict(self) -> Dict:
        data = asdict(self)
        data['generated_at'] = self.generated_at.isoformat()
        data['content_type'] = self.content_type.value
        data['industry_vertical'] = self.industry_vertical.value
        return data

@dataclass
class UserProfile:
    """User preferences and customization"""
    user_id: str
    name: str
    email: str
    industry_verticals: List[IndustryVertical]
    content_preferences: List[ContentType] = None
    focus_companies: List[str] = None
    focus_topics: List[str] = None
    tone_preference: str = "professional"  # professional, casual, technical
    frequency: str = "daily"  # daily, weekly, real_time
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.content_preferences is None:
            self.content_preferences = [ContentType.INTELLIGENCE_BRIEF, ContentType.LINKEDIN_POST]
        if self.focus_companies is None:
            self.focus_companies = []
        if self.focus_topics is None:
            self.focus_topics = []

class IntelligenceCollector:
    """Enhanced intelligence collection with industry focus"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        
        # Industry-specific source mapping
        self.industry_sources = {
            IndustryVertical.FINTECH: {
                "primary": [
                    {"name": "TechCrunch Fintech", "url": "https://techcrunch.com/category/fintech/", "rss": "https://techcrunch.com/category/fintech/feed/"},
                    {"name": "American Banker", "url": "https://americanbanker.com", "rss": "https://americanbanker.com/feed"},
                    {"name": "Finextra", "url": "https://finextra.com", "rss": "https://finextra.com/rss/allnews.aspx"}
                ],
                "secondary": [
                    {"name": "PaymentsSource", "url": "https://paymentssource.com"},
                    {"name": "The Block", "url": "https://theblock.co"},
                    {"name": "Coindesk", "url": "https://coindesk.com"}
                ]
            },
            IndustryVertical.VENTURE_CAPITAL: {
                "primary": [
                    {"name": "Crunchbase News", "url": "https://news.crunchbase.com", "rss": "https://news.crunchbase.com/feed/"},
                    {"name": "PitchBook", "url": "https://pitchbook.com/news", "rss": "https://pitchbook.com/news/rss"},
                    {"name": "VentureBeat", "url": "https://venturebeat.com", "rss": "https://venturebeat.com/feed/"}
                ],
                "secondary": [
                    {"name": "First Round Review", "url": "https://review.firstround.com"},
                    {"name": "a16z", "url": "https://a16z.com"},
                    {"name": "Sequoia Capital", "url": "https://sequoiacap.com"}
                ]
            },
            IndustryVertical.AI_ML: {
                "primary": [
                    {"name": "AI News", "url": "https://artificialintelligence-news.com", "rss": "https://artificialintelligence-news.com/feed/"},
                    {"name": "VentureBeat AI", "url": "https://venturebeat.com/ai/", "rss": "https://venturebeat.com/category/ai/feed/"},
                    {"name": "The Gradient", "url": "https://thegradient.pub"}
                ],
                "secondary": [
                    {"name": "OpenAI Blog", "url": "https://openai.com/blog"},
                    {"name": "Google AI Blog", "url": "https://ai.googleblog.com"},
                    {"name": "Anthropic", "url": "https://anthropic.com/news"}
                ]
            }
        }
        
    async def collect_intelligence(self, industry_vertical: IndustryVertical, hours_back: int = 24) -> List[IntelligenceItem]:
        """Collect intelligence for specific industry vertical"""
        intelligence_items = []
        
        if industry_vertical not in self.industry_sources:
            logger.warning(f"No sources configured for {industry_vertical}")
            return intelligence_items
        
        sources = self.industry_sources[industry_vertical]
        
        # Collect from primary sources
        for source in sources["primary"]:
            try:
                items = await self._collect_from_rss(source, industry_vertical, hours_back)
                intelligence_items.extend(items)
            except Exception as e:
                logger.error(f"Failed to collect from {source['name']}: {e}")
        
        # Score and rank intelligence items
        ranked_items = self._rank_intelligence_items(intelligence_items)
        
        return ranked_items[:20]  # Return top 20 items
    
    async def _collect_from_rss(self, source: Dict, industry_vertical: IndustryVertical, hours_back: int) -> List[IntelligenceItem]:
        """Collect intelligence from RSS feed"""
        if "rss" not in source:
            return []
        
        async with aiohttp.ClientSession(headers=self.headers) as session:
            try:
                async with session.get(source["rss"], timeout=10) as response:
                    if response.status == 200:
                        rss_content = await response.text()
                        return self._parse_rss_to_intelligence(rss_content, source, industry_vertical, hours_back)
            except Exception as e:
                logger.error(f"RSS collection failed for {source['name']}: {e}")
        
        return []
    
    def _parse_rss_to_intelligence(self, rss_content: str, source: Dict, industry_vertical: IndustryVertical, hours_back: int) -> List[IntelligenceItem]:
        """Parse RSS and create intelligence items"""
        import re
        from xml.etree import ElementTree as ET
        
        intelligence_items = []
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        try:
            # Parse XML
            root = ET.fromstring(rss_content)
            
            # Handle both RSS and Atom feeds
            items = root.findall('.//item') or root.findall('.//{http://www.w3.org/2005/Atom}entry')
            
            for item in items[:10]:  # Limit to 10 items per source
                try:
                    title = self._get_xml_text(item, ['title'])
                    link = self._get_xml_text(item, ['link', 'guid'])
                    description = self._get_xml_text(item, ['description', 'summary'])
                    pub_date = self._get_xml_text(item, ['pubDate', 'published'])
                    
                    if not title or not link:
                        continue
                    
                    # Parse publication date
                    published_at = self._parse_date(pub_date)
                    if published_at < cutoff_time:
                        continue
                    
                    # Clean and extract key information
                    summary = self._clean_html(description)[:300]
                    key_entities = self._extract_entities(title + " " + summary)
                    tags = self._generate_tags(title, summary, industry_vertical)
                    relevance_score = self._calculate_relevance_score(title, summary, industry_vertical)
                    
                    intelligence_item = IntelligenceItem(
                        title=self._clean_html(title),
                        summary=summary,
                        source=source["name"],
                        url=link,
                        published_at=published_at,
                        relevance_score=relevance_score,
                        key_entities=key_entities,
                        tags=tags,
                        industry_vertical=industry_vertical
                    )
                    
                    intelligence_items.append(intelligence_item)
                    
                except Exception as e:
                    logger.warning(f"Failed to parse RSS item: {e}")
                    continue
        
        except ET.ParseError as e:
            logger.error(f"Failed to parse RSS XML: {e}")
        
        return intelligence_items
    
    def _get_xml_text(self, element, tag_names: List[str]) -> str:
        """Get text from XML element trying multiple tag names"""
        for tag in tag_names:
            elem = element.find(tag) or element.find(f'.//{tag}')
            if elem is not None and elem.text:
                return elem.text.strip()
        return ""
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse various date formats"""
        if not date_str:
            return datetime.now()
        
        import dateutil.parser
        try:
            return dateutil.parser.parse(date_str)
        except:
            return datetime.now()
    
    def _clean_html(self, text: str) -> str:
        """Remove HTML tags and clean text"""
        import re
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Decode HTML entities
        text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&#39;', "'")
        return text.strip()
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract key entities (companies, people, technologies)"""
        import re
        
        # Simple entity extraction - in production, use spaCy or similar
        entities = []
        
        # Company patterns (capitalize words, possibly with Inc, Corp, etc.)
        company_pattern = r'\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*(?:\s+(?:Inc|Corp|Ltd|LLC|Co)\.?)?\b'
        companies = re.findall(company_pattern, text)
        entities.extend(companies[:5])
        
        # Technology terms
        tech_terms = ['AI', 'API', 'blockchain', 'fintech', 'SaaS', 'cloud', 'machine learning', 'cryptocurrency']
        for term in tech_terms:
            if term.lower() in text.lower():
                entities.append(term)
        
        return list(set(entities))[:10]
    
    def _generate_tags(self, title: str, summary: str, industry_vertical: IndustryVertical) -> List[str]:
        """Generate relevant tags for content"""
        text = (title + " " + summary).lower()
        tags = [industry_vertical.value]
        
        # Industry-specific tag mapping
        tag_keywords = {
            'funding': ['funding', 'investment', 'series', 'raised', 'venture capital'],
            'acquisition': ['acquired', 'acquisition', 'merger', 'bought'],
            'product_launch': ['launched', 'introduces', 'announces', 'unveils'],
            'partnership': ['partnership', 'partners', 'collaboration', 'alliance'],
            'regulation': ['regulation', 'regulatory', 'compliance', 'sec', 'fda'],
            'earnings': ['earnings', 'revenue', 'profit', 'financial results'],
            'leadership': ['ceo', 'founder', 'appointed', 'joins', 'executive']
        }
        
        for tag, keywords in tag_keywords.items():
            if any(keyword in text for keyword in keywords):
                tags.append(tag)
        
        return tags[:8]
    
    def _calculate_relevance_score(self, title: str, summary: str, industry_vertical: IndustryVertical) -> float:
        """Calculate relevance score for intelligence item"""
        score = 0.5  # Base score
        text = (title + " " + summary).lower()
        
        # High-value keywords
        high_value_keywords = ['funding', 'acquisition', 'ipo', 'breakthrough', 'launches', 'announces']
        medium_value_keywords = ['partnership', 'expansion', 'growth', 'revenue', 'customers']
        
        for keyword in high_value_keywords:
            if keyword in text:
                score += 0.2
        
        for keyword in medium_value_keywords:
            if keyword in text:
                score += 0.1
        
        # Recency boost
        score += 0.1  # Recent content gets boost
        
        # Industry relevance
        industry_keywords = {
            IndustryVertical.FINTECH: ['fintech', 'payments', 'banking', 'financial'],
            IndustryVertical.VENTURE_CAPITAL: ['venture capital', 'vc', 'investment', 'startup'],
            IndustryVertical.AI_ML: ['ai', 'machine learning', 'artificial intelligence', 'ml']
        }
        
        if industry_vertical in industry_keywords:
            for keyword in industry_keywords[industry_vertical]:
                if keyword in text:
                    score += 0.15
        
        return min(score, 1.0)
    
    def _rank_intelligence_items(self, items: List[IntelligenceItem]) -> List[IntelligenceItem]:
        """Rank intelligence items by relevance and recency"""
        return sorted(items, key=lambda x: (x.relevance_score, x.published_at), reverse=True)

class ContentGenerator:
    """AI-powered content generation from intelligence"""
    
    def __init__(self, openai_api_key: str):
        self.client = openai.AsyncOpenAI(api_key=openai_api_key)
        
    async def generate_intelligence_brief(self, intelligence_items: List[IntelligenceItem], user_profile: UserProfile) -> GeneratedContent:
        """Generate an intelligence brief from collected items"""
        
        # Prepare intelligence context
        intelligence_context = self._format_intelligence_for_prompt(intelligence_items[:5])
        
        prompt = f"""
        Create a professional intelligence brief for a {user_profile.industry_verticals[0].value} professional.
        
        User Focus: {', '.join(user_profile.focus_topics) if user_profile.focus_topics else 'General industry trends'}
        Tone: {user_profile.tone_preference}
        
        Recent Intelligence:
        {intelligence_context}
        
        Create a brief that:
        1. Summarizes the most important developments
        2. Explains why each item matters
        3. Identifies potential implications or trends
        4. Maintains a professional, analytical tone
        5. Includes specific data points and company names
        
        Format as:
        TITLE: [Brief title]
        
        KEY DEVELOPMENTS:
        [3-5 key points with specific details]
        
        ANALYSIS:
        [What this means for the industry]
        
        IMPLICATIONS:
        [What to watch next]
        """
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800,
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            title = self._extract_title(content)
            key_points = self._extract_key_points(content)
            
            return GeneratedContent(
                content_id=str(uuid.uuid4()),
                content_type=ContentType.INTELLIGENCE_BRIEF,
                title=title,
                body=content,
                key_points=key_points,
                source_intelligence=[item.title for item in intelligence_items[:5]],
                generated_at=datetime.now(),
                user_id=user_profile.user_id,
                industry_vertical=user_profile.industry_verticals[0]
            )
            
        except Exception as e:
            logger.error(f"Content generation failed: {e}")
            raise
    
    async def generate_social_content(self, intelligence_items: List[IntelligenceItem], content_type: ContentType, user_profile: UserProfile) -> GeneratedContent:
        """Generate social media content from intelligence"""
        
        intelligence_context = self._format_intelligence_for_prompt(intelligence_items[:3])
        
        if content_type == ContentType.LINKEDIN_POST:
            prompt = f"""
            Create a LinkedIn post for a {user_profile.industry_verticals[0].value} professional based on this intelligence:
            
            {intelligence_context}
            
            Requirements:
            - Professional tone that demonstrates industry expertise
            - Include specific data points or company names
            - End with a thought-provoking question
            - 150-200 words maximum
            - Include 3-5 relevant hashtags
            
            Focus on insights rather than just news reporting.
            """
        
        elif content_type == ContentType.TWITTER_THREAD:
            prompt = f"""
            Create a Twitter thread (3-5 tweets) based on this intelligence:
            
            {intelligence_context}
            
            Requirements:
            - Tweet 1: Hook with key insight
            - Tweets 2-4: Supporting details and analysis
            - Final tweet: Conclusion or call to action
            - Each tweet under 280 characters
            - Include relevant hashtags
            """
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
                temperature=0.8
            )
            
            content = response.choices[0].message.content
            title = f"{content_type.value.replace('_', ' ').title()} - {datetime.now().strftime('%Y-%m-%d')}"
            
            return GeneratedContent(
                content_id=str(uuid.uuid4()),
                content_type=content_type,
                title=title,
                body=content,
                key_points=self._extract_key_points(content),
                source_intelligence=[item.title for item in intelligence_items[:3]],
                generated_at=datetime.now(),
                user_id=user_profile.user_id,
                industry_vertical=user_profile.industry_verticals[0]
            )
            
        except Exception as e:
            logger.error(f"Social content generation failed: {e}")
            raise
    
    def _format_intelligence_for_prompt(self, items: List[IntelligenceItem]) -> str:
        """Format intelligence items for AI prompt"""
        formatted = []
        for i, item in enumerate(items, 1):
            formatted.append(f"""
            {i}. {item.title}
               Source: {item.source}
               Summary: {item.summary}
               Key entities: {', '.join(item.key_entities[:3])}
               Tags: {', '.join(item.tags)}
            """)
        return '\n'.join(formatted)
    
    def _extract_title(self, content: str) -> str:
        """Extract title from generated content"""
        lines = content.split('\n')
        for line in lines:
            if line.startswith('TITLE:'):
                return line.replace('TITLE:', '').strip()
        return f"Intelligence Brief - {datetime.now().strftime('%Y-%m-%d')}"
    
    def _extract_key_points(self, content: str) -> List[str]:
        """Extract key points from content"""
        import re
        
        # Look for bullet points or numbered lists
        points = re.findall(r'(?:^|\n)(?:\d+\.|\-|\*)\s*([^\n]+)', content)
        return points[:5] if points else [content[:100] + "..."]

class IntelligenceEngine:
    """Main orchestrator for intelligence collection and content generation"""
    
    def __init__(self, openai_api_key: str, output_dir: str = "intelligence_briefs"):
        self.collector = IntelligenceCollector()
        self.generator = ContentGenerator(openai_api_key)
        self.users = {}  # In production, use proper database
        self.intelligence_cache = {}  # In production, use Redis or similar
        self.output_dir = output_dir
        
        # Create output directory if it doesn't exist
        import os
        os.makedirs(self.output_dir, exist_ok=True)
        
    def create_user(self, name: str, email: str, industry_verticals: List[IndustryVertical], **kwargs) -> UserProfile:
        """Create new user profile"""
        user_id = str(uuid.uuid4())
        user_profile = UserProfile(
            user_id=user_id,
            name=name,
            email=email,
            industry_verticals=industry_verticals,
            **kwargs
        )
        self.users[user_id] = user_profile
        return user_profile
    
    async def generate_daily_brief(self, user_id: str) -> GeneratedContent:
        """Generate daily intelligence brief for user"""
        if user_id not in self.users:
            raise ValueError(f"User {user_id} not found")
        
        user_profile = self.users[user_id]
        
        # Collect intelligence for user's industries
        all_intelligence = []
        for industry in user_profile.industry_verticals:
            intelligence = await self.collector.collect_intelligence(industry, hours_back=24)
            all_intelligence.extend(intelligence)
        
        # Filter and personalize based on user preferences
        personalized_intelligence = self._personalize_intelligence(all_intelligence, user_profile)
        
        # Generate brief
        brief = await self.generator.generate_intelligence_brief(personalized_intelligence, user_profile)
        
        return brief
    
    async def generate_content(self, user_id: str, content_type: ContentType) -> GeneratedContent:
        """Generate specific content type for user"""
        if user_id not in self.users:
            raise ValueError(f"User {user_id} not found")
        
        user_profile = self.users[user_id]
        
        # Get recent intelligence
        all_intelligence = []
        for industry in user_profile.industry_verticals:
            intelligence = await self.collector.collect_intelligence(industry, hours_back=24)
            all_intelligence.extend(intelligence)
        
        personalized_intelligence = self._personalize_intelligence(all_intelligence, user_profile)
        
        if content_type == ContentType.INTELLIGENCE_BRIEF:
            return await self.generator.generate_intelligence_brief(personalized_intelligence, user_profile)
        else:
            return await self.generator.generate_social_content(personalized_intelligence, content_type, user_profile)
    
    def save_content_to_file(self, content: GeneratedContent, user_profile: UserProfile = None) -> str:
        """Save generated content to a local text file"""
        import os
        
        # Create filename with timestamp and content type
        timestamp = content.generated_at.strftime("%Y%m%d_%H%M%S")
        content_type_name = content.content_type.value.replace('_', '-')
        
        if user_profile:
            filename = f"{timestamp}_{user_profile.name.replace(' ', '-')}_{content_type_name}.txt"
        else:
            filename = f"{timestamp}_{content_type_name}.txt"
        
        filepath = os.path.join(self.output_dir, filename)
        
        # Format content for file
        file_content = self._format_content_for_file(content, user_profile)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(file_content)
            
            logger.info(f"Content saved to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save content to file: {e}")
            raise
    
    def _format_content_for_file(self, content: GeneratedContent, user_profile: UserProfile = None) -> str:
        """Format content for saving to text file"""
        separator = "=" * 80
        
        # Header section
        header = f"""
{separator}
INTELLIGENCE BRIEF - {content.title}
{separator}

Generated: {content.generated_at.strftime("%Y-%m-%d %H:%M:%S")}
Content Type: {content.content_type.value.replace('_', ' ').title()}
Industry: {content.industry_vertical.value.replace('_', ' ').title()}
Content ID: {content.content_id}
"""
        
        if user_profile:
            header += f"""
User: {user_profile.name} ({user_profile.email})
User Focus: {', '.join(user_profile.focus_topics) if user_profile.focus_topics else 'General'}
Tone: {user_profile.tone_preference}
"""
        
        # Source intelligence section
        sources_section = f"""
{separator}
SOURCE INTELLIGENCE
{separator}

Based on the following sources:
"""
        for i, source in enumerate(content.source_intelligence, 1):
            sources_section += f"{i}. {source}\n"
        
        # Key points section
        key_points_section = f"""
{separator}
KEY POINTS
{separator}

"""
        for i, point in enumerate(content.key_points, 1):
            key_points_section += f"{i}. {point}\n"
        
        # Main content section
        content_section = f"""
{separator}
CONTENT
{separator}

{content.body}
"""
        
        # Footer
        footer = f"""
{separator}
Generated by Intelligence Engine
{separator}
"""
        
        return header + sources_section + key_points_section + content_section + footer
    
    def _personalize_intelligence(self, intelligence_items: List[IntelligenceItem], user_profile: UserProfile) -> List[IntelligenceItem]:
        """Personalize intelligence based on user preferences"""
        filtered_items = intelligence_items
        
        # Filter by focus companies
        if user_profile.focus_companies:
            company_filtered = []
            for item in filtered_items:
                for company in user_profile.focus_companies:
                    if company.lower() in item.title.lower() or company.lower() in item.summary.lower():
                        company_filtered.append(item)
                        break
            if company_filtered:
                filtered_items = company_filtered
        
        # Filter by focus topics
        if user_profile.focus_topics:
            topic_filtered = []
            for item in filtered_items:
                for topic in user_profile.focus_topics:
                    if topic.lower() in item.title.lower() or topic.lower() in item.summary.lower():
                        topic_filtered.append(item)
                        break
            if topic_filtered:
                filtered_items = topic_filtered
        
        # Sort by relevance and recency
        return sorted(filtered_items, key=lambda x: (x.relevance_score, x.published_at), reverse=True)[:10]
        """Personalize intelligence based on user preferences"""
        filtered_items = intelligence_items
        
        # Filter by focus companies
        if user_profile.focus_companies:
            company_filtered = []
            for item in filtered_items:
                for company in user_profile.focus_companies:
                    if company.lower() in item.title.lower() or company.lower() in item.summary.lower():
                        company_filtered.append(item)
                        break
            if company_filtered:
                filtered_items = company_filtered
        
        # Filter by focus topics
        if user_profile.focus_topics:
            topic_filtered = []
            for item in filtered_items:
                for topic in user_profile.focus_topics:
                    if topic.lower() in item.title.lower() or topic.lower() in item.summary.lower():
                        topic_filtered.append(item)
                        break
            if topic_filtered:
                filtered_items = topic_filtered
        
        # Sort by relevance and recency
        return sorted(filtered_items, key=lambda x: (x.relevance_score, x.published_at), reverse=True)[:10]

# Example usage and testing
async def demo_intelligence_engine():
    """Demonstrate the intelligence engine capabilities"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    openai_api_key = os.getenv('OPENAI_API_KEY')
    
    if not openai_api_key:
        print("Please set OPENAI_API_KEY environment variable")
        return
    
    # Initialize engine with output directory
    engine = IntelligenceEngine(openai_api_key, output_dir="intelligence_output")
    
    # Create sample user
    user = engine.create_user(
        name="Alex Johnson",
        email="alex@example.com",
        industry_verticals=[IndustryVertical.FINTECH, IndustryVertical.VENTURE_CAPITAL],
        focus_companies=["Stripe", "Square", "PayPal"],
        focus_topics=["digital payments", "venture capital", "fintech regulation"],
        tone_preference="professional"
    )
    
    print(f"Created user: {user.name} ({user.user_id})")
    print(f"Output directory: {engine.output_dir}")
    
    try:
        # Generate daily brief
        print("\nGenerating daily intelligence brief...")
        brief = await engine.generate_daily_brief(user.user_id)
        print(f"Brief Title: {brief.title}")
        print(f"Content Preview: {brief.body[:200]}...")
        
        # Save brief to file
        brief_file = engine.save_content_to_file(brief, user)
        print(f"Brief saved to: {brief_file}")
        
        # Generate LinkedIn post
        print("\nGenerating LinkedIn post...")
        linkedin_post = await engine.generate_content(user.user_id, ContentType.LINKEDIN_POST)
        print(f"LinkedIn Post Preview: {linkedin_post.body[:200]}...")
        
        # Save LinkedIn post to file
        linkedin_file = engine.save_content_to_file(linkedin_post, user)
        print(f"LinkedIn post saved to: {linkedin_file}")
        
        # Generate Twitter thread
        print("\nGenerating Twitter thread...")
        twitter_thread = await engine.generate_content(user.user_id, ContentType.TWITTER_THREAD)
        print(f"Twitter Thread Preview: {twitter_thread.body[:200]}...")
        
        # Save Twitter thread to file
        twitter_file = engine.save_content_to_file(twitter_thread, user)
        print(f"Twitter thread saved to: {twitter_file}")
        
        print(f"\nAll content saved to '{engine.output_dir}' directory")
        
        # List all generated files
        import os
        files = os.listdir(engine.output_dir)
        print(f"\nGenerated files:")
        for file in sorted(files):
            print(f"  - {file}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(demo_intelligence_engine())