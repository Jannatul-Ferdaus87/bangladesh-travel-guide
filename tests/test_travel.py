import unittest
from pathlib import Path
from travel_guide.services import (DestinationCatalog, TransportCostCalculator,
    HotelCostCalculator, SeasonGuide, TripSuggestionService, TravelPlanner)

ROOT = Path(__file__).resolve().parents[1]


class TravelPlannerTests(unittest.TestCase):
    def setUp(self):
        self.repo = DestinationCatalog(ROOT / 'travel_guide' / 'destinations.json')
        self.transport = TransportCostCalculator()
        self.hotel = HotelCostCalculator()
        self.season = SeasonGuide()
        self.recommender = TripSuggestionService(self.transport, self.hotel)
        self.guide = TravelPlanner(self.repo, self.transport, self.hotel, self.season, self.recommender)
        self.cox = self.repo.by_id(1)

    def test_destinations_loaded(self):
        self.assertEqual(len(self.repo.all()), 5)

    def test_search_case_insensitive(self):
        self.assertEqual(self.repo.find('COX')[0]['id'], 1)

    def test_search_by_attraction(self):
        self.assertTrue(any(p['name'] == 'Srimangal' for p in self.repo.find('Lawachara')))

    def test_search_empty_gives_all(self):
        self.assertEqual(len(self.repo.find('')), 5)

    def test_unknown_place(self):
        self.assertIsNone(self.repo.by_id(999))

    def test_season_matches(self):
        self.assertIn('Good', self.season.advise(self.cox, 12))

    def test_invalid_month_rejected(self):
        with self.assertRaises(ValueError):
            self.season.advise(self.cox, 13)

    def test_transport_scales_by_travelers(self):
        self.assertEqual(self.transport.estimate(self.cox, 2)[0], 3600)

    def test_room_sharing(self):
        self.assertEqual(self.hotel.estimate(self.cox, 1, 3, 'budget')[0], 2400)

    def test_budget_and_midrange(self):
        self.assertGreater(self.hotel.estimate(self.cox, 2, 2, 'midrange')[0], self.hotel.estimate(self.cox, 2, 2, 'budget')[0])

    def test_quote_includes_components(self):
        quote = self.guide.quote(self.cox, 3, 2)
        self.assertEqual(quote.minimum, quote.transport_low + quote.hotel_low + quote.food_low + quote.local_low)
        self.assertGreaterEqual(quote.maximum, quote.minimum)

    def test_day_one_has_zero_hotel_nights(self):
        quote = self.guide.quote(self.cox, 1, 1)
        self.assertEqual(quote.hotel_low, 0)

    def test_invalid_travelers_rejected(self):
        with self.assertRaises(ValueError):
            self.guide.quote(self.cox, 2, 0)

    def test_recommendation_sorted(self):
        results = self.recommender.recommend(self.repo.all(), 12, 12000, 2, 1)
        self.assertEqual(results, sorted(results, key=lambda x: (-x[0], x[1], x[3]['name'])))

    def test_recommendations_include_only_available_destinations(self):
        places = [result[-1]["name"] for result in self.recommender.recommend(self.repo.all(), 12, 100000, 3, 2)]
        self.assertEqual(set(places), {place["name"] for place in self.repo.all()})

    def test_unknown_hotel_style(self):
        with self.assertRaises(ValueError):
            self.hotel.estimate(self.cox, 2, 1, 'luxury')


if __name__ == '__main__':
    unittest.main()
