# utils/ramadan_dates.py - Ramadan dates from the Fiqh Council of North America (FCNA) calendar
#
# Source: https://fiqhcouncil.org/calendar/ (Islamic Calendar 1440-1467 AH). FCNA calculates the
# months: after conjunction, if somewhere on the globe the moon is at least 5° above the horizon
# and 8° from the sun at local sunset, the month begins the next day.
#
# init_db.py writes these rows into the ramadan_dates table on every start, so editing a date
# here and redeploying is all it takes to correct it.

# Days to move every Ramadan by (e.g. -1 to start and end each one a day earlier). The number
# of fasting days (29 or 30) doesn't change.
RAMADAN_DAY_SHIFT = 0

# (hijri_year, 1 Ramadan, 1 Shawwal = Eid al-Fitr), exactly as FCNA publishes them
FCNA_RAMADAN = [
    (1446, '2025-03-01', '2025-03-30'),
    (1447, '2026-02-18', '2026-03-20'),
    (1448, '2027-02-08', '2027-03-09'),
    (1449, '2028-01-28', '2028-02-26'),
    (1450, '2029-01-16', '2029-02-14'),
    (1451, '2030-01-05', '2030-02-04'),
    (1452, '2030-12-26', '2031-01-24'),  # second Ramadan of 2030
    (1453, '2031-12-15', '2032-01-14'),
    (1454, '2032-12-04', '2033-01-02'),
    (1455, '2033-11-23', '2033-12-23'),
    (1456, '2034-11-12', '2034-12-12'),
    (1457, '2035-11-01', '2035-12-01'),
    (1458, '2036-10-20', '2036-11-19'),
    (1459, '2037-10-10', '2037-11-08'),
    (1460, '2038-09-30', '2038-10-29'),
    (1461, '2039-09-19', '2039-10-19'),
    (1462, '2040-09-07', '2040-10-07'),
    (1463, '2041-08-28', '2041-09-26'),
]


def ramadan_rows():
    """(hijri_year, first day of fasting, last day of fasting) for each Ramadan, as dates"""
    from datetime import date, timedelta
    shift = timedelta(days=RAMADAN_DAY_SHIFT)
    return [
        (hijri, date.fromisoformat(start) + shift,
         date.fromisoformat(eid) - timedelta(days=1) + shift)
        for hijri, start, eid in FCNA_RAMADAN
    ]
