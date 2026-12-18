# Using IslamicFinder API-compatible calculations

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
from utils.db import execute_query, get_connection
from utils.mosque_finder import find_nearby_mosques
import math
import requests

app = Flask(__name__)
CORS(app)

def calculate_prayer_times_accurate(lat, lon, date, method='ISNA', asr_method='standard'):
    """
    Calculate prayer times using the Aladhan API (free, reliable, accurate)
    This is what IslamicFinder and most apps use behind the scenes
    """
    try:
        # Format date
        date_str = date.strftime('%d-%m-%Y')
        
        # Method mapping to Aladhan API codes
        method_codes = {
            'ISNA': 2,
            'MWL': 3,
            'EGYPTIAN': 5,
            'KARACHI': 1,
            'MAKKAH': 4,
            'TEHRAN': 7
        }
        
        method_code = method_codes.get(method, 2)
        
        # School mapping (0 = Standard Shafi, 1 = Hanafi)
        school = 1 if asr_method == 'hanafi' else 0
        
        # Call Aladhan API
        url = f'https://api.aladhan.com/v1/timings/{date_str}'
        params = {
            'latitude': lat,
            'longitude': lon,
            'method': method_code,
            'school': school
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data['code'] == 200:
                timings = data['data']['timings']
                
                # Extract and format times (they come as HH:MM)
                times = {
                    'fajr': timings['Fajr'],
                    'sunrise': timings['Sunrise'],
                    'dhuhr': timings['Dhuhr'],
                    'asr': timings['Asr'],
                    'maghrib': timings['Maghrib'],
                    'isha': timings['Isha']
                }
                
                print(f"✅ Prayer times calculated via Aladhan API:")
                print(f"   Location: {lat:.4f}, {lon:.4f}")
                print(f"   Date: {date.strftime('%Y-%m-%d')}")
                print(f"   Method: {method}, Asr: {asr_method}")
                print(f"   Fajr: {times['fajr']}, Sunrise: {times['sunrise']}, Dhuhr: {times['dhuhr']}")
                print(f"   Asr: {times['asr']}, Maghrib: {times['maghrib']}, Isha: {times['isha']}")
                
                return times
            else:
                raise Exception(f"Aladhan API error: {data.get('data', 'Unknown error')}")
        else:
            raise Exception(f"HTTP error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Prayer time calculation error: {e}")
        import traceback
        traceback.print_exc()
        raise

def get_cached_prayer_times(lat, lon, date_str, method, asr_method):
    """Get cached prayer times from database"""
    try:
        # Round coordinates to 4 decimal places for cache matching
        lat = round(lat, 4)
        lon = round(lon, 4)
        
        query = """
            SELECT fajr_time, sunrise_time, dhuhr_time, asr_time, 
                   maghrib_time, isha_time
            FROM prayer_time_cache
            WHERE ROUND(CAST(latitude AS numeric), 4) = %s 
              AND ROUND(CAST(longitude AS numeric), 4) = %s 
              AND prayer_date = %s
              AND calculation_method = %s
              AND asr_method = %s
            LIMIT 1
        """
        
        result = execute_query(query, (lat, lon, date_str, method, asr_method), fetch_one=True)
        
        if result:
            return {
                'fajr': str(result['fajr_time'])[:-3] if result['fajr_time'] else '00:00',
                'sunrise': str(result['sunrise_time'])[:-3] if result['sunrise_time'] else '00:00',
                'dhuhr': str(result['dhuhr_time'])[:-3] if result['dhuhr_time'] else '00:00',
                'asr': str(result['asr_time'])[:-3] if result['asr_time'] else '00:00',
                'maghrib': str(result['maghrib_time'])[:-3] if result['maghrib_time'] else '00:00',
                'isha': str(result['isha_time'])[:-3] if result['isha_time'] else '00:00'
            }
    except Exception as e:
        print(f"⚠️ Cache lookup failed: {e}")
    
    return None

def cache_prayer_times(lat, lon, date_str, method, asr_method, times):
    """Cache calculated prayer times to database"""
    try:
        # Round coordinates to 4 decimal places
        lat = round(lat, 4)
        lon = round(lon, 4)
        
        query = """
            INSERT INTO prayer_time_cache 
            (latitude, longitude, calculation_method, asr_method, prayer_date,
             fajr_time, sunrise_time, dhuhr_time, asr_time, maghrib_time, isha_time)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (latitude, longitude, calculation_method, asr_method, prayer_date)
            DO UPDATE SET
                fajr_time = EXCLUDED.fajr_time,
                sunrise_time = EXCLUDED.sunrise_time,
                dhuhr_time = EXCLUDED.dhuhr_time,
                asr_time = EXCLUDED.asr_time,
                maghrib_time = EXCLUDED.maghrib_time,
                isha_time = EXCLUDED.isha_time
        """
        
        execute_query(query, (
            lat, lon, method, asr_method, date_str,
            times['fajr'], times['sunrise'], times['dhuhr'],
            times['asr'], times['maghrib'], times['isha']
        ))
        
        print(f"💾 Prayer times cached for {date_str}")
    except Exception as e:
        print(f"⚠️ Failed to cache prayer times: {e}")

ALADHAN_METHOD_CODES = {'ISNA': 2, 'MWL': 3, 'EGYPTIAN': 5, 'KARACHI': 1, 'MAKKAH': 4, 'TEHRAN': 7}

def fetch_month_prayer_times(lat, lon, year, month, method='ISNA', asr_method='standard'):
    """Prayer times for every day of a month from one Aladhan calendar request, keyed by YYYY-MM-DD"""
    response = requests.get(
        f'https://api.aladhan.com/v1/calendar/{year}/{month}',
        params={
            'latitude': lat,
            'longitude': lon,
            'method': ALADHAN_METHOD_CODES.get(method, 2),
            'school': 1 if asr_method == 'hanafi' else 0,
        },
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    if data.get('code') != 200:
        raise Exception(f"Aladhan API error: {data.get('data', 'Unknown error')}")

    month_times = {}
    for day in data['data']:
        timings = day['timings']
        # Calendar timings carry the time zone, e.g. "05:40 (EST)"
        clean = lambda name: timings[name].split(' ')[0]
        date_str = datetime.strptime(day['date']['gregorian']['date'], '%d-%m-%Y').strftime('%Y-%m-%d')
        month_times[date_str] = {
            'fajr': clean('Fajr'),
            'sunrise': clean('Sunrise'),
            'dhuhr': clean('Dhuhr'),
            'asr': clean('Asr'),
            'maghrib': clean('Maghrib'),
            'isha': clean('Isha'),
        }
    return month_times

def get_prayer_times_for_range(lat, lon, start_date, end_date, method='ISNA', asr_method='standard'):
    """
    Prayer times for each day from start_date to end_date, keyed by YYYY-MM-DD.
    Reads the cache in one query and fetches missing days a month at a time, so a
    30-day range takes a few requests instead of ~90.
    """
    rlat, rlon = round(lat, 4), round(lon, 4)
    times_by_date = {}

    try:
        rows = execute_query("""
            SELECT prayer_date, fajr_time, sunrise_time, dhuhr_time, asr_time, maghrib_time, isha_time
            FROM prayer_time_cache
            WHERE ROUND(CAST(latitude AS numeric), 4) = %s
              AND ROUND(CAST(longitude AS numeric), 4) = %s
              AND prayer_date BETWEEN %s AND %s
              AND calculation_method = %s
              AND asr_method = %s
        """, (rlat, rlon, start_date, end_date, method, asr_method))
        hhmm = lambda t: t.strftime('%H:%M') if t else '00:00'
        for row in rows:
            times_by_date[row['prayer_date'].strftime('%Y-%m-%d')] = {
                'fajr': hhmm(row['fajr_time']),
                'sunrise': hhmm(row['sunrise_time']),
                'dhuhr': hhmm(row['dhuhr_time']),
                'asr': hhmm(row['asr_time']),
                'maghrib': hhmm(row['maghrib_time']),
                'isha': hhmm(row['isha_time']),
            }
    except Exception as e:
        print(f"⚠️ Cache lookup failed: {e}")

    all_dates = []
    current = start_date
    while current <= end_date:
        all_dates.append(current)
        current += timedelta(days=1)

    missing = [d for d in all_dates if d.strftime('%Y-%m-%d') not in times_by_date]
    fetched = {}
    for year, month in sorted({(d.year, d.month) for d in missing}):
        fetched.update(fetch_month_prayer_times(lat, lon, year, month, method, asr_method))

    new_rows = []
    for d in missing:
        date_str = d.strftime('%Y-%m-%d')
        times = fetched[date_str]
        times_by_date[date_str] = times
        new_rows.append((rlat, rlon, method, asr_method, date_str,
                         times['fajr'], times['sunrise'], times['dhuhr'],
                         times['asr'], times['maghrib'], times['isha']))

    if new_rows:
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.executemany("""
                        INSERT INTO prayer_time_cache
                        (latitude, longitude, calculation_method, asr_method, prayer_date,
                         fajr_time, sunrise_time, dhuhr_time, asr_time, maghrib_time, isha_time)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (latitude, longitude, calculation_method, asr_method, prayer_date)
                        DO NOTHING
                    """, new_rows)
                conn.commit()
            print(f"💾 Cached prayer times for {len(new_rows)} days")
        except Exception as e:
            print(f"⚠️ Failed to cache prayer times: {e}")

    return times_by_date

# ============= PRAYER TIMES ROUTE =============

@app.route('/api/prayer-times', methods=['POST'])
def get_prayer_times():
    """Get prayer times for specific date and location"""
    data = request.json
    
    try:
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        date_str = data.get('date')
        method = data.get('method', 'ISNA')
        asr_method = data.get('asr_method', 'standard')
        bypass_cache = data.get('bypass_cache', False)
        
        # Parse date
        date = datetime.strptime(date_str, '%Y-%m-%d')
        
        # Check cache first (unless bypassed)
        if not bypass_cache:
            cached = get_cached_prayer_times(lat, lon, date_str, method, asr_method)
            if cached:
                print(f"📦 Serving cached prayer times for {date_str}")
                return jsonify({
                    'success': True,
                    'date': date_str,
                    'times': cached,
                    'method': method,
                    'asr_method': asr_method,
                    'cached': True
                })
        
        # Calculate new times using Aladhan API
        print(f"🔄 Calculating prayer times via Aladhan API for {date_str}")
        times = calculate_prayer_times_accurate(lat, lon, date, method, asr_method)
        
        # Cache the results
        cache_prayer_times(lat, lon, date_str, method, asr_method, times)
        
        return jsonify({
            'success': True,
            'date': date_str,
            'times': times,
            'method': method,
            'asr_method': asr_method,
            'cached': False
        })
        
    except Exception as e:
        print(f"❌ Prayer times error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= MONTHLY PRAYERS ROUTE =============

@app.route('/api/monthly-prayers', methods=['POST'])
def get_monthly_prayers():
    """Get prayer times for entire month"""
    data = request.json
    
    try:
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        year = int(data.get('year'))
        month = int(data.get('month'))
        method = data.get('method', 'ISNA')
        asr_method = data.get('asr_method', 'standard')
        
        import calendar
        num_days = calendar.monthrange(year, month)[1]
        
        prayers = []
        for day in range(1, num_days + 1):
            date = datetime(year, month, day)
            date_str = date.strftime('%Y-%m-%d')
            
            # Check cache first
            cached = get_cached_prayer_times(lat, lon, date_str, method, asr_method)
            if cached:
                times = cached
            else:
                times = calculate_prayer_times_accurate(lat, lon, date, method, asr_method)
                cache_prayer_times(lat, lon, date_str, method, asr_method, times)
            
            prayers.append({
                'day': day,
                'date': date_str,
                'times': times
            })
        
        return jsonify({
            'success': True,
            'year': year,
            'month': month,
            'prayers': prayers
        })
        
    except Exception as e:
        print(f"❌ Monthly prayers error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= RAMADAN ROUTE =============

@app.route('/api/ramadan', methods=['POST'])
def get_ramadan():
    """Get Ramadan fasting schedule"""
    data = request.json
    
    try:
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        method = data.get('method', 'ISNA')

        # Pick the Ramadan by Hijri year, by the Gregorian year it starts in (the first one,
        # when a year has two, as 2030 does), or else the current/next one
        if data.get('hijri_year') is not None:
            where, params = 'hijri_year = %s', (int(data['hijri_year']),)
            label = f"{int(data['hijri_year'])} AH"
        elif data.get('year') is not None:
            where, params = 'gregorian_year = %s', (int(data['year']),)
            label = str(int(data['year']))
        else:
            where, params = 'end_date >= CURRENT_DATE', ()
            label = 'the coming year'

        query = f"""
            SELECT hijri_year, start_date, end_date,
                   EXISTS (SELECT 1 FROM ramadan_dates p WHERE p.hijri_year = r.hijri_year - 1) AS has_previous,
                   EXISTS (SELECT 1 FROM ramadan_dates n WHERE n.hijri_year = r.hijri_year + 1) AS has_next
            FROM ramadan_dates r
            WHERE {where}
            ORDER BY start_date
            LIMIT 1
        """
        ramadan_dates = execute_query(query, params, fetch_one=True)

        if not ramadan_dates:
            return jsonify({
                'success': False,
                'error': f'Ramadan dates not found for {label}'
            }), 404

        start_date = ramadan_dates['start_date']
        end_date = ramadan_dates['end_date']
        year = start_date.year
        
        # Islamic lunar months have at most 30 days
        end_date = min(end_date, start_date + timedelta(days=29))
        times_by_date = get_prayer_times_for_range(lat, lon, start_date, end_date, method, 'standard')

        # Calculate fasting times for each day
        fasting_schedule = []
        current_date = start_date
        day_num = 1

        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            times = times_by_date[date_str]

            fasting_schedule.append({
                'day': day_num,
                'date': date_str,
                'suhoor_end': times['fajr'],
                'iftar_time': times['maghrib']
            })
            
            current_date += timedelta(days=1)
            day_num += 1

        # Ensure we have 29 or 30 days (never more)
        if len(fasting_schedule) > 30:
            fasting_schedule = fasting_schedule[:30]

        return jsonify({
            'success': True,
            'year': year,
            'hijri_year': ramadan_dates['hijri_year'],
            'has_previous': ramadan_dates['has_previous'],
            'has_next': ramadan_dates['has_next'],
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'fasting_schedule': fasting_schedule
        })
        
    except Exception as e:
        print(f"❌ Ramadan error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= QIBLA ROUTE =============

@app.route('/api/qibla', methods=['POST'])
def get_qibla():
    """Calculate Qibla direction"""
    data = request.json
    
    try:
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        
        # Kaaba coordinates
        kaaba_lat = 21.4225
        kaaba_lon = 39.8262
        
        # Calculate qibla direction
        lat_rad = math.radians(lat)
        lon_rad = math.radians(lon)
        kaaba_lat_rad = math.radians(kaaba_lat)
        kaaba_lon_rad = math.radians(kaaba_lon)
        
        dlon = kaaba_lon_rad - lon_rad
        y = math.sin(dlon) * math.cos(kaaba_lat_rad)
        x = math.cos(lat_rad) * math.sin(kaaba_lat_rad) - \
            math.sin(lat_rad) * math.cos(kaaba_lat_rad) * math.cos(dlon)
        
        qibla = math.degrees(math.atan2(y, x))
        qibla = (qibla + 360) % 360
        
        return jsonify({
            'success': True,
            'qibla_direction': round(qibla, 2)
        })
        
    except Exception as e:
        print(f"❌ Qibla error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= MOSQUES ROUTE (POST) =============

@app.route('/api/mosques', methods=['POST'])
def get_mosques():
    """Get nearby mosques"""
    data = request.json
    
    try:
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        radius = float(data.get('radius', 10.0))
        
        mosques = find_nearby_mosques(lat, lon, radius)
        
        return jsonify({
            'success': True,
            'mosques': mosques if mosques else []
        })
        
    except Exception as e:
        print(f"❌ Mosques error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= MOSQUES ROUTE (GET) =============

@app.route('/api/mosques/nearby', methods=['GET'])
def get_mosques_nearby_get():
    """Get nearby mosques (GET method for compatibility)"""
    try:
        lat = float(request.args.get('lat'))
        lng = float(request.args.get('lng'))
        radius = float(request.args.get('radius', 10.0))
        
        mosques = find_nearby_mosques(lat, lng, radius)
        
        return jsonify({
            'success': True,
            'mosques': mosques if mosques else []
        })
        
    except Exception as e:
        print(f"❌ Mosques error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400

# ============= HEALTH CHECK =============

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'version': '1.0',
        'calculation_method': 'Aladhan API'
    })

# ============= CALCULATION METHODS =============

@app.route('/api/calculation-methods', methods=['GET'])
def get_calculation_methods():
    """Get available calculation methods"""
    return jsonify({
        'success': True,
        'methods': ['ISNA', 'MWL', 'EGYPTIAN', 'KARACHI', 'MAKKAH', 'TEHRAN']
    })

if __name__ == '__main__':
    print('🚀 Starting Worldwide Salah API...')
    print('📍 Prayer time calculation: ENABLED (Aladhan API)')
    print('🕌 Mosque queries: ENABLED')
    print('💾 PostgreSQL caching: ENABLED')
    app.run(host='0.0.0.0', port=5000, debug=True)