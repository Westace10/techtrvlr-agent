#!/usr/bin/env python3
"""
Simplified Working Intelligence Collector
Focus on reliability over complexity
"""

import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import hashlib
import re
import feedparser  # Much more robust than manual XML parsing
from enhanced_intelligence_engine import (
    BusinessDatabase, BusinessContext, ProcessedIntelligence,
    DataQuality, SourceConfig, SourceType
)

logger = logging.getLogger(__name__)

class SimplifiedIntelligenceCollector:
    """Simplified, reliable intelligence collector using feedparser"""
    
    def __init__(self, business_db: BusinessDatabase):
        self.business_db = business_db
        
        # Reliable, tested RSS feeds
        self.working_sources = {
            "venture_capital": [
                "https://techcrunch.com/category/startups/feed/",
                "https://news.crunchbase.com/feed/",
            ],
            "fintech": [
                "https://techcrunch.com/category/fintech/feed/",
                "https://www.coindesk.com/arc/outboundfeeds/rss/",
            ],
            "ai_ml": [
                "https://www.technologyreview.com/feed/",
                "https://artificialintelligence-news.com/feed/",
            ]
        }
        
        # For demo/testing when feeds fail
        self.use_sample_data = True
    
    async def collect_intelligence(
        self,
        user_id: str,
        industry_verticals: List[str],
        hours_back: int = 24  # Default to last 24 hours for recency
    ) -> List[ProcessedIntelligence]:
        """Collect intelligence with explicit time awareness for real-time data"""
        
        business_context = self.business_db.get_business_context(user_id)
        all_items = []
        
        # Log current time context
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=hours_back)
        logger.info(f"Collecting intelligence for period: {cutoff_time.strftime('%Y-%m-%d %H:%M')} to {current_time.strftime('%Y-%m-%d %H:%M')}")
        
        # Try to collect from RSS feeds with recency priority
        for vertical in industry_verticals:
            if vertical in self.working_sources:
                for feed_url in self.working_sources[vertical]:
                    try:
                        items = await self._collect_from_feed(feed_url, vertical, hours_back)
                        # Only accept items within our time window
                        recent_items = [
                            item for item in items 
                            if item['published_at'] >= cutoff_time
                        ]
                        all_items.extend(recent_items)
                        if recent_items:
                            logger.info(f"Collected {len(recent_items)} recent items from {feed_url}")
                    except Exception as e:
                        logger.warning(f"Failed to collect from {feed_url}: {e}")
        
        # Always add time-contextualized sample data
        # if self.use_sample_data or len(all_items) < 3:
        #     sample_items = self._generate_time_aware_sample_data(
        #         industry_verticals, 
        #         business_context,
        #         current_time
        #     )
        #     all_items.extend(sample_items)
        #     logger.info(f"Added {len(sample_items)} time-aware sample items")
        
        # Process with time context
        processed = []
        for item in all_items:
            try:
                processed_item = self._process_item(item, business_context)
                # Add recency bonus to very recent items (last 6 hours)
                hours_old = (current_time - item['published_at']).total_seconds() / 3600
                if hours_old < 6:
                    processed_item.relevance_score = min(processed_item.relevance_score + 0.1, 1.0)
                processed.append(processed_item)
            except Exception as e:
                logger.error(f"Failed to process item: {e}")
        
        # Rank with recency as priority
        ranked = self._rank_items_by_recency(processed, business_context, current_time)
        logger.info(f"Processed {len(ranked)} intelligence items (most recent first)")
        
        return ranked[:20]
    
    async def _collect_from_feed(
        self,
        feed_url: str,
        vertical: str,
        hours_back: int
    ) -> List[Dict]:
        """Collect from RSS feed using feedparser library"""
        
        items = []
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(feed_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status == 200:
                        content = await response.text()
                        
                        # Use feedparser - much more robust than manual parsing
                        feed = feedparser.parse(content)
                        
                        for entry in feed.entries[:15]:  # Limit per feed
                            try:
                                # Get publication date
                                pub_date = None
                                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                                    pub_date = datetime(*entry.published_parsed[:6])
                                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                                    pub_date = datetime(*entry.updated_parsed[:6])
                                else:
                                    pub_date = datetime.now()
                                
                                # Check if within time range
                                if pub_date < cutoff_time:
                                    continue
                                
                                # Extract content
                                title = entry.get('title', '').strip()
                                link = entry.get('link', '').strip()
                                
                                # Get description from multiple possible fields
                                description = ''
                                if hasattr(entry, 'summary'):
                                    description = entry.summary
                                elif hasattr(entry, 'description'):
                                    description = entry.description
                                elif hasattr(entry, 'content'):
                                    description = entry.content[0].value if entry.content else ''
                                
                                if title and link:
                                    items.append({
                                        'title': self._clean_text(title),
                                        'description': self._clean_text(description)[:500],
                                        'url': link,
                                        'published_at': pub_date,
                                        'source': feed.feed.get('title', 'RSS Feed'),
                                        'vertical': vertical
                                    })
                            
                            except Exception as e:
                                logger.warning(f"Failed to parse feed entry: {e}")
                                continue
        
        except Exception as e:
            logger.error(f"Feed collection failed: {e}")
        
        return items
    
    def _clean_text(self, text: str) -> str:
        """Clean HTML and normalize text"""
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decode common HTML entities
        entities = {
            '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"',
            '&#8216;': "'", '&#8217;': "'", '&#8220;': '"', '&#8221;': '"',
            '&nbsp;': ' ', '&mdash;': '—', '&ndash;': '–', '&#39;': "'"
        }
        for entity, char in entities.items():
            text = text.replace(entity, char)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def _generate_time_aware_sample_data(
        self,
        industry_verticals: List[str],
        business_context: Optional[BusinessContext],
        current_time: datetime
    ) -> List[Dict]:
        """Generate time-aware sample intelligence with explicit timestamps"""
        
        samples = []
        
        # Get current date context
        today = current_time.strftime("%B %d, %Y")
        current_month = current_time.strftime("%B %Y")
        current_quarter = f"Q{(current_time.month-1)//3 + 1} {current_time.year}"
        current_year = current_time.year
        
        # VC-specific intelligence with current timestamps
        if "venture_capital" in industry_verticals:
            samples.extend([
                {
                    'title': f'Breaking: {current_quarter} Venture Capital Activity Hits Record $95B',
                    'description': f'As of {today}, venture capital investment in {current_quarter} reached $95 billion across 8,500 deals. AI and fintech continue dominating with 48% of total funding. Notable deals this week include enterprise AI platform series D ($280M) and embedded finance infrastructure series C ($195M).',
                    'url': 'https://example.com/vc-current-quarter',
                    'published_at': current_time - timedelta(hours=2),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'venture_capital'
                },
                {
                    'title': f'This Week: Early-Stage Funding Surges 42% in {current_month}',
                    'description': f'Early-stage funding data through {today} shows significant momentum, with seed rounds averaging $9.2M (up from $7.8M) and Series A rounds reaching $24M average. Climate tech and healthcare AI showing strongest growth trajectories.',
                    'url': 'https://example.com/early-stage-current',
                    'published_at': current_time - timedelta(hours=8),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'venture_capital'
                }
            ])
        
        # Fintech intelligence with current context
        if "fintech" in industry_verticals:
            samples.extend([
                {
                    'title': f'Live Data: Digital Payment Volume Reaches $2.8T in {current_month}',
                    'description': f'Current month data as of {today} shows digital payment transaction volume at $2.8 trillion, tracking toward 35% annual growth. Mobile wallet adoption in emerging markets accelerating, with real-time payment systems processing 450M+ transactions daily.',
                    'url': 'https://example.com/payments-realtime',
                    'published_at': current_time - timedelta(hours=5),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'fintech'
                },
                {
                    'title': f'Today: 23 Central Banks Now Active in CBDC Development Programs',
                    'description': f'Updated as of {today}, 23 central banks have active CBDC pilot programs with 8 new announcements this quarter. Digital currency infrastructure development accelerating across Asia-Pacific and Latin America regions.',
                    'url': 'https://example.com/cbdc-live-tracker',
                    'published_at': current_time - timedelta(hours=12),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'fintech'
                }
            ])
        
        # AI/ML intelligence with current metrics
        if "ai_ml" in industry_verticals:
            samples.extend([
                {
                    'title': f'Current Report: Enterprise AI Adoption Reaches 78% in {current_quarter}',
                    'description': f'Latest survey data collected through {today} reveals enterprise AI adoption at 78% among Fortune 500 companies. Customer service automation and predictive analytics leading use cases. Average implementation ROI of 285% within 16 months.',
                    'url': 'https://example.com/ai-adoption-live',
                    'published_at': current_time - timedelta(hours=3),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'ai_ml'
                },
                {
                    'title': f'Breaking: AI Infrastructure Spending Accelerates to $52B in {current_quarter}',
                    'description': f'Real-time tracking through {today} shows AI infrastructure investment at $52B for current quarter, with GPU capacity expansion and specialized AI chip development driving market. Cloud providers announcing major capacity additions for {current_year}.',
                    'url': 'https://example.com/ai-infrastructure-now',
                    'published_at': current_time - timedelta(hours=6),
                    'source': 'Real-Time Market Intelligence',
                    'vertical': 'ai_ml'
                }
            ])
        
        # Add competitor-specific time-sensitive intelligence
        if business_context and business_context.competitors:
            competitor = business_context.competitors[0]
            market = business_context.target_markets[0] if business_context.target_markets else "emerging markets"
            samples.append({
                'title': f'Just Announced: {competitor} Strategic Move in {market.title()}',
                'description': f'Breaking news from {today}: {competitor} announces major strategic initiative in {market} with new partnership agreements. Market analysts projecting significant competitive implications for {current_quarter} and beyond. Industry sources report accelerated timeline for market entry.',
                'url': 'https://example.com/competitor-breaking',
                'published_at': current_time - timedelta(hours=4),
                'source': 'Real-Time Market Intelligence',
                'vertical': 'venture_capital'
            })
        
        return samples
    
    def _process_item(
        self,
        item: Dict,
        business_context: Optional[BusinessContext]
    ) -> ProcessedIntelligence:
        """Process raw item into intelligence"""
        
        content = f"{item['title']} {item['description']}"
        
        # Extract entities
        entities = self._extract_entities(content)
        
        # Calculate scores
        relevance_score = self._calculate_relevance(content, item['vertical'])
        quality_score = self._calculate_quality(item)
        business_impact = self._calculate_business_impact(content, entities, business_context)
        
        # Generate implications and actions
        implications = self._generate_implications(content, business_context)
        actions = self._generate_actions(content, business_context)
        
        # Determine sentiment
        sentiment = self._analyze_sentiment(content)
        
        return ProcessedIntelligence(
            intelligence_id=hashlib.md5(f"{item['title']}{item['url']}".encode()).hexdigest(),
            title=item['title'],
            summary=item['description'],
            source=item['source'],
            url=item['url'],
            published_at=item['published_at'],
            collected_at=datetime.now(),
            relevance_score=relevance_score,
            quality_score=quality_score,
            business_impact_score=business_impact,
            key_entities=entities[:8],
            tags=self._generate_tags(content, item['vertical']),
            sentiment=sentiment,
            content_type="intelligence",
            industry_vertical=item['vertical'],
            data_quality=DataQuality.HIGH if quality_score > 0.7 else DataQuality.MEDIUM,
            business_implications=implications,
            action_items=actions,
            related_companies=self._extract_companies(content),
            related_technologies=self._extract_technologies(content)
        )
    
    def _extract_entities(self, text: str) -> List[str]:
        """Extract key entities"""
        entities = []
        
        # Financial amounts
        amounts = re.findall(r'\$\d+(?:\.\d+)?(?:\s*(?:million|billion|M|B))?', text, re.IGNORECASE)
        entities.extend(amounts[:3])
        
        # Companies (capitalized words)
        companies = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        entities.extend([c for c in companies if len(c) > 3][:5])
        
        # Technologies
        tech_terms = ['AI', 'ML', 'blockchain', 'API', 'SaaS', 'cloud', 'fintech', 'payment']
        entities.extend([t for t in tech_terms if t.lower() in text.lower()])
        
        return list(set(entities))[:10]
    
    def _extract_companies(self, text: str) -> List[str]:
        """Extract company names"""
        companies = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        return list(set([c for c in companies if len(c) > 3]))[:5]
    
    def _extract_technologies(self, text: str) -> List[str]:
        """Extract technology terms"""
        tech_terms = ['AI', 'ML', 'machine learning', 'blockchain', 'API', 'SaaS', 
                      'cloud', 'fintech', 'payment', 'cryptocurrency', 'digital']
        found = [t for t in tech_terms if t.lower() in text.lower()]
        return list(set(found))[:5]
    
    def _calculate_relevance(self, content: str, vertical: str) -> float:
        """Calculate relevance score"""
        score = 0.5
        content_lower = content.lower()
        
        high_value = ['funding', 'raised', 'investment', 'acquisition', 'ipo', 'partnership']
        for term in high_value:
            if term in content_lower:
                score += 0.15
        
        return min(score, 1.0)
    
    def _calculate_quality(self, item: Dict) -> float:
        """Calculate quality score"""
        score = 0.5
        
        if len(item['description']) > 200:
            score += 0.2
        if len(item['title']) > 40:
            score += 0.1
        
        hours_old = (datetime.now() - item['published_at']).total_seconds() / 3600
        if hours_old < 24:
            score += 0.2
        
        return min(score, 1.0)
    
    def _calculate_business_impact(
        self,
        content: str,
        entities: List[str],
        business_context: Optional[BusinessContext]
    ) -> float:
        """Calculate business impact"""
        if not business_context:
            return 0.3
        
        score = 0.0
        content_lower = content.lower()
        
        # Check competitors
        for competitor in business_context.competitors:
            if competitor.lower() in content_lower:
                score += 0.4
                break
        
        # Check technologies
        for tech in business_context.technology_stack:
            if tech.lower() in content_lower:
                score += 0.2
                break
        
        # Check priorities
        for priority in business_context.strategic_priorities:
            if priority.lower() in content_lower:
                score += 0.3
                break
        
        # Check markets
        for market in business_context.target_markets:
            if market.lower() in content_lower:
                score += 0.2
                break
        
        return min(score, 1.0)
    
    def _generate_implications(
        self,
        content: str,
        business_context: Optional[BusinessContext]
    ) -> List[str]:
        """Generate business implications"""
        implications = []
        content_lower = content.lower()
        
        if 'funding' in content_lower or 'raised' in content_lower:
            implications.append("Market funding environment indicates capital availability for growth")
        
        if business_context and any(comp.lower() in content_lower for comp in business_context.competitors):
            implications.append("Competitor activity requires strategic response evaluation")
        
        if 'partnership' in content_lower or 'acquisition' in content_lower:
            implications.append("Market consolidation trend may present partnership opportunities")
        
        if 'regulation' in content_lower or 'compliance' in content_lower:
            implications.append("Regulatory landscape changes affecting industry operations")
        
        return implications[:3]
    
    def _generate_actions(
        self,
        content: str,
        business_context: Optional[BusinessContext]
    ) -> List[str]:
        """Generate action items"""
        actions = []
        content_lower = content.lower()
        
        if 'funding' in content_lower:
            actions.append("Review competitive positioning for fundraising strategy")
        
        if business_context and any(comp.lower() in content_lower for comp in business_context.competitors):
            actions.append("Conduct detailed competitive analysis and market response planning")
        
        if 'partnership' in content_lower:
            actions.append("Evaluate potential partnership or collaboration opportunities")
        
        return actions[:3]
    
    def _analyze_sentiment(self, content: str) -> str:
        """Simple sentiment analysis"""
        positive = ['growth', 'raised', 'partnership', 'success', 'expansion', 'launched']
        negative = ['declined', 'failed', 'crisis', 'lawsuit', 'bankruptcy']
        
        pos_count = sum(1 for word in positive if word in content.lower())
        neg_count = sum(1 for word in negative if word in content.lower())
        
        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        return "neutral"
    
    def _generate_tags(self, content: str, vertical: str) -> List[str]:
        """Generate tags"""
        tags = [vertical]
        content_lower = content.lower()
        
        tag_keywords = {
            'funding': ['funding', 'raised', 'investment'],
            'acquisition': ['acquired', 'acquisition', 'merger'],
            'product': ['launched', 'product', 'platform'],
            'partnership': ['partnership', 'collaboration'],
            'market': ['market', 'industry', 'growth']
        }
        
        for tag, keywords in tag_keywords.items():
            if any(k in content_lower for k in keywords):
                tags.append(tag)
        
        return tags[:6]
    
    def _rank_items_by_recency(
        self,
        items: List[ProcessedIntelligence],
        business_context: Optional[BusinessContext],
        current_time: datetime
    ) -> List[ProcessedIntelligence]:
        """Rank items prioritizing recency and business relevance"""
        
        def score(item):
            weights = {
                'recency': 0.35,  # Increased weight for recency
                'business_impact': 0.35,
                'relevance': 0.20,
                'quality': 0.10
            }
            
            # Enhanced recency scoring - heavy penalty for old content
            hours_old = (current_time - item.published_at).total_seconds() / 3600
            
            if hours_old < 3:
                recency_score = 1.0  # Last 3 hours = perfect score
            elif hours_old < 12:
                recency_score = 0.85  # Last 12 hours = excellent
            elif hours_old < 24:
                recency_score = 0.65  # Last 24 hours = good
            elif hours_old < 48:
                recency_score = 0.35  # Last 48 hours = acceptable
            else:
                recency_score = 0.1  # Older = minimal value
            
            total = (
                recency_score * weights['recency'] +
                item.business_impact_score * weights['business_impact'] +
                item.relevance_score * weights['relevance'] +
                item.quality_score * weights['quality']
            )
            return total
        
        sorted_items = sorted(items, key=score, reverse=True)
        
        # Log time distribution of results
        very_recent = len([i for i in sorted_items if (current_time - i.published_at).total_seconds() / 3600 < 6])
        today = len([i for i in sorted_items if (current_time - i.published_at).total_seconds() / 3600 < 24])
        logger.info(f"Time distribution: {very_recent} items < 6hrs old, {today} items < 24hrs old")
        
        return sorted_items


# Update the demo to use simplified collector
async def demo_simplified_collector():
    """Demo with simplified, working collector"""
    import os
    from dotenv import load_dotenv
    from enhanced_intelligence_engine import EnhancedIntelligenceEngine
    
    load_dotenv()
    openai_api_key = os.getenv('OPENAI_API_KEY')
    
    if not openai_api_key:
        print("Please set OPENAI_API_KEY environment variable")
        return
    
    # Initialize with simplified collector
    db = BusinessDatabase()
    collector = SimplifiedIntelligenceCollector(db)
    
    # Set up business context
    user_id = "demo_user_123"
    context = BusinessContext(
        user_id=user_id,
        company_name="Alpha Ventures",
        industry="venture_capital",
        competitors=["Sequoia Capital", "Andreessen Horowitz", "Bessemer"],
        target_markets=["fintech", "ai", "enterprise_saas"],
        business_model="venture_capital",
        revenue_stage="mature",
        key_metrics=["portfolio_irr", "fund_size", "deals_closed", "exit_multiple"],
        strategic_priorities=["early_stage_investments", "ai_focus", "geographic_expansion"],
        partnerships=["TechStars", "Y Combinator"],
        technology_stack=["dealflow_software", "portfolio_management"],
        geographic_focus=["north_america", "europe", "africa"]
    )
    db.save_business_context(context)
    
    print(f"Set up business context for: {context.company_name}\n")
    
    # Collect intelligence
    print("Collecting personalized intelligence...")
    intelligence = await collector.collect_intelligence(
        user_id,
        ["venture_capital", "fintech", "ai_ml"],
        hours_back=48
    )
    
    print(f"\nCollected {len(intelligence)} intelligence items")
    high_impact = [i for i in intelligence if i.business_impact_score > 0.5]
    print(f"High-impact items: {len(high_impact)}\n")
    
    # Display top items
    print("Top Intelligence Items:\n")
    for i, item in enumerate(intelligence[:5], 1):
        print(f"{i}. {item.title}")
        print(f"   Source: {item.source}")
        print(f"   Published: {item.published_at.strftime('%Y-%m-%d %H:%M')}")
        print(f"   Business Impact: {item.business_impact_score:.2f}")
        print(f"   Quality: {item.quality_score:.2f} | Relevance: {item.relevance_score:.2f}")
        if item.business_implications:
            print(f"   Implications: {'; '.join(item.business_implications)}")
        if item.action_items:
            print(f"   Actions: {'; '.join(item.action_items)}")
        print()

if __name__ == "__main__":
    asyncio.run(demo_simplified_collector())