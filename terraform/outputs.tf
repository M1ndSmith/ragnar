output "resources" {
  description = "Name or URL of each desk object this blueprint created."
  value = {
    s3             = aws_s3_bucket.documents.bucket
    sqs            = aws_sqs_queue.ingest.url
    secretsmanager = aws_secretsmanager_secret.ragnar.name
    logs           = aws_cloudwatch_log_group.ragnar.name
    iam            = aws_iam_role.ragnar.name
    ecr            = aws_ecr_repository.ragnar.name
    ecs            = aws_ecs_task_definition.ragnar.family
    rds            = aws_db_instance.ragnar.identifier
    dynamodb       = aws_dynamodb_table.ragnar.name
    sns            = aws_sns_topic.ragnar.name
    kms            = aws_kms_key.ragnar.id
    lambda         = aws_lambda_function.ragnar.function_name
  }
}
