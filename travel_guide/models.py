"""Simple models for destination search and trip estimates."""
from dataclasses import dataclass


@dataclass(frozen=True)
class TripBudget:
    destination: str
    travelers: int
    days: int
    transport_low: int
    transport_high: int
    hotel_low: int
    hotel_high: int
    food_low: int
    food_high: int
    local_low: int
    local_high: int

    @property
    def minimum(self):
        return self.transport_low + self.hotel_low + self.food_low + self.local_low

    @property
    def maximum(self):
        return self.transport_high + self.hotel_high + self.food_high + self.local_high
