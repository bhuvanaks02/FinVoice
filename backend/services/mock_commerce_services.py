#!/usr/bin/env python3
"""
Mock Commerce Services for FinVoice
Comprehensive commerce implementations with detailed data collection
"""

import os
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import random
import psycopg2
from psycopg2.extras import RealDictCursor

from models.personal_expense import PersonalExpense, get_personal_expense_manager

logger = logging.getLogger(__name__)

class MockUberService:
    """Mock Uber service with comprehensive ride booking"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
        self.expense_manager = get_personal_expense_manager(postgres_url)
        self.base_rates = {
            'UberX': {'base': 40, 'per_km': 12, 'per_min': 2},
            'Uber Premier': {'base': 80, 'per_km': 20, 'per_min': 3},
            'UberXL': {'base': 60, 'per_km': 15, 'per_min': 2.5}
        }
    
    def get_ride_options(self, user_id: str, pickup: str, destination: str) -> Dict[str, Any]:
        """Get available ride options with fare estimates"""
        try:
            # Calculate base distance and time
            estimated_km = random.uniform(2, 25)
            estimated_time = max(10, int(estimated_km * 3 + random.uniform(5, 15)))
            
            # Current hour for surge pricing
            current_hour = datetime.now().hour
            surge_multiplier = 1.5 if current_hour in [8, 9, 18, 19, 20] else 1.0
            surge_text = f" (Surge {surge_multiplier}x)" if surge_multiplier > 1 else ""
            
            options = []
            for ride_type, rates in self.base_rates.items():
                base_fare = rates['base'] + (estimated_km * rates['per_km']) + (estimated_time * rates['per_min'])
                base_amount = round(base_fare * surge_multiplier, 2)
                taxes = round(base_amount * 0.18, 2)
                total_amount = base_amount + taxes
                
                options.append({
                    'ride_type': ride_type,
                    'estimated_fare': total_amount,
                    'base_amount': base_amount,
                    'taxes': taxes,
                    'estimated_time': estimated_time + random.randint(-3, 3),
                    'capacity': '4 seats' if 'XL' not in ride_type else '6 seats',
                    'surge_multiplier': surge_multiplier
                })
            
            # Create ride booking session in database
            session_id = str(uuid.uuid4())
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO ride_booking_sessions 
                (id, user_id, pickup_location, destination, platform, estimated_distance, 
                 estimated_time, surge_multiplier, options, status, expires_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                session_id, user_id, pickup, destination, 'uber',
                estimated_km, estimated_time, surge_multiplier,
                json.dumps(options), 'OPTIONS_SHOWN',
                datetime.now() + timedelta(minutes=10)
            ))
            
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'session_id': session_id,
                'pickup': pickup,
                'destination': destination,
                'platform': 'uber',
                'estimated_distance': f"{estimated_km:.1f} km",
                'options': options,
                'surge_active': surge_multiplier > 1,
                'message': f"🚗 **Available Uber Options** {surge_text}\n\n📍 **Route**: {pickup} → {destination}\n📏 **Distance**: {estimated_km:.1f} km\n\n" + 
                          "\n".join([f"**{opt['ride_type']}** - ₹{opt['estimated_fare']:.0f} ({opt['estimated_time']} min, {opt['capacity']})" 
                                    for opt in options]) +
                          f"\n\n💡 *Prices include 18% GST{surge_text}*\n\n**Ready to book? Confirm your choice!**"
            }
            
        except Exception as e:
            logger.error(f"Error getting ride options: {e}")
            return {'success': False, 'error': str(e)}
    
    def book_ride(self, user_id: str, pickup: str, destination: str, 
                  ride_type: str = 'UberX', payment_method: str = 'wallet') -> Dict[str, Any]:
        """Book a ride with comprehensive data collection and database population"""
        try:
            # Calculate fare estimation
            estimated_km = random.uniform(2, 25)
            estimated_time = max(10, int(estimated_km * 3 + random.uniform(5, 15)))
            
            rates = self.base_rates.get(ride_type, self.base_rates['UberX'])
            base_fare = rates['base'] + (estimated_km * rates['per_km']) + (estimated_time * rates['per_min'])
            
            # Add surge if peak hours
            current_hour = datetime.now().hour
            surge_multiplier = 1.5 if current_hour in [8, 9, 18, 19, 20] else 1.0
            
            # Calculate breakdown
            base_amount = round(base_fare * surge_multiplier, 2)
            taxes = round(base_amount * 0.18, 2)
            total_amount = base_amount + taxes
            
            # Generate comprehensive IDs and details
            expense_id = f"uber_{uuid.uuid4().hex[:8]}"
            booking_id = f"UBR{uuid.uuid4().hex[:10].upper()}"
            tracking_id = f"TRK{uuid.uuid4().hex[:8].upper()}"
            
            # Driver details
            driver_details = {
                'driver_name': random.choice(['Raj Kumar', 'Amit Singh', 'Deepak Sharma', 'Vikash Yadav']),
                'driver_phone': f"+91{random.randint(7000000000, 9999999999)}",
                'driver_rating': round(random.uniform(4.2, 4.9), 1),
                'vehicle_number': f"KA{random.randint(10,99)}{random.choice(['A','B','C'])}{random.randint(1000,9999)}",
                'vehicle_model': random.choice(['Swift Dzire', 'Honda City', 'Hyundai Verna', 'Toyota Etios']),
                'vehicle_color': random.choice(['White', 'Silver', 'Black', 'Blue', 'Red'])
            }
            
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            # 1. Create ride booking session with options
            options = [{
                'ride_type': ride_type,
                'estimated_fare': total_amount,
                'base_amount': base_amount,
                'taxes': taxes,
                'estimated_time': estimated_time,
                'capacity': '4 seats' if 'XL' not in ride_type else '6 seats',
                'surge_multiplier': surge_multiplier
            }]
            
            cursor.execute("""
                INSERT INTO ride_booking_sessions 
                (id, user_id, pickup_location, destination, platform, estimated_distance, 
                 estimated_time, surge_multiplier, options, selected_ride_type, selected_fare, 
                 selected_eta, payment_method, status, confirmed_at, booking_id, 
                 expense_id, driver_details)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                str(uuid.uuid4()), user_id, pickup, destination, 'uber',
                estimated_km, estimated_time, surge_multiplier, json.dumps(options),
                ride_type, total_amount, estimated_time, payment_method, 'CONFIRMED',
                datetime.now(), booking_id, expense_id, json.dumps(driver_details)
            ))
            
            # 2. Create ride status tracking
            cursor.execute("""
                INSERT INTO ride_status_tracking 
                (booking_id, user_id, platform, status, driver_name, driver_phone,
                 driver_rating, vehicle_number, vehicle_model, vehicle_color,
                 estimated_arrival_time, tracking_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                booking_id, user_id, 'uber', 'DRIVER_ASSIGNED',
                driver_details['driver_name'], driver_details['driver_phone'],
                driver_details['driver_rating'], driver_details['vehicle_number'],
                driver_details['vehicle_model'], driver_details['vehicle_color'],
                estimated_time, json.dumps({
                    'surge_multiplier': surge_multiplier,
                    'estimated_km': estimated_km,
                    'fare_breakdown': {
                        'base_amount': base_amount,
                        'taxes': taxes,
                        'total': total_amount
                    }
                })
            ))
            
            conn.commit()
            conn.close()
            
            # 3. Create comprehensive personal expense record
            expense = PersonalExpense(
                expense_id=expense_id,
                user_id=user_id,
                commerce_type='ride',
                platform='uber',
                amount=total_amount,
                description=f"Uber {ride_type} ride from {pickup} to {destination}",
                category='Travel',
                status='pending',
                vendor_name='Uber India',
                pickup_location=pickup,
                destination=destination,
                estimated_time=estimated_time,
                order_placed_at=datetime.now(),
                base_amount=base_amount,
                taxes=taxes,
                payment_method=payment_method,
                order_id=booking_id,
                tracking_id=tracking_id,
                metadata={
                    'ride_type': ride_type,
                    'estimated_km': round(estimated_km, 2),
                    'surge_multiplier': surge_multiplier,
                    'driver_details': driver_details,
                    'fare_breakdown': {
                        'base_fare': base_amount,
                        'gst_18_percent': taxes,
                        'surge_applied': surge_multiplier > 1
                    },
                    'trip_details': {
                        'pickup_location': pickup,
                        'destination': destination,
                        'estimated_distance_km': round(estimated_km, 2),
                        'estimated_time_min': estimated_time
                    }
                }
            )
            
            # Save expense to database
            success = self.expense_manager.add_expense(expense)
            
            if success:
                return {
                    'success': True,
                    'booking_id': booking_id,
                    'expense_id': expense_id,
                    'tracking_id': tracking_id,
                    'estimated_fare': total_amount,
                    'estimated_time': estimated_time,
                    'pickup_location': pickup,
                    'destination': destination,
                    'ride_type': ride_type,
                    'driver_details': driver_details,
                    'fare_breakdown': {
                        'base_amount': base_amount,
                        'taxes': taxes,
                        'surge_multiplier': surge_multiplier,
                        'total_amount': total_amount
                    },
                    'message': f"🚗 Uber {ride_type} booked successfully!\n\n**Booking Details:**\n• Booking ID: {booking_id}\n• Fare: ₹{total_amount}\n• ETA: {estimated_time} minutes\n\n**Driver Details:**\n• {driver_details['driver_name']} ({driver_details['driver_rating']}⭐)\n• {driver_details['vehicle_model']} - {driver_details['vehicle_number']}\n• Phone: {driver_details['driver_phone']}\n\n🚗 Your driver is on the way to {pickup}!"
                }
            else:
                return {'success': False, 'error': 'Failed to save expense record'}
                
        except Exception as e:
            logger.error(f"Error booking Uber ride: {e}")
            return {'success': False, 'error': str(e)}

class MockOlaService:
    """Mock Ola service with comprehensive ride booking"""
    
    def __init__(self, postgres_url: str):
        self.expense_manager = get_personal_expense_manager(postgres_url)
        self.base_rates = {
            'Ola Micro': {'base': 30, 'per_km': 10, 'per_min': 1.5},
            'Ola Mini': {'base': 35, 'per_km': 11, 'per_min': 2},
            'Ola Prime': {'base': 70, 'per_km': 18, 'per_min': 3}
        }
    
    def get_ride_options(self, user_id: str, pickup: str, destination: str) -> Dict[str, Any]:
        """Get available Ola ride options with fare estimates"""
        
        estimated_km = random.uniform(1.5, 20)
        estimated_time = max(8, int(estimated_km * 2.8 + random.uniform(3, 12)))
        
        options = []
        for ride_type, rates in self.base_rates.items():
            base_fare = rates['base'] + (estimated_km * rates['per_km']) + (estimated_time * rates['per_min'])
            base_amount = round(base_fare, 2)
            taxes = round(base_amount * 0.18, 2)
            convenience_fee = 5
            total_amount = base_amount + taxes + convenience_fee
            
            options.append({
                'ride_type': ride_type,
                'estimated_fare': total_amount,
                'base_amount': base_amount,
                'taxes': taxes,
                'convenience_fee': convenience_fee,
                'estimated_time': estimated_time + random.randint(-2, 4),
                'capacity': '4 seats' if ride_type != 'Ola Prime' else '4 seats (Premium)',
            })
        
        return {
            'success': True,
            'pickup': pickup,
            'destination': destination,
            'platform': 'ola',
            'estimated_distance': f"{estimated_km:.1f} km",
            'options': options,
            'message': f"🚕 **Available Ola Options**\n\n📍 **Route**: {pickup} → {destination}\n📏 **Distance**: {estimated_km:.1f} km\n\n" +
                      "\n".join([f"**{opt['ride_type']}** - ₹{opt['estimated_fare']:.0f} ({opt['estimated_time']} min, {opt['capacity']})" 
                                for opt in options]) +
                      f"\n\n💡 *Prices include ₹5 convenience fee & 18% GST*\n\n**Select your ride type to proceed!**"
        }
    
    def book_ride(self, user_id: str, pickup: str, destination: str, 
                  ride_type: str = 'Ola Mini', payment_method: str = 'wallet') -> Dict[str, Any]:
        """Book Ola ride with detailed tracking"""
        
        estimated_km = random.uniform(1.5, 20)
        estimated_time = max(8, int(estimated_km * 2.8 + random.uniform(3, 12)))
        
        rates = self.base_rates.get(ride_type, self.base_rates['Ola Mini'])
        base_fare = rates['base'] + (estimated_km * rates['per_km']) + (estimated_time * rates['per_min'])
        
        # Ola specific calculations
        base_amount = round(base_fare, 2)
        taxes = round(base_amount * 0.18, 2)
        convenience_fee = 5  # Ola convenience fee
        total_amount = base_amount + taxes + convenience_fee
        
        expense_id = f"ola_{uuid.uuid4().hex[:8]}"
        booking_id = f"OLA{uuid.uuid4().hex[:10].upper()}"
        
        expense = PersonalExpense(
            expense_id=expense_id,
            user_id=user_id,
            commerce_type='ride',
            platform='ola',
            amount=total_amount,
            description=f"Ola {ride_type} ride from {pickup} to {destination}",
            category='Travel',
            status='pending',
            vendor_name='Ola Cabs',
            pickup_location=pickup,
            destination=destination,
            estimated_time=estimated_time,
            order_placed_at=datetime.now(),
            base_amount=base_amount,
            taxes=taxes,
            delivery_fee=convenience_fee,
            payment_method=payment_method,
            order_id=booking_id,
            tracking_id=f"OTK{uuid.uuid4().hex[:8].upper()}",
            metadata={
                'ride_type': ride_type,
                'estimated_km': round(estimated_km, 2),
                'driver_name': random.choice(['Suresh Kumar', 'Ramesh Gupta', 'Manoj Singh', 'Rakesh Yadav']),
                'vehicle_number': f"DL{random.randint(1,20)}{random.choice(['C','D','E'])}{random.randint(1000,9999)}",
                'vehicle_model': random.choice(['Maruti Alto', 'Hyundai i10', 'Honda Amaze', 'Tata Zest']),
                'convenience_fee': convenience_fee
            }
        )
        
        success = self.expense_manager.add_expense(expense)
        
        return {
            'success': success,
            'booking_id': booking_id,
            'expense_id': expense_id,
            'estimated_fare': total_amount,
            'estimated_time': estimated_time,
            'pickup_location': pickup,
            'destination': destination,
            'ride_type': ride_type,
            'message': f"🚕 Ola {ride_type} booked successfully!\n\nBooking ID: {booking_id}\nEstimated Fare: ₹{total_amount} (incl. convenience fee ₹{convenience_fee})\nETA: {estimated_time} minutes\n\nYour driver is on the way to {pickup}!"
        }

class MockZomatoService:
    """Mock Zomato food delivery service with comprehensive tracking"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
        self.expense_manager = get_personal_expense_manager(postgres_url)
        self.restaurants = [
            {'name': 'Dominos Pizza', 'cuisine': 'Italian', 'rating': 4.2, 'delivery_time': 25, 'id': 'dom_001'},
            {'name': 'KFC', 'cuisine': 'Fast Food', 'rating': 4.1, 'delivery_time': 20, 'id': 'kfc_001'},
            {'name': 'McDonald\'s', 'cuisine': 'Fast Food', 'rating': 4.0, 'delivery_time': 18, 'id': 'mcd_001'},
            {'name': 'Biryani Blues', 'cuisine': 'Indian', 'rating': 4.3, 'delivery_time': 35, 'id': 'bb_001'},
            {'name': 'Subway', 'cuisine': 'Healthy', 'rating': 4.1, 'delivery_time': 15, 'id': 'sub_001'},
            {'name': 'Pizza Hut', 'cuisine': 'Italian', 'rating': 4.0, 'delivery_time': 30, 'id': 'ph_001'},
            {'name': 'Burger King', 'cuisine': 'Fast Food', 'rating': 3.9, 'delivery_time': 22, 'id': 'bk_001'}
        ]
    
    def order_food(self, user_id: str, items: List[str], quantities: List[int], 
                   restaurant_name: str = None, delivery_address: str = None,
                   payment_method: str = 'wallet') -> Dict[str, Any]:
        """Order food with comprehensive tracking"""
        
        if not restaurant_name:
            restaurant = random.choice(self.restaurants)
            restaurant_name = restaurant['name']
            estimated_time = restaurant['delivery_time']
        else:
            # Find restaurant or create default
            restaurant = next((r for r in self.restaurants if restaurant_name.lower() in r['name'].lower()), 
                            {'name': restaurant_name, 'cuisine': 'Mixed', 'rating': 4.0, 'delivery_time': 30})
            estimated_time = restaurant['delivery_time']
        
        # Calculate item costs
        item_costs = []
        for i, item in enumerate(items):
            qty = quantities[i] if i < len(quantities) else 1
            base_price = random.uniform(150, 400)  # Base item price
            item_costs.append(base_price * qty)
        
        subtotal = sum(item_costs)
        taxes = round(subtotal * 0.05, 2)  # 5% CGST + SGST
        delivery_fee = 30 if subtotal < 300 else 0  # Free delivery above ₹300
        platform_fee = 5
        total_amount = round(subtotal + taxes + delivery_fee + platform_fee, 2)
        
        expense_id = f"zomato_{uuid.uuid4().hex[:8]}"
        order_id = f"ZOM{uuid.uuid4().hex[:10].upper()}"
        
        expense = PersonalExpense(
            expense_id=expense_id,
            user_id=user_id,
            commerce_type='food',
            platform='zomato',
            amount=total_amount,
            description=f"Zomato order from {restaurant_name}",
            category='Food',
            status='pending',
            vendor_name=restaurant_name,
            delivery_address=delivery_address or "Home",
            items=items,
            quantities=quantities,
            estimated_time=estimated_time,
            order_placed_at=datetime.now(),
            base_amount=subtotal,
            taxes=taxes,
            delivery_fee=delivery_fee,
            payment_method=payment_method,
            order_id=order_id,
            tracking_id=f"ZTK{uuid.uuid4().hex[:8].upper()}",
            metadata={
                'restaurant': restaurant,
                'item_costs': item_costs,
                'platform_fee': platform_fee,
                'delivery_partner': random.choice(['Ramesh', 'Suresh', 'Mahesh', 'Naresh']),
                'preparation_time': max(10, estimated_time - 15)
            }
        )
        
        success = self.expense_manager.add_expense(expense)
        
        return {
            'success': success,
            'order_id': order_id,
            'expense_id': expense_id,
            'total_amount': total_amount,
            'estimated_time': estimated_time,
            'restaurant_name': restaurant_name,
            'items': items,
            'quantities': quantities,
            'message': f"🍕 Food ordered from {restaurant_name}!\n\nOrder ID: {order_id}\nTotal: ₹{total_amount}\nETA: {estimated_time} minutes\n\nItems: {', '.join([f'{items[i]} x{quantities[i] if i < len(quantities) else 1}' for i in range(len(items))])}\n\nYour order is being prepared!"
        }

class MockAmazonService:
    """Mock Amazon ecommerce service with comprehensive tracking"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
        self.expense_manager = get_personal_expense_manager(postgres_url)
        self.categories = {
            'Electronics': {'delivery_days': 2, 'tax_rate': 0.18},
            'Books': {'delivery_days': 3, 'tax_rate': 0.05},
            'Clothing': {'delivery_days': 4, 'tax_rate': 0.12},
            'Home & Garden': {'delivery_days': 5, 'tax_rate': 0.18},
            'Sports': {'delivery_days': 3, 'tax_rate': 0.18},
            'Beauty': {'delivery_days': 2, 'tax_rate': 0.18},
            'Automotive': {'delivery_days': 4, 'tax_rate': 0.28}
        }
        self.sellers = [
            'Amazon Retail', 'Cloudtail India', 'Appario Retail', 'RetailNet',
            'TechMart Solutions', 'SuperComNet', 'Darshita Infotech'
        ]
    
    def purchase_product(self, user_id: str, items: List[str], quantities: List[int],
                        category: str = 'Electronics', delivery_address: str = None,
                        payment_method: str = 'wallet') -> Dict[str, Any]:
        """Purchase products with comprehensive tracking and database population"""
        try:
            category_info = self.categories.get(category, self.categories['Electronics'])
            seller_name = random.choice(self.sellers)
            
            # Calculate detailed product costs with realistic pricing
            detailed_items = []
            item_costs = []
            total_qty = 0
            
            for i, item in enumerate(items):
                qty = quantities[i] if i < len(quantities) else 1
                total_qty += qty
                
                # Realistic pricing based on category and item
                if category == 'Electronics':
                    if any(word in item.lower() for word in ['phone', 'mobile', 'smartphone']):
                        base_price = random.uniform(8000, 80000)
                    elif any(word in item.lower() for word in ['laptop', 'computer']):
                        base_price = random.uniform(25000, 150000)
                    elif any(word in item.lower() for word in ['headphone', 'earphone', 'earbuds']):
                        base_price = random.uniform(500, 15000)
                    elif any(word in item.lower() for word in ['watch', 'smartwatch']):
                        base_price = random.uniform(2000, 50000)
                    else:
                        base_price = random.uniform(500, 5000)
                elif category == 'Books':
                    base_price = random.uniform(200, 1200)
                elif category == 'Clothing':
                    base_price = random.uniform(300, 3000)
                elif category == 'Beauty':
                    base_price = random.uniform(150, 2500)
                else:
                    base_price = random.uniform(200, 2000)
                
                item_total = base_price * qty
                item_costs.append(item_total)
                
                detailed_items.append({
                    'name': item,
                    'quantity': qty,
                    'unit_price': round(base_price, 2),
                    'total_price': round(item_total, 2),
                    'seller': seller_name,
                    'warranty': random.choice(['1 Year', '6 Months', '2 Years', 'No Warranty']) if category == 'Electronics' else 'N/A'
                })
            
            subtotal = round(sum(item_costs), 2)
            taxes = round(subtotal * category_info['tax_rate'], 2)
            shipping_fee = 0  # Amazon Prime free delivery
            handling_fee = 0
            discount_amount = round(subtotal * 0.05, 2) if subtotal > 1000 else 0  # 5% discount on orders above ₹1000
            coupon_code = f"SAVE{random.randint(10,99)}" if discount_amount > 0 else None
            total_amount = round(subtotal + taxes + shipping_fee + handling_fee - discount_amount, 2)
            
            delivery_date = datetime.now() + timedelta(days=category_info['delivery_days'])
            delivery_type = random.choice(['STANDARD', 'EXPRESS']) if category == 'Electronics' else 'STANDARD'
            
            # Generate comprehensive IDs
            expense_id = f"amazon_{uuid.uuid4().hex[:8]}"
            order_id = f"AMZ{uuid.uuid4().hex[:12].upper()}"
            tracking_id = f"AMZ{uuid.uuid4().hex[:10].upper()}"
            tracking_number = f"TRK{random.randint(100000000000, 999999999999)}"
            
            courier_partner = random.choice(['Blue Dart', 'Delhivery', 'Amazon Logistics', 'DTDC', 'Ecom Express'])
            
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            # 1. Create ecommerce purchase session
            cursor.execute("""
                INSERT INTO ecommerce_purchase_sessions 
                (id, user_id, platform, category, seller_name, delivery_address, items,
                 subtotal, taxes, shipping_fee, handling_fee, discount_amount, coupon_code,
                 total_amount, estimated_delivery_date, delivery_type, status, payment_method,
                 confirmed_at, order_id, expense_id, tracking_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                str(uuid.uuid4()), user_id, 'amazon', category, seller_name,
                delivery_address or "Home", json.dumps(detailed_items), subtotal, taxes,
                shipping_fee, handling_fee, discount_amount, coupon_code, total_amount,
                delivery_date, delivery_type, 'CONFIRMED', payment_method,
                datetime.now(), order_id, expense_id, tracking_number
            ))
            
            # 2. Create ecommerce order tracking
            cursor.execute("""
                INSERT INTO ecommerce_order_tracking 
                (order_id, user_id, platform, seller_name, status, courier_partner,
                 tracking_number, shipping_date, expected_delivery_date, return_eligible_until,
                 tracking_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                order_id, user_id, 'amazon', seller_name, 'CONFIRMED', courier_partner,
                tracking_number, datetime.now() + timedelta(hours=2), delivery_date,
                delivery_date + timedelta(days=7), json.dumps({
                    'product_details': detailed_items,
                    'category_info': category_info,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'taxes': taxes,
                        'shipping': shipping_fee,
                        'discount': discount_amount,
                        'coupon': coupon_code,
                        'total': total_amount
                    }
                })
            ))
            
            conn.commit()
            conn.close()
            
            # 3. Create comprehensive personal expense record
            expense = PersonalExpense(
                expense_id=expense_id,
                user_id=user_id,
                commerce_type='ecommerce',
                platform='amazon',
                amount=total_amount,
                description=f"Amazon {category} purchase - {total_qty} items",
                category='Shopping',
                status='pending',
                vendor_name=f'Amazon India ({seller_name})',
                delivery_address=delivery_address or "Home",
                items=items,
                quantities=quantities,
                estimated_time=category_info['delivery_days'] * 1440,
                order_placed_at=datetime.now(),
                base_amount=subtotal,
                taxes=taxes,
                delivery_fee=shipping_fee,
                payment_method=payment_method,
                order_id=order_id,
                tracking_id=tracking_id,
                metadata={
                    'detailed_items': detailed_items,
                    'seller_name': seller_name,
                    'courier_partner': courier_partner,
                    'tracking_number': tracking_number,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'taxes_gst': taxes,
                        'shipping_fee': shipping_fee,
                        'discount_applied': discount_amount,
                        'coupon_used': coupon_code,
                        'final_total': total_amount
                    },
                    'delivery_details': {
                        'estimated_delivery_date': delivery_date.isoformat(),
                        'delivery_type': delivery_type,
                        'return_window_days': 7,
                        'warranty_info': [item['warranty'] for item in detailed_items if item['warranty'] != 'N/A']
                    }
                }
            )
            
            # Save expense to database
            success = self.expense_manager.add_expense(expense)
            
            if success:
                items_display = ', '.join([f'{detailed_items[i]["name"]} x{detailed_items[i]["quantity"]}' for i in range(len(detailed_items))])
                discount_text = f"\n• Discount Applied: -₹{discount_amount} ({coupon_code})" if discount_amount > 0 else ""
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'expense_id': expense_id,
                    'tracking_id': tracking_id,
                    'tracking_number': tracking_number,
                    'total_amount': total_amount,
                    'delivery_date': delivery_date.strftime('%Y-%m-%d'),
                    'category': category,
                    'items': items,
                    'detailed_items': detailed_items,
                    'seller_name': seller_name,
                    'courier_partner': courier_partner,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'taxes': taxes,
                        'shipping': shipping_fee,
                        'discount': discount_amount,
                        'total': total_amount
                    },
                    'message': f"📦 Amazon order placed successfully!\n\n**Order Details:**\n• Order ID: {order_id}\n• Total: ₹{total_amount}{discount_text}\n• Delivery by: {delivery_date.strftime('%B %d, %Y')}\n\n**Items Ordered:**\n{items_display}\n\n**Seller:** {seller_name}\n**Courier:** {courier_partner}\n**Tracking:** {tracking_number}\n\n📦 Your order is being processed!"
                }
            else:
                return {'success': False, 'error': 'Failed to save expense record'}
                
        except Exception as e:
            logger.error(f"Error purchasing from Amazon: {e}")
            return {'success': False, 'error': str(e)}

class MockBlinkitService:
    """Mock Blinkit quick commerce service with comprehensive tracking"""
    
    def __init__(self, postgres_url: str):
        self.postgres_url = postgres_url
        self.expense_manager = get_personal_expense_manager(postgres_url)
        self.stores = [
            {'name': 'Blinkit MG Road Store', 'location': 'MG Road, Bangalore'},
            {'name': 'Blinkit Koramangala Store', 'location': 'Koramangala, Bangalore'},
            {'name': 'Blinkit Indiranagar Store', 'location': 'Indiranagar, Bangalore'},
            {'name': 'Blinkit HSR Layout Store', 'location': 'HSR Layout, Bangalore'}
        ]
    
    def order_groceries(self, user_id: str, items: List[str], quantities: List[int],
                       delivery_address: str = None, payment_method: str = 'wallet') -> Dict[str, Any]:
        """Order groceries with 10-minute delivery and comprehensive tracking"""
        try:
            store = random.choice(self.stores)
            
            # Calculate detailed grocery costs with realistic pricing
            detailed_items = []
            item_costs = []
            total_qty = 0
            
            for i, item in enumerate(items):
                qty = quantities[i] if i < len(quantities) else 1
                total_qty += qty
                
                # Realistic grocery pricing
                if any(word in item.lower() for word in ['milk', 'bread', 'butter', 'eggs']):
                    base_price = random.uniform(25, 120)
                elif any(word in item.lower() for word in ['rice', 'wheat', 'dal', 'oil']):
                    base_price = random.uniform(80, 300)
                elif any(word in item.lower() for word in ['vegetable', 'onion', 'potato', 'tomato']):
                    base_price = random.uniform(20, 80)
                elif any(word in item.lower() for word in ['fruit', 'apple', 'banana', 'orange']):
                    base_price = random.uniform(40, 150)
                elif any(word in item.lower() for word in ['soap', 'shampoo', 'detergent']):
                    base_price = random.uniform(50, 250)
                elif any(word in item.lower() for word in ['biscuit', 'chocolate', 'chips']):
                    base_price = random.uniform(25, 100)
                else:
                    base_price = random.uniform(30, 180)
                
                item_total = base_price * qty
                item_costs.append(item_total)
                
                detailed_items.append({
                    'name': item,
                    'quantity': qty,
                    'unit_price': round(base_price, 2),
                    'total_price': round(item_total, 2),
                    'brand': random.choice(['Amul', 'Tata', 'Patanjali', 'Britannia', 'Nestle', 'Store Brand'])
                })
            
            subtotal = round(sum(item_costs), 2)
            delivery_fee = 25 if subtotal < 200 else 0  # Free delivery above ₹200
            handling_fee = 15
            bag_fee = 5 if total_qty > 5 else 0
            tip_amount = 0  # User can add tip later
            discount_amount = round(subtotal * 0.08, 2) if subtotal > 300 else 0  # 8% discount on orders above ₹300
            total_amount = round(subtotal + delivery_fee + handling_fee + bag_fee + tip_amount - discount_amount, 2)
            
            # Generate comprehensive IDs
            expense_id = f"blinkit_{uuid.uuid4().hex[:8]}"
            order_id = f"BLK{uuid.uuid4().hex[:10].upper()}"
            tracking_id = f"BLK{uuid.uuid4().hex[:8].upper()}"
            
            # Picker and delivery partner details
            picker_name = random.choice(['Rajesh', 'Suresh', 'Mukesh', 'Dinesh'])
            delivery_partner = {
                'name': random.choice(['Arjun Kumar', 'Vikram Singh', 'Rohit Yadav', 'Karan Sharma']),
                'phone': f"+91{random.randint(7000000000, 9999999999)}",
                'rating': round(random.uniform(4.3, 4.9), 1),
                'vehicle': random.choice(['Bike', 'Electric Scooter'])
            }
            
            conn = psycopg2.connect(self.postgres_url)
            cursor = conn.cursor()
            
            # 1. Create grocery order session
            cursor.execute("""
                INSERT INTO grocery_order_sessions 
                (id, user_id, platform, store_name, store_location, delivery_address,
                 delivery_type, items, subtotal, delivery_fee, handling_fee, bag_fee,
                 tip_amount, discount_amount, total_amount, estimated_delivery_time,
                 status, payment_method, confirmed_at, order_id, expense_id, delivery_partner_details)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                str(uuid.uuid4()), user_id, 'blinkit', store['name'], store['location'],
                delivery_address or "Home", 'QUICK', json.dumps(detailed_items),
                subtotal, delivery_fee, handling_fee, bag_fee, tip_amount,
                discount_amount, total_amount, 10, 'CONFIRMED', payment_method,
                datetime.now(), order_id, expense_id, json.dumps(delivery_partner)
            ))
            
            # 2. Create grocery order tracking
            cursor.execute("""
                INSERT INTO grocery_order_tracking 
                (order_id, user_id, platform, store_name, status, picker_name,
                 packing_time, delivery_partner_name, delivery_partner_phone,
                 delivery_partner_rating, estimated_arrival_time, final_amount,
                 tracking_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                order_id, user_id, 'blinkit', store['name'], 'PICKING', picker_name,
                5, delivery_partner['name'], delivery_partner['phone'],
                delivery_partner['rating'], 10, total_amount, json.dumps({
                    'store_details': store,
                    'picker_name': picker_name,
                    'grocery_items': detailed_items,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'delivery_fee': delivery_fee,
                        'handling_fee': handling_fee,
                        'bag_fee': bag_fee,
                        'discount': discount_amount,
                        'total': total_amount
                    }
                })
            ))
            
            conn.commit()
            conn.close()
            
            # 3. Create comprehensive personal expense record
            expense = PersonalExpense(
                expense_id=expense_id,
                user_id=user_id,
                commerce_type='qcommerce',
                platform='blinkit',
                amount=total_amount,
                description=f"Blinkit grocery delivery - {total_qty} items",
                category='Groceries',
                status='pending',
                vendor_name=f'Blinkit ({store["name"]})',
                delivery_address=delivery_address or "Home",
                items=items,
                quantities=quantities,
                estimated_time=10,
                order_placed_at=datetime.now(),
                base_amount=subtotal,
                delivery_fee=delivery_fee,
                payment_method=payment_method,
                order_id=order_id,
                tracking_id=tracking_id,
                metadata={
                    'detailed_items': detailed_items,
                    'store_details': store,
                    'picker_name': picker_name,
                    'delivery_partner': delivery_partner,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'delivery_fee': delivery_fee,
                        'handling_fee': handling_fee,
                        'bag_fee': bag_fee,
                        'discount_applied': discount_amount,
                        'final_total': total_amount
                    },
                    'delivery_details': {
                        'delivery_type': 'quick_commerce',
                        'estimated_delivery_minutes': 10,
                        'free_delivery_threshold': 200,
                        'picker_assigned': picker_name
                    }
                }
            )
            
            # Save expense to database
            success = self.expense_manager.add_expense(expense)
            
            if success:
                items_display = ', '.join([f'{detailed_items[i]["name"]} x{detailed_items[i]["quantity"]}' for i in range(len(detailed_items))])
                discount_text = f"\n• Discount Applied: -₹{discount_amount}" if discount_amount > 0 else ""
                
                return {
                    'success': True,
                    'order_id': order_id,
                    'expense_id': expense_id,
                    'tracking_id': tracking_id,
                    'total_amount': total_amount,
                    'estimated_time': 10,
                    'items': items,
                    'detailed_items': detailed_items,
                    'store_details': store,
                    'picker_name': picker_name,
                    'delivery_partner': delivery_partner,
                    'fare_breakdown': {
                        'subtotal': subtotal,
                        'delivery_fee': delivery_fee,
                        'handling_fee': handling_fee,
                        'bag_fee': bag_fee,
                        'discount': discount_amount,
                        'total': total_amount
                    },
                    'message': f"🛒 Blinkit order placed successfully!\n\n**Order Details:**\n• Order ID: {order_id}\n• Total: ₹{total_amount}{discount_text}\n• Delivery in: 10 minutes\n\n**Items Ordered:**\n{items_display}\n\n**Store:** {store['name']}\n**Picker:** {picker_name}\n**Delivery Partner:** {delivery_partner['name']} ({delivery_partner['rating']}⭐)\n• Phone: {delivery_partner['phone']}\n\n🛒 Your groceries are being picked!"
                }
            else:
                return {'success': False, 'error': 'Failed to save expense record'}
                
        except Exception as e:
            logger.error(f"Error ordering groceries from Blinkit: {e}")
            return {'success': False, 'error': str(e)}

def get_commerce_services(postgres_url: str) -> Dict[str, Any]:
    """Factory function to get all commerce services"""
    return {
        'uber': MockUberService(postgres_url),
        'ola': MockOlaService(postgres_url),
        'zomato': MockZomatoService(postgres_url),
        'amazon': MockAmazonService(postgres_url),
        'blinkit': MockBlinkitService(postgres_url)
    }