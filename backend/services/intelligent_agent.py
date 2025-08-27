#!/usr/bin/env python3
"""
Intelligent Agent using OpenAI Function Calling
Completely replaces the broken pattern-based approach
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

class IntelligentFinanceAgent:
    """OpenAI-powered intelligent agent with perfect conversation understanding"""
    
    def __init__(self, openai_key: str, postgres_url: str):
        self.openai_client = OpenAI(api_key=openai_key)
        self.postgres_url = postgres_url
        self.conversation_history = {}  # user_id -> conversation history
        
        # Define available functions for OpenAI
        self.available_functions = [
            {
                "name": "add_personal_expense",
                "description": "Add a personal expense (not shared with anyone)",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "amount": {"type": "number", "description": "The expense amount"},
                        "description": {"type": "string", "description": "What the expense was for"},
                        "category": {"type": "string", "enum": ["Food", "Travel", "Shopping", "Entertainment", "Bills", "Medical", "Education", "Other"], "description": "Expense category"}
                    },
                    "required": ["amount", "description", "category"]
                }
            },
            {
                "name": "add_group_expense",
                "description": "Add an expense to a group and split it among group members",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "amount": {"type": "number", "description": "The expense amount"},
                        "description": {"type": "string", "description": "What the expense was for"},
                        "category": {"type": "string", "enum": ["Food", "Travel", "Shopping", "Entertainment", "Bills", "Medical", "Education", "Other"], "description": "Expense category"},
                        "group_name": {"type": "string", "description": "Name of the group to add expense to"},
                        "split_type": {"type": "string", "enum": ["equal", "unequal"], "default": "equal", "description": "How to split the expense"}
                    },
                    "required": ["amount", "description", "category", "group_name"]
                }
            },
            {
                "name": "create_expense_group",
                "description": "Create a new expense sharing group",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "group_name": {"type": "string", "description": "Name for the new group"},
                        "description": {"type": "string", "description": "Optional description for the group"}
                    },
                    "required": ["group_name"]
                }
            },
            {
                "name": "add_friend_to_group",
                "description": "Add a friend to an existing group",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "friend_identifier": {"type": "string", "description": "Friend's username or email"},
                        "group_name": {"type": "string", "description": "Name of the group to add friend to"}
                    },
                    "required": ["friend_identifier", "group_name"]
                }
            },
            {
                "name": "get_user_groups",
                "description": "Get list of user's groups",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            },
            {
                "name": "get_balance_summary",
                "description": "Get user's financial balance and settlement information",
                "parameters": {
                    "type": "object", 
                    "properties": {},
                    "required": []
                }
            }
        ]
    
    async def process_conversation(self, user_id: str, message: str) -> Dict[str, Any]:
        """Process conversation using OpenAI function calling"""
        try:
            # Get conversation history
            history = self.conversation_history.get(user_id, [])
            
            # Add user message to history
            history.append({"role": "user", "content": message})
            
            # Get user context (groups, recent expenses, etc.)
            user_context = await self._get_user_context(user_id)
            
            # Create system message with context
            system_message = f"""You are an intelligent financial assistant for FinVoice, a comprehensive expense management app.

USER CONTEXT:
- User Groups: {', '.join([g['name'] for g in user_context['groups']]) if user_context['groups'] else 'No groups yet'}
- Recent Activity: {user_context.get('recent_activity', 'No recent activity')}

IMPORTANT INSTRUCTIONS:
1. For expenses, ALWAYS ask for missing information (amount, description, category) before calling functions
2. For group operations, use existing group names from user context when possible
3. If user mentions adding friends like "add kat25" or "add john123", they want to add a FRIEND to a group, NOT an expense
4. Usernames often contain numbers (kat25, john123) - these are NOT currency amounts
5. Maintain conversation context - remember what was discussed previously
6. Be conversational and helpful, ask clarifying questions when needed

EXAMPLES:
- "add kat25 my friend to the group" → call add_friend_to_group
- "add 200 rupees for travel" → call add_personal_expense or add_group_expense (ask which)
- "put it under travel and in the group guns, split equally" → call add_group_expense with travel category and guns group

Use the available functions to help the user manage their expenses effectively."""

            # Make API call with function calling
            messages = [{"role": "system", "content": system_message}] + history[-10:]  # Keep last 10 messages
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                functions=self.available_functions,
                function_call="auto",
                temperature=0.1
            )
            
            response_message = response.choices[0].message
            
            # Handle function calls
            if response_message.function_call:
                function_name = response_message.function_call.name
                function_args = json.loads(response_message.function_call.arguments)
                
                # Execute the function
                function_result = await self._execute_function(user_id, function_name, function_args)
                
                # Add function call to history
                history.append({
                    "role": "assistant",
                    "content": None,
                    "function_call": {
                        "name": function_name,
                        "arguments": response_message.function_call.arguments
                    }
                })
                
                # Add function result to history
                history.append({
                    "role": "function",
                    "name": function_name,
                    "content": json.dumps(function_result)
                })
                
                # Get final response from AI
                final_response = self.openai_client.chat.completions.create(
                    model="gpt-4", 
                    messages=messages + [
                        history[-2],  # Function call
                        history[-1]   # Function result
                    ],
                    temperature=0.1
                )
                
                final_message = final_response.choices[0].message.content
                history.append({"role": "assistant", "content": final_message})
                
                # Update conversation history
                self.conversation_history[user_id] = history[-20:]  # Keep last 20 messages
                
                return {
                    'success': True,
                    'response': final_message,
                    'function_called': function_name,
                    'function_args': function_args,
                    'function_result': function_result,
                    'intent': function_name,
                    'entities': function_args,
                    'actions': [f"{function_name}_executed"],
                    'suggestions': self._generate_suggestions(function_name, function_result)
                }
            
            else:
                # Regular conversation response
                regular_response = response_message.content
                history.append({"role": "assistant", "content": regular_response})
                self.conversation_history[user_id] = history[-20:]
                
                return {
                    'success': True,
                    'response': regular_response,
                    'intent': 'general_chat',
                    'entities': {},
                    'actions': ['ai_response_generated'],
                    'suggestions': ['Add an expense', 'Create a group', 'Check my balance', 'Add friends to group']
                }
                
        except Exception as e:
            logger.error(f"Intelligent agent processing failed: {e}")
            return {
                'success': False,
                'response': "I encountered an error. Please try again or rephrase your request.",
                'error': str(e),
                'intent': 'error',
                'entities': {},
                'actions': ['error_occurred'],
                'suggestions': ['Try again', 'Rephrase your request']
            }
    
    async def _get_user_context(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive user context"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get user's groups
            cursor.execute("""
                SELECT g.id, g.name, g.description, gm.role,
                       COUNT(gm2.user_id) as member_count
                FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                LEFT JOIN group_members gm2 ON g.id = gm2.group_id
                WHERE gm.user_id = %s AND g.active = TRUE
                GROUP BY g.id, g.name, g.description, gm.role
                ORDER BY g.created_at DESC
            """, (user_id,))
            
            groups = [dict(row) for row in cursor.fetchall()]
            
            # Get recent expenses
            cursor.execute("""
                SELECT title, amount, category, created_at
                FROM expenses 
                WHERE user_id = %s 
                ORDER BY created_at DESC 
                LIMIT 5
            """, (user_id,))
            
            recent_expenses = [dict(row) for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                'groups': groups,
                'recent_expenses': recent_expenses,
                'recent_activity': f"Last {len(recent_expenses)} expenses" if recent_expenses else "No recent expenses"
            }
            
        except Exception as e:
            logger.error(f"Failed to get user context: {e}")
            return {'groups': [], 'recent_expenses': [], 'recent_activity': 'No recent activity'}
    
    async def _execute_function(self, user_id: str, function_name: str, function_args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the called function"""
        try:
            if function_name == "add_personal_expense":
                return await self._add_personal_expense(user_id, **function_args)
            elif function_name == "add_group_expense": 
                return await self._add_group_expense(user_id, **function_args)
            elif function_name == "create_expense_group":
                return await self._create_expense_group(user_id, **function_args)
            elif function_name == "add_friend_to_group":
                return await self._add_friend_to_group(user_id, **function_args)
            elif function_name == "get_user_groups":
                return await self._get_user_groups(user_id)
            elif function_name == "get_balance_summary":
                return await self._get_balance_summary(user_id)
            else:
                return {"success": False, "error": f"Unknown function: {function_name}"}
                
        except Exception as e:
            logger.error(f"Function execution failed: {function_name}: {e}")
            return {"success": False, "error": str(e)}
    
    async def _add_personal_expense(self, user_id: str, amount: float, description: str, category: str) -> Dict[str, Any]:
        """Add personal expense"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute("""
                INSERT INTO expenses (user_id, title, description, amount, category, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id, title, amount, category, created_at
            """, (user_id, description, description, amount, category, datetime.now()))
            
            result = cursor.fetchone()
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "expense_id": result['id'],
                "amount": result['amount'],
                "description": description,
                "category": category,
                "message": f"Added personal expense of ₹{amount} for {description} under {category}"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _add_group_expense(self, user_id: str, amount: float, description: str, category: str, group_name: str, split_type: str = "equal") -> Dict[str, Any]:
        """Add group expense and split it"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find group
            cursor.execute("""
                SELECT g.id, g.name FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE g.name ILIKE %s AND gm.user_id = %s AND g.active = TRUE
            """, (f"%{group_name}%", user_id))
            
            group = cursor.fetchone()
            if not group:
                return {"success": False, "error": f"Group '{group_name}' not found or you're not a member"}
            
            # Create group expense with pending approval status
            cursor.execute("""
                INSERT INTO group_expenses (group_id, created_by, title, description, amount, category, approval_status, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (group['id'], user_id, description, description, amount, category, 'pending', 'pending_approval', datetime.now()))
            
            expense_id = cursor.fetchone()['id']
            
            # Get ALL group members for split calculation
            cursor.execute("""
                SELECT user_id FROM group_members 
                WHERE group_id = %s AND (status IS NULL OR status != 'inactive')
            """, (group['id'],))
            
            all_members = cursor.fetchall()
            member_count = len(all_members)
            per_person = amount / member_count
            
            # Create split_data JSON
            split_data = {str(member['user_id']): per_person for member in all_members}
            
            # Update the expense with split_data
            cursor.execute("""
                UPDATE group_expenses 
                SET split_data = %s
                WHERE id = %s
            """, (json.dumps(split_data), expense_id))
            
            # Get other group members (excluding the creator) for sending requests
            other_members = [member for member in all_members if member['user_id'] != user_id]
            
            # Create expense requests for other members
            requests_sent = 0
            for member in other_members:
                cursor.execute("""
                    INSERT INTO expense_requests (expense_id, from_user_id, to_user_id, group_id, amount, status, request_type, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (expense_id, user_id, member['user_id'], group['id'], per_person, 'pending', 'expense_approval', datetime.now()))
                requests_sent += 1
            
            conn.commit()
            conn.close()
            
            if requests_sent > 0:
                return {
                    "success": True,
                    "expense_id": expense_id,
                    "group_name": group['name'],
                    "amount": amount,
                    "description": description, 
                    "category": category,
                    "per_person": per_person,
                    "member_count": member_count,
                    "requests_sent": requests_sent,
                    "message": f"Created expense request for ₹{amount} ({description}) in '{group['name']}' group. Sent requests to {requests_sent} member(s). Each person will pay ₹{per_person:.2f} when approved. The expense will appear in the group once all members approve."
                }
            else:
                # Single-member group - no approval needed
                return {
                    "success": True,
                    "expense_id": expense_id,
                    "group_name": group['name'],
                    "amount": amount,
                    "description": description, 
                    "category": category,
                    "per_person": per_person,
                    "member_count": member_count,
                    "requests_sent": requests_sent,
                    "message": f"Added ₹{amount} expense to '{group['name']}' group (solo group). The expense is now active."
                }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _create_expense_group(self, user_id: str, group_name: str, description: str = None) -> Dict[str, Any]:
        """Create new expense group"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Create group
            cursor.execute("""
                INSERT INTO expense_groups (name, description, creator_id, created_at)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name
            """, (group_name, description or f"Expense group created by user", user_id, datetime.now()))
            
            group = cursor.fetchone()
            
            # Add creator as admin
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, %s, %s)
            """, (group['id'], user_id, 'admin', datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "group_id": group['id'],
                "group_name": group['name'],
                "message": f"Created group '{group['name']}' successfully! You can now add friends and expenses."
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _add_friend_to_group(self, user_id: str, friend_identifier: str, group_name: str) -> Dict[str, Any]:
        """Add friend to group"""
        try:
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Find friend
            cursor.execute("""
                SELECT id, username FROM users 
                WHERE username = %s OR email = %s
            """, (friend_identifier, friend_identifier))
            
            friend = cursor.fetchone()
            if not friend:
                return {"success": False, "error": f"User '{friend_identifier}' not found. Make sure they're registered on FinVoice."}
            
            # Find group
            cursor.execute("""
                SELECT g.id, g.name FROM expense_groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE g.name ILIKE %s AND gm.user_id = %s AND gm.role = 'admin' AND g.active = TRUE
            """, (f"%{group_name}%", user_id))
            
            group = cursor.fetchone()
            if not group:
                return {"success": False, "error": f"Group '{group_name}' not found or you don't have admin access"}
            
            # Add friend to group
            cursor.execute("""
                INSERT INTO group_members (group_id, user_id, role, joined_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (group_id, user_id) DO NOTHING
            """, (group['id'], friend['id'], 'member', datetime.now()))
            
            conn.commit()
            conn.close()
            
            return {
                "success": True,
                "friend_username": friend['username'],
                "group_name": group['name'],
                "message": f"Added {friend['username']} to '{group['name']}' group successfully!"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _get_user_groups(self, user_id: str) -> Dict[str, Any]:
        """Get user's groups"""
        context = await self._get_user_context(user_id)
        return {
            "success": True,
            "groups": context['groups'],
            "message": f"You have {len(context['groups'])} groups" if context['groups'] else "You haven't joined any groups yet"
        }
    
    async def _get_balance_summary(self, user_id: str) -> Dict[str, Any]:
        """Get balance summary"""
        # Placeholder - implement actual balance calculation
        return {
            "success": True,
            "message": "Balance calculation feature coming soon!",
            "total_expenses": 0,
            "pending_settlements": 0
        }
    
    def _generate_suggestions(self, function_name: str, function_result: Dict[str, Any]) -> List[str]:
        """Generate contextual suggestions based on the function executed"""
        if function_name == "create_expense_group" and function_result.get('success'):
            return ['Add friends to group', 'Add expense to group', 'Create another group']
        elif function_name == "add_friend_to_group" and function_result.get('success'):
            return ['Add another friend', 'Add expense to group', 'Create new group']
        elif function_name in ["add_personal_expense", "add_group_expense"] and function_result.get('success'):
            return ['Add another expense', 'Check my balance', 'Create settlement']
        else:
            return ['Add an expense', 'Create a group', 'Check my balance', 'Add friends to group']


# Factory function for easy integration
def get_intelligent_agent(openai_key: str, postgres_url: str) -> IntelligentFinanceAgent:
    """Factory function to create intelligent agent"""
    return IntelligentFinanceAgent(openai_key, postgres_url)