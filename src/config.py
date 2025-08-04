from dotenv import load_dotenv
import os

load_dotenv()


class Config:
    ODDS_API_KEY = os.getenv('ODDS_API_KEY')
    ODDS_API_BASE_URL = 'https://api.the-odds-api.com'
    SOURCE = 'odd-api'

    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_REGION = os.getenv('AWS_REGION')
    SNS_TOPIC_ARN = os.getenv('SNS_TOPIC_ARN')
    SQS_QUEUE_URL = os.getenv('SQS_QUEUE_URL')

    REDIS_SERVICE_BUS_HOST = os.getenv('REDIS_SERVICE_BUS_HOST')
    REDIS_SERVICE_BUS_PORT = int(os.getenv('REDIS_SERVICE_BUS_PORT'))
    REDIS_SERVICE_BUS_USERNAME = int = os.getenv('REDIS_SERVICE_BUS_USERNAME')
    REDIS_SERVICE_BUS_PASSWORD = int = os.getenv('REDIS_SERVICE_BUS_PASSWORD')

    REDIS_CONFIG_HOST = os.getenv('REDIS_CONFIG_HOST')
    REDIS_CONFIG_PORT = os.getenv('REDIS_CONFIG_PORT')
    REDIS_CONFIG_USERNAME = os.getenv('REDIS_CONFIG_USERNAME')
    REDIS_CONFIG_PASSWORD = os.getenv('REDIS_CONFIG_PASSWORD')