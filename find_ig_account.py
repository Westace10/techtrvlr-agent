#!/usr/bin/env python3
"""
Quick script to find your Instagram Business Account ID
"""

import asyncio
import aiohttp
import os
from dotenv import load_dotenv

async def find_instagram_accounts():
    """Find all Instagram Business accounts linked to your token"""
    load_dotenv()
    access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN')
    
    if not access_token:
        print("❌ INSTAGRAM_ACCESS_TOKEN not found in .env file")
        return
    
    print("🔍 Searching for Instagram Business Accounts...")
    print("-" * 50)
    
    async with aiohttp.ClientSession() as session:
        try:
            # Get user's Facebook pages
            url = "https://graph.facebook.com/v19.0/me/accounts"
            params = {
                'access_token': access_token,
                'fields': 'id,name,access_token'
            }
            
            async with session.get(url, params=params) as response:
                if response.status != 200:
                    error = await response.text()
                    print(f"❌ Failed to get Facebook pages: {error}")
                    return
                
                data = await response.json()
                pages = data.get('data', [])
                
                if not pages:
                    print("❌ No Facebook pages found")
                    print("You need to create a Facebook page first")
                    return
                
                instagram_accounts = []
                
                for page in pages:
                    page_id = page['id']
                    page_name = page['name']
                    page_token = page['access_token']
                    
                    print(f"\n📄 Checking page: {page_name}")
                    
                    # Check for Instagram account
                    ig_url = f"https://graph.facebook.com/v19.0/{page_id}"
                    ig_params = {
                        'access_token': page_token,
                        'fields': 'instagram_business_account'
                    }
                    
                    async with session.get(ig_url, params=ig_params) as ig_response:
                        if ig_response.status == 200:
                            ig_data = await ig_response.json()
                            instagram_account = ig_data.get('instagram_business_account')
                            
                            if instagram_account:
                                instagram_id = instagram_account['id']
                                
                                # Get Instagram details
                                detail_url = f"https://graph.facebook.com/v19.0/{instagram_id}"
                                detail_params = {
                                    'access_token': page_token,
                                    'fields': 'id,username,name'
                                }
                                
                                async with session.get(detail_url, params=detail_params) as detail_response:
                                    if detail_response.status == 200:
                                        detail_data = await detail_response.json()
                                        username = detail_data.get('username', 'Unknown')
                                        name = detail_data.get('name', 'Unknown')
                                        
                                        print(f"   ✅ Instagram Account Found!")
                                        print(f"   📱 Username: @{username}")
                                        print(f"   📝 Name: {name}")
                                        print(f"   🆔 ID: {instagram_id}")
                                        
                                        instagram_accounts.append({
                                            'id': instagram_id,
                                            'username': username,
                                            'page_name': page_name,
                                            'name': name
                                        })
                                    else:
                                        error = await detail_response.text()
                                        print(f"   ❌ Could not get Instagram details: {error}")
                            else:
                                print(f"   ❌ No Instagram account linked to this page")
                        else:
                            error = await ig_response.text()
                            print(f"   ❌ Error checking page: {error}")
                
                # Summary
                print("\n" + "=" * 50)
                if instagram_accounts:
                    print("🎯 FOUND INSTAGRAM ACCOUNTS:")
                    print("-" * 30)
                    for account in instagram_accounts:
                        print(f"Account: @{account['username']}")
                        print(f"Page: {account['page_name']}")
                        print(f"Name: {account['name']}")
                        print(f"ID: {account['id']}")
                        print()
                        print(f"Add this to your .env file:")
                        print(f"INSTAGRAM_ACCOUNT_ID={account['id']}")
                        print("-" * 30)
                else:
                    print("❌ NO INSTAGRAM BUSINESS ACCOUNTS FOUND")
                    print("\nTo fix this:")
                    print("1. Make sure your Instagram is a Business account")
                    print("2. Link it to your Facebook page at business.facebook.com")
                    print("3. Ensure your access token has the right permissions")
                    
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(find_instagram_accounts())