"""Orthographic globe projection for public natural-hazard observations."""
from math import radians,sin,cos


def project(longitude,latitude,centre_longitude=0,centre_latitude=20):
    """Unit sphere x/y and front-hemisphere visibility; y increases downward."""
    lon=radians(longitude-centre_longitude)
    lat=radians(latitude)
    origin=radians(centre_latitude)
    x=cos(lat)*sin(lon)
    y=-(cos(origin)*sin(lat)-sin(origin)*cos(lat)*cos(lon))
    depth=sin(origin)*sin(lat)+cos(origin)*cos(lat)*cos(lon)
    return x,y,depth>=-1e-10


def visible_segments(points,centre_lon,centre_lat):
    """Draw only adjacent front-facing points; no spurious far-side lines."""
    previous=None
    for lon,lat in points:
        x,y,visible=project(lon,lat,centre_lon,centre_lat)
        if visible and previous is not None:
            yield previous,(x,y)
        previous=(x,y) if visible else None
