"""Ordered proposal chain."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Link:
    number: int
    name: str
    variable: str
    frequency: str
    supplementary: bool = False
CHAIN = [Link(0,"Lunar nodal cycle","tide_year","annual",True),Link(1,"ENSO","roni","monthly"),Link(2,"Rainfall / drought","rain_anom, spi","monthly"),Link(3,"Floods / river flow","flood_dummy","annual/event"),Link(4,"Crop production","yield_anom","annual"),Link(5,"Food prices","food_cpi_sa, commodity idx","monthly"),Link(6,"CPI and policy rate","cpi_yoy, policy_rate","monthly")]
