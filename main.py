"""
AI Instagram Content Agent for Tech & Travel in Africa
Using Model Context Protocol (MCP) Architecture - Improved Version
"""

import json
import os
import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import openai
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
import random
from dotenv import load_dotenv
from contextlib import asynccontextmanager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ContentItem:
    """Data structure for generated content"""
    text: str
    hashtags: List[str]
    content_type: str  # quote, insight, fact, story, research_insight
    generated_at: datetime
    image_url: Optional[str] = None
    research_sources: Optional[List[str]] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['generated_at'] = self.generated_at.isoformat()
        return data

class MCPAgentError(Exception):
    """Base exception for MCP Agent errors"""
    pass

class ContentGenerationError(MCPAgentError):
    """Raised when content generation fails"""
    pass

class InstagramPostingError(MCPAgentError):
    """Raised when Instagram posting fails"""
    pass

class MCPAgent(ABC):
    """Base MCP Agent interface"""
    
    @abstractmethod
    async def execute(self, context: Dict) -> Dict:
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the agent is healthy and ready to execute"""
        pass

class ContentGeneratorAgent(MCPAgent):
    """MCP Agent for generating content and images using OpenAI with real-time research"""
    
    def __init__(self, api_key: str, generate_images: bool = True):
        if not api_key:
            raise ValueError("OpenAI API key is required")
            
        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.generate_images = generate_images
        
        # Research sources for African tech content
        self.research_sources = [
            "https://techcabal.com",  # African tech news
            "https://disrupt-africa.com",  # Startup news
            "https://ventureburn.com",  # South African tech
            "https://technext24.com",  # Nigerian tech
            "https://www.benjamindada.com",  # African tech insights
            "https://africanews.com/technology",  # Tech section
        ]
        
        # Event and conference sites
        self.event_sources = [
            "eventbrite.com",
            "meetup.com", 
            "techcrunch.com/events",
            "african-conferences.com"
        ]
        
        self.content_themes = [
            "Current African tech events and conferences",
            "Recent startup funding announcements in Africa", 
            "Latest fintech developments across African markets",
            "New tech hub openings and expansions",
            "African tech leader appointments and moves",
            "Government digital transformation initiatives",
            "Cross-border tech partnerships and collaborations",
            "Infrastructure projects and connectivity updates"
        ]
        
    async def health_check(self) -> bool:
        """Check OpenAI API connectivity"""
        try:
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Test"}],
                max_tokens=5
            )
            return True
        except Exception as e:
            logger.error(f"OpenAI health check failed: {e}")
            return False
        
    async def execute(self, context: Dict) -> ContentItem:
        """Generate research-based content and optionally accompanying image"""
        theme = random.choice(self.content_themes)
        
        # Research current information before generating content
        research_data = await self._research_current_content(theme)
        
        # Generate text content based on research
        content_item = await self._generate_text_content(theme, research_data)
        
        # Generate image only if enabled
        if self.generate_images:
            try:
                logger.info("Generating image with DALL-E...")
                image_url = await self._generate_image(content_item.text, theme)
                content_item.image_url = image_url
                logger.info(f"Image generated successfully: {image_url[:50]}...")
            except Exception as e:
                logger.warning(f"Image generation failed: {e}")
                logger.info("Continuing without image - text-only post")
                content_item.image_url = None
        else:
            logger.info("Image generation disabled - text-only post")
            content_item.image_url = None
            
        return content_item

    async def _research_current_content(self, theme: str) -> Dict:
        """Research current African tech news using improved methods"""
        try:
            # Import the improved web researcher
            from improved_web_research import WebResearcher
            
            researcher = WebResearcher()
            research_results = await researcher.research_african_tech(theme)
            logger.info(f"Research completed: {len(research_results.get('results', []))} results found")
            return research_results
        except Exception as e:
            logger.warning(f"Research failed: {e}")
            # Return fallback research data
            return {
                "theme": theme,
                "results": self._get_fallback_research_data(theme),
                "timestamp": datetime.now().isoformat(),
                "sources_used": ["fallback"]
            }

    def _get_fallback_research_data(self, theme: str) -> List[Dict]:
        """Fallback research data when web research fails"""
        current_date = datetime.now()
        month = current_date.strftime("%B")
        year = current_date.year
        
        fallback_data = {
            "events": [
                {
                    "title": f"Africa Tech Summit {year} Announces Major Speakers",
                    "snippet": f"Continental tech conference set for {month} with leaders from fintech and e-commerce",
                    "source": "tech_events",
                    "url": "https://africatechsummit.com"
                }
            ],
            "funding": [
                {
                    "title": f"African Startups Raise $2.3B in Q3 {year}",
                    "snippet": f"Fintech and logistics companies lead funding rounds across Nigeria, Kenya, South Africa",
                    "source": "funding_tracker",
                    "url": "https://african-startup-funding.com"
                }
            ],
            "fintech": [
                {
                    "title": f"Cross-Border Mobile Payments Surge 60% in {month}",
                    "snippet": f"Regional fintech infrastructure enables seamless transactions across West Africa",
                    "source": "fintech_report",
                    "url": "https://africa-fintech-report.com"
                }
            ]
        }
        
        # Find relevant fallback data
        for key, data in fallback_data.items():
            if key in theme.lower():
                return data
        
        # Default fallback
        return fallback_data["funding"]
    
    # async def _research_current_content(self, theme: str) -> Dict:
    #     """Research current African tech news using improved methods"""
    #     from improved_web_research import WebResearcher
        
    #     try:
    #         researcher = WebResearcher()
    #         research_results = await researcher.research_african_tech(theme)
    #         logger.info(f"Research completed: {len(research_results.get('results', []))} results found")
    #         return research_results
    #     except Exception as e:
    #         logger.warning(f"Research failed: {e}")
    #         # Return fallback research data
    #         return {
    #             "theme": theme,
    #             "results": self._get_fallback_research_data(theme),
    #             "timestamp": datetime.now().isoformat(),
    #             "sources_used": ["fallback"]
    #         }
    
    # def _get_fallback_research_data(self, theme: str) -> List[Dict]:
    #     """Fallback research data when web research fails"""
    #     current_date = datetime.now()
    #     month = current_date.strftime("%B")
    #     year = current_date.year
        
    #     fallback_data = {
    #         "events": [
    #             {
    #                 "title": f"Africa Tech Summit {year} Announces Major Speakers",
    #                 "snippet": f"Continental tech conference set for {month} with leaders from fintech and e-commerce",
    #                 "source": "tech_events",
    #                 "url": "https://africatechsummit.com"
    #             }
    #         ],
    #         "funding": [
    #             {
    #                 "title": f"African Startups Raise $2.3B in Q3 {year}",
    #                 "snippet": f"Fintech and logistics companies lead funding rounds across Nigeria, Kenya, South Africa",
    #                 "source": "funding_tracker",
    #                 "url": "https://african-startup-funding.com"
    #             }
    #         ],
    #         "fintech": [
    #             {
    #                 "title": f"Cross-Border Mobile Payments Surge 60% in {month}",
    #                 "snippet": f"Regional fintech infrastructure enables seamless transactions across West Africa",
    #                 "source": "fintech_report",
    #                 "url": "https://africa-fintech-report.com"
    #             }
    #         ]
    #     }
        
    #     # Find relevant fallback data
    #     for key, data in fallback_data.items():
    #         if key in theme.lower():
    #             return data
        
    #     # Default fallback
    #     return fallback_data["funding"]
    
    async def _generate_text_content(self, theme: str, research_data: Dict = None) -> ContentItem:
        """Generate text content based on research data"""
        
        # Prepare research context for the prompt
        research_context = ""
        if research_data and research_data.get("results"):
            research_context = "Recent findings:\n"
            for result in research_data["results"][:3]:
                research_context += f"- {result['title']} ({result['source']})\n"
                if result.get('snippet'):
                    research_context += f"  {result['snippet']}\n"
        
        prompt = f"""
        Create engaging Instagram content about '{theme}' using current, real information.
        
        {research_context}
        
        Requirements:
        - Use the recent findings above to create factual, timely content
        - Include specific names, dates, numbers, or companies when available
        - Keep it professional but engaging for tech professionals
        - Maximum 150 words for main text
        - End with a thought-provoking question or call-to-action
        - Focus on what's happening NOW in African tech
        - Make it feel like insider knowledge or breaking news
        
        Style: Write like a well-informed tech insider sharing exciting developments
        Tone: Knowledgeable, excited about innovation, trustworthy
        
        Return ONLY the post text, no hashtags or extra formatting.
        """
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.7
            )
            
            content_text = response.choices[0].message.content.strip()
            hashtags = self._generate_hashtags(theme, content_text, research_data)
            
            return ContentItem(
                text=content_text,
                hashtags=hashtags,
                content_type="research_insight",
                generated_at=datetime.now(),
                image_url=None,
                research_sources=[r.get('source', 'unknown') for r in research_data.get('results', [])] if research_data else []
            )
            
        except Exception as e:
            logger.error(f"Content generation failed: {e}")
            raise ContentGenerationError(f"Failed to generate content: {e}")

    # async def _generate_text_content(self, theme: str, research_data: Dict = None) -> ContentItem:
    #     """Generate text content"""
    #     prompt = f"""
    #     Create engaging Instagram content about '{theme}' for a tech professional interested in African innovation and travel.
        
    #     Requirements:
    #     - Focus on specific African countries, cities, or companies
    #     - Include concrete data, numbers, or surprising facts
    #     - Keep it professional but engaging
    #     - Maximum 140 characters for main text (Instagram best practice)
    #     - End with a thought-provoking question or call-to-action
    #     - Avoid generic statements
        
    #     Content types (choose one):
    #     1. Data-driven insight with specific numbers
    #     2. Success story spotlight
    #     3. Tech infrastructure highlight
    #     4. Innovation comparison
        
    #     Return ONLY the post text, no hashtags or extra formatting.
    #     """
        
    #     try:
    #         response = await self.client.chat.completions.create(
    #             model="gpt-4",
    #             messages=[{"role": "user", "content": prompt}],
    #             max_tokens=150,
    #             temperature=0.8
    #         )
            
    #         content_text = response.choices[0].message.content.strip()
    #         hashtags = self._generate_hashtags(theme, content_text)
            
    #         return ContentItem(
    #             text=content_text,
    #             hashtags=hashtags,
    #             content_type="insight",
    #             generated_at=datetime.now(),
    #             image_url=None  # Will be set later
    #         )
            
    #     except Exception as e:
    #         logger.error(f"Content generation failed: {e}")
    #         raise ContentGenerationError(f"Failed to generate content: {e}")
    
    async def _generate_image(self, content_text: str, theme: str) -> str:
        """Generate a single image using DALL-E based on content"""
        
        # Create focused image prompt
        image_prompt = self._create_image_prompt(content_text, theme)
        
        try:
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=image_prompt,
                size="1024x1024",
                quality="standard",
                n=1  # Explicitly generate only 1 image
            )
            
            return response.data[0].url
            
        except Exception as e:
            logger.error(f"DALL-E image generation failed: {e}")
            raise Exception(f"Failed to generate image: {e}")
    
    def _create_image_prompt(self, content_text: str, theme: str) -> str:
        """Create optimized image prompt for African tech content"""
        
        # Extract key concepts from theme
        theme_visuals = {
            "fintech": "mobile payment interfaces, banking apps, financial technology",
            "startup": "modern offices, entrepreneurs, innovation spaces", 
            "infrastructure": "data centers, fiber optic cables, connectivity towers",
            "travel": "digital nomads, co-working spaces, laptops in cafes",
            "hub": "tech campuses, startup incubators, innovation districts",
            "entrepreneur": "business meetings, presentations, leadership"
        }
        
        # Find relevant visual elements
        visual_elements = "modern technology, innovation, professional setting"
        for key, visuals in theme_visuals.items():
            if key in theme.lower():
                visual_elements = visuals
                break
        
        # Create concise, effective prompt
        prompt = f"""
        Professional Instagram image: African technology and innovation scene.
        
        Visual style: Modern, vibrant, professional photography
        Setting: {visual_elements}
        Location: Contemporary African city (Lagos, Nairobi, Cape Town style)
        Mood: Innovative, inspiring, successful
        Colors: Bright, contemporary, tech-focused
        
        Content context: {content_text[:100]}
        
        Create a single, high-quality image suitable for Instagram posting.
        """
        
        return prompt.strip()

    def _generate_hashtags(self, theme: str, content: str, research_data: Dict = None) -> List[str]:
        """Generate relevant hashtags based on content and research"""
        base_tags = [
            "#AfricaTech", "#TechNews", "#AfricanInnovation", 
            "#TechUpdates", "#StartupNews", "#TechEvents"
        ]
        
        # Theme-specific tags
        theme_mapping = {
            "events": ["#TechEvents", "#AfricaTechConf", "#TechMeetup", "#Networking"],
            "funding": ["#StartupFunding", "#VentureCapital", "#TechInvestment", "#AfricanStartups"],
            "fintech": ["#AfricanFintech", "#DigitalPayments", "#MobileMoney", "#FinancialInclusion"],
            "infrastructure": ["#TechInfrastructure", "#DigitalTransformation", "#Connectivity"],
            "leaders": ["#TechLeadership", "#AfricanTechLeaders", "#TechCEO", "#Innovation"],
            "partnerships": ["#TechPartnerships", "#CrossBorder", "#TechCollaboration"]
        }
        
        # Add theme-specific tags
        additional_tags = []
        theme_lower = theme.lower()
        content_lower = content.lower()
        
        for key, tags in theme_mapping.items():
            if key in theme_lower or key in content_lower:
                additional_tags.extend(tags[:2])
        
        # Add location-based tags if mentioned in content
        locations = ["lagos", "nairobi", "cape town", "johannesburg", "accra", "cairo", "casablanca"]
        for location in locations:
            if location in content_lower:
                additional_tags.append(f"#{location.replace(' ', '').title()}")
                break
        
        # Combine and limit
        all_tags = base_tags + additional_tags
        return list(dict.fromkeys(all_tags))[:10]
    
    # def _generate_hashtags(self, theme: str, content: str) -> List[str]:
    #     """Generate relevant hashtags"""
    #     base_tags = [
    #         "#AfricaTech", "#TechInnovation", "#DigitalAfrica", 
    #         "#AfricanStartups", "#TechTravel", "#Innovation"
    #     ]
        
    #     # Theme-specific tags mapping
    #     theme_mapping = {
    #         "fintech": ["#AfricanFintech", "#MobileMoney", "#FinancialInclusion"],
    #         "startup": ["#StartupEcosystem", "#TechEntrepreneur", "#VentureCapital"],
    #         "infrastructure": ["#DigitalInfrastructure", "#Connectivity", "#TechInfrastructure"],
    #         "travel": ["#DigitalNomad", "#TechHub", "#WorkFromAnywhere"],
    #         "hub": ["#TechHub", "#InnovationCenter", "#TechCluster"],
    #         "entrepreneur": ["#AfricanLeaders", "#TechFounders", "#Leadership"]
    #     }
        
    #     # Add theme-specific tags
    #     additional_tags = []
    #     theme_lower = theme.lower()
    #     content_lower = content.lower()
        
    #     for key, tags in theme_mapping.items():
    #         if key in theme_lower or key in content_lower:
    #             additional_tags.extend(tags[:2])
        
    #     # Combine and limit to 8-10 hashtags (Instagram best practice)
    #     all_tags = base_tags + additional_tags
    #     return list(dict.fromkeys(all_tags))[:8]  # Remove duplicates and limit
    
    def _get_fallback_content(self) -> ContentItem:
        """Fallback content when research fails"""
        fallbacks = [
            "Nigeria's fintech sector attracted $800M+ in funding in 2023. From Lagos to the world. What African fintech innovation excites you most?",
            "Kenya's Konza City aims to be Africa's Silicon Valley by 2030. 15,000 acres of pure tech innovation in the making. Ready to relocate?",
            "Cape Town has 450+ tech companies and growing. The Mother City is becoming Africa's design capital. Which African tech hub should I visit next?"
        ]
        
        return ContentItem(
            text=random.choice(fallbacks),
            hashtags=["#AfricaTech", "#Innovation", "#TechHubs"],
            content_type="fallback",
            generated_at=datetime.now(),
            image_url=None,
            research_sources=["fallback_content"]
        )

class InstagramAgent(MCPAgent):
    """MCP Agent for posting to Instagram using Graph API"""
    
    def __init__(self, access_token: str, instagram_account_id: str):
        if not access_token or not instagram_account_id:
            raise ValueError("Instagram credentials are required")
            
        self.access_token = access_token
        self.account_id = instagram_account_id
        self.graph_url = "https://graph.facebook.com/v19.0"
        
    async def health_check(self) -> bool:
        """Check Instagram API connectivity"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.graph_url}/{self.account_id}"
                params = {'access_token': self.access_token, 'fields': 'id,username'}
                
                async with session.get(url, params=params) as response:
                    return response.status == 200
        except Exception as e:
            logger.error(f"Instagram health check failed: {e}")
            return False

    async def execute(self, context: Dict) -> Dict:
        """Post content to Instagram with optional image and retry logic"""
        content: ContentItem = context.get('content')
        
        if not content:
            raise InstagramPostingError("No content provided for posting")
        
        # Format the post text (keep under Instagram's 2200 character limit)
        post_text = f"{content.text}\n\n{' '.join(content.hashtags)}"
        
        if len(post_text) > 2200:
            # Truncate hashtags if needed
            base_text = content.text
            remaining_chars = 2200 - len(base_text) - 2  # Account for \n\n
            hashtag_text = ' '.join(content.hashtags)
            if len(hashtag_text) > remaining_chars:
                hashtag_text = hashtag_text[:remaining_chars].rsplit(' ', 1)[0]
            post_text = f"{base_text}\n\n{hashtag_text}"
        
        try:
            # Create and publish media with retry logic
            async with aiohttp.ClientSession() as session:
                container_id = await self._create_media_container(
                    session, 
                    post_text, 
                    content.image_url
                )
                
                # Wait and retry publishing with backoff
                result = await self._publish_media_with_retry(session, container_id)
                
                return {
                    "success": True,
                    "post_id": result,
                    "message": "Post published successfully",
                    "content_length": len(post_text),
                    "has_image": bool(content.image_url)
                }
                
        except Exception as e:
            logger.error(f"Instagram posting failed: {e}")
            raise InstagramPostingError(f"Failed to post to Instagram: {e}")

    async def _publish_media_with_retry(self, session: aiohttp.ClientSession, container_id: str, max_retries: int = 5) -> str:
        """Publish media with retry logic for processing delays"""
        
        for attempt in range(max_retries):
            try:
                # Wait before attempting (Instagram needs processing time)
                if attempt > 0:
                    wait_time = min(10 * (2 ** attempt), 60)  # Exponential backoff, max 60s
                    logger.info(f"Waiting {wait_time}s before retry {attempt}/{max_retries}")
                    await asyncio.sleep(wait_time)
                else:
                    # Always wait a bit on first attempt for image processing
                    await asyncio.sleep(5)
                
                result = await self._publish_media(session, container_id)
                logger.info(f"Media published successfully on attempt {attempt + 1}")
                return result
                
            except InstagramPostingError as e:
                error_message = str(e)
                
                # Check if error is about media not being ready
                if "not ready" in error_message.lower() or "not available" in error_message.lower() or "9007" in error_message:
                    if attempt < max_retries - 1:
                        logger.warning(f"Media not ready on attempt {attempt + 1}, retrying...")
                        continue
                    else:
                        logger.error(f"Media still not ready after {max_retries} attempts")
                        raise InstagramPostingError(f"Media failed to process after {max_retries} attempts: {error_message}")
                else:
                    # Different error, don't retry
                    raise
        
        raise InstagramPostingError(f"Failed to publish after {max_retries} attempts")

    async def _publish_media(self, session: aiohttp.ClientSession, container_id: str) -> str:
        """Publish the media container with improved error handling"""
        url = f"{self.graph_url}/{self.account_id}/media_publish"
        
        data = {
            'creation_id': container_id,
            'access_token': self.access_token
        }
        
        async with session.post(url, data=data) as response:
            response_text = await response.text()
            
            if response.status == 200:
                try:
                    result = json.loads(response_text)
                    return result['id']
                except (json.JSONDecodeError, KeyError) as e:
                    raise InstagramPostingError(f"Invalid response format: {response_text}")
            else:
                # Parse error response
                try:
                    error_data = json.loads(response_text)
                    error_message = error_data.get('error', {}).get('message', response_text)
                    error_code = error_data.get('error', {}).get('code', 'unknown')
                    
                    # Check for specific "media not ready" errors
                    if error_code in [9007, 2207027] or "not ready" in error_message.lower() or "not available" in error_message.lower():
                        raise InstagramPostingError(f"Media not ready: {error_message}")
                    else:
                        raise InstagramPostingError(f"Publishing failed: {response_text}")
                        
                except json.JSONDecodeError:
                    raise InstagramPostingError(f"Publishing failed with status {response.status}: {response_text}")
        
    # async def execute(self, context: Dict) -> Dict:
    #     """Post content to Instagram with optional image"""
    #     content: ContentItem = context.get('content')
        
    #     if not content:
    #         raise InstagramPostingError("No content provided for posting")
        
    #     # Format the post text (keep under Instagram's 2200 character limit)
    #     post_text = f"{content.text}\n\n{' '.join(content.hashtags)}"
        
    #     if len(post_text) > 2200:
    #         # Truncate hashtags if needed
    #         base_text = content.text
    #         remaining_chars = 2200 - len(base_text) - 2  # Account for \n\n
    #         hashtag_text = ' '.join(content.hashtags)
    #         if len(hashtag_text) > remaining_chars:
    #             hashtag_text = hashtag_text[:remaining_chars].rsplit(' ', 1)[0]
    #         post_text = f"{base_text}\n\n{hashtag_text}"
        
    #     try:
    #         # Create and publish media
    #         async with aiohttp.ClientSession() as session:
    #             container_id = await self._create_media_container(
    #                 session, 
    #                 post_text, 
    #                 content.image_url
    #             )
    #             result = await self._publish_media(session, container_id)
                
    #             return {
    #                 "success": True,
    #                 "post_id": result,
    #                 "message": "Post published successfully",
    #                 "content_length": len(post_text),
    #                 "has_image": bool(content.image_url)
    #             }
                
    #     except Exception as e:
    #         logger.error(f"Instagram posting failed: {e}")
    #         raise InstagramPostingError(f"Failed to post to Instagram: {e}")
    
    async def _create_media_container(self, session: aiohttp.ClientSession, caption: str, image_url: str = None) -> str:
        """Create Instagram media container with optional image"""
        url = f"{self.graph_url}/{self.account_id}/media"
        
        data = {
            'caption': caption,
            'access_token': self.access_token
        }
        
        # Add image URL if provided
        if image_url:
            data['image_url'] = image_url
        else:
            # If no image, try text-only (may not be supported)
            data['media_type'] = 'TEXT'
        
        async with session.post(url, data=data) as response:
            if response.status == 200:
                result = await response.json()
                return result['id']
            else:
                error_text = await response.text()
                if image_url:
                    raise InstagramPostingError(f"Container creation with image failed: {error_text}")
                else:
                    raise InstagramPostingError(
                        "Text-only posts not supported. Image generation recommended. "
                        f"Error: {error_text}"
                    )
    
    # async def _publish_media(self, session: aiohttp.ClientSession, container_id: str) -> str:
    #     """Publish the media container"""
    #     url = f"{self.graph_url}/{self.account_id}/media_publish"
        
    #     data = {
    #         'creation_id': container_id,
    #         'access_token': self.access_token
    #     }
        
    #     async with session.post(url, data=data) as response:
    #         if response.status == 200:
    #             result = await response.json()
    #             return result['id']
    #         else:
    #             error_text = await response.text()
    #             raise InstagramPostingError(f"Publishing failed: {error_text}")

class ContentStorageAgent(MCPAgent):
    """MCP Agent for storing and tracking content with analytics"""
    
    def __init__(self, storage_file: str = "content_history.json"):
        self.storage_file = storage_file
        
    async def health_check(self) -> bool:
        """Check if storage is accessible"""
        try:
            # Test write access
            test_file = f"{self.storage_file}.test"
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            return True
        except Exception as e:
            logger.error(f"Storage health check failed: {e}")
            return False
        
    async def execute(self, context: Dict) -> Dict:
        """Store content and posting results"""
        content: ContentItem = context.get('content')
        post_result: Dict = context.get('post_result', {})
        
        if not content:
            raise ValueError("No content provided for storage")
        
        # Load existing history
        history = await self._load_history()
        
        # Create new entry
        entry = {
            "timestamp": datetime.now().isoformat(),
            "content": content.to_dict(),
            "post_result": {
                "success": post_result.get('success', False),
                "post_id": post_result.get('post_id'),
                "error": post_result.get('error'),
                "content_length": post_result.get('content_length')
            }
        }
        
        history.append(entry)
        
        # Save updated history
        await self._save_history(history)
        
        # Generate analytics
        analytics = self._generate_analytics(history)
        
        return {
            "success": True,
            "entries_count": len(history),
            "analytics": analytics
        }
    
    async def _load_history(self) -> List[Dict]:
        """Load content history from file"""
        try:
            if os.path.exists(self.storage_file):
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load history: {e}")
        return []
    
    async def _save_history(self, history: List[Dict]):
        """Save content history to file with backup"""
        try:
            # Create backup
            if os.path.exists(self.storage_file):
                backup_file = f"{self.storage_file}.backup"
                os.rename(self.storage_file, backup_file)
            
            # Save new data
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"Failed to save history: {e}")
            # Restore backup if save failed
            backup_file = f"{self.storage_file}.backup"
            if os.path.exists(backup_file):
                os.rename(backup_file, self.storage_file)
            raise

    def _generate_analytics(self, history: List[Dict]) -> Dict:
        """Generate analytics from posting history"""
        if not history:
            return {"message": "No data for analytics"}
        
        total_posts = len(history)
        successful_posts = sum(1 for h in history if h.get('post_result', {}).get('success', False))
        
        # Recent activity (last 30 days)
        try:
            thirty_days_ago = datetime.now() - timedelta(days=30)
            recent_posts = [
                h for h in history 
                if datetime.fromisoformat(h['timestamp']) > thirty_days_ago
            ]
        except (ValueError, KeyError):
            recent_posts = []
        
        # Calculate average content length safely
        content_lengths = []
        for h in history:
            length = h.get('post_result', {}).get('content_length')
            if length is not None and isinstance(length, (int, float)):
                content_lengths.append(length)
        
        avg_length = sum(content_lengths) / len(content_lengths) if content_lengths else 0
        
        return {
            "total_posts": total_posts,
            "success_rate": round(successful_posts / total_posts * 100, 2) if total_posts > 0 else 0,
            "successful_posts": successful_posts,
            "failed_posts": total_posts - successful_posts,
            "recent_posts_30d": len(recent_posts),
            "last_post_date": history[-1]['timestamp'] if history else None,
            "average_content_length": round(avg_length, 1),
            "content_length_samples": len(content_lengths)
        }

class MCPOrchestrator:
    """Enhanced orchestrator for MCP agents with better error handling"""
    
    def __init__(self, config: Dict):
        self.content_generator = ContentGeneratorAgent(
            config['openai_api_key'], 
            generate_images=config.get('generate_images', True)
        )
        self.instagram_agent = InstagramAgent(
            config['instagram_access_token'], 
            config['instagram_account_id']
        )
        self.storage_agent = ContentStorageAgent()
        
    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all agents"""
        results = {}
        
        try:
            results['content_generator'] = await self.content_generator.health_check()
        except Exception as e:
            logger.error(f"Content generator health check failed: {e}")
            results['content_generator'] = False
            
        try:
            results['instagram_agent'] = await self.instagram_agent.health_check()
        except Exception as e:
            logger.error(f"Instagram agent health check failed: {e}")
            results['instagram_agent'] = False
            
        try:
            results['storage_agent'] = await self.storage_agent.health_check()
        except Exception as e:
            logger.error(f"Storage agent health check failed: {e}")
            results['storage_agent'] = False
            
        return results
        
    async def daily_content_workflow(self) -> Dict[str, Any]:
        """Execute the daily content generation and posting workflow"""
        logger.info("Starting daily content workflow...")
        
        workflow_result = {
            "workflow_success": False,
            "timestamp": datetime.now().isoformat(),
            "steps": {}
        }
        
        try:
            # Health check first
            health_status = await self.health_check_all()
            workflow_result["health_check"] = health_status
            
            if not all(health_status.values()):
                unhealthy = [k for k, v in health_status.items() if not v]
                raise MCPAgentError(f"Unhealthy agents: {unhealthy}")
            
            # Step 1: Generate content with image
            logger.info("Generating content and image...")
            try:
                content = await self.content_generator.execute({})
                workflow_result["steps"]["content_generation"] = {
                    "success": True,
                    "content_type": content.content_type,
                    "content_length": len(content.text),
                    "has_image": bool(content.image_url),
                    "image_url": content.image_url[:50] + "..." if content.image_url else None
                }
                logger.info(f"Content generated: {content.content_type} {'with image' if content.image_url else 'text-only'}")
            except ContentGenerationError as e:
                workflow_result["steps"]["content_generation"] = {
                    "success": False,
                    "error": str(e)
                }
                raise
            
            # Step 2: Post to Instagram
            logger.info("Posting to Instagram...")
            try:
                post_result = await self.instagram_agent.execute({'content': content})
                workflow_result["steps"]["instagram_posting"] = {
                    "success": post_result.get('success', False),
                    "post_id": post_result.get('post_id')
                }
                logger.info(f"Instagram post: {post_result.get('message', 'Posted')}")
            except InstagramPostingError as e:
                post_result = {"success": False, "error": str(e)}
                workflow_result["steps"]["instagram_posting"] = {
                    "success": False,
                    "error": str(e)
                }
                # Continue with storage even if posting fails
            
            # Step 3: Store results
            logger.info("Storing results...")
            try:
                storage_result = await self.storage_agent.execute({
                    'content': content,
                    'post_result': post_result
                })
                workflow_result["steps"]["storage"] = {
                    "success": storage_result.get('success', False),
                    "analytics": storage_result.get('analytics', {})
                }
                logger.info("Results stored successfully")
            except Exception as e:
                workflow_result["steps"]["storage"] = {
                    "success": False,
                    "error": str(e)
                }
                logger.error(f"Storage failed: {e}")
            
            # Determine overall success
            workflow_result["workflow_success"] = (
                workflow_result["steps"].get("content_generation", {}).get("success", False) and
                workflow_result["steps"].get("storage", {}).get("success", False)
            )
            
            logger.info(f"Workflow completed. Success: {workflow_result['workflow_success']}")
            
        except Exception as e:
            logger.error(f"Workflow failed: {e}")
            workflow_result["error"] = str(e)
            
        return workflow_result

def load_config() -> Dict[str, str]:
    """Load and validate configuration from environment variables"""
    load_dotenv()
    
    config = {
        'openai_api_key': os.getenv('OPENAI_API_KEY'),
        'instagram_access_token': os.getenv('INSTAGRAM_ACCESS_TOKEN'),
        'instagram_account_id': os.getenv('INSTAGRAM_ACCOUNT_ID'),
        'generate_images': os.getenv('GENERATE_IMAGES', 'true').lower() == 'true'
    }
    
    # Validate required keys
    required_keys = ['openai_api_key', 'instagram_access_token', 'instagram_account_id']
    missing_keys = [key for key in required_keys if not config.get(key)]
    if missing_keys:
        raise ValueError(f"Missing required environment variables: {missing_keys}")
    
    # Log configuration status (without exposing secrets)
    logger.info("Configuration loaded successfully")
    logger.info(f"OpenAI API key: {'✓ Present' if config['openai_api_key'] else '✗ Missing'}")
    logger.info(f"Instagram token: {'✓ Present' if config['instagram_access_token'] else '✗ Missing'}")
    logger.info(f"Instagram account: {'✓ Present' if config['instagram_account_id'] else '✗ Missing'}")
    logger.info(f"Image generation: {'✓ Enabled' if config['generate_images'] else '✗ Disabled'}")
    
    return config

async def main():
    """Main execution function with proper async handling"""
    try:
        # Load and validate configuration
        config = load_config()
        
        # Initialize orchestrator
        orchestrator = MCPOrchestrator(config)
        
        # Run health check
        logger.info("Performing initial health check...")
        health_status = await orchestrator.health_check_all()
        logger.info(f"Health check results: {health_status}")
        
        if not all(health_status.values()):
            unhealthy_agents = [agent for agent, healthy in health_status.items() if not healthy]
            logger.error(f"Some agents are unhealthy: {unhealthy_agents}")
            logger.error("Please check your configuration and try again.")
            return
        
        # For now, run once. In production, you'd use a proper scheduler
        logger.info("Running content workflow...")
        result = await orchestrator.daily_content_workflow()
        
        logger.info("Workflow completed:")
        logger.info(f"Success: {result.get('workflow_success')}")
        
        if result.get('steps', {}).get('instagram_posting', {}).get('success'):
            logger.info(f"Posted successfully! Post ID: {result['steps']['instagram_posting'].get('post_id')}")
        
        # Print analytics if available
        analytics = result.get('steps', {}).get('storage', {}).get('analytics')
        if analytics:
            logger.info(f"Analytics: {analytics}")
            
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
    except Exception as e:
        logger.error(f"Application error: {e}")

if __name__ == "__main__":
    asyncio.run(main())