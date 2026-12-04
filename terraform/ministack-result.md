# MiniStack apply result

MiniStack `1.5.26` (light) is the Compose service `ministack`, published on `127.0.0.1:4566`. Terraform `1.17.3` and AWS provider `5.100.0` created these objects, and a later read returned each one.

| Service | Object |
| --- | --- |
| S3 | bucket `ragnar-documents`, versioning on, public access blocked |
| SQS | `http://localhost:4566/000000000000/ragnar-ingest` and dead-letter queue `ragnar-ingest-dlq` |
| Secrets Manager | secret `ragnar-secret` |
| CloudWatch Logs | log group `ragnar`, stream `api` |
| IAM | role `ragnar-role`, policy `ragnar-desk` |
| ECR | repository `ragnar-repository` |
| ECS | cluster `ragnar-cluster`, task definition `ragnar` |
| RDS | Postgres instance `ragnar` and parameter group `ragnar-postgres` |
| DynamoDB | table `ragnar-items` |
| SNS | topic `ragnar-events` |
| KMS | key `12fba99b-8e66-4986-9ae2-7ab34b010d54` |
| Lambda | function `ragnar-function` |

MiniStack accepted an ECS service create, then left the network block out of the reply. The AWS provider crashed while reading that reply, so the sketch keeps the task definition and does not declare a service.

The API still uses the Postgres, Qdrant, and Valkey containers. The RDS instance is only an emulator object.
