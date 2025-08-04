import time
import requests
import copy
from src.config import Config
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OddsApi:

    API_KEY = Config.ODDS_API_KEY
    BASE_URL = Config.ODDS_API_BASE_URL
    data = list()
    available_regions = ['us', 'us2', 'uk', 'eu', 'au']

    # we have hard coded h2h. spreads, totals markets to increase efficiency and reduce number of odds-api request cost
    # that why those markets are not in required_markets list
    required_markets = [
        'alternate_spreads', 'alternate_totals', 'btts', 'draw_no_bet', 'h2h_3_way', 'team_totals',
        'alternate_team_totals',
    ]

    sport_specific_markets = {
        'ice hockey': ['h2h_p1', 'h2h_p2', 'h2h_p3', 'spreads_p1', 'spreads_p2', 'spreads_p3', 'totals_p1', 'totals_p2',
                       'totals_p3'],

        'baseball': ['h2h_1st_1_innings', 'h2h_1st_3_innings', 'h2h_1st_5_innings', 'h2h_1st_7_innings',
                     'h2h_3_way_1st_1_innings', 'h2h_3_way_1st_3_innings', 'h2h_3_way_1st_5_innings',
                     'h2h_3_way_1st_7_innings', 'spreads_1st_1_innings', 'spreads_1st_3_innings',
                     'spreads_1st_5_innings', 'spreads_1st_7_innings', 'alternate_spreads_1st_1_innings',
                     'alternate_spreads_1st_3_innings', 'alternate_spreads_1st_5_innings',
                     'alternate_spreads_1st_7_innings', 'totals_1st_1_innings', 'totals_1st_3_innings',
                     'totals_1st_5_innings', 'totals_1st_7_innings', 'alternate_totals_1st_1_innings',
                     'alternate_totals_1st_3_innings', 'alternate_totals_1st_5_innings',
                     'alternate_totals_1st_7_innings'],

        'general': ['h2h_q1', 'h2h_q2', 'h2h_q3', 'h2h_q4', 'h2h_h1', 'h2h_h2', 'spreads_q1', 'spreads_q2',
                    'spreads_q3', 'spreads_q4', 'spreads_h1', 'spreads_h2', 'alternate_spreads_q1',
                    'alternate_spreads_h1', 'totals_q1', 'totals_q2', 'totals_q3', 'totals_q4', 'totals_h1',
                    'totals_h2', 'alternate_totals_q1', 'alternate_totals_h1', 'team_totals_h1', 'team_totals_h2',
                    'team_totals_q1', 'team_totals_q2', 'team_totals_q3', 'team_totals_q4', 'alternate_team_totals_h1',
                    'alternate_team_totals_h2']
    }

    has_request_quota = True

    def __init__(self):
        self.leagues_info = self.parse_leagues()

    def check_request_quota(self, response_headers):
        """
            check requests quota we have left in our account.
            Returns TRUE if quota is above 1000 else FALSE
        """

        remaining_requests = int(response_headers.get('X-Requests-Remaining', 0))
        if remaining_requests > 1000:
            return True

        logger.warning(f'Please Upgrade Your Subscription. You have {remaining_requests} Requests Remaining.')
        self.has_request_quota = False
        return False

    def parse_leagues(self):
        """
            Fetch all sports and their leagues and KEYS available on ODDS-API.
        """

        leagues_info = list()
        url = self.BASE_URL + '/v4/sports/?apiKey={}'.format(self.API_KEY)
        sport_response = requests.get(url=url)

        if sport_response.status_code == 200:
            if self.check_request_quota(sport_response.headers):
                all_sports = sport_response.json()
                for sport in all_sports:

                    if 'winner' not in sport['key']:  # skip outright
                        leagues_info.append({
                            'sport_name': sport['group'],
                            'league_name': sport['description'],
                            'league_key': sport['key'],
                            'league_sh': sport['title']
                        })

        else:
            logger.error(f"Got Error, Message: {sport_response.text}, URL: {url}")

        return leagues_info

    def get_matches(self, event_info):
        """
            Fetch all matches for a league and its three hard coded markets h2h, spreads, totals
        """
        all_matches = dict()

        league_key = event_info['league_key']
        for region in self.available_regions:
            url = self.BASE_URL + '/v4/sports/{}/odds?regions={}&apiKey={}&markets=spreads,h2h,totals'.format(league_key, region, self.API_KEY)

            if self.has_request_quota:

                # Retry 5 times if we didn't get success response
                retry_count = 0
                while retry_count < 5:
                    match_response = requests.get(url)
                    if match_response.status_code == 200:
                        break

                    # Too many requests
                    if match_response.status_code == 429:
                        time.sleep(2)
                        logger.warning(f"Message: {match_response.text}, URL: {url}")
                    else:
                        logger.error(f"Got Error, Message: {match_response.text}, URL: {url}")
                    retry_count += 1

                if match_response.status_code == 200 and self.check_request_quota(match_response.headers):

                    matches = match_response.json()
                    for match in matches:
                        match_id = match['id']

                        if match_id not in all_matches.keys():
                            all_matches[match_id] = dict()

                            event_info = copy.deepcopy(event_info)
                            event_info['match_id'] = match_id
                            event_info['home_team'] = match["home_team"]
                            event_info['away_team'] = match["away_team"]

                            # Parse the original string with the 'Z' format
                            parsed_date = datetime.strptime(match["commence_time"], '%Y-%m-%dT%H:%M:%SZ')

                            # Convert the datetime object to the desired format
                            formatted_date = parsed_date.strftime('%Y-%m-%dT%H:%M:%S%z')
                            event_info['time'] = formatted_date

                            all_matches[match_id] = event_info
                            all_matches[match_id]['bookmakers'] = list()

                        all_matches[match_id]['bookmakers'] += match['bookmakers']

        return all_matches

    @staticmethod
    def merge_bookies(event, bookies_list):
        """
            Compare bookmakers from event object and bookie_list. And merge odds from them.
            And return updated event object
        """
        for bookie in event['bookmakers']:
            bookie_name = bookie['key']
            markets = [v['markets'] for v in bookies_list if v['key'] == bookie_name]
            if markets:
                bookie['markets'] += markets[0]

        return event

    def get_markets_by_bookies(self, event_info):
        """
            Fetch All Markets from Available list of vendors in event_info['bookmakers']
        """

        league_key = event_info['league_key']
        match_id = event_info['match_id']
        sport_name = event_info['sport_name']

        # Get Markets List based on sport
        if self.sport_specific_markets.get(sport_name.lower(), ''):
            markets = ','.join(self.required_markets + self.sport_specific_markets.get(sport_name.lower()))
        else:
            markets = ','.join(self.required_markets + self.sport_specific_markets['general'])

        # available bookmakers name for this event
        all_bookmakers = [v['key'] for v in event_info['bookmakers']]

        # all markets info for each bookmaker
        bookmakers_with_all_markets = list()

        # fetch rest of markets for given bookmakers
        for bookmaker_batch in range(0, len(all_bookmakers), 10):
            bookmakers_keys = ','.join(all_bookmakers[bookmaker_batch: bookmaker_batch+10])
            get_odds_url = self.BASE_URL + '/v4/sports/{}/events/{}/odds?apiKey={}&markets={}&bookmakers={}'.format(league_key, match_id, self.API_KEY, markets, bookmakers_keys)

            # Retry 5 times if we didn't get success response
            retry_count = 0
            while retry_count < 5:
                markets_response = requests.get(get_odds_url)

                if markets_response.status_code == 200:
                    break

                # Too many requests
                if markets_response.status_code == 429:
                    time.sleep(2)
                    logger.warning(f"Message: {markets_response.text}, URL: {get_odds_url}")
                else:
                    logger.error(f"Got Error, Message: {markets_response.text}, URL: {get_odds_url}")
                retry_count += 1

            if markets_response.status_code and self.check_request_quota(markets_response.headers):
                bookmakers = markets_response.json()['bookmakers']
                if bookmakers:
                    bookmakers_with_all_markets += bookmakers

        # merge event_info bookie's markets and bookmakers_list's markets
        event_info = self.merge_bookies(event_info, bookmakers_with_all_markets)

        return event_info

    def parse_odds(self, markets, home_team, away_team):
        """
            It Accepts Bookmakers Markets, Home Team, Away Team
            And Parse Event Odds of That Match and Returns Odds
        """
        prices = dict()
        for market in markets:
            market_key = market['key']
            prices[market_key] = dict()
            for outcome in market['outcomes']:

                ots_key = outcome['name']
                if home_team in ots_key:
                    ots_key = ots_key.replace(home_team, '1')
                if away_team in ots_key:
                    ots_key = ots_key.replace(away_team, '2')

                handicap = 'null'
                if outcome.get('point'):
                    handicap = outcome['point']
                    if ots_key == '2':
                        handicap = handicap * -1

                if handicap not in prices[market_key].keys():
                    prices[market_key][handicap] = dict()

                prices[market_key][handicap][ots_key] = outcome['price']

        return prices

