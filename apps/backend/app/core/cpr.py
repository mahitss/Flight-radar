import math
from typing import Tuple, Optional

def NL(lat: float) -> int:
    """Calculate the number of longitude zones for a given latitude, per RTCA DO-260B."""
    lat_abs = abs(lat)
    if lat_abs >= 87.0:
        return 1
    try:
        a = 1.0 - math.cos(math.pi / 30.0)
        b = math.cos(math.radians(lat_abs)) ** 2
        c = 1.0 - (a / b)
        if c < -1.0 or c > 1.0:
            return 1
        return int(2.0 * math.pi / math.acos(c))
    except Exception:
        return 1

def encode_cpr(lat: float, lon: float, is_odd: bool) -> Tuple[int, int]:
    """
    Encode latitude and longitude into 17-bit CPR integers.
    is_odd: False for Even frame (i=0), True for Odd frame (i=1).
    """
    i = 1 if is_odd else 0
    dlat = 360.0 / (60.0 - i)
    
    # Calculate CPR Latitude (17 bits)
    yz = int(round((2**17) * ((lat % dlat) / dlat))) % (2**17)
    
    # Calculate CPR Longitude (17 bits)
    nl = NL(lat)
    dlon = 360.0 / max(1, nl - i)
    xz = int(round((2**17) * ((lon % dlon) / dlon))) % (2**17)
    
    return yz, xz

def decode_cpr(
    cpr_lat_even: int, cpr_lon_even: int,
    cpr_lat_odd: int, cpr_lon_odd: int,
    is_last_odd: bool
) -> Optional[Tuple[float, float]]:
    """
    Decode coordinates from a pair of Even and Odd 17-bit CPR values using Global CPR.
    Returns: (lat, lon) or None if decoding is impossible/corrupt.
    """
    # 17-bit scale
    c = 2**17
    
    lat_e = cpr_lat_even / c
    lat_o = cpr_lat_odd / c
    lon_e = cpr_lon_even / c
    lon_o = cpr_lon_odd / c
    
    # Solve for Latitude Index 'j'
    j = math.floor(59 * lat_e - 60 * lat_o + 0.5)
    
    # Reconstruct Latitudes
    dlat_e = 360.0 / 60.0
    dlat_o = 360.0 / 59.0
    
    lat_even_rec = dlat_e * ((j % 60) + lat_e)
    lat_odd_rec = dlat_o * ((j % 59) + lat_o)
    
    # Handle northern/southern hemispheres
    if lat_even_rec >= 270.0:
        lat_even_rec -= 360.0
    if lat_odd_rec >= 270.0:
        lat_odd_rec -= 360.0
        
    # Pick latitude based on the last frame received
    lat_res = lat_odd_rec if is_last_odd else lat_even_rec
    
    # Verify both frames lie in the same zone
    nl_e = NL(lat_even_rec)
    nl_o = NL(lat_odd_rec)
    if nl_e != nl_o:
        return None  # Latitude crossed a boundary, need next pair
        
    nl = nl_e
    
    # Reconstruct Longitude
    # Index 'm'
    m = math.floor(lon_e * (nl - 1) - lon_o * nl + 0.5)
    
    dlon_e = 360.0 / max(1, nl)
    dlon_o = 360.0 / max(1, nl - 1)
    
    if is_last_odd:
        lon_res = dlon_o * ((m % max(1, nl - 1)) + lon_o)
    else:
        lon_res = dlon_e * ((m % max(1, nl)) + lon_e)
        
    if lon_res >= 180.0:
        lon_res -= 360.0
        
    return round(lat_res, 6), round(lon_res, 6)
