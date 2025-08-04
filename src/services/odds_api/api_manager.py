from src.api.oddsapi import OddsApi
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OddsAPIProcessor:
    """
    A class to handle fetching and processing odds data from the OddsApi.
    """

    def __init__(self):
        self.odds_api = OddsApi()
        self.all_data = dict()

    def fetch_and_process_odds_data(self):
        """
        Fetches odds data from the API and processes it into a structured format.
        """

        all_matches = self.fetch_all_matches()
        self._fetch_and_process_matches(all_matches)

        return self.all_data

    def fetch_all_matches(self):
        """
            Fetching All matches at once so we can do threading effectively
        """
        all_matches = dict()
        leagues_info = self.odds_api.leagues_info

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(self.odds_api.get_matches, league) for league in leagues_info]

            # As each future completes, access the matches
            for future in as_completed(futures):
                try:
                    matches = future.result()  # Get the result of the future
                    all_matches.update(matches)
                except Exception as e:
                    logger.error(f"Exception occurred: {e}")

        return all_matches

    def _fetch_and_process_matches(self, matches):
        """
            Processes all matches and fetches all markets for all available bookies
        """
        all_matches_with_bookies = list()

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(self.odds_api.get_markets_by_bookies, match) for match in matches.values()]

            # As each future completes, access the matches
            for future in as_completed(futures):
                try:
                    match_info = future.result()  # Get the result of the future
                    all_matches_with_bookies.append(match_info)
                except Exception as e:
                    logger.error(f"Exception occurred: {e}")

        # parse all matches
        for match in all_matches_with_bookies:
            self._parse_bookmakers(match)

    def _parse_bookmakers(self, bookmakers):
        """
        Processes odds data for each bookmaker in the match.
        """
        sport = bookmakers['sport_name']
        home_team = bookmakers['home_team']
        away_team = bookmakers['away_team']
        match_time = bookmakers['time']

        for bookmaker in bookmakers['bookmakers']:
            bookie_name = bookmaker['key']
            self._initialize_bookmaker_structure(bookie_name)
            prices = self.odds_api.parse_odds(bookmaker['markets'], bookmakers['home_team'], bookmakers['away_team'])
            self.all_data[bookie_name].append({
                "sport": sport,
                "competitor1": home_team,
                "competitor2": away_team,
                "timestamp": match_time,
                "prices": prices,
            })

        logger.info(f"Sport: {sport}, Key: {home_team}--vs--{away_team} is processed")

    def _initialize_bookmaker_structure(self, bookie_name):
        """
        Initializes the dictionary structure for each new bookmaker
        """
        if bookie_name not in self.all_data:
            self.all_data[bookie_name] = list()


def fetch_events():
    # Create an instance of the OddsDataProcessor and fetch/process odds data.
    odds_processor = OddsAPIProcessor()
    _processed_data = odds_processor.fetch_and_process_odds_data()

    return _processed_data
