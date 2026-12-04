resource "aws_secretsmanager_secret" "ragnar" {
  name = "ragnar-secret"
}

resource "aws_secretsmanager_secret_version" "ragnar" {
  secret_id     = aws_secretsmanager_secret.ragnar.id
  secret_string = "local-emulator"
}
