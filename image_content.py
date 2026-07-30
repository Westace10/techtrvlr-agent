#!/usr/bin/env python3
"""
Enhanced Instagram agent with simple image generation
"""

import asyncio
import aiohttp
import os
import io
import base64
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv
from main import ContentGeneratorAgent, ContentStorageAgent

class ImageContentAgent:
    """Generate simple quote-style images for Instagram posts"""
    
    def __init__(self):
        self.image_size = (1080, 1080)  # Instagram square format
        self.background_colors = [
            (41, 128, 185),   # Blue
            (155, 89, 182),   # Purple  
            (52, 152, 219),   # Light blue
            (46, 204, 113),   # Green
            (241, 196, 15),   # Yellow
            (230, 126, 34),   # Orange
        ]
    
    def create_quote_image(self, text: str, hashtags: list) -> io.BytesIO:
        """Create a simple quote-style image"""
        import random
        
        # Create image
        img = Image.new('RGB', self.image_size, random.choice(self.background_colors))
        draw = ImageDraw.Draw(img)
        
        # Try to use a nice font, fall back to default
        try:
            # You can download fonts and put them in your project directory
            font_large = ImageFont.truetype("arial.ttf", 48)
            font_small = ImageFont.truetype("arial.ttf", 24)
        except:
            try:
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
            except:
                font_large = ImageFont.load_default()
                font_small = font_large
        
        # Text wrapping
        max_width = self.image_size[0] - 100  # 50px margin on each side
        wrapped_text = self._wrap_text(text, font_large, max_width)
        
        # Calculate text position (centered)
        text_height = len(wrapped_text) * 60  # Approximate line height
        start_y = (self.image_size[1] - text_height) // 2
        
        # Draw main text
        for i, line in enumerate(wrapped_text):
            text_bbox = draw.textbbox((0, 0), line, font=font_large)
            text_width = text_bbox[2] - text_bbox[0]
            x = (self.image_size[0] - text_width) // 2
            y = start_y + (i * 60)
            
            # Add text shadow
            draw.text((x + 2, y + 2), line, font=font_large, fill=(0, 0, 0, 128))
            # Main text
            draw.text((x, y), line, font=font_large, fill=(255, 255, 255))
        
        # Add hashtags at bottom
        hashtag_text = ' '.join(hashtags[:5])  # First 5 hashtags
        hashtag_bbox = draw.textbbox((0, 0), hashtag_text, font=font_small)
        hashtag_width = hashtag_bbox[2] - hashtag_bbox[0]
        hashtag_x = (self.image_size[0] - hashtag_width) // 2
        hashtag_y = self.image_size[1] - 80
        
        draw.text((hashtag_x, hashtag_y), hashtag_text, font=font_small, fill=(255, 255, 255, 200))
        
        # Save to BytesIO
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='JPEG', quality=95)
        img_buffer.seek(0)
        
        return img_buffer
    
    def _wrap_text(self, text: str, font, max_width: int) -> list:
        """Wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            # Create a temporary draw object to measure text
            temp_img = Image.new('RGB', (1, 1))
            temp_draw = ImageDraw.Draw(temp_img)
            bbox = temp_draw.textbbox((0, 0), test_line, font=font)
            text_width = bbox[2] - bbox[0]
            
            if text_width <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    lines.append(word)  # Word too long, add anyway
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines

async def test_image_content():
    """Test content generation with image"""
    load_dotenv()
    
    print("🎨 Testing Image Content Generation...")
    
    # Generate content
    api_key = os.getenv('OPENAI_API_KEY')
    generator = ContentGeneratorAgent(api_key)
    content = await generator.execute({})
    
    print(f"📝 Generated: {content.text}")
    print(f"📱 Hashtags: {' '.join(content.hashtags)}")
    
    # Create image
    image_agent = ImageContentAgent()
    image_buffer = image_agent.create_quote_image(content.text, content.hashtags)
    
    # Save test image
    with open("test_quote.jpg", "wb") as f:
        f.write(image_buffer.read())
    
    print("✅ Image created: test_quote.jpg")
    print("🚀 Now you can use this image with Instagram posting!")

if __name__ == "__main__":
    asyncio.run(test_image_content())