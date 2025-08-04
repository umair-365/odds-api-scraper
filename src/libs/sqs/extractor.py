import json
import time
import signal
import threading
import logging
from src.config import Config
from src.providers._redis import RedisProvider
from src.services.catalogue.config import VendorConfig
from src.providers.sqs import SQSProvider
from src.providers.sns import SNSProvider
from src.services.odds_api.api_manager import fetch_events
from src.utils.helper import generate_custom_key
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SNSExtractorSender:
    source = 'odds-api'
    category = 'odds'

    def __init__(self):
        self.region_name = Config.AWS_REGION
        self.topic_arn = Config.SNS_TOPIC_ARN
        self.shutdown_flag = threading.Event()
        self.redisClient = RedisProvider.getClient()
        self.sqs = SQSProvider.getClient()
        self.sns = SNSProvider.getClient()
        self.queue_url = Config.SQS_QUEUE_URL

        self.vendor_config = VendorConfig()
        self.redisDataTTL = 1 * 24 * 60 * 60
        self.source = Config.SOURCE

    def process_message(self, message):
        try:
            # Add your message processing logic here
            logger.info(f" Processing message: {message['Body']}")
            try:
                body_str = message['Body']
                try:
                    body = json.loads(body_str)
                except json.JSONDecodeError as e:
                    logger.error(
                        f"JSONDecodeError: Failed to decode message body: {body_str}. Error: {e}")
                    return

                # Extract the actual message from the SNS payload
                sns_message_str = body.get('Message', '{}')

                try:
                    start_message = json.loads(sns_message_str)
                except json.JSONDecodeError as e:
                    logging.error(
                        f"JSONDecodeError: Failed to decode SNS message: {sns_message_str}. Error: {e}")
                    return

                if start_message.get('action', '') == 'start':
                    all_events = fetch_events()
                    for vendor in all_events:
                        vendor_idn = self.vendor_config.get_vendor_idn(vendor)

                        if self.vendor_config.verify_source(vendor) and vendor_idn:
                            vendor_data = all_events[vendor]

                            redis_event = {
                                'events': vendor_data,
                                'source': self.source,
                                'category': self.category,
                                'createdAt': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S%z'),
                                'vendor': {
                                    'vdId': vendor,
                                    'vdIdn': vendor_idn,
                                }
                            }
                            extracted_data = json.dumps(redis_event)
                            unique_key = f'etl/{self.source}/{self.category}/' + generate_custom_key()
                            self.redisClient.execute_command('JSON.SET', unique_key, '.', extracted_data)
                            self.redisClient.expire(unique_key, self.redisDataTTL)

                            sns_message_obj = {
                                'key': unique_key,
                                'vdId': vendor,
                                'vdIdn': vendor_idn
                            }

                            sns_sender_message = {
                                'payload': [
                                    sns_message_obj
                                ]
                            }

                            # Publish Event to SNS Service
                            self.sns.publish(
                                TopicArn=self.topic_arn,
                                Message=json.dumps(sns_sender_message),
                            )
                else:
                    logger.error(f"Invalid Action Is Given")

            except Exception as e:
                logger.error(f"Error processing message: {e}")

            self.sqs.delete_message(
                QueueUrl=self.queue_url,
                ReceiptHandle=message['ReceiptHandle']
            )
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def health_check(self):
        while not self.shutdown_flag.is_set():
            # Add your health check logic here
            logger.info(" Health check: OK")
            time.sleep(60)  # Health check interval

    def graceful_shutdown(self, signum, frame):
        logger.info(" Received shutdown signal, shutting down gracefully...")
        self.shutdown_flag.set()

    def listen_to_sqs(self):
        while not self.shutdown_flag.is_set():
            try:
                # Receive message from SQS queue with long polling
                response = self.sqs.receive_message(
                    QueueUrl=self.queue_url,
                    MaxNumberOfMessages=10,
                    WaitTimeSeconds=20
                )

                messages = response.get('Messages', [])

                if messages:
                    for message in messages:
                        self.process_message(message)
                else:
                    logger.info(" No messages received. Continuing to poll.")

            except Exception as e:
                logger.info(f" An error occurred: {e}")

    def start(self):
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.graceful_shutdown)
        signal.signal(signal.SIGTERM, self.graceful_shutdown)

        # Start health check thread
        health_check_thread = threading.Thread(target=self.health_check)
        health_check_thread.start()

        try:
            # Start listening to SQS
            self.listen_to_sqs()
        finally:
            logger.info("Shutting down gracefully...")
            self.shutdown_flag.set()
            health_check_thread.join()
            logger.info("Shutdown complete.")