import os
import time
import uuid

import boto3

topicARN = os.environ["TOPIC_ARN"]
'''
Add the SNS topic ARN and the DynamoDB table name to an env.
'''
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
sns=boto3.client("sns")

def send_alert(subject,message):
    try:
        sns.publish(TopicARN=topicARN,Subject=subject,Message=message)
    except Exception:
        print("Exception has occured",Exception)


