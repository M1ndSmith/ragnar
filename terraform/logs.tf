resource "aws_cloudwatch_log_group" "ragnar" {
  name = "ragnar"
}

resource "aws_cloudwatch_log_stream" "api" {
  name           = "api"
  log_group_name = aws_cloudwatch_log_group.ragnar.name
}
