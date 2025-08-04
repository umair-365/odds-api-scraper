from src.libs.sqs.extractor import SNSExtractorSender

if __name__ == '__main__':
    odds_obj = SNSExtractorSender()
    odds_obj.start()
