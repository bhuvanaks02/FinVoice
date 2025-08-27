#!/usr/bin/env python3
"""
Simple Intelligent Agent - Minimal implementation that just works
No dependencies on complex initialization, just pure OpenAI function calling
"""

import os
import json
import uuid
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from openai import OpenAI

logger = logging.getLogger(__name__)

class SimpleIntelligentAgent:
    """Minimal intelligent agent using OpenAI function calling"""
    
    def __init__(self, openai_key: str, postgres_url: str):
        self.openai_client = OpenAI(api_key=openai_key)
        self.postgres_url = postgres_url
    
    async def process_message(self, user_id: str, message: str) -> Dict[str, Any]:
        """Process a single message with OpenAI function calling"""
        try:
            # Get user context
            user_groups = await self._get_user_groups(user_id)
            group_names = [g['name'] for g in user_groups] if user_groups else []
            
            # Create system message
            system_message = f"""You are an intelligent financial assistant for FinVoice.

USER'S GROUPS: {', '.join(group_names) if group_names else 'No groups yet'}

INSTRUCTIONS:
- For "add [username] my friend to group" → use add_friend_to_group
- For "add [amount] expense" → use add_personal_expense  
- For "add [amount] to group" → use add_group_expense
- For "create group [name]" → use create_expense_group
- Usernames like "kat25", "john123" are FRIENDS, not expenses!
- Always ask for missing required information

Be helpful and conversational."""

            # Define functions
            functions = [
                {
                    "name": "add_friend_to_group",
                    "description": "Add a friend to an existing group",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "friend_identifier": {"type": "string", "description": "Friend's username"},
                            "group_name": {"type": "string", "description": "Name of the group"}
                        },
                        "required": ["friend_identifier", "group_name"]
                    }
                },
                {
                    "name": "add_personal_expense", 
                    "description": "Add a personal expense",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "amount": {"type": "number"},
                            "description": {"type": "string"},
                            "category": {"type": "string", "enum": ["Food", "Travel", "Shopping", "Entertainment", "Bills", "Other"]}
                        },
                        "required": ["amount", "description", "category"]
                    }
                },
                {
                    "name": "add_group_expense",
                    "description": "Add expense to group and split it",
                    "parameters": {
                        "type": "object", 
                        "properties": {
                            "amount": {"type": "number"},
                            "description": {"type": "string"},
                            "category": {"type": "string", "enum": ["Food", "Travel", "Shopping", "Entertainment", "Bills", "Other"]},
                            "group_name": {"type": "string"}
                        },
                        "required": ["amount", "description", "category", "group_name"]
                    }
                },
                {
                    "name": "create_expense_group",
                    "description": "Create a new expense group",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "group_name": {"type": "string"}
                        },
                        "required": ["group_name"]
                    }
                }
            ]
            
            # Make API call
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": message}
                ],
                functions=functions,
                function_call="auto",
                temperature=0.1,
                max_tokens=500
            )
            
            response_message = response.choices[0].message
            
            # Handle function call
            if response_message.function_call:
                function_name = response_message.function_call.name
                function_args = json.loads(response_message.function_call.arguments)
                
                logger.info(f"🎯 Function called: {function_name}({function_args})")
                
                # Execute function
                if function_name == "add_friend_to_group":
                    result = await self._add_friend_to_group(user_id, **function_args)
                elif function_name == "add_personal_expense":
                    result = await self._add_personal_expense(user_id, **function_args) 
                elif function_name == "add_group_expense":
                    result = await self._add_group_expense(user_id, **function_args)
                elif function_name == "create_expense_group":
                    result = await self._create_group(user_id, **function_args)
                else:
                    result = {"success": False, "error": f"Unknown function: {function_name}"}
                
                # Generate final response
                if result.get('success'):
                    final_response = result.get('message', f"Successfully executed {function_name}")
                    intent = function_name
                    suggestions = ['Add another expense', 'Create a group', 'Add friends', 'Check balance']
                else:
                    final_response = f"Error: {result.get('error', 'Unknown error')}"
                    intent = 'error'
                    suggestions = ['Try again', 'Rephrase request']
                    
                return {
                    'success': result.get('success', False),
                    'response': final_response,
                    'intent': intent,
                    'entities': function_args,
                    'actions': [f"{function_name}_executed"],
                    'suggestions': suggestions,
                    'function_called': function_name,
                    'function_result': result
                }
            
            else:
                # Regular conversation
                return {
                    'success': True,
                    'response': response_message.content,
                    'intent': 'general_chat',
                    'entities': {},
                    'actions': ['ai_response'],
                    'suggestions': ['Add expense', 'Create group', 'Add friend', 'Check balance']
                }
                
        except Exception as e:
            logger.error(f"Simple intelligent agent error: {e}")
            return {
                'success': False,
                'response': "I encountered an error. Please try again.",
                'intent': 'error',
                'entities': {},
                'actions': ['error'],
                'suggestions': ['Try again', 'Rephrase request'],
                'error': str(e)
            }
    
    async def _get_user_groups(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's groups"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                SELECT g.id, g.name FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id  
                WHERE gm.user_id = %s AND g.active = TRUE
                ORDER BY g.created_at DESC
            """, (user_id,))
            
            result = [dict(row) for row in cursor.fetchall()]
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Get user groups failed: {e}")
            return []
    
    async def _add_friend_to_group(self, user_id: str, friend_identifier: str, group_name: str) -> Dict[str, Any]:
        """Add friend to group"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find friend
            cursor.execute("SELECT id FROM users WHERE username = %s", (friend_identifier,))
            friend = cursor.fetchone()
            if not friend:
                return {"success": False, "error": f"User '{friend_identifier}' not found"}
            
            # Find group
            cursor.execute("""
                SELECT g.id FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE g.name ILIKE %s AND gm.user_id = %s AND gm.role = 'admin'
            """, (f"%{group_name}%", user_id))
            
            group = cursor.fetchone()
            if not group:
                return {"success": False, "error": f"Group '{group_name}' not found or no admin access"}
            
            # Add friend
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, 'member', %s)
                ON CONFLICT (group_id, user_id) DO NOTHING
            """, (group['id'], friend['id'], datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "message": f"✅ Added {friend_identifier} to '{group_name}' successfully!"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _add_personal_expense(self, user_id: str, amount: float, description: str, category: str) -> Dict[str, Any]:
        """Add personal expense"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                INSERT INTO expenses (user_id, title, description, amount, category, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, description, description, amount, category, datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "message": f"✅ Added personal expense: ₹{amount} for {description} ({category})"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _add_group_expense(self, user_id: str, amount: float, description: str, category: str, group_name: str) -> Dict[str, Any]:
        """Add group expense"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find group
            cursor.execute("""
                SELECT g.id FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE g.name ILIKE %s AND gm.user_id = %s
            """, (f"%{group_name}%", user_id))
            
            group = cursor.fetchone()
            if not group:
                return {"success": False, "error": f"Group '{group_name}' not found"}
            
            # Add group expense
            cursor.execute("""
                INSERT INTO group_expenses (group_id, created_by, title, description, amount, category, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (group['id'], user_id, description, description, amount, category, datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "message": f"✅ Added ₹{amount} expense to '{group_name}' group ({category})"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _create_group(self, user_id: str, group_name: str) -> Dict[str, Any]:
        """Create group"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Create group
            cursor.execute("""
                INSERT INTO expense_groups (name, creator_id, created_at)
                VALUES (%s, %s, %s) RETURNING id
            """, (group_name, user_id, datetime.now()))
            
            group_id = cursor.fetchone()['id']
            
            # Add creator as admin
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, 'admin', %s)
            """, (group_id, user_id, datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "message": f"✅ Created group '{group_name}' successfully!"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}