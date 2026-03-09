"""
Search Service Module
Provides unified search functionality across all travel options.
"""

class SearchService:
    """Service for unified search across all travel options with real-time availability."""
    
    def __init__(self, flight_model, hotel_model, train_model, bus_model):
        self.flight_model = flight_model
        self.hotel_model = hotel_model
        self.train_model = train_model
        self.bus_model = bus_model
    
    def search_travel(self, collection_type, source=None, destination=None, date=None, 
                      city=None, passengers=1, sort_by_price=True):
        """
        Reusable search function for any travel collection.
        
        Args:
            collection_type: 'flight', 'train', 'bus', or 'hotel'
            source: Source city/location (case insensitive)
            destination: Destination city/location (case insensitive)
            date: Departure/check-in date
            city: City for hotel search
            passengers: Number of passengers/rooms required
            sort_by_price: Sort results by price (lowest first)
        
        Returns:
            List of available options with seats/rooms > 0, sorted by price
        """
        results = []
        
        if collection_type == 'flight':
            results = self.flight_model.search_flights(
                source=source,
                destination=destination,
                departure_date=date,
                sort_by='price' if sort_by_price else 'departure_time',
                only_available=True
            )
            # Filter by required passengers
            results = [r for r in results if r.get('available_seats', 0) >= passengers]
            
        elif collection_type == 'train':
            results = self.train_model.search_trains(
                source=source,
                destination=destination,
                departure_date=date,
                sort_by='price' if sort_by_price else 'departure_time',
                only_available=True
            )
            results = [r for r in results if r.get('available_seats', 0) >= passengers]
            
        elif collection_type == 'bus':
            results = self.bus_model.search_buses(
                source=source,
                destination=destination,
                departure_date=date,
                sort_by='price' if sort_by_price else 'departure_time',
                only_available=True
            )
            results = [r for r in results if r.get('available_seats', 0) >= passengers]
            
        elif collection_type == 'hotel':
            results = self.hotel_model.search_hotels(
                city=city or destination,
                check_in_date=date,
                sort_by='price_per_night' if sort_by_price else 'rating',
                only_available=True
            )
            results = [r for r in results if r.get('available_rooms', 0) >= passengers]
        
        # Convert ObjectIds to strings for JSON serialization
        for r in results:
            r['_id'] = str(r['_id'])
        
        return results
    
    def search_all(self, source=None, destination=None, date=None, city=None, 
                   min_price=None, max_price=None, passengers=1):
        """Search across all travel options with unified filters."""
        results = {
            'flights': [],
            'hotels': [],
            'trains': [],
            'buses': []
        }
        
        # Search flights
        if source or destination:
            flights = self.flight_model.search_flights(
                source=source,
                destination=destination,
                departure_date=date,
                min_price=min_price,
                max_price=max_price,
                only_available=True
            )
            for f in flights:
                if f.get('available_seats', 0) >= passengers:
                    f['_id'] = str(f['_id'])
                    results['flights'].append(f)
        
        # Search hotels
        search_city = city or destination
        if search_city:
            hotels = self.hotel_model.search_hotels(
                city=search_city,
                check_in_date=date,
                min_price=min_price,
                max_price=max_price,
                only_available=True
            )
            for h in hotels:
                if h.get('available_rooms', 0) >= passengers:
                    h['_id'] = str(h['_id'])
                    results['hotels'].append(h)
        
        # Search trains
        if source or destination:
            trains = self.train_model.search_trains(
                source=source,
                destination=destination,
                departure_date=date,
                min_price=min_price,
                max_price=max_price,
                only_available=True
            )
            for t in trains:
                if t.get('available_seats', 0) >= passengers:
                    t['_id'] = str(t['_id'])
                    results['trains'].append(t)
        
        # Search buses
        if source or destination:
            buses = self.bus_model.search_buses(
                source=source,
                destination=destination,
                departure_date=date,
                min_price=min_price,
                max_price=max_price,
                only_available=True
            )
            for b in buses:
                if b.get('available_seats', 0) >= passengers:
                    b['_id'] = str(b['_id'])
                    results['buses'].append(b)
        
        return results
    
    def compare_prices(self, source, destination, date=None, min_price=None, max_price=None):
        """Compare prices across different travel modes."""
        results = self.search_all(
            source=source,
            destination=destination,
            date=date,
            min_price=min_price,
            max_price=max_price
        )
        
        comparison = []
        
        # Get cheapest flight
        if results['flights']:
            cheapest_flight = min(results['flights'], key=lambda x: x['price'])
            comparison.append({
                'type': 'Flight',
                'name': f"{cheapest_flight.get('provider_name', cheapest_flight.get('airline', 'N/A'))}",
                'price': cheapest_flight['price'],
                'details': f"{cheapest_flight['source']} → {cheapest_flight['destination']}",
                'departure': cheapest_flight.get('departure_time', 'N/A'),
                'date': cheapest_flight.get('departure_date', 'N/A'),
                'available': cheapest_flight.get('available_seats', 0),
                'id': cheapest_flight['_id']
            })
        
        # Get cheapest train
        if results['trains']:
            cheapest_train = min(results['trains'], key=lambda x: x['price'])
            comparison.append({
                'type': 'Train',
                'name': f"{cheapest_train.get('provider_name', cheapest_train.get('train_name', 'N/A'))} ({cheapest_train.get('train_number', '')})",
                'price': cheapest_train['price'],
                'details': f"{cheapest_train['source']} → {cheapest_train['destination']}",
                'departure': cheapest_train.get('departure_time', 'N/A'),
                'date': cheapest_train.get('departure_date', 'N/A'),
                'available': cheapest_train.get('available_seats', 0),
                'id': cheapest_train['_id']
            })
        
        # Get cheapest bus
        if results['buses']:
            cheapest_bus = min(results['buses'], key=lambda x: x['price'])
            comparison.append({
                'type': 'Bus',
                'name': f"{cheapest_bus.get('provider_name', cheapest_bus.get('operator', 'N/A'))} ({cheapest_bus.get('bus_type', '')})",
                'price': cheapest_bus['price'],
                'details': f"{cheapest_bus['source']} → {cheapest_bus['destination']}",
                'departure': cheapest_bus.get('departure_time', 'N/A'),
                'date': cheapest_bus.get('departure_date', 'N/A'),
                'available': cheapest_bus.get('available_seats', 0),
                'id': cheapest_bus['_id']
            })
        
        # Sort by price
        comparison.sort(key=lambda x: x['price'])
        
        return comparison
    
    def get_popular_destinations(self, limit=10):
        """Get popular destinations based on available options."""
        destinations = set()
        
        for flight in self.flight_model.get_all_flights(only_available=True):
            destinations.add(flight['destination'])
        
        for hotel in self.hotel_model.get_all_hotels(only_available=True):
            destinations.add(hotel['city'])
        
        for train in self.train_model.get_all_trains(only_available=True):
            destinations.add(train['destination'])
        
        for bus in self.bus_model.get_all_buses(only_available=True):
            destinations.add(bus['destination'])
        
        return list(destinations)[:limit]
    
    def get_deals(self, limit=6):
        """Get best deals across all categories (only available options)."""
        deals = []
        
        # Get cheapest flights
        flights = sorted(self.flight_model.get_all_flights(only_available=True), 
                        key=lambda x: x['price'])[:2]
        for f in flights:
            deals.append({
                'type': 'flight',
                'title': f"{f['source']} to {f['destination']}",
                'subtitle': f.get('provider_name', f.get('airline', 'N/A')),
                'price': f['price'],
                'available': f.get('available_seats', 0),
                'id': str(f['_id'])
            })
        
        # Get best rated hotels
        hotels = sorted(self.hotel_model.get_all_hotels(only_available=True), 
                       key=lambda x: x.get('rating', 0), reverse=True)[:2]
        for h in hotels:
            deals.append({
                'type': 'hotel',
                'title': h.get('hotel_name', h.get('name', 'N/A')),
                'subtitle': f"{h['city']} - ⭐ {h.get('rating', 'N/A')}",
                'price': h['price_per_night'],
                'available': h.get('available_rooms', 0),
                'id': str(h['_id'])
            })
        
        # Get cheapest trains
        trains = sorted(self.train_model.get_all_trains(only_available=True), 
                       key=lambda x: x['price'])[:1]
        for t in trains:
            deals.append({
                'type': 'train',
                'title': f"{t['source']} to {t['destination']}",
                'subtitle': t.get('provider_name', t.get('train_name', 'N/A')),
                'price': t['price'],
                'available': t.get('available_seats', 0),
                'id': str(t['_id'])
            })
        
        # Get cheapest buses
        buses = sorted(self.bus_model.get_all_buses(only_available=True), 
                      key=lambda x: x['price'])[:1]
        for b in buses:
            deals.append({
                'type': 'bus',
                'title': f"{b['source']} to {b['destination']}",
                'subtitle': f"{b.get('provider_name', b.get('operator', 'N/A'))} - {b.get('bus_type', '')}",
                'price': b['price'],
                'available': b.get('available_seats', 0),
                'id': str(b['_id'])
            })
        
        return deals[:limit]
