resource "aws_ecs_cluster" "ragnar" {
  name = "ragnar-cluster"
}

resource "aws_ecs_task_definition" "ragnar" {
  family                   = "ragnar"
  requires_compatibilities = ["EC2"]
  network_mode             = "bridge"
  cpu                      = "256"
  memory                   = "512"

  container_definitions = jsonencode([{
    name      = "api"
    image     = "ragnar-repository:local"
    essential = true
    portMappings = [{
      containerPort = 8000
    }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.ragnar.name
        awslogs-region        = "us-east-1"
        awslogs-stream-prefix = "api"
      }
    }
  }])
}

