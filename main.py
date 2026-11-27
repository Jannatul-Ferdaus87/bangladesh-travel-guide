"""A simple terminal guide for planning trips around Bangladesh."""
import sys
from pathlib import Path
from travel_guide.services import (MONTHS, DestinationCatalog, TransportCostCalculator,
    HotelCostCalculator, SeasonGuide, TripSuggestionService, TravelPlanner)

DESTINATIONS_FILE = Path(__file__).parent / "travel_guide" / "destinations.json"


def ask_number(message, minimum, maximum):
    while True:
        try:
            value = int(input(message).strip())
            if minimum <= value <= maximum:
                return value
        except ValueError:
            pass
        print(f"Please enter a number from {minimum} to {maximum}.")


def show_places(places):
    if not places:
        print("No destinations matched your search.")
        return
    print("\nAvailable destinations:")
    for place in places:
        print(f"  {place['id']:>2}. {place['name']:<22} | {place['category']:<9} | {place['district']}")


def show_details(place):
    print("\n" + "=" * 62)
    print(place["name"].upper())
    print("=" * 62)
    print("District / division:", f"{place['district']} / {place['division']}")
    print("Famous for:", place["famous_for"])
    print("Places to see:", ", ".join(place["attractions"]))
    print("Foods to try:", ", ".join(place["foods"]))
    print("Good months:", ", ".join(MONTHS[x-1] for x in place["good_months"]))
    print("Recommended duration:", place["suggested_days"], "day(s)")
    print("From Dhaka (approx. route distance):", place["distance_from_dhaka_km"], "km")
    print("Travel options:", ", ".join(place["transport_options"]))
    minimum_fare, maximum_fare = place["transport_roundtrip_bdt"]
    print(f"Illustrative round-trip travel/person: BDT {minimum_fare:,} - {maximum_fare:,}")
    for hotel_type, (minimum_rate, maximum_rate) in place["hotel_per_room_bdt"].items():
        print(f"Illustrative {hotel_type} room/night: BDT {minimum_rate:,} - {maximum_rate:,}")
    print("Travel note:", place["note"])
    if place.get("special_access"):
        print("ACCESS ALERT:", place["special_access"])
    print("Source:", place["source"])
    print("NOTE: Cost bands and distances are sample planning assumptions, NOT live quotes.")


def show_quote(estimate):
    print(f"\nTrip estimate: {estimate.destination} | {estimate.days} day(s) | {estimate.travelers} person(s)")
    for label, minimum_cost, maximum_cost in [
        ("Round-trip transport", estimate.transport_low, estimate.transport_high),
        ("Hotel", estimate.hotel_low, estimate.hotel_high),
        ("Food", estimate.food_low, estimate.food_high),
        ("Local travel", estimate.local_low, estimate.local_high)]:
        print(f"  {label:<23} BDT {minimum_cost:>6,} - {maximum_cost:>6,}")
    print(f"  {'TOTAL':<23} BDT {estimate.minimum:>6,} - {estimate.maximum:>6,}")
    print("Assumptions: departing from Dhaka; 2 people share a room; nights = days - 1.")
    print("Not included: tickets, tours, permits, emergency costs, holiday surcharges.")
    print("All prices are illustrative, not current operator/hotel quotes.")


def start():
    repository = DestinationCatalog(DESTINATIONS_FILE)
    transport = TransportCostCalculator()
    hotels = HotelCostCalculator()
    guide = TravelPlanner(repository, transport, hotels, SeasonGuide(),
                        TripSuggestionService(transport, hotels))
    print("\nBangladesh Travel Guide")
    print("Find places to visit, local food to try, and sample trip costs.")
    while True:
        print("\n1. List destinations\n2. Search by name / region / attraction")
        print("3. Destination details\n4. Estimate trip budget")
        print("5. Suggest places for my budget and month\n0. Exit")
        menu_choice = input("Choose an option: ").strip()
        if menu_choice == "0":
            print("Thanks for using Bangladesh Travel Guide. Have a good trip!")
            return
        elif menu_choice == "1":
            show_places(repository.all())
        elif menu_choice == "2":
            show_places(repository.find(input("Search: ")))
        elif menu_choice in ("3", "4"):
            show_places(repository.all())
            destination_id = ask_number("Destination number: ", 1, len(repository.all()))
            place = repository.by_id(destination_id)
            if menu_choice == "3":
                show_details(place)
            else:
                days = ask_number("Number of days (1-14): ", 1, 14)
                travelers = ask_number("Travelers (1-20): ", 1, 20)
                style = "midrange" if input("Hotel: budget/midrange [budget]: ").strip().lower() == "midrange" else "budget"
                show_quote(guide.quote(place, days, travelers, style))
        elif menu_choice == "5":
            month = ask_number("Month (1-12): ", 1, 12)
            budget = ask_number("Total budget (BDT): ", 1, 10000000)
            days = ask_number("Days (1-14): ", 1, 14)
            travelers = ask_number("Travelers (1-20): ", 1, 20)
            suggestions = guide.recommender.recommend(repository.all(), month, budget, days, travelers)
            print("\nSuggested places (heuristic ranking, not visitor ratings):")
            for score, minimum_cost, maximum_cost, place in suggestions[:7]:
                within = "within sample low estimate" if minimum_cost <= budget else "over budget"
                print(f"  {place['name']:<21} BDT {minimum_cost:,}-{maximum_cost:,} | {within}")
            print("Ranking favors a suitable month and budget. It is not a quality or popularity score.")
        else:
            print("Please choose a valid menu option.")


if __name__ == "__main__":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        start()
    except (KeyboardInterrupt, EOFError):
        print("\nSession closed.")
