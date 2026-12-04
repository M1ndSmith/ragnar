resource "aws_dynamodb_table" "ragnar" {
  name         = "ragnar-items"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"

  attribute {
    name = "pk"
    type = "S"
  }
}
