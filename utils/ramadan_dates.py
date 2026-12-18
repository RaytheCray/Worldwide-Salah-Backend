# utils/ramadan_dates.py - First and last day of fasting for each Ramadan
#
# Generated from the Umm al-Qura calendar (hijridate package), with every Ramadan shifted
# one day earlier: start = 1 Ramadan - 1 day, end = 1 Shawwal - 2 days. The number of
# fasting days (29 or 30) is unchanged by the shift.
#
# init_db.py writes these rows into the ramadan_dates table on every start, so editing a
# date here and redeploying is all it takes to correct it.

# (hijri_year, first day of fasting, last day of fasting)
RAMADAN_DATES = [
    (1446, '2025-02-28', '2025-03-28'),  # 29 days
    (1447, '2026-02-17', '2026-03-18'),  # 30 days
    (1448, '2027-02-07', '2027-03-07'),  # 29 days
    (1449, '2028-01-27', '2028-02-24'),  # 29 days
    (1450, '2029-01-15', '2029-02-12'),  # 29 days
    (1451, '2030-01-04', '2030-02-02'),  # 30 days
    (1452, '2030-12-25', '2031-01-22'),  # 29 days - second Ramadan of 2030
    (1453, '2031-12-14', '2032-01-12'),  # 30 days
    (1454, '2032-12-03', '2032-12-31'),  # 29 days
    (1455, '2033-11-22', '2033-12-21'),  # 30 days
    (1456, '2034-11-11', '2034-12-10'),  # 30 days
    (1457, '2035-10-31', '2035-11-29'),  # 30 days
    (1458, '2036-10-19', '2036-11-17'),  # 30 days
    (1459, '2037-10-09', '2037-11-06'),  # 29 days
    (1460, '2038-09-29', '2038-10-27'),  # 29 days
    (1461, '2039-09-18', '2039-10-17'),  # 30 days
    (1462, '2040-09-06', '2040-10-05'),  # 30 days
    (1463, '2041-08-27', '2041-09-24'),  # 29 days
]
