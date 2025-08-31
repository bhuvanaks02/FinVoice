#!/usr/bin/env python3
"""
Minimal Flask server for testing the balance calculation endpoint
"""
import os
import json
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def _calculate_group_balance_for_user(user_id: str, group_id: str, cursor):
    """Calculate user's balance and total expenses in a specific group"""
    try:
        # Get all approved expenses for this group from group_expenses table
        cursor.execute("""
            SELECT ge.amount, ge.split_data, ge.created_by as payer_id
            FROM group_expenses ge
            WHERE ge.group_id = %s AND ge.approval_status = 'approved'
        """, (group_id,))
        
        expense_data = cursor.fetchall()
        
        total_expenses = 0.0
        balance = 0.0
        
        for expense in expense_data:
            if not expense['amount'] or not expense['split_data']:
                continue
                
            amount = float(expense['amount'])
            payer_id = expense['payer_id']
            total_expenses += amount
            
            try:
                split_data = json.loads(expense['split_data']) if isinstance(expense['split_data'], str) else expense['split_data']
            except (json.JSONDecodeError, TypeError):
                continue
            
            # Handle both old format (user_id: amount) and new format (splits array)
            user_share = 0
            others_total = 0
            
            if isinstance(split_data, dict):
                if 'splits' in split_data:
                    # New format: {"splits": [{"user_id": "...", "amount": 123}]}
                    splits = split_data.get('splits', [])
                    for split in splits:
                        if split.get('user_id') == user_id:
                            user_share = float(split.get('amount', 0))
                        elif split.get('status', 'pending') != 'settled':
                            others_total += float(split.get('amount', 0))
                else:
                    # Old format: {"user_id_1": amount, "user_id_2": amount}
                    user_share = float(split_data.get(user_id, 0))
                    others_total = sum(float(share) for uid, share in split_data.items() if uid != user_id)
            
            if payer_id == user_id:
                # User paid - they are owed what others should pay (minus settled amounts)
                balance += others_total
            else:
                # Someone else paid, user owes their share (unless settled)
                balance -= user_share
        
        # Adjust balance based on settlements
        # Get all completed settlements for this group where user is involved
        cursor.execute("""
            SELECT ss.payer_id, ss.receiver_id, ss.amount
            FROM simple_settlements ss
            WHERE ss.group_id = %s AND ss.status = 'completed'
            AND (ss.payer_id = %s OR ss.receiver_id = %s)
        """, (group_id, user_id, user_id))
        
        settlement_data = cursor.fetchall()
        
        for settlement in settlement_data:
            payer_id = settlement['payer_id']
            receiver_id = settlement['receiver_id']
            amount = float(settlement['amount'])
            
            if payer_id == user_id:
                # User paid someone - reduces what they're owed (or increases what they owe)
                balance -= amount
            elif receiver_id == user_id:
                # User received payment - increases what they're owed (or reduces what they owe)
                balance += amount
        
        return balance, total_expenses
        
    except Exception as e:
        print(f"Error calculating group balance: {e}")
        return 0.0, 0.0

@app.route('/api/groups/<group_id>/balances', methods=['GET'])
def get_group_member_balances(group_id):
    """Get individual balances for each member in a group"""
    try:
        # Mock authentication - in real app this would check token
        # For testing, we'll use a hardcoded user_id or get it from query params
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id required for testing'}), 400
        
        # Database connection
        # Parse DATABASE_URL
        import urllib.parse
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            url = urllib.parse.urlparse(database_url)
            conn = psycopg2.connect(
                host=url.hostname,
                port=url.port,
                database=url.path[1:],  # Remove leading slash
                user=url.username,
                password=url.password,
                sslmode='require',
                cursor_factory=RealDictCursor
            )
        else:
            # Fallback to individual env vars
            conn = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'finvoice'),
                user=os.getenv('DB_USER', 'postgres'),
                password=os.getenv('DB_PASSWORD', ''),
                cursor_factory=RealDictCursor
            )
        cursor = conn.cursor()
        
        # Check if user is member of this group
        cursor.execute("""
            SELECT 1 FROM group_members gm 
            WHERE gm.group_id = %s AND gm.user_id = %s
        """, (group_id, user_id))
        
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'Access denied - not a group member'}), 403
        
        # Calculate balances for each member in the group
        cursor.execute("""
            SELECT gm.user_id, u.username, u.full_name
            FROM group_members gm
            LEFT JOIN users u ON gm.user_id::uuid = u.id
            WHERE gm.group_id = %s
        """, (group_id,))
        
        members = cursor.fetchall()
        member_balances = []
        logger.info(f"Calculating balances for group {group_id} with {len(members)} members")
        
        # NEW APPROACH: Use the working group balance calculation and break it down per member
        logger.info(f"=== SIMPLE MEMBER BALANCE CALCULATION for group {group_id} ===")
        
        # First, get the total group balance for current user (this works correctly)
        total_group_balance, _ = _calculate_group_balance_for_user(user_id, group_id, cursor)
        logger.info(f"Total group balance for current user: {total_group_balance}")
        
        # Get all other members (excluding current user)
        other_members = [m for m in members if m['user_id'] != user_id]
        
        if len(other_members) == 0:
            logger.info("No other members in group")
            # Return empty list for no other members
            pass
        elif len(other_members) == 1:
            # Simple case: only 2 people in group, entire balance is with the other person
            member = other_members[0]
            member_balances.append({
                'user_id': member['user_id'],
                'username': member['username'] or 'Unknown',
                'full_name': member['full_name'] or member['username'] or 'Unknown',
                'amount': round(total_group_balance, 2)  # Entire group balance
            })
            logger.info(f"Two-person group: {member['username']} balance = {total_group_balance}")
        else:
            # Multi-person group: Calculate bilateral balances using proven balance logic
            logger.info(f"Multi-person group with {len(other_members)} other members")
            
            for member in other_members:
                member_id = member['user_id']
                member_name = member['username'] or 'Unknown'
                logger.info(f"Calculating bilateral balance with {member_name}")
                
                # Calculate bilateral balance: what does this member owe current user (or vice versa)
                # We'll examine all expenses where BOTH current user and this member are involved
                
                cursor.execute("""
                    SELECT amount, split_data, created_by, description
                    FROM group_expenses  
                    WHERE group_id = %s 
                    AND approval_status = 'approved'
                """, (group_id,))
                
                all_expenses = cursor.fetchall()
                bilateral_balance = 0.0
                
                for expense in all_expenses:
                    try:
                        split_data = expense['split_data']
                        if isinstance(split_data, str):
                            split_data = json.loads(split_data)
                        
                        created_by = expense['created_by']
                        description = expense.get('description', 'Expense')
                        
                        # Handle both old format (user_id: amount) and new format (splits array)
                        user_owes = 0.0
                        member_owes = 0.0
                        user_status = 'pending'
                        member_status = 'pending'
                        
                        if 'splits' in split_data:
                            # New format: {"splits": [{"user_id": "...", "amount": 123}]}
                            splits = split_data.get('splits', [])
                            for split in splits:
                                if split.get('user_id') == user_id:
                                    user_owes = float(split.get('amount', 0))
                                    user_status = split.get('status', 'pending')
                                elif split.get('user_id') == member_id:
                                    member_owes = float(split.get('amount', 0))
                                    member_status = split.get('status', 'pending')
                        else:
                            # Old format: {"user_id_1": amount, "user_id_2": amount}
                            user_owes = float(split_data.get(user_id, 0))
                            member_owes = float(split_data.get(member_id, 0))
                            # In old format, we assume status is 'pending' (no settlement info)
                        
                        # Skip if neither user is involved in this expense
                        if user_owes == 0 and member_owes == 0:
                            continue
                        
                        # Calculate the bilateral effect
                        if created_by == user_id:
                            # Current user paid - member owes current user (if not settled)
                            if member_status != 'settled':
                                bilateral_balance += member_owes
                                logger.info(f"  {description}: User paid {expense['amount']}, member owes {member_owes}")
                        elif created_by == member_id:
                            # Member paid - current user owes member (if not settled)
                            if user_status != 'settled':
                                bilateral_balance -= user_owes
                                logger.info(f"  {description}: Member paid {expense['amount']}, user owes {user_owes}")
                        else:
                            # Third party paid - check if there's an imbalance between user and member
                            if user_status != 'settled' and member_status != 'settled':
                                # Both owe third party, but if amounts differ, there's a net effect between them
                                # This is a complex case - for now, we'll ignore third party differences
                                # and focus on direct payments between the two users
                                pass
                        
                    except Exception as e:
                        logger.warning(f"Error processing expense for bilateral calculation: {e}")
                        continue
                
                # Also check for any direct settlements between these two users
                cursor.execute("""
                    SELECT payer_id, receiver_id, amount
                    FROM simple_settlements 
                    WHERE group_id = %s AND status = 'completed'
                    AND ((payer_id = %s AND receiver_id = %s) OR (payer_id = %s AND receiver_id = %s))
                """, (group_id, user_id, member_id, member_id, user_id))
                
                settlements = cursor.fetchall()
                for settlement in settlements:
                    amount = float(settlement['amount'])
                    if settlement['payer_id'] == user_id:
                        # Current user paid member - reduces what member owes
                        bilateral_balance -= amount
                    else:
                        # Member paid current user - increases what member owes (or reduces debt)
                        bilateral_balance += amount
                
                logger.info(f"Final bilateral balance for {member_name}: {bilateral_balance}")
                
                member_balances.append({
                    'user_id': member_id,
                    'username': member['username'] or 'Unknown',
                    'full_name': member['full_name'] or member['username'] or 'Unknown',
                    'amount': round(bilateral_balance, 2)
                })
        
        cursor.close()
        conn.close()
        
        logger.info(f"Returning {len(member_balances)} member balances for group {group_id}")
        
        return jsonify({
            'success': True,
            'balances': member_balances
        })
        
    except Exception as e:
        logger.error(f"Get group member balances error: {e}")
        return jsonify({'error': 'Failed to get member balances'}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    print("Starting test balance server on port 5001...")
    app.run(debug=True, host='0.0.0.0', port=5001)