"""Interface contracts used by the travel guide."""
from abc import ABC, abstractmethod


class DestinationRepository(ABC):
    @abstractmethod
    def all(self): ...

    @abstractmethod
    def find(self, query): ...

    @abstractmethod
    def by_id(self, destination_id): ...


class TransportEstimator(ABC):
    @abstractmethod
    def estimate(self, destination, travelers): ...


class StayEstimator(ABC):
    @abstractmethod
    def estimate(self, destination, nights, travelers, style): ...


class SeasonAdvisor(ABC):
    @abstractmethod
    def advise(self, destination, month): ...


class TripRecommender(ABC):
    @abstractmethod
    def recommend(self, destinations, month, budget, days, travelers): ...
