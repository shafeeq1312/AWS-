# TravelGo - Unified Travel Booking Platform

![TravelGo](https://img.shields.io/badge/TravelGo-MARTBRIDGE-blue)
![Python](https://img.shields.io/badge/Python-3.9+-green)
![Flask](https://img.shields.io/badge/Flask-2.3+-orange)
![MongoDB](https://img.shields.io/badge/MongoDB-4.5+-green)

## 🏢 Organization: MARTBRIDGE

## 📌 Project Overview

**TravelGo** is a unified travel booking platform that solves the common problem of users having to visit multiple websites to book different travel services. With TravelGo, users can:

- ✈️ **Search & Book Flights** - Find domestic and international flights
- 🏨 **Book Hotels** - From budget stays to luxury accommodations
- 🚆 **Reserve Train Tickets** - Comfortable rail journeys
- 🚌 **Book Bus Seats** - Intercity and long-distance travel
- 📊 **Compare Prices** - See all options side by side
- 🔔 **Get Real-time Notifications** - Booking confirmations via email
- 👤 **Manage Profile & History** - All bookings in one place
- 📧 **Email Confirmations** - Automatic booking and cancellation emails
- 📄 **PDF Invoices** - Downloadable invoices for all bookings
- ❌ **Smart Cancellation** - Cancel bookings with automatic refund tracking
- 🔒 **Overbooking Prevention** - Real-time seat/room availability checks

## 🏗️ System Architecture

```
Frontend (HTML, CSS)
        ↓
Flask Backend (REST APIs)
        ↓
MongoDB (Database)
        ↓
Cloud Deployment (Render/Railway/AWS)
```

## 📂 Project Structure

```
travelgo/
│
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── config.py              # Configuration settings
│   ├── requirements.txt       # Python dependencies
│   │
│   ├── models/                # MongoDB models
│   │   ├── user_model.py
│   │   ├── flight_model.py
│   │   ├── hotel_model.py
│   │   ├── train_model.py
│   │   ├── bus_model.py
│   │   └── booking_model.py
│   │
│   ├── routes/                # API routes
│   │   ├── auth_routes.py
│   │   ├── flight_routes.py
│   │   ├── hotel_routes.py
│   │   ├── train_routes.py
│   │   ├── bus_routes.py
│   │   └── booking_routes.py
│   │
│   ├── services/              # Business logic services
│   │   ├── notification_service.py
│   │   ├── search_service.py
│   │   ├── invoice_service.py # PDF invoice generation
│   │   └── email_service.py   # Email notifications
│   │
│   ├── invoices/              # Generated PDF invoices
│   │
│   ├── static/
│   │   └── css/
│   │       └── style.css
│   │
│   └── templates/             # HTML templates
│       ├── base.html
│       ├── index.html
│       ├── login.html
│       ├── register.html
│       ├── dashboard.html
│       ├── flights.html
│       ├── hotels.html
│       ├── trains.html
│       ├── buses.html
│       ├── booking_history.html
│       └── ...
│
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- MongoDB (local or MongoDB Atlas)
- pip (Python package manager)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/travelgo.git
   cd travelgo
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   
   Create a `.env` file in the backend directory:
   ```env
   SECRET_KEY=your-secret-key-here
   MONGO_URI=mongodb://localhost:27017/travelgo
   FLASK_DEBUG=True
   
   # Email Configuration (for notifications)
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=your-app-password
   MAIL_DEFAULT_SENDER=noreply@travelgo.com
   ```
   
   **Note for Gmail:** Use an [App Password](https://support.google.com/accounts/answer/185833) instead of your regular password.

5. **Start MongoDB**
   
   Make sure MongoDB is running on your system:
   ```bash
   # If using local MongoDB
   mongod
   ```

6. **Run the application**
   ```bash
   python app.py
   ```

7. **Open in browser**
   
   Navigate to `http://localhost:5000`

## 🗄️ Database Collections

### Users
```json
{
  "_id": ObjectId,
  "name": "Mohamed",
  "email": "user@gmail.com",
  "password": "hashed_password",
  "created_at": Date
}
```

### Flights
```json
{
  "_id": ObjectId,
  "airline": "IndiGo",
  "provider_name": "IndiGo Airlines",
  "source": "Chennai",
  "destination": "Dubai",
  "price": 5500,
  "departure_time": "10:30 AM",
  "arrival_time": "2:30 PM",
  "departure_date": "2024-03-15",
  "total_seats": 180,
  "available_seats": 100
}
```

### Hotels
```json
{
  "_id": ObjectId,
  "name": "Grand Palace",
  "hotel_name": "Grand Palace Hotel",
  "city": "Dubai",
  "address": "Sheikh Zayed Road",
  "price_per_night": 4500,
  "rating": 4.5,
  "amenities": ["WiFi", "Pool", "Spa"],
  "check_in_date": "2024-03-15",
  "check_out_date": "2024-03-20",
  "total_rooms": 100,
  "available_rooms": 50
}
```

### Trains
```json
{
  "_id": ObjectId,
  "train_name": "Rajdhani Express",
  "provider_name": "Indian Railways",
  "train_number": "12951",
  "source": "Mumbai",
  "destination": "Delhi",
  "price": 1800,
  "departure_time": "4:00 PM",
  "departure_date": "2024-03-15",
  "total_seats": 500,
  "available_seats": 200
}
```

### Buses
```json
{
  "_id": ObjectId,
  "operator": "VRL Travels",
  "provider_name": "VRL Travels",
  "bus_type": "AC Sleeper",
  "source": "Bangalore",
  "destination": "Mumbai",
  "price": 1200,
  "departure_time": "8:00 PM",
  "departure_date": "2024-03-15",
  "total_seats": 40,
  "available_seats": 40
}
```

### Bookings
```json
{
  "_id": ObjectId,
  "booking_id": "TG123ABC",
  "user_id": ObjectId,
  "type": "flight",
  "reference_id": ObjectId,
  "passengers": 2,
  "total_price": 11000,
  "status": "confirmed",
  "booking_date": Date,
  "cancellation_date": null,
  "refund_status": null,
  "invoice_path": "/invoices/TG123ABC.pdf",
  "additional_info": {}
}
```

## 🔐 Core Features

### Authentication
- User Registration with email validation
- Secure Login with password hashing (bcrypt)
- Session management
- Logout functionality

### Search Engine
- Search by location/date/price
- Advanced filtering options
- Date-based search for all travel types
- Sorting capabilities
- Unified search across all services
- Real-time availability display

### Booking System
- Real-time availability checking
- **Overbooking Prevention** - Atomic seat/room decrease operations
- Instant booking confirmation
- Unique booking ID generation
- Booking history management
- Cancel booking option with seat restoration

### Invoice System
- **PDF Invoice Generation** - Professional invoices using ReportLab
- Automatic invoice creation on booking
- Download invoices from booking history
- Invoice attached to confirmation emails

### Email Notifications
- **Flask-Mail Integration** - Real email delivery
- Welcome email on registration
- Booking confirmation with PDF invoice attachment
- Cancellation confirmation with refund details
- HTML-formatted professional emails

### Cancellation & Refunds
- One-click cancellation from booking history
- Automatic seat/room restoration
- Refund status tracking (initiated/processing/completed)
- Cancellation confirmation email

### Price Comparison
- Compare prices across flights, trains, and buses
- Best deal highlighting
- Side-by-side comparison view

## ☁️ Cloud Deployment

### Deploy to Render

1. Push your code to GitHub
2. Create a new Web Service on [Render](https://render.com)
3. Connect your GitHub repository
4. Set build command: `pip install -r backend/requirements.txt`
5. Set start command: `cd backend && gunicorn app:app`
6. Add environment variables:
   - `SECRET_KEY`
   - `MONGO_URI` (use MongoDB Atlas)

### Deploy to Railway

1. Push your code to GitHub
2. Create a new project on [Railway](https://railway.app)
3. Connect your GitHub repository
4. Add MongoDB Atlas as environment variable
5. Deploy

### MongoDB Atlas Setup

1. Create a free cluster at [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create a database user
3. Whitelist IP addresses (use 0.0.0.0/0 for all)
4. Get connection string and add to environment variables

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, Flask |
| Database | MongoDB |
| Authentication | Flask Sessions, bcrypt |
| Email | Flask-Mail |
| PDF Generation | ReportLab |
| Icons | Font Awesome |
| Fonts | Google Fonts (Poppins) |
| Cloud | Render / Railway / AWS |

## 📝 API Endpoints

### Authentication
- `GET/POST /register` - User registration
- `GET/POST /login` - User login
- `GET /logout` - User logout

### Flights
- `GET /flights` - List/Search flights
- `GET /flights/<id>` - Flight details
- `GET/POST /flights/book/<id>` - Book flight

### Hotels
- `GET /hotels` - List/Search hotels
- `GET /hotels/<id>` - Hotel details
- `GET/POST /hotels/book/<id>` - Book hotel

### Trains
- `GET /trains` - List/Search trains
- `GET /trains/<id>` - Train details
- `GET/POST /trains/book/<id>` - Book train

### Buses
- `GET /buses` - List/Search buses
- `GET /buses/<id>` - Bus details
- `GET/POST /buses/book/<id>` - Book bus

### Bookings
- `GET /bookings` - Booking history
- `GET /bookings/<id>` - Booking details
- `POST /bookings/cancel/<id>` - Cancel booking (restores seats/rooms)
- `GET /bookings/download-invoice/<id>` - Download PDF invoice

### General
- `GET /` - Home page
- `GET /dashboard` - User dashboard
- `GET /search` - Unified search
- `GET /compare` - Price comparison

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 👥 Team

**Developed by MARTBRIDGE Organization**

---

Made with ❤️ for travelers everywhere
