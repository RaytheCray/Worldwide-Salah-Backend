# Worldwide Salah - Backend API

Flask REST API for calculating Islamic prayer times, Qibla direction, and Ramadan schedules.

## Features

- Prayer time calculations using astronomical algorithms
- Multiple calculation methods (ISNA, MWL, Egyptian, Karachi, Makkah, Tehran)
- Hanafi and Standard Asr time calculations
- Qibla direction calculation
- Ramadan date and fasting schedule
- Monthly prayer timetables

## Installation

1. Clone the repository:
```bash
git clone https://github.com/YOUR_USERNAME/worldwide-salah-backend.git
cd worldwide-salah-backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the server:
```bash
python app.py
```

The API will be available at `http://localhost:5000`

## API Endpoints

### Get Prayer Times
**POST** `/api/prayer-times`

Request:
```json
{
  "latitude": 40.7128,
  "longitude": -74.0060,
  "date": "2025-11-18",
  "method": "ISNA",
  "asr_method": "standard"
}
```

### Get Monthly Prayers
**POST** `/api/monthly-prayers`

Request:
```json
{
  "latitude": 40.7128,
  "longitude": -74.0060,
  "year": 2025,
  "month": 11,
  "method": "ISNA",
  "asr_method": "standard"
}
```

### Get Ramadan Schedule
**POST** `/api/ramadan`

Request:
```json
{
  "latitude": 40.7128,
  "longitude": -74.0060,
  "hijri_year": 1448,
  "method": "ISNA"
}
```

Pick the Ramadan with `hijri_year`, or with `year` (the first Ramadan that starts in that Gregorian year).
With neither, the current or next Ramadan is returned. The response includes `hijri_year`, `has_previous`
and `has_next`. Dates come from the FCNA calendar in `utils/ramadan_dates.py`.

### Get Qibla Direction
**POST** `/api/qibla`

Request:
```json
{
  "latitude": 40.7128,
  "longitude": -74.0060
}
```

### Get Calculation Methods
**GET** `/api/calculation-methods`

### Health Check
**GET** `/api/health`

## Nearby Mosques
`/api/mosques` and `/api/mosques/nearby` look up mosques the first time an area is searched and store them in
the `mosques` table. The same area is served from the database for 30 days before it is refreshed.

- **Google Places** (Nearby Search, `type=mosque`) is used when `GOOGLE_API_KEY` is set
- **OpenStreetMap** (Overpass API, no key) is the fallback. Set `OVERPASS_URL` to use a different Overpass server

## Deployment

### Render + Neon (recommended)
The API runs on Render's free web service and the database on Neon's free PostgreSQL, which doesn't expire
(Render's free database is deleted after 30 days). `render.yaml` describes the web service.

1. Create a free project at https://neon.tech and copy its connection string (`postgresql://...?sslmode=require`)
2. Sign in at https://render.com with GitHub, choose **New → Blueprint**, and select this repository
3. Paste the Neon connection string as `DATABASE_URL` and your Google key as `GOOGLE_API_KEY`, then click **Apply**
4. On first start, `init_db.py` creates the tables from `schema.sql` (it skips this on later starts), applies
   migrations, and writes the Ramadan dates from `utils/ramadan_dates.py`
5. Your API is live at `https://<service-name>.onrender.com/api/health`

Notes:
- The free web service sleeps after ~15 minutes of inactivity; the first request afterwards takes up to a minute

### Other hosts
- Build command: `pip install -r requirements.txt`
- Start command: `python init_db.py && gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120`
- Set `DATABASE_URL` to your PostgreSQL connection string

## Environment Variables

- `FLASK_ENV`: development or production
- `PORT`: Server port (default: 5000)
- `DATABASE_URL`: PostgreSQL connection string (used instead of the `DB_*` variables when set)
- `HOST`: Server host (default: 0.0.0.0)
- `CORS_ORIGINS`: Allowed CORS origins

## License

MIT License