resource "aws_db_parameter_group" "ragnar" {
  name        = "ragnar-postgres"
  family      = "postgres16"
  description = "RAGnar postgres parameters"
}

resource "aws_db_instance" "ragnar" {
  identifier           = "ragnar"
  engine               = "postgres"
  engine_version       = "16"
  instance_class       = "db.t3.micro"
  allocated_storage    = 5
  db_name              = "ragnar"
  username             = "ragnar"
  password             = "ragnar-local"
  parameter_group_name = aws_db_parameter_group.ragnar.name
  skip_final_snapshot  = true
  publicly_accessible  = false

  timeouts {
    create = "2m"
  }
}
