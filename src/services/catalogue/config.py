import json
import logging
import redis
from src.config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VendorConfig:
    client = None
    config = None
    source = Config.SOURCE

    @staticmethod
    def getClient():
        if not VendorConfig.client:
            VendorConfig.client = redis.Redis(
                host=Config.REDIS_CONFIG_HOST,
                port=Config.REDIS_CONFIG_PORT,
                username=Config.REDIS_CONFIG_USERNAME,
                password=Config.REDIS_CONFIG_PASSWORD,
                decode_responses=True
            )

        return VendorConfig.client

    @staticmethod
    def getConfig():
        if not VendorConfig.client:
            VendorConfig.getClient()

        if not VendorConfig.config:
            vendor_config_str = VendorConfig.client.execute_command('JSON.GET', 'vds', '.')
            try:
                VendorConfig.config = json.loads(vendor_config_str)
            except TypeError as error:
                VendorConfig.config = list()

                logger.error(f"No Configurations Found in Redis, Message: {error}")

        return VendorConfig.config

    def verify_source(self, vendor_name):
        if not VendorConfig.config:
            VendorConfig.getConfig()

        for vd in VendorConfig.config:
            if vd['id'] == vendor_name and vd.get('source', '') == self.source:
                return True

        return False

    def get_vendor_idn(self, vendor_name):
        """
            Get Vendor IDN corresponding to vendor id if finds else return NONE
        """
        if not VendorConfig.config:
            VendorConfig.getConfig()

        for vd in VendorConfig.config:
            if vd['id'] == vendor_name:
                return vd['idn']

        return None

