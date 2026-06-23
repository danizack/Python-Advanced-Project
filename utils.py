def compare_countries(country_a, country_b):
    """Isolates identical matching dates between two Country instances via set logic."""
    dates_a = {h.date: h for h in country_a.holidays}
    dates_b = {h.date: h for h in country_b.holidays}
    
    # Run rapid set intersection math across primary tracking keys
    overlapping_dates = set(dates_a.keys()) & set(dates_b.keys())
    
    shared = []
    for date in sorted(overlapping_dates):
        shared.append({
            "date": date,
            "country_a_holiday": dates_a[date].name,
            "country_b_holiday": dates_b[date].name
        })
    return shared

def save_to_file(filename, content_string):
    """Safely streams string outputs onto the physical disk drive sector."""
    with open(filename, "w", encoding="utf-8") as file:
        file.write(content_string)