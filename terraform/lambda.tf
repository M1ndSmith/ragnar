data "archive_file" "handler" {
  type        = "zip"
  output_path = "${path.module}/files/handler.zip"

  source {
    content  = "def handler(event, context):\n    return {\"ok\": True}\n"
    filename = "handler.py"
  }
}

resource "aws_lambda_function" "ragnar" {
  function_name    = "ragnar-function"
  role             = aws_iam_role.ragnar.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.handler.output_path
  source_code_hash = data.archive_file.handler.output_base64sha256
}
