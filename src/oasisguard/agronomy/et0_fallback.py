import math

def hargreaves_et0(tmax_c: float, tmin_c: float, lat_deg: float, doy: int) -> float:
    """
    Hargreaves-Samani equation (1985) for reference ET (mm/day).
    ET0 = 0.0023 * Ra * (Tmean + 17.8) * sqrt(Tmax - Tmin)
    """
    tmean = (tmax_c + tmin_c) / 2.0
    tdelta = tmax_c - tmin_c
    if tdelta < 0:
        tdelta = 0.0
        
    # Ra (extraterrestrial radiation) calculation
    lat_rad = math.radians(lat_deg)
    # Inverse relative distance Earth-Sun
    dr = 1 + 0.033 * math.cos(2 * math.pi * doy / 365.0)
    # Solar declination
    delta = 0.409 * math.sin(2 * math.pi * doy / 365.0 - 1.39)
    # Sunset hour angle
    ws_arg = -math.tan(lat_rad) * math.tan(delta)
    # Clamp for poles/seasons
    ws_arg = max(-1.0, min(1.0, ws_arg))
    ws = math.acos(ws_arg)
    
    # Ra in MJ/m2/day
    Gsc = 0.0820  # Solar constant MJ/m2/min
    ra_mj = (24 * 60 / math.pi) * Gsc * dr * (
        ws * math.sin(lat_rad) * math.sin(delta) + 
        math.cos(lat_rad) * math.cos(delta) * math.sin(ws)
    )
    
    # Convert Ra from MJ/m2/day to mm/day equivalent (1 mm approx 2.45 MJ/m2)
    ra_mm = ra_mj / 2.45
    
    et0 = 0.0023 * ra_mm * (tmean + 17.8) * math.sqrt(tdelta)
    return max(0.0, et0)
