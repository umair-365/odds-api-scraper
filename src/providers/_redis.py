import redis
from src.config import Config


class RedisProvider:

    @classmethod
    def getClient(self):
        self.client = redis.Redis(
            host=Config.REDIS_SERVICE_BUS_HOST,
            port=Config.REDIS_SERVICE_BUS_PORT,
            username=Config.REDIS_SERVICE_BUS_USERNAME,
            password=Config.REDIS_SERVICE_BUS_PASSWORD,
            decode_responses=True
        )

        return self.client