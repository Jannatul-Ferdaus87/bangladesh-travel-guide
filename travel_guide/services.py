"""Implementations: file-backed destinations, budget estimates and recommendations."""
import json
from pathlib import Path
from .contracts import (DestinationRepository, TransportEstimator, StayEstimator,
                        SeasonAdvisor, TripRecommender)
from .models import TripBudget

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


class DestinationCatalog(DestinationRepository):
    def __init__(self, path):
        with Path(path).open(encoding="utf-8") as destination_file:
            self._places = json.load(destination_file)
        if not isinstance(self._places, list):
            raise ValueError("Destination file should contain a list")

    def all(self):
        return list(self._places)

    def find(self, query):
        query = query.casefold().strip()
        if not query:
            return self.all()
        return [place for place in self._places if query in " ".join(
            [place["name"], place["division"], place["district"], place["category"]] + place["attractions"]
        ).casefold()]

    def by_id(self, destination_id):
        return next((place for place in self._places if place["id"] == destination_id), None)


class TransportCostCalculator(TransportEstimator):
    """Uses example round-trip price bands stored with each place; not live fares."""
    def estimate(self, destination, travelers):
        minimum_fare, maximum_fare = destination["transport_roundtrip_bdt"]
        return minimum_fare * travelers, maximum_fare * travelers


class HotelCostCalculator(StayEstimator):
    """Simple room estimate. Two people share one room; ceiling division rounds up."""
    def estimate(self, destination, nights, travelers, style):
        if style not in ("budget", "midrange"):
            raise ValueError("Hotel type must be budget or midrange")
        rooms = (travelers + 1) // 2
        minimum_room_rate, maximum_room_rate = destination["hotel_per_room_bdt"][style]
        return rooms * nights * minimum_room_rate, rooms * nights * maximum_room_rate


class SeasonGuide(SeasonAdvisor):
    def advise(self, destination, month):
        if not 1 <= month <= 12:
            raise ValueError("Month must be between 1 and 12")
        if month in destination.get("good_months", []):
            return "Good general season for this destination."
        return "Outside suggested months; check conditions and access before travel."


class TripSuggestionService(TripRecommender):
    def __init__(self, transport, hotels):
        self.transport = transport
        self.hotels = hotels

    def recommend(self, destinations, month, budget, days, travelers):
        results = []
        for place in destinations:
            if place.get("special_access"):
                continue  # avoid automatically recommending regulated/conditional destinations
            transport_min, transport_max = self.transport.estimate(place, travelers)
            hotel_min, hotel_max = self.hotels.estimate(place, max(days - 1, 0), travelers, "budget")
            minimum_cost = transport_min + hotel_min + days * travelers * (place["food_per_person_day_bdt"][0] + place["local_per_person_day_bdt"][0])
            maximum_cost = transport_max + hotel_max + days * travelers * (place["food_per_person_day_bdt"][1] + place["local_per_person_day_bdt"][1])
            score = (60 if month in place["good_months"] else 25) + (30 if minimum_cost <= budget else 0)
            score += max(0, 10 - abs(days - place["suggested_days"]) * 5)
            results.append((score, minimum_cost, maximum_cost, place))
        return sorted(results, key=lambda x: (-x[0], x[1], x[3]["name"]))


class TravelPlanner:
    """Application layer depends on contracts, not particular data providers."""
    def __init__(self, repository: DestinationRepository, transport: TransportEstimator,
                 hotels: StayEstimator, seasons: SeasonAdvisor, recommender: TripRecommender):
        self.repository = repository
        self.transport = transport
        self.hotels = hotels
        self.seasons = seasons
        self.recommender = recommender

    def quote(self, destination, days, travelers, hotel_style="budget"):
        if days < 1 or travelers < 1:
            raise ValueError("Days and travelers must be positive")
        transport_min, transport_max = self.transport.estimate(destination, travelers)
        hotel_min, hotel_max = self.hotels.estimate(destination, days - 1, travelers, hotel_style)
        food_low, food_high = destination["food_per_person_day_bdt"]
        local_low, local_high = destination["local_per_person_day_bdt"]
        return TripBudget(destination["name"], travelers, days, transport_min, transport_max,
                              hotel_min, hotel_max, food_low * days * travelers,
                              food_high * days * travelers,
                              local_low * days * travelers, local_high * days * travelers)
