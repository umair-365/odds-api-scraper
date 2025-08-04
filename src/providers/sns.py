import boto3
from src.config import Config


class SNSProvider:

    @classmethod
    def getClient(self):
        self.sns = boto3.client(
            'sqs',
            region_name=Config.AWS_REGION,
            aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY
        )
        return self.sns