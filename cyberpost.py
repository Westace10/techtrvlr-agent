"""
Daily Cybersecurity Awareness Content Generator
Generates beginner-friendly Twitter posts with tips, graphics, and saves to text file
Includes duplicate detection to ensure unique content
"""

import os
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional
import openai
from dataclasses import dataclass, asdict
from dotenv import load_dotenv
import random
import json
from difflib import SequenceMatcher

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class CyberPost:
    """Data structure for cybersecurity post"""
    content: str
    hashtags: List[str]
    topic: str
    generated_at: datetime
    char_count: int
    image_url: Optional[str] = None
    tip: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'content': self.content,
            'hashtags': self.hashtags,
            'topic': self.topic,
            'generated_at': self.generated_at.isoformat(),
            'char_count': self.char_count,
            'image_url': self.image_url,
            'tip': self.tip
        }

class ContentHistory:
    """Manages content history and duplicate detection"""
    
    def __init__(self, history_file: str = "content_history.json"):
        self.history_file = history_file
        self.history = self._load_history()
    
    def _load_history(self) -> List[Dict]:
        """Load previous posts from history file"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Ensure data is a list
                    if isinstance(data, list):
                        return data
                    logger.warning("History file is not a list, resetting")
        except Exception as e:
            logger.warning(f"Could not load history: {e}")
        return []
    
    def _save_history(self):
        """Save history to file"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save history: {e}")
    
    def add_post(self, post: CyberPost):
        """Add new post to history"""
        self.history.append(post.to_dict())
        self._save_history()
        logger.info(f"Post added to history (total: {len(self.history)})")
    
    def is_duplicate(self, content: str, similarity_threshold: float = 0.70) -> bool:
        """Check if content is too similar to previous posts"""
        if not self.history:
            return False
        
        # Ensure content is a string
        if not isinstance(content, str):
            logger.error(f"Content is not a string: {type(content)}")
            return False
        
        for previous in self.history:
            if not isinstance(previous, dict):
                continue
                
            previous_content = previous.get('content', '')
            
            # Skip if previous content is not a string or is empty
            if not isinstance(previous_content, str) or not previous_content:
                continue
            
            similarity = self._calculate_similarity(content, previous_content)
            
            if similarity >= similarity_threshold:
                logger.warning(
                    f"Content too similar to previous post ({similarity:.2%} match)"
                )
                return True
        
        return False
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity ratio between two texts"""
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    
    def get_recent_topics(self, count: int = 10) -> List[str]:
        """Get recently used topics"""
        if not self.history:
            return []
        
        recent = self.history[-count:]
        topics = []
        for post in recent:
            if isinstance(post, dict):
                topic = post.get('topic', '')
                if topic:
                    topics.append(topic)
        return topics
    
    def get_stats(self) -> Dict:
        """Get history statistics"""
        if not self.history:
            return {"total_posts": 0}
        
        topics_used = {}
        for post in self.history:
            if not isinstance(post, dict):
                continue
            topic = post.get('topic', 'Unknown')
            if topic and topic != 'Unknown':
                topics_used[topic] = topics_used.get(topic, 0) + 1
        
        return {
            "total_posts": len(self.history),
            "topics_covered": len(topics_used),
            "most_used_topic": max(topics_used.items(), key=lambda x: x[1])[0] if topics_used else "None yet",
            "recent_topics": self.get_recent_topics(5)
        }

class CyberSecurityContentGenerator:
    """Generates beginner-friendly cybersecurity content with tips and graphics"""
    
    def __init__(self, api_key: str, history: ContentHistory, generate_images: bool = True):
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.history = history
        self.generate_images = generate_images
        
        # Beginner-friendly cybersecurity topics
        self.topics = [
            "Creating strong passwords",
            "Spotting phishing emails",
            "Two-factor authentication setup",
            "Recognizing social engineering",
            "Protecting against ransomware",
            "Securing your smartphone",
            "Safe public Wi-Fi practices",
            "Keeping software updated",
            "Backing up important data",
            "Avoiding email scams",
            "Safe web browsing tips",
            "Protecting personal information online",
            "Preventing identity theft",
            "Understanding malware basics",
            "Securing cloud storage",
            "Smart home device security",
            "Protecting cryptocurrency",
            "Social media privacy settings",
            "Working safely from home",
            "Recognizing insider threats",
            "Basic security at work",
            "Securing home networks",
            "Using password managers",
            "What to do after a breach",
            "Safe USB drive usage",
            "Secure file sharing",
            "Protecting online accounts",
            "Understanding HTTPS",
            "Safe online shopping",
            "Children's online safety"
        ]
    
    def _select_topic(self) -> str:
        """Select a topic, avoiding recently used ones"""
        recent_topics = self.history.get_recent_topics(10)
        
        # Filter out recently used topics
        available_topics = [t for t in self.topics if t not in recent_topics]
        
        # If all topics recently used, use any topic
        if not available_topics:
            available_topics = self.topics
        
        return random.choice(available_topics)
    
    async def generate_post(self, max_attempts: int = 3) -> CyberPost:
        """Generate a unique, beginner-friendly cybersecurity post with tip"""
        
        for attempt in range(max_attempts):
            topic = self._select_topic()
            logger.info(f"Attempt {attempt + 1}/{max_attempts}: Generating content about '{topic}'")
            
            # Get recent posts to provide context for avoiding duplicates
            recent_content = self._get_recent_content_summary()
            
            prompt = f"""
            Create an engaging, beginner-friendly Twitter post about: {topic}
            
            Requirements:
            - Write for complete beginners with NO technical background
            - Use simple, everyday language (avoid jargon like "phishing", "malware" unless explained)
            - Include ONE specific, actionable tip that anyone can do RIGHT NOW
            - Keep main content under 200 characters (excluding tip and hashtags)
            - Use relatable examples or analogies
            - Be encouraging and empowering, not scary or overwhelming
            - Focus on what TO DO, not just what NOT to do
            - Must be UNIQUE and different from these recent posts:
            {recent_content}
            
            Format your response EXACTLY like this:
            CONTENT: [Your beginner-friendly explanation here]
            TIP: [One simple action step starting with an action verb like "Enable", "Check", "Use", etc.]
            
            Example format:
            CONTENT: Your password is like your house key - you wouldn't use the same key for everything! Using unique passwords for each account keeps you safer.
            TIP: Create a unique password for your most important account today (email, bank, or social media).
            
            Style: Friendly teacher explaining to a curious friend
            Tone: Helpful, encouraging, simple, practical
            """
            
            try:
                response = await self.client.chat.completions.create(
                    model="gpt-4",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=250,
                    temperature=0.8
                )
                
                full_response = response.choices[0].message.content.strip()
                
                # Parse response
                content, tip = self._parse_response(full_response)
                
                if not content or not tip:
                    logger.warning("Failed to parse content and tip, retrying...")
                    continue
                
                # Check for duplicates
                if self.history.is_duplicate(content):
                    logger.warning("Generated content is too similar to previous posts. Retrying...")
                    continue
                
                # Generate relevant hashtags
                hashtags = self._generate_hashtags(topic)
                
                # Generate image if enabled
                image_url = None
                if self.generate_images:
                    try:
                        logger.info("Generating accompanying graphic...")
                        image_url = await self._generate_image(topic, content)
                        logger.info("Graphic generated successfully")
                    except Exception as e:
                        logger.warning(f"Image generation failed: {e}. Continuing with text-only post.")
                
                post = CyberPost(
                    content=content,
                    hashtags=hashtags,
                    topic=topic,
                    generated_at=datetime.now(),
                    char_count=len(content),
                    image_url=image_url,
                    tip=tip
                )
                
                logger.info("Unique content generated successfully")
                return post
                
            except Exception as e:
                logger.error(f"Content generation failed on attempt {attempt + 1}: {e}")
                if attempt == max_attempts - 1:
                    raise
        
        raise Exception("Failed to generate unique content after maximum attempts")
    
    def _parse_response(self, response: str) -> tuple:
        """Parse the GPT response to extract content and tip"""
        try:
            # Remove any markdown code blocks
            response = response.replace('```', '').strip()
            
            lines = response.split('\n')
            content = ""
            tip = ""
            
            for line in lines:
                line = line.strip()
                if line.startswith('CONTENT:'):
                    content = line.replace('CONTENT:', '').strip()
                elif line.startswith('TIP:'):
                    tip = line.replace('TIP:', '').strip()
            
            # Clean up quotes
            content = content.strip('"').strip("'")
            tip = tip.strip('"').strip("'")
            
            return content, tip
            
        except Exception as e:
            logger.error(f"Failed to parse response: {e}")
            return None, None
    
    async def _generate_image(self, topic: str, content: str) -> str:
        """Generate a realistic, photographic cybersecurity image using DALL-E"""
        
        # Map topics to realistic visual concepts
        visual_concepts = {
            "password": "close-up of hands typing on a laptop keyboard with a secure padlock hologram overlay",
            "phishing": "person checking email on smartphone with caution, modern office setting",
            "authentication": "smartphone displaying a two-factor authentication code notification",
            "social engineering": "professional workspace with laptop showing security alert",
            "ransomware": "modern computer screen with digital security shield protecting files",
            "smartphone": "person holding smartphone with security app interface visible",
            "wi-fi": "laptop in a coffee shop with digital Wi-Fi signal visualization",
            "software": "computer screen showing software update notification in modern workspace",
            "backup": "external hard drive connected to laptop on clean desk",
            "email": "person reviewing emails on laptop in bright, modern office",
            "browsing": "laptop displaying secure HTTPS padlock in browser address bar",
            "privacy": "laptop with privacy screen in modern workspace",
            "identity": "hands protecting personal information on digital tablet",
            "cloud": "laptop with cloud storage interface on screen, modern desk setup",
            "home": "smart home devices on shelf with security indicator lights",
            "shopping": "person safely shopping online on laptop with credit card"
        }
        
        # Find matching visual concept
        visual = "modern laptop showing security dashboard in bright, professional workspace"
        for key, concept in visual_concepts.items():
            if key in topic.lower():
                visual = concept
                break
        
        image_prompt = f"""
        Professional, realistic photograph for cybersecurity awareness social media post.
        
        Scene: {visual}
        
        Style requirements:
        - High-quality, photorealistic image
        - Bright, natural lighting
        - Clean, modern aesthetic
        - Professional but approachable atmosphere
        - Shallow depth of field for focus
        - Warm color grading (slightly blue/teal tech tones)
        - Clean, uncluttered composition
        - Leave space in upper third or side for text overlay
        - Instagram/Twitter ready format
        
        Topic context: {topic}
        
        Think: professional stock photography for tech company, bright and inviting, modern workspace aesthetic.
        Mood: secure, professional, trustworthy, accessible.
        Note: Image should have clear negative space for adding text overlay later.
        """
        
        try:
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=image_prompt.strip(),
                size="1024x1024",
                quality="standard",
                n=1
            )
            
            return response.data[0].url
            
        except Exception as e:
            logger.error(f"DALL-E image generation failed: {e}")
            raise
        
        try:
            response = await self.client.images.generate(
                model="dall-e-3",
                prompt=image_prompt.strip(),
                size="1024x1024",
                quality="standard",
                n=1
            )
            
            return response.data[0].url
            
        except Exception as e:
            logger.error(f"DALL-E image generation failed: {e}")
            raise
    
    def _get_recent_content_summary(self, count: int = 5) -> str:
        """Get summary of recent posts to avoid duplication"""
        if not self.history.history:
            return "No previous posts"
        
        recent = self.history.history[-count:]
        summaries = []
        
        for i, post in enumerate(recent, 1):
            if not isinstance(post, dict):
                continue
            content = post.get('content', '')
            if content and isinstance(content, str):
                content_preview = content[:80] if len(content) > 80 else content
                summaries.append(f"{i}. {content_preview}...")
        
        return "\n".join(summaries) if summaries else "No previous posts"
    
    def _generate_hashtags(self, topic: str) -> List[str]:
        """Generate beginner-friendly hashtags"""
        base_tags = ["#CyberSecurity", "#StaySafeOnline", "#CyberAwareness", "#TechTips"]
        
        topic_mapping = {
            "password": ["#PasswordSafety", "#StrongPasswords"],
            "phishing": ["#EmailSafety", "#ScamAlert"],
            "authentication": ["#2FA", "#AccountSecurity"],
            "social engineering": ["#OnlineSafety", "#SecurityTips"],
            "ransomware": ["#DataProtection", "#BackupYourData"],
            "smartphone": ["#MobileSecurity", "#PhoneSafety"],
            "wi-fi": ["#WiFiSafety", "#PublicWiFi"],
            "software": ["#UpdateYourApps", "#SecurityUpdates"],
            "backup": ["#DataBackup", "#ProtectYourData"],
            "email": ["#EmailSecurity", "#InboxSafety"],
            "browsing": ["#SafeBrowsing", "#InternetSafety"],
            "privacy": ["#OnlinePrivacy", "#DataPrivacy"],
            "identity": ["#IdentityProtection", "#PersonalSecurity"],
            "cloud": ["#CloudSafety", "#DataSecurity"],
            "home": ["#SmartHomeSecurity", "#IoTSafety"],
            "shopping": ["#OnlineShopping", "#SafeShopping"]
        }
        
        # Find relevant tags
        additional_tags = []
        topic_lower = topic.lower()
        
        for key, tags in topic_mapping.items():
            if key in topic_lower:
                additional_tags.extend(tags[:1])
                break
        
        # Combine and limit to 5 tags
        all_tags = base_tags + additional_tags
        return list(dict.fromkeys(all_tags))[:5]

class ContentExporter:
    """Exports content to text file with image reference"""
    
    def __init__(self, output_dir: str = "daily_posts"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def export_post(self, post: CyberPost) -> str:
        """Export post to text file and return filepath"""
        timestamp = post.generated_at.strftime("%Y%m%d_%H%M%S")
        filename = f"cyber_post_{timestamp}.txt"
        filepath = os.path.join(self.output_dir, filename)
        
        # Format the complete post with tip
        full_post = f"{post.content}\n\n💡 Quick Tip: {post.tip}\n\n{' '.join(post.hashtags)}"
        
        # Create detailed file content
        file_content = f"""
{'='*60}
CYBERSECURITY AWARENESS POST
{'='*60}
Generated: {post.generated_at.strftime("%Y-%m-%d %H:%M:%S")}
Topic: {post.topic}
Character Count: {len(full_post)}
Has Image: {'Yes' if post.image_url else 'No'}

{'='*60}
COPY BELOW FOR TWITTER:
{'='*60}

{full_post}

{'='*60}
"""
        
        # Add image information if available
        if post.image_url:
            # Extract key phrase for overlay (first sentence or key point)
            overlay_text = self._suggest_overlay_text(post.topic, post.tip)
            
            file_content += f"""
IMAGE GRAPHIC:
{'='*60}
Download your base image from:
{post.image_url}

⚠️  NOTE: Image links from DALL-E expire after 1 hour.
Download immediately!

{'='*60}
SUGGESTED TEXT OVERLAY FOR IMAGE:
{'='*60}

Main Text (Large, Bold):
"{overlay_text['headline']}"

Subtext (Smaller):
"{overlay_text['subtext']}"

Design Tips:
- Use Canva, Adobe Express, or Photopea to add text
- White or light text with dark semi-transparent background
- Place text in upper third or left side of image
- Use sans-serif font (Montserrat, Poppins, or Inter)
- Main text: 48-60pt, Subtext: 24-32pt

Quick Canva Steps:
1. Upload your downloaded image
2. Add text elements
3. Apply semi-transparent rectangle behind text
4. Download and post!

{'='*60}
"""
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(file_content)
            
            logger.info(f"Content exported to: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            raise
    
    def _suggest_overlay_text(self, topic: str, tip: str) -> Dict[str, str]:
        """Generate suggested text overlay for image"""
        # Create catchy headline from topic
        headlines = {
            "password": "Strong Passwords Save Lives",
            "phishing": "Don't Take the Bait",
            "authentication": "Double Your Security",
            "social engineering": "Trust But Verify",
            "ransomware": "Backup Before Attack",
            "smartphone": "Secure Your Mobile Life",
            "wi-fi": "WiFi Safety First",
            "software": "Update = Protect",
            "backup": "Save Today, Safe Tomorrow",
            "email": "Email Smart, Stay Safe",
            "browsing": "Browse Safely",
            "privacy": "Your Privacy Matters",
            "identity": "Protect Your Identity",
            "cloud": "Cloud Security 101",
            "home": "Smart Home, Safe Home",
            "shopping": "Shop Secure Online"
        }
        
        # Find matching headline
        headline = "Stay Cyber Safe"
        for key, text in headlines.items():
            if key in topic.lower():
                headline = text
                break
        
        # Use tip as subtext (shortened if needed)
        subtext = tip[:60] + "..." if len(tip) > 60 else tip
        
        return {
            "headline": headline,
            "subtext": subtext
        }
    
    def create_history_log(self, post: CyberPost, filepath: str):
        """Append to history log"""
        log_file = os.path.join(self.output_dir, "generation_history.txt")
        
        log_entry = f"""
[{post.generated_at.strftime("%Y-%m-%d %H:%M:%S")}]
Topic: {post.topic}
File: {os.path.basename(filepath)}
Has Image: {'Yes' if post.image_url else 'No'}
Preview: {post.content[:60]}...
Tip: {post.tip[:60]}...
---
"""
        
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except Exception as e:
            logger.warning(f"History log failed: {e}")

async def main():
    """Main execution function"""
    try:
        # Load environment variables
        load_dotenv()
        api_key = os.getenv('OPENAI_API_KEY')
        generate_images = os.getenv('GENERATE_IMAGES', 'true').lower() == 'true'
        
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY not found in environment variables.\n"
                "Please create a .env file with: OPENAI_API_KEY=your_key_here"
            )
        
        logger.info("Starting Cybersecurity Content Generator...")
        logger.info(f"Image generation: {'Enabled' if generate_images else 'Disabled'}")
        
        # Initialize history tracker
        history = ContentHistory()
        stats = history.get_stats()
        
        print("\n" + "="*60)
        print("CONTENT HISTORY STATS:")
        print("="*60)
        print(f"Total posts generated: {stats['total_posts']}")
        if stats['total_posts'] > 0:
            print(f"Topics covered: {stats['topics_covered']}")
            print(f"Most used topic: {stats.get('most_used_topic', 'N/A')}")
            if stats.get('recent_topics'):
                recent = [t for t in stats['recent_topics'] if t][:3]
                if recent:
                    print(f"Recent topics: {', '.join(recent)}...")
        print("="*60 + "\n")
        
        # Initialize generator and exporter
        generator = CyberSecurityContentGenerator(api_key, history, generate_images)
        exporter = ContentExporter()
        
        # Generate content
        logger.info("Generating unique cybersecurity post with tip...")
        post = await generator.generate_post()
        
        # Display preview
        print("\n" + "="*60)
        print("GENERATED CONTENT PREVIEW:")
        print("="*60)
        print(f"\nTopic: {post.topic}")
        print(f"\nContent ({post.char_count} chars):")
        print(post.content)
        print(f"\nTip:")
        print(f"💡 {post.tip}")
        print(f"\nHashtags:")
        print(' '.join(post.hashtags))
        if post.image_url:
            print(f"\nImage: Generated ✓")
            print(f"URL: {post.image_url[:60]}...")
        print("="*60)
        
        # Export to file
        logger.info("Exporting to file...")
        filepath = exporter.export_post(post)
        exporter.create_history_log(post, filepath)
        
        # Add to history
        history.add_post(post)
        
        print(f"\n✓ Content saved to: {filepath}")
        print("✓ Added to history to prevent duplicates")
        if post.image_url:
            print("✓ Image URL included (download within 1 hour)")
        print("✓ Ready to copy and post to Twitter!")
        print(f"✓ Check '{exporter.output_dir}' folder for your post\n")
        
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        print(f"\nError: {e}\n")
    except Exception as e:
        logger.error(f"Application error: {e}")
        print(f"\nUnexpected error: {e}\n")

if __name__ == "__main__":
    asyncio.run(main())