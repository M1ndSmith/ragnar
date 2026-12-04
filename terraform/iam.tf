resource "aws_iam_role" "ragnar" {
  name = "ragnar-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = [
          "lambda.amazonaws.com",
          "states.amazonaws.com",
          "firehose.amazonaws.com",
          "codebuild.amazonaws.com",
          "cloudtrail.amazonaws.com",
          "config.amazonaws.com",
          "eks.amazonaws.com",
          "ecs-tasks.amazonaws.com",
          "ec2.amazonaws.com",
          "pipes.amazonaws.com",
          "airflow.amazonaws.com",
          "bedrock.amazonaws.com",
        ]
      }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "ragnar" {
  name = "ragnar-desk"
  role = aws_iam_role.ragnar.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.documents.arn,
          "${aws_s3_bucket.documents.arn}/*",
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
        Resource = [aws_sqs_queue.ingest.arn, aws_sqs_queue.ingest_dlq.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.ragnar.arn}:*"
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = aws_secretsmanager_secret.ragnar.arn
      },
    ]
  })
}
