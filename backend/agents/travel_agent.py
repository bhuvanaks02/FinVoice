"""
Comprehensive Travel and Cab Booking Agent
Supports Uber, Ola, MakeMyTrip, Booking.com, and other travel APIs
"""

import os
import json
import logging
import asyncio
import aiohttp
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import openai
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import requests
import hashlib
import time

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CabOption:
    """Cab booking option representation"""
    id: str
    provider: str  # uber, ola, auto
    vehicle_type: str  # economy, premium, auto, bike
    estimated_fare: float
    estimated_time: int  # pickup time in minutes
    trip_duration: int  # trip duration in minutes
    distance_km: float
    driver_rating: float = 0.0
    vehicle_details: str = ""
    surge_multiplier: float = 1.0
    estimated_arrival: str = ""
    cancellation_policy: str = ""
    payment_methods: List[str] = None

@dataclass
class FlightOption:
    """Flight booking option representation"""
    id: str
    airline: str
    flight_number: str
    departure_airport: str
    arrival_airport: str
    departure_time: datetime
    arrival_time: datetime
    duration: str
    price: float
    stops: int = 0
    aircraft_type: str = ""
    baggage_included: str = ""
    cancellation_policy: str = ""
    booking_class: str = "economy"
    available_seats: int = 0

@dataclass
class HotelOption:
    """Hotel booking option representation"""
    id: str
    name: str
    location: str
    rating: float
    price_per_night: float
    total_price: float
    check_in: datetime
    check_out: datetime
    room_type: str
    amenities: List[str]
    cancellation_policy: str = ""
    breakfast_included: bool = False
    wifi_included: bool = True
    distance_from_center: float = 0.0
    image_urls: List[str] = None

@dataclass
class TrainOption:
    """Train booking option representation"""
    id: str
    train_number: str
    train_name: str
    departure_station: str
    arrival_station: str
    departure_time: datetime
    arrival_time: datetime
    duration: str
    price: float
    class_type: str  # sleeper, ac, first_class
    available_seats: int
    platform: str = ""
    status: str = "on_time"

class UberAPI:
    """Uber API integration"""
    
    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = "https://api.uber.com/v1.2"
        self.access_token = None
    
    async def authenticate(self):
        """Authenticate with Uber API"""
        try:
            auth_url = "https://login.uber.com/oauth/v2/token"
            data = {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": "request"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(auth_url, data=data) as response:
                    if response.status == 200:
                        token_data = await response.json()
                        self.access_token = token_data.get("access_token")
                        return True
                    return False
        except Exception as e:
            logger.error(f"Uber authentication error: {e}")
            return False
    
    async def get_ride_estimates(self, pickup_lat: float, pickup_lng: float,
                               dropoff_lat: float, dropoff_lng: float) -> List[CabOption]:
        """Get ride estimates from Uber"""
        if not self.access_token:
            await self.authenticate()
        
        try:
            headers = {"Authorization": f"Bearer {self.access_token}"}
            
            # Get price estimates
            price_url = f"{self.base_url}/estimates/price"
            price_params = {
                "start_latitude": pickup_lat,
                "start_longitude": pickup_lng,
                "end_latitude": dropoff_lat,
                "end_longitude": dropoff_lng
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(price_url, params=price_params, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        cab_options = []
                        
                        for estimate in data.get("prices", []):
                            # Calculate fare from estimate range
                            low_estimate = estimate.get("low_estimate", 0)
                            high_estimate = estimate.get("high_estimate", 0)
                            avg_fare = (low_estimate + high_estimate) / 2 if low_estimate and high_estimate else 200
                            
                            cab_option = CabOption(
                                id=f"uber_{estimate.get('product_id')}",
                                provider="uber",
                                vehicle_type=estimate.get("display_name", "UberGo").lower(),
                                estimated_fare=avg_fare,
                                estimated_time=estimate.get("estimate", 5),
                                trip_duration=estimate.get("duration", 1800) // 60,  # Convert to minutes
                                distance_km=estimate.get("distance", 5.0),
                                surge_multiplier=estimate.get("surge_multiplier", 1.0),
                                payment_methods=["razorpay", "upi", "cash"]
                            )
                            cab_options.append(cab_option)
                        
                        return cab_options
                    else:
                        logger.error(f"Uber API error: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Uber estimates error: {e}")
            return []

class OlaAPI:
    """Ola API integration (mock implementation)"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.base_url = "https://devapi.olacabs.com"
    
    async def get_ride_estimates(self, pickup_lat: float, pickup_lng: float,
                               dropoff_lat: float, dropoff_lng: float) -> List[CabOption]:
        """Mock Ola ride estimates"""
        # Mock data since Ola API access is limited
        distance = geodesic((pickup_lat, pickup_lng), (dropoff_lat, dropoff_lng)).kilometers
        
        mock_options = [
            CabOption(
                id="ola_micro_1",
                provider="ola",
                vehicle_type="micro",
                estimated_fare=distance * 8,  # ₹8 per km
                estimated_time=3,
                trip_duration=int(distance * 3),  # 3 minutes per km
                distance_km=distance,
                driver_rating=4.2,
                payment_methods=["ola_money", "razorpay", "cash"]
            ),
            CabOption(
                id="ola_mini_1",
                provider="ola",
                vehicle_type="mini",
                estimated_fare=distance * 10,  # ₹10 per km
                estimated_time=4,
                trip_duration=int(distance * 3),
                distance_km=distance,
                driver_rating=4.3,
                payment_methods=["ola_money", "razorpay", "cash"]
            ),
            CabOption(
                id="ola_prime_1",
                provider="ola",
                vehicle_type="prime",
                estimated_fare=distance * 15,  # ₹15 per km
                estimated_time=5,
                trip_duration=int(distance * 3),
                distance_km=distance,
                driver_rating=4.5,
                payment_methods=["ola_money", "razorpay", "cash"]
            )
        ]
        
        return mock_options

class MakeMyTripAPI:
    """MakeMyTrip API integration (using partner APIs)"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://developer.makemytrip.com/api"
    
    async def search_flights(self, origin: str, destination: str, 
                           departure_date: str, return_date: str = None,
                           passengers: int = 1) -> List[FlightOption]:
        """Search flights on MakeMyTrip"""
        try:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            
            params = {
                "origin": origin,
                "destination": destination,
                "departure_date": departure_date,
                "passengers": passengers,
                "class": "economy"
            }
            
            if return_date:
                params["return_date"] = return_date
            
            # Mock flight data since actual API requires partnership
            mock_flights = [
                FlightOption(
                    id="mmt_flight_1",
                    airline="IndiGo",
                    flight_number="6E-234",
                    departure_airport=origin,
                    arrival_airport=destination,
                    departure_time=datetime.strptime(f"{departure_date} 09:30", "%Y-%m-%d %H:%M"),
                    arrival_time=datetime.strptime(f"{departure_date} 11:45", "%Y-%m-%d %H:%M"),
                    duration="2h 15m",
                    price=4500.0,
                    stops=0,
                    aircraft_type="A320",
                    available_seats=45
                ),
                FlightOption(
                    id="mmt_flight_2",
                    airline="Air India",
                    flight_number="AI-566",
                    departure_airport=origin,
                    arrival_airport=destination,
                    departure_time=datetime.strptime(f"{departure_date} 14:20", "%Y-%m-%d %H:%M"),
                    arrival_time=datetime.strptime(f"{departure_date} 16:40", "%Y-%m-%d %H:%M"),
                    duration="2h 20m",
                    price=3800.0,
                    stops=0,
                    aircraft_type="Boeing 737",
                    available_seats=32
                ),
                FlightOption(
                    id="mmt_flight_3",
                    airline="SpiceJet",
                    flight_number="SG-128",
                    departure_airport=origin,
                    arrival_airport=destination,
                    departure_time=datetime.strptime(f"{departure_date} 18:45", "%Y-%m-%d %H:%M"),
                    arrival_time=datetime.strptime(f"{departure_date} 21:10", "%Y-%m-%d %H:%M"),
                    duration="2h 25m",
                    price=3200.0,
                    stops=0,
                    aircraft_type="Boeing 737-800",
                    available_seats=28
                )
            ]
            
            return mock_flights
        
        except Exception as e:
            logger.error(f"MakeMyTrip flights error: {e}")
            return []
    
    async def search_hotels(self, city: str, check_in: str, check_out: str,
                          guests: int = 2) -> List[HotelOption]:
        """Search hotels on MakeMyTrip"""
        try:
            # Mock hotel data
            check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
            check_out_date = datetime.strptime(check_out, "%Y-%m-%d")
            nights = (check_out_date - check_in_date).days
            
            mock_hotels = [
                HotelOption(
                    id="mmt_hotel_1",
                    name="The Leela Palace",
                    location=f"{city} City Center",
                    rating=4.8,
                    price_per_night=8500.0,
                    total_price=8500.0 * nights,
                    check_in=check_in_date,
                    check_out=check_out_date,
                    room_type="Deluxe Room",
                    amenities=["WiFi", "Pool", "Spa", "Gym", "Restaurant"],
                    breakfast_included=True,
                    distance_from_center=0.5
                ),
                HotelOption(
                    id="mmt_hotel_2",
                    name="Taj Hotel",
                    location=f"{city} Business District",
                    rating=4.6,
                    price_per_night=6200.0,
                    total_price=6200.0 * nights,
                    check_in=check_in_date,
                    check_out=check_out_date,
                    room_type="Executive Room",
                    amenities=["WiFi", "Pool", "Business Center", "Restaurant"],
                    breakfast_included=True,
                    distance_from_center=1.2
                ),
                HotelOption(
                    id="mmt_hotel_3",
                    name="Radisson Blu",
                    location=f"{city} Airport Road",
                    rating=4.3,
                    price_per_night=4500.0,
                    total_price=4500.0 * nights,
                    check_in=check_in_date,
                    check_out=check_out_date,
                    room_type="Standard Room",
                    amenities=["WiFi", "Pool", "Restaurant", "Airport Shuttle"],
                    breakfast_included=False,
                    distance_from_center=12.0
                )
            ]
            
            return mock_hotels
        
        except Exception as e:
            logger.error(f"MakeMyTrip hotels error: {e}")
            return []

class IRCTCApi:
    """IRCTC Train booking API (mock implementation)"""
    
    def __init__(self, username: str = None, password: str = None):
        self.username = username
        self.password = password
        self.base_url = "https://www.irctc.co.in/eticketing"
    
    async def search_trains(self, origin: str, destination: str, 
                          journey_date: str) -> List[TrainOption]:
        """Search trains on IRCTC"""
        try:
            # Mock train data
            journey_datetime = datetime.strptime(journey_date, "%Y-%m-%d")
            
            mock_trains = [
                TrainOption(
                    id="irctc_train_1",
                    train_number="12301",
                    train_name="Rajdhani Express",
                    departure_station=origin,
                    arrival_station=destination,
                    departure_time=journey_datetime.replace(hour=16, minute=0),
                    arrival_time=journey_datetime.replace(hour=22, minute=30),
                    duration="6h 30m",
                    price=1850.0,
                    class_type="3AC",
                    available_seats=45,
                    platform="TBA",
                    status="on_time"
                ),
                TrainOption(
                    id="irctc_train_2",
                    train_number="12002",
                    train_name="Shatabdi Express",
                    departure_station=origin,
                    arrival_station=destination,
                    departure_time=journey_datetime.replace(hour=6, minute=15),
                    arrival_time=journey_datetime.replace(hour=12, minute=45),
                    duration="6h 30m",
                    price=1250.0,
                    class_type="CC",
                    available_seats=32,
                    platform="TBA",
                    status="on_time"
                ),
                TrainOption(
                    id="irctc_train_3",
                    train_number="12621",
                    train_name="Tamil Nadu Express",
                    departure_station=origin,
                    arrival_station=destination,
                    departure_time=journey_datetime.replace(hour=22, minute=30),
                    arrival_time=(journey_datetime + timedelta(days=1)).replace(hour=6, minute=15),
                    duration="7h 45m",
                    price=865.0,
                    class_type="SL",
                    available_seats=62,
                    platform="TBA",
                    status="on_time"
                )
            ]
            
            return mock_trains
        
        except Exception as e:
            logger.error(f"IRCTC trains error: {e}")
            return []

class ComprehensiveTravelAgent:
    """
    Comprehensive Travel Agent with AI-powered recommendations
    """
    
    def __init__(self, openai_api_key: str, uber_client_id: str = None,
                 uber_client_secret: str = None, mmt_api_key: str = None):
        self.openai_api_key = openai_api_key
        openai.api_key = openai_api_key
        
        # Initialize API clients
        self.apis = {}
        
        if uber_client_id and uber_client_secret:
            self.apis['uber'] = UberAPI(uber_client_id, uber_client_secret)
        
        self.apis['ola'] = OlaAPI()  # Mock implementation
        
        if mmt_api_key:
            self.apis['makemytrip'] = MakeMyTripAPI(mmt_api_key)
        
        self.apis['irctc'] = IRCTCApi()  # Mock implementation
        
        # User preferences and history
        self.user_preferences = {}
        self.booking_history = {}
        
        # Cache for API responses
        self.cache = {}
        self.cache_expiry = {}
        self.cache_duration = timedelta(minutes=15)  # Shorter cache for dynamic pricing
        
        logger.info("ComprehensiveTravelAgent initialized")
    
    async def process_travel_request(self, user_id: str, voice_transcript: str,
                                   current_location: str = None, budget: float = None) -> Dict[str, Any]:
        """
        Process travel request with AI understanding
        """
        try:
            # Extract travel intent
            travel_intent = await self._extract_travel_intent(voice_transcript, user_id)
            
            if not travel_intent:
                return {
                    "success": False,
                    "message": "I couldn't understand your travel request. Could you please be more specific?",
                    "suggestions": ["Try saying 'Book a cab to airport' or 'Find flights to Mumbai'"]
                }
            
            # Route to appropriate service
            if travel_intent.get('intent_type') == 'cab_booking':
                return await self._handle_cab_booking(travel_intent, user_id, current_location, budget)
            elif travel_intent.get('intent_type') == 'flight_booking':
                return await self._handle_flight_booking(travel_intent, user_id, budget)
            elif travel_intent.get('intent_type') == 'hotel_booking':
                return await self._handle_hotel_booking(travel_intent, user_id, budget)
            elif travel_intent.get('intent_type') == 'train_booking':
                return await self._handle_train_booking(travel_intent, user_id, budget)
            else:
                return await self._handle_general_travel_query(travel_intent, user_id, budget)
        
        except Exception as e:
            logger.error(f"Travel request processing error: {e}")
            return {
                "success": False,
                "message": "Sorry, I encountered an error processing your travel request. Please try again.",
                "error": str(e)
            }
    
    async def _extract_travel_intent(self, transcript: str, user_id: str) -> Dict[str, Any]:
        """Extract travel intent using OpenAI"""
        try:
            user_context = self._get_user_context(user_id)
            
            prompt = f"""
            Analyze this travel request and extract the key information:
            
            User request: "{transcript}"
            
            User context:
            - Recent bookings: {user_context.get('recent_bookings', [])}
            - Preferred mode: {user_context.get('preferred_transport', 'Unknown')}
            - Typical budget: {user_context.get('typical_budget', 'Unknown')}
            
            Extract and return JSON with:
            1. intent_type: "cab_booking", "flight_booking", "hotel_booking", "train_booking", or "general_travel"
            2. origin: starting location if mentioned
            3. destination: destination location if mentioned
            4. travel_date: date if mentioned (YYYY-MM-DD format)
            5. return_date: return date if mentioned (YYYY-MM-DD format)
            6. passenger_count: number of passengers/guests
            7. budget_range: budget hints if mentioned
            8. urgency: how urgent the travel is
            9. preferences: any specific preferences mentioned
            10. confidence: confidence in extraction (0-1)
            
            Return only valid JSON.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert at understanding travel requests. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            intent_json = response.choices[0].message.content.strip()
            intent = json.loads(intent_json)
            
            if intent.get('confidence', 0) < 0.3:
                return None
            
            return intent
        
        except Exception as e:
            logger.error(f"Travel intent extraction error: {e}")
            return None
    
    async def _handle_cab_booking(self, intent: Dict[str, Any], user_id: str,
                                current_location: str, budget: float) -> Dict[str, Any]:
        """Handle cab booking requests"""
        try:
            # Get coordinates for origin and destination
            origin_coords = await self._get_coordinates(intent.get('origin', current_location))
            dest_coords = await self._get_coordinates(intent.get('destination'))
            
            if not origin_coords or not dest_coords:
                return {
                    "success": False,
                    "message": "I need both pickup and drop locations to find cab options.",
                    "quick_actions": [
                        {"type": "location_input", "text": "Set Pickup Location"},
                        {"type": "location_input", "text": "Set Drop Location"}
                    ]
                }
            
            # Search cab options across platforms
            all_cab_options = []
            
            for platform, api in self.apis.items():
                if hasattr(api, 'get_ride_estimates'):
                    try:
                        options = await api.get_ride_estimates(*origin_coords, *dest_coords)
                        all_cab_options.extend(options)
                    except Exception as e:
                        logger.error(f"Error getting cabs from {platform}: {e}")
                        continue
            
            if not all_cab_options:
                return {
                    "success": False,
                    "message": "No cab options available at the moment. Please try again later.",
                    "suggestions": ["Try booking a train or bus instead"]
                }
            
            # Filter by budget if specified
            if budget:
                all_cab_options = [cab for cab in all_cab_options if cab.estimated_fare <= budget]
            
            # Sort by price and rating
            all_cab_options.sort(key=lambda x: (x.estimated_fare, -x.driver_rating))
            
            # Generate AI response
            response = await self._generate_cab_response(intent, all_cab_options[:5], budget)
            
            return {
                "success": True,
                "message": response["message"],
                "cab_options": [asdict(cab) for cab in all_cab_options[:10]],
                "travel_intent": intent,
                "ai_insights": response.get("insights", {}),
                "quick_actions": self._generate_cab_actions(all_cab_options[:3])
            }
        
        except Exception as e:
            logger.error(f"Cab booking error: {e}")
            return {
                "success": False,
                "message": "Error finding cab options. Please try again.",
                "error": str(e)
            }
    
    async def _handle_flight_booking(self, intent: Dict[str, Any], user_id: str,
                                   budget: float) -> Dict[str, Any]:
        """Handle flight booking requests"""
        try:
            origin = intent.get('origin')
            destination = intent.get('destination')
            travel_date = intent.get('travel_date')
            
            if not all([origin, destination, travel_date]):
                return {
                    "success": False,
                    "message": "I need origin, destination, and travel date to search flights.",
                    "quick_actions": [
                        {"type": "date_input", "text": "Select Travel Date"},
                        {"type": "location_input", "text": "Select Origin"},
                        {"type": "location_input", "text": "Select Destination"}
                    ]
                }
            
            # Search flights
            flight_options = []
            
            if 'makemytrip' in self.apis:
                try:
                    options = await self.apis['makemytrip'].search_flights(
                        origin, destination, travel_date,
                        intent.get('return_date'),
                        intent.get('passenger_count', 1)
                    )
                    flight_options.extend(options)
                except Exception as e:
                    logger.error(f"MakeMyTrip flights error: {e}")
            
            if not flight_options:
                return {
                    "success": False,
                    "message": "No flights found for your route and date. Try different dates?",
                    "suggestions": ["Check nearby dates", "Consider train travel"]
                }
            
            # Filter by budget if specified
            if budget:
                flight_options = [flight for flight in flight_options if flight.price <= budget]
            
            # Sort by price and stops
            flight_options.sort(key=lambda x: (x.price, x.stops))
            
            # Generate AI response
            response = await self._generate_flight_response(intent, flight_options[:5], budget)
            
            return {
                "success": True,
                "message": response["message"],
                "flight_options": [asdict(flight) for flight in flight_options[:10]],
                "travel_intent": intent,
                "ai_insights": response.get("insights", {}),
                "quick_actions": self._generate_flight_actions(flight_options[:3])
            }
        
        except Exception as e:
            logger.error(f"Flight booking error: {e}")
            return {
                "success": False,
                "message": "Error searching flights. Please try again.",
                "error": str(e)
            }
    
    async def _handle_hotel_booking(self, intent: Dict[str, Any], user_id: str,
                                  budget: float) -> Dict[str, Any]:
        """Handle hotel booking requests"""
        try:
            city = intent.get('destination')
            check_in = intent.get('travel_date')
            check_out = intent.get('return_date')
            
            if not all([city, check_in]):
                return {
                    "success": False,
                    "message": "I need city and check-in date to search hotels.",
                    "quick_actions": [
                        {"type": "location_input", "text": "Select City"},
                        {"type": "date_input", "text": "Select Check-in Date"},
                        {"type": "date_input", "text": "Select Check-out Date"}
                    ]
                }
            
            # Default checkout to next day if not provided
            if not check_out:
                check_in_date = datetime.strptime(check_in, "%Y-%m-%d")
                check_out = (check_in_date + timedelta(days=1)).strftime("%Y-%m-%d")
            
            # Search hotels
            hotel_options = []
            
            if 'makemytrip' in self.apis:
                try:
                    options = await self.apis['makemytrip'].search_hotels(
                        city, check_in, check_out, intent.get('passenger_count', 2)
                    )
                    hotel_options.extend(options)
                except Exception as e:
                    logger.error(f"MakeMyTrip hotels error: {e}")
            
            if not hotel_options:
                return {
                    "success": False,
                    "message": "No hotels found for your location and dates. Try different dates?",
                    "suggestions": ["Check nearby cities", "Try different dates"]
                }
            
            # Filter by budget if specified
            if budget:
                hotel_options = [hotel for hotel in hotel_options if hotel.total_price <= budget]
            
            # Sort by rating and price
            hotel_options.sort(key=lambda x: (-x.rating, x.price_per_night))
            
            # Generate AI response
            response = await self._generate_hotel_response(intent, hotel_options[:5], budget)
            
            return {
                "success": True,
                "message": response["message"],
                "hotel_options": [asdict(hotel) for hotel in hotel_options[:10]],
                "travel_intent": intent,
                "ai_insights": response.get("insights", {}),
                "quick_actions": self._generate_hotel_actions(hotel_options[:3])
            }
        
        except Exception as e:
            logger.error(f"Hotel booking error: {e}")
            return {
                "success": False,
                "message": "Error searching hotels. Please try again.",
                "error": str(e)
            }
    
    async def _handle_train_booking(self, intent: Dict[str, Any], user_id: str,
                                  budget: float) -> Dict[str, Any]:
        """Handle train booking requests"""
        try:
            origin = intent.get('origin')
            destination = intent.get('destination')
            travel_date = intent.get('travel_date')
            
            if not all([origin, destination, travel_date]):
                return {
                    "success": False,
                    "message": "I need origin, destination, and travel date to search trains.",
                    "quick_actions": [
                        {"type": "date_input", "text": "Select Travel Date"},
                        {"type": "location_input", "text": "Select Origin Station"},
                        {"type": "location_input", "text": "Select Destination Station"}
                    ]
                }
            
            # Search trains
            train_options = []
            
            if 'irctc' in self.apis:
                try:
                    options = await self.apis['irctc'].search_trains(origin, destination, travel_date)
                    train_options.extend(options)
                except Exception as e:
                    logger.error(f"IRCTC trains error: {e}")
            
            if not train_options:
                return {
                    "success": False,
                    "message": "No trains found for your route and date. Try different dates?",
                    "suggestions": ["Check flight options", "Try nearby stations"]
                }
            
            # Filter by budget if specified
            if budget:
                train_options = [train for train in train_options if train.price <= budget]
            
            # Sort by departure time and price
            train_options.sort(key=lambda x: (x.departure_time, x.price))
            
            # Generate AI response
            response = await self._generate_train_response(intent, train_options[:5], budget)
            
            return {
                "success": True,
                "message": response["message"],
                "train_options": [asdict(train) for train in train_options[:10]],
                "travel_intent": intent,
                "ai_insights": response.get("insights", {}),
                "quick_actions": self._generate_train_actions(train_options[:3])
            }
        
        except Exception as e:
            logger.error(f"Train booking error: {e}")
            return {
                "success": False,
                "message": "Error searching trains. Please try again.",
                "error": str(e)
            }
    
    async def _handle_general_travel_query(self, intent: Dict[str, Any], user_id: str,
                                         budget: float) -> Dict[str, Any]:
        """Handle general travel queries"""
        return {
            "success": True,
            "message": "I can help you with cab bookings, flight tickets, hotel reservations, and train bookings. What would you like to do?",
            "quick_actions": [
                {"type": "service_select", "text": "Book a Cab", "service": "cab"},
                {"type": "service_select", "text": "Find Flights", "service": "flight"},
                {"type": "service_select", "text": "Book Hotel", "service": "hotel"},
                {"type": "service_select", "text": "Train Tickets", "service": "train"}
            ]
        }
    
    async def _get_coordinates(self, location: str) -> Optional[Tuple[float, float]]:
        """Get coordinates for a location"""
        try:
            if not location:
                return None
            
            geolocator = Nominatim(user_agent="finvoice")
            location_data = geolocator.geocode(location)
            if location_data:
                return (location_data.latitude, location_data.longitude)
            return None
        except Exception as e:
            logger.error(f"Geocoding error: {e}")
            return None
    
    async def _generate_cab_response(self, intent: Dict[str, Any], cab_options: List[CabOption],
                                   budget: float = None) -> Dict[str, Any]:
        """Generate AI response for cab booking"""
        try:
            context = {
                "intent": intent,
                "cab_count": len(cab_options),
                "cheapest_fare": min(cab.estimated_fare for cab in cab_options) if cab_options else 0,
                "fastest_pickup": min(cab.estimated_time for cab in cab_options) if cab_options else 0,
                "budget": budget
            }
            
            prompt = f"""
            Generate a helpful response for a cab booking request:
            
            Context: {json.dumps(context, default=str)}
            
            Create a response that:
            1. Acknowledges the cab booking request
            2. Highlights the best options available
            3. Mentions key details like fare, pickup time, provider
            4. Provides helpful recommendations
            
            Return JSON with "message" and "insights" fields.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful travel assistant. Be practical and friendly."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            return json.loads(response.choices[0].message.content.strip())
        
        except Exception as e:
            logger.error(f"Cab response generation error: {e}")
            return {
                "message": f"Found {len(cab_options)} cab options for you! Check out the available rides.",
                "insights": {"error": "Could not generate detailed insights"}
            }
    
    async def _generate_flight_response(self, intent: Dict[str, Any], flight_options: List[FlightOption],
                                      budget: float = None) -> Dict[str, Any]:
        """Generate AI response for flight booking"""
        try:
            context = {
                "intent": intent,
                "flight_count": len(flight_options),
                "cheapest_price": min(flight.price for flight in flight_options) if flight_options else 0,
                "airlines": list(set(flight.airline for flight in flight_options)),
                "budget": budget
            }
            
            prompt = f"""
            Generate a helpful response for a flight booking request:
            
            Context: {json.dumps(context, default=str)}
            
            Create a response that:
            1. Acknowledges the flight search
            2. Highlights the best flight options
            3. Mentions airlines, prices, timings
            4. Provides booking recommendations
            
            Return JSON with "message" and "insights" fields.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful travel assistant. Be practical and informative."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            return json.loads(response.choices[0].message.content.strip())
        
        except Exception as e:
            logger.error(f"Flight response generation error: {e}")
            return {
                "message": f"Found {len(flight_options)} flight options for your trip!",
                "insights": {"error": "Could not generate detailed insights"}
            }
    
    async def _generate_hotel_response(self, intent: Dict[str, Any], hotel_options: List[HotelOption],
                                     budget: float = None) -> Dict[str, Any]:
        """Generate AI response for hotel booking"""
        try:
            context = {
                "intent": intent,
                "hotel_count": len(hotel_options),
                "price_range": f"₹{min(h.price_per_night for h in hotel_options)}-₹{max(h.price_per_night for h in hotel_options)}" if hotel_options else "N/A",
                "top_rated": max(hotel_options, key=lambda h: h.rating).name if hotel_options else "N/A",
                "budget": budget
            }
            
            prompt = f"""
            Generate a helpful response for a hotel booking request:
            
            Context: {json.dumps(context, default=str)}
            
            Create a response that:
            1. Acknowledges the hotel search
            2. Highlights the best hotel options
            3. Mentions ratings, prices, amenities
            4. Provides booking recommendations
            
            Return JSON with "message" and "insights" fields.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful travel assistant. Be welcoming and informative."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            return json.loads(response.choices[0].message.content.strip())
        
        except Exception as e:
            logger.error(f"Hotel response generation error: {e}")
            return {
                "message": f"Found {len(hotel_options)} hotel options for your stay!",
                "insights": {"error": "Could not generate detailed insights"}
            }
    
    async def _generate_train_response(self, intent: Dict[str, Any], train_options: List[TrainOption],
                                     budget: float = None) -> Dict[str, Any]:
        """Generate AI response for train booking"""
        try:
            context = {
                "intent": intent,
                "train_count": len(train_options),
                "cheapest_fare": min(train.price for train in train_options) if train_options else 0,
                "fastest_train": min(train_options, key=lambda t: t.departure_time).train_name if train_options else "N/A",
                "budget": budget
            }
            
            prompt = f"""
            Generate a helpful response for a train booking request:
            
            Context: {json.dumps(context, default=str)}
            
            Create a response that:
            1. Acknowledges the train search
            2. Highlights the best train options
            3. Mentions timings, prices, classes
            4. Provides booking recommendations
            
            Return JSON with "message" and "insights" fields.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful travel assistant. Be practical and reliable."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            return json.loads(response.choices[0].message.content.strip())
        
        except Exception as e:
            logger.error(f"Train response generation error: {e}")
            return {
                "message": f"Found {len(train_options)} train options for your journey!",
                "insights": {"error": "Could not generate detailed insights"}
            }
    
    def _generate_cab_actions(self, top_cabs: List[CabOption]) -> List[Dict[str, Any]]:
        """Generate quick actions for cab booking"""
        actions = []
        
        for cab in top_cabs:
            actions.append({
                "type": "book_cab",
                "text": f"Book {cab.provider.title()} {cab.vehicle_type.title()}",
                "cab_id": cab.id,
                "estimated_fare": f"₹{cab.estimated_fare:.0f}",
                "pickup_time": f"{cab.estimated_time} min"
            })
        
        return actions[:3]
    
    def _generate_flight_actions(self, top_flights: List[FlightOption]) -> List[Dict[str, Any]]:
        """Generate quick actions for flight booking"""
        actions = []
        
        for flight in top_flights:
            actions.append({
                "type": "book_flight",
                "text": f"Book {flight.airline} {flight.flight_number}",
                "flight_id": flight.id,
                "price": f"₹{flight.price:.0f}",
                "departure": flight.departure_time.strftime("%H:%M")
            })
        
        return actions[:3]
    
    def _generate_hotel_actions(self, top_hotels: List[HotelOption]) -> List[Dict[str, Any]]:
        """Generate quick actions for hotel booking"""
        actions = []
        
        for hotel in top_hotels:
            actions.append({
                "type": "book_hotel",
                "text": f"Book {hotel.name}",
                "hotel_id": hotel.id,
                "price": f"₹{hotel.price_per_night:.0f}/night",
                "rating": f"{hotel.rating}★"
            })
        
        return actions[:3]
    
    def _generate_train_actions(self, top_trains: List[TrainOption]) -> List[Dict[str, Any]]:
        """Generate quick actions for train booking"""
        actions = []
        
        for train in top_trains:
            actions.append({
                "type": "book_train",
                "text": f"Book {train.train_name}",
                "train_id": train.id,
                "price": f"₹{train.price:.0f}",
                "departure": train.departure_time.strftime("%H:%M")
            })
        
        return actions[:3]
    
    def _get_user_context(self, user_id: str) -> Dict[str, Any]:
        """Get user context and preferences"""
        return self.user_preferences.get(user_id, {
            "recent_bookings": [],
            "preferred_transport": [],
            "typical_budget": 1000,
            "home_location": "",
            "work_location": ""
        })
    
    def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]):
        """Update user preferences"""
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = {}
        
        self.user_preferences[user_id].update(preferences)
        logger.info(f"Updated travel preferences for user {user_id}")
    
    def get_booking_history(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's booking history"""
        bookings = self.booking_history.get(user_id, [])
        return bookings
    
    def clear_cache(self):
        """Clear API response cache"""
        self.cache.clear()
        self.cache_expiry.clear()
        logger.info("Travel agent cache cleared")

# Factory function
def create_travel_agent(openai_api_key: str, uber_client_id: str = None,
                       uber_client_secret: str = None, mmt_api_key: str = None) -> ComprehensiveTravelAgent:
    """Create and initialize the comprehensive travel agent"""
    return ComprehensiveTravelAgent(
        openai_api_key=openai_api_key,
        uber_client_id=uber_client_id,
        uber_client_secret=uber_client_secret,
        mmt_api_key=mmt_api_key
    )