"""
Real-time Order Tracking Service for FinVoice
Advanced web scraping for live order status across all platforms
"""

import os
import json
import logging
import asyncio
import time
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import requests
from bs4 import BeautifulSoup

from .browser_automation import get_commerce_engine
from models.database import get_db_manager

logger = logging.getLogger(__name__)

@dataclass
class TrackingUpdate:
    timestamp: datetime
    status: str
    description: str
    location: Optional[str] = None
    eta: Optional[str] = None
    driver_info: Optional[Dict[str, Any]] = None

@dataclass
class OrderTrackingData:
    order_id: str
    platform: str
    current_status: str
    progress_percentage: int
    estimated_delivery: str
    updates: List[TrackingUpdate]
    metadata: Dict[str, Any]

class OrderTrackingService:
    """Real-time order tracking with intelligent scraping"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.commerce_engine = get_commerce_engine()
        self.tracking_cache = {}  # Cache tracking data
        self.active_trackers = {}  # Active tracking sessions
        
        # Platform-specific tracking configurations
        self.platform_configs = {
            'zomato': {
                'base_url': 'https://www.zomato.com',
                'order_url_pattern': '/orders/{order_id}',
                'status_selector': '[data-testid="order-status"]',
                'eta_selector': '[data-testid="delivery-eta"]',
                'progress_selector': '[data-testid="order-progress"]',
                'updates_selector': '[data-testid="status-update"]',
                'driver_selector': '[data-testid="driver-info"]'
            },
            'swiggy': {
                'base_url': 'https://www.swiggy.com',
                'order_url_pattern': '/my-account/orders/{order_id}',
                'status_selector': '.order-status',
                'eta_selector': '.delivery-time',
                'progress_selector': '.order-progress',
                'updates_selector': '.status-timeline li',
                'driver_selector': '.driver-details'
            },
            'uber': {
                'base_url': 'https://m.uber.com',
                'order_url_pattern': '/trips/{trip_id}',
                'status_selector': '.trip-status',
                'eta_selector': '.arrival-time',
                'progress_selector': '.trip-progress',
                'updates_selector': '.trip-updates .update',
                'driver_selector': '.driver-card'
            },
            'ola': {
                'base_url': 'https://book.olacabs.com',
                'order_url_pattern': '/rides/{ride_id}',
                'status_selector': '.ride-status',
                'eta_selector': '.eta-time',
                'progress_selector': '.ride-progress',
                'updates_selector': '.status-updates .update',
                'driver_selector': '.driver-info'
            },
            'amazon': {
                'base_url': 'https://www.amazon.in',
                'order_url_pattern': '/gp/your-account/order-details?orderID={order_id}',
                'status_selector': '.delivery-box .a-size-medium',
                'eta_selector': '.delivery-date',
                'progress_selector': '.shipment-progress',
                'updates_selector': '.shipment-updates .update',
                'driver_selector': None  # Amazon doesn't show driver info
            },
            'flipkart': {
                'base_url': 'https://www.flipkart.com',
                'order_url_pattern': '/account/orders/{order_id}',
                'status_selector': '.order-status-value',
                'eta_selector': '.delivery-date',
                'progress_selector': '.order-progress-bar',
                'updates_selector': '.order-timeline .timeline-item',
                'driver_selector': None
            }
        }
    
    async def start_tracking(self, order_id: str, platform: str, external_order_id: str = None) -> Dict[str, Any]:
        """Start real-time tracking for an order"""
        try:
            tracking_key = f"{platform}:{order_id}"
            
            # Get initial tracking data
            tracking_data = await self._scrape_order_status(platform, external_order_id or order_id)
            
            if not tracking_data:
                return {
                    'success': False,
                    'message': 'Failed to initialize order tracking',
                    'order_id': order_id
                }
            
            # Store in tracking cache
            self.tracking_cache[tracking_key] = {
                'data': tracking_data,
                'last_updated': time.time(),
                'active': True
            }
            
            # Start background tracking for active orders
            if tracking_data.current_status not in ['delivered', 'cancelled', 'completed']:
                asyncio.create_task(self._background_track_order(tracking_key, platform, external_order_id or order_id))
            
            # Store initial tracking in database
            self.db_manager.store_order_tracking(order_id, asdict(tracking_data))
            
            return {
                'success': True,
                'tracking_data': asdict(tracking_data),
                'message': f'Tracking started for order {order_id}',
                'real_time': True
            }
            
        except Exception as e:
            logger.error(f"Failed to start tracking for {order_id}: {e}")
            return {
                'success': False,
                'message': 'Failed to start order tracking',
                'error': str(e)
            }
    
    async def get_tracking_status(self, order_id: str, platform: str, force_refresh: bool = False) -> Dict[str, Any]:
        """Get current tracking status (cached or fresh)"""
        try:
            tracking_key = f"{platform}:{order_id}"
            
            # Check cache first
            if not force_refresh and tracking_key in self.tracking_cache:
                cached_data = self.tracking_cache[tracking_key]
                if time.time() - cached_data['last_updated'] < 60:  # 1 minute cache
                    return {
                        'success': True,
                        'tracking_data': cached_data['data'],
                        'from_cache': True
                    }
            
            # Get fresh data
            external_order_id = self.db_manager.get_external_order_id(order_id)
            tracking_data = await self._scrape_order_status(platform, external_order_id or order_id)
            
            if not tracking_data:
                # Return cached data if available
                if tracking_key in self.tracking_cache:
                    return {
                        'success': True,
                        'tracking_data': self.tracking_cache[tracking_key]['data'],
                        'from_cache': True,
                        'message': 'Using cached data due to scraping error'
                    }
                else:
                    return {
                        'success': False,
                        'message': 'No tracking data available'
                    }
            
            # Update cache and database
            self.tracking_cache[tracking_key] = {
                'data': tracking_data,
                'last_updated': time.time(),
                'active': tracking_data.current_status not in ['delivered', 'cancelled', 'completed']
            }
            
            self.db_manager.store_order_tracking(order_id, asdict(tracking_data))
            
            return {
                'success': True,
                'tracking_data': asdict(tracking_data),
                'from_cache': False
            }
            
        except Exception as e:
            logger.error(f"Failed to get tracking status for {order_id}: {e}")
            return {
                'success': False,
                'message': 'Failed to get tracking status',
                'error': str(e)
            }
    
    async def _scrape_order_status(self, platform: str, order_id: str) -> Optional[OrderTrackingData]:
        """Scrape order status from platform"""
        config = self.platform_configs.get(platform)
        if not config:
            logger.error(f"Platform {platform} not supported for tracking")
            return None
        
        browser = await self.commerce_engine.browser_pool.get_browser()
        try:
            # Navigate to order page
            order_url = config['base_url'] + config['order_url_pattern'].format(order_id=order_id)
            browser.get(order_url)
            await asyncio.sleep(3)
            
            # Extract tracking information
            tracking_data = await self._extract_tracking_data(browser, platform, config, order_id)
            
            return tracking_data
            
        except Exception as e:
            logger.error(f"Scraping failed for {platform} order {order_id}: {e}")
            return None
        finally:
            await self.commerce_engine.browser_pool.return_browser(browser)
    
    async def _extract_tracking_data(self, browser: webdriver.Chrome, platform: str, 
                                   config: Dict[str, Any], order_id: str) -> Optional[OrderTrackingData]:
        """Extract tracking data from browser"""
        try:
            # Extract current status
            current_status = await self._extract_status(browser, config['status_selector'])
            
            # Extract ETA
            eta = await self._extract_eta(browser, config['eta_selector'])
            
            # Calculate progress percentage
            progress = await self._calculate_progress(browser, config['progress_selector'], current_status)
            
            # Extract status updates
            updates = await self._extract_updates(browser, config['updates_selector'])
            
            # Extract driver info (if available)
            driver_info = None
            if config['driver_selector']:
                driver_info = await self._extract_driver_info(browser, config['driver_selector'])
            
            # Normalize status
            normalized_status = self._normalize_status(current_status, platform)
            
            return OrderTrackingData(
                order_id=order_id,
                platform=platform,
                current_status=normalized_status,
                progress_percentage=progress,
                estimated_delivery=eta or "Calculating...",
                updates=updates,
                metadata={
                    'raw_status': current_status,
                    'driver_info': driver_info,
                    'scraped_at': datetime.now().isoformat(),
                    'platform_url': browser.current_url
                }
            )
            
        except Exception as e:
            logger.error(f"Data extraction failed: {e}")
            return None
    
    async def _extract_status(self, browser: webdriver.Chrome, selector: str) -> str:
        """Extract current order status"""
        try:
            status_elem = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            return status_elem.text.strip()
        except (TimeoutException, NoSuchElementException):
            return "Status unavailable"
    
    async def _extract_eta(self, browser: webdriver.Chrome, selector: str) -> Optional[str]:
        """Extract estimated delivery time"""
        try:
            eta_elem = browser.find_element(By.CSS_SELECTOR, selector)
            eta_text = eta_elem.text.strip()
            
            # Parse different ETA formats
            if re.search(r'\d+\s*min', eta_text, re.IGNORECASE):
                return eta_text
            elif re.search(r'\d{1,2}:\d{2}', eta_text):
                return eta_text
            elif re.search(r'by\s+\d{1,2}:\d{2}', eta_text, re.IGNORECASE):
                return eta_text
            
            return eta_text
            
        except (NoSuchElementException, TimeoutException):
            return None
    
    async def _calculate_progress(self, browser: webdriver.Chrome, selector: str, status: str) -> int:
        """Calculate progress percentage"""
        try:
            # Try to find progress bar
            progress_elem = browser.find_element(By.CSS_SELECTOR, selector)
            
            # Check for data attributes
            if progress_elem.get_attribute('data-progress'):
                return int(progress_elem.get_attribute('data-progress'))
            
            # Check for style width
            style = progress_elem.get_attribute('style')
            if style and 'width:' in style:
                width_match = re.search(r'width:\s*(\d+)%', style)
                if width_match:
                    return int(width_match.group(1))
            
            # Check for aria-valuenow
            if progress_elem.get_attribute('aria-valuenow'):
                return int(progress_elem.get_attribute('aria-valuenow'))
                
        except (NoSuchElementException, TimeoutException, ValueError):
            pass
        
        # Fallback: estimate progress based on status
        return self._estimate_progress_from_status(status)
    
    def _estimate_progress_from_status(self, status: str) -> int:
        """Estimate progress based on status text"""
        status_lower = status.lower()
        
        if any(word in status_lower for word in ['placed', 'confirmed', 'received']):
            return 10
        elif any(word in status_lower for word in ['preparing', 'cooking', 'packing']):
            return 35
        elif any(word in status_lower for word in ['ready', 'picked', 'dispatched']):
            return 60
        elif any(word in status_lower for word in ['out for delivery', 'on the way']):
            return 85
        elif any(word in status_lower for word in ['delivered', 'completed']):
            return 100
        elif any(word in status_lower for word in ['cancelled', 'failed']):
            return 0
        else:
            return 25  # Default
    
    async def _extract_updates(self, browser: webdriver.Chrome, selector: str) -> List[TrackingUpdate]:
        """Extract status update timeline"""
        updates = []
        try:
            update_elements = browser.find_elements(By.CSS_SELECTOR, selector)
            
            for elem in update_elements[:10]:  # Limit to 10 updates
                try:
                    text = elem.text.strip()
                    if not text:
                        continue
                    
                    # Parse timestamp and description
                    time_match = re.search(r'(\d{1,2}:\d{2})', text)
                    timestamp_str = time_match.group(1) if time_match else ""
                    
                    # Remove timestamp from description
                    description = re.sub(r'\d{1,2}:\d{2}\s*[AP]M?', '', text).strip()
                    
                    # Parse date if available
                    date_match = re.search(r'(\d{1,2}/\d{1,2})', text)
                    
                    # Create timestamp
                    if timestamp_str:
                        try:
                            today = datetime.now().date()
                            time_obj = datetime.strptime(timestamp_str, '%H:%M').time()
                            timestamp = datetime.combine(today, time_obj)
                        except ValueError:
                            timestamp = datetime.now()
                    else:
                        timestamp = datetime.now()
                    
                    updates.append(TrackingUpdate(
                        timestamp=timestamp,
                        status=self._extract_status_from_update(description),
                        description=description
                    ))
                    
                except Exception as e:
                    logger.error(f"Failed to parse update: {e}")
                    continue
            
            return sorted(updates, key=lambda x: x.timestamp, reverse=True)
            
        except (NoSuchElementException, TimeoutException):
            return []
    
    def _extract_status_from_update(self, description: str) -> str:
        """Extract status from update description"""
        desc_lower = description.lower()
        
        if any(word in desc_lower for word in ['placed', 'confirmed']):
            return 'confirmed'
        elif any(word in desc_lower for word in ['preparing', 'cooking']):
            return 'preparing'
        elif any(word in desc_lower for word in ['ready', 'picked']):
            return 'ready'
        elif any(word in desc_lower for word in ['out for delivery', 'dispatched']):
            return 'out_for_delivery'
        elif any(word in desc_lower for word in ['delivered', 'completed']):
            return 'delivered'
        else:
            return 'in_progress'
    
    async def _extract_driver_info(self, browser: webdriver.Chrome, selector: str) -> Optional[Dict[str, Any]]:
        """Extract driver/delivery person information"""
        try:
            driver_elem = browser.find_element(By.CSS_SELECTOR, selector)
            
            # Extract driver name
            name = ""
            try:
                name_elem = driver_elem.find_element(By.CSS_SELECTOR, '.driver-name, .name, h4, h5')
                name = name_elem.text.strip()
            except NoSuchElementException:
                pass
            
            # Extract phone number
            phone = ""
            try:
                phone_elem = driver_elem.find_element(By.CSS_SELECTOR, '.phone, .contact, [href^="tel:"]')
                phone = phone_elem.text.strip()
            except NoSuchElementException:
                pass
            
            # Extract vehicle info
            vehicle = ""
            try:
                vehicle_elem = driver_elem.find_element(By.CSS_SELECTOR, '.vehicle, .bike, .car')
                vehicle = vehicle_elem.text.strip()
            except NoSuchElementException:
                pass
            
            if name or phone or vehicle:
                return {
                    'name': name,
                    'phone': phone,
                    'vehicle': vehicle
                }
            
        except (NoSuchElementException, TimeoutException):
            pass
        
        return None
    
    def _normalize_status(self, raw_status: str, platform: str) -> str:
        """Normalize status across platforms"""
        status_lower = raw_status.lower()
        
        # Common status mappings
        if any(word in status_lower for word in ['placed', 'confirmed', 'accepted']):
            return 'confirmed'
        elif any(word in status_lower for word in ['preparing', 'cooking', 'processing']):
            return 'preparing'
        elif any(word in status_lower for word in ['ready', 'packed', 'picked']):
            return 'ready'
        elif any(word in status_lower for word in ['out for delivery', 'on the way', 'dispatched']):
            return 'out_for_delivery'
        elif any(word in status_lower for word in ['delivered', 'completed', 'arrived']):
            return 'delivered'
        elif any(word in status_lower for word in ['cancelled', 'rejected', 'failed']):
            return 'cancelled'
        else:
            return 'in_progress'
    
    async def _background_track_order(self, tracking_key: str, platform: str, order_id: str):
        """Background task to continuously track an order"""
        try:
            update_interval = 60  # 1 minute
            max_duration = 3600 * 4  # 4 hours max tracking
            start_time = time.time()
            
            while tracking_key in self.tracking_cache and self.tracking_cache[tracking_key]['active']:
                if time.time() - start_time > max_duration:
                    break
                
                await asyncio.sleep(update_interval)
                
                # Get fresh tracking data
                tracking_data = await self._scrape_order_status(platform, order_id)
                
                if tracking_data:
                    # Update cache
                    old_data = self.tracking_cache[tracking_key]['data']
                    self.tracking_cache[tracking_key] = {
                        'data': tracking_data,
                        'last_updated': time.time(),
                        'active': tracking_data.current_status not in ['delivered', 'cancelled', 'completed']
                    }
                    
                    # Store in database
                    self.db_manager.store_order_tracking(order_id, asdict(tracking_data))
                    
                    # Check for status change
                    if old_data.current_status != tracking_data.current_status:
                        logger.info(f"Status changed for {order_id}: {old_data.current_status} -> {tracking_data.current_status}")
                        
                        # Notify user about status change (would integrate with notification system)
                        await self._notify_status_change(order_id, old_data.current_status, tracking_data.current_status)
                    
                    # Stop tracking if order is completed
                    if not self.tracking_cache[tracking_key]['active']:
                        break
                else:
                    # Increase interval on error
                    update_interval = min(update_interval * 1.5, 300)  # Max 5 minutes
                    
        except Exception as e:
            logger.error(f"Background tracking failed for {tracking_key}: {e}")
        finally:
            # Clean up
            if tracking_key in self.tracking_cache:
                self.tracking_cache[tracking_key]['active'] = False
    
    async def _notify_status_change(self, order_id: str, old_status: str, new_status: str):
        """Notify user about status change"""
        try:
            # This would integrate with the notification system
            notification_data = {
                'order_id': order_id,
                'old_status': old_status,
                'new_status': new_status,
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"Status change notification: {notification_data}")
            
            # Store notification for user
            # self.db_manager.create_notification(user_id, notification_data)
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    def stop_tracking(self, order_id: str, platform: str):
        """Stop tracking an order"""
        tracking_key = f"{platform}:{order_id}"
        if tracking_key in self.tracking_cache:
            self.tracking_cache[tracking_key]['active'] = False
            logger.info(f"Stopped tracking {order_id}")
    
    def get_active_trackings(self) -> List[Dict[str, Any]]:
        """Get list of actively tracked orders"""
        active_orders = []
        for tracking_key, cache_data in self.tracking_cache.items():
            if cache_data['active']:
                tracking_data = cache_data['data']
                active_orders.append({
                    'order_id': tracking_data.order_id,
                    'platform': tracking_data.platform,
                    'status': tracking_data.current_status,
                    'progress': tracking_data.progress_percentage,
                    'last_updated': cache_data['last_updated']
                })
        
        return active_orders

# Global instance
tracking_service: Optional[OrderTrackingService] = None

def get_tracking_service() -> OrderTrackingService:
    """Get global tracking service instance"""
    global tracking_service
    if tracking_service is None:
        tracking_service = OrderTrackingService()
    return tracking_service