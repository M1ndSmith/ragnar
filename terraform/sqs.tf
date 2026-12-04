resource "aws_sqs_queue" "ingest_dlq" {
  name = "ragnar-ingest-dlq"
}

resource "aws_sqs_queue" "ingest" {
  name = "ragnar-ingest"

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.ingest_dlq.arn
    maxReceiveCount     = 5
  })
}
