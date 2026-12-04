# Desk sketch

MiniStack runs in the same Compose file as Postgres, Qdrant, and Valkey. `make docker-up` and `make stack-up` start it on `http://127.0.0.1:4566`.

This directory then creates the AWS objects for that emulator:

- S3 bucket `ragnar-documents`, with versioning and a public-access block
- SQS queue `ragnar-ingest` and its dead-letter queue
- Secrets Manager secret `ragnar-secret`
- CloudWatch log group `ragnar` and stream `api`
- IAM role `ragnar-role` and a desk policy
- ECR repository `ragnar-repository`
- ECS cluster `ragnar-cluster` and task definition `ragnar`
- RDS Postgres instance `ragnar`
- DynamoDB table `ragnar-items`
- SNS topic `ragnar-events`
- KMS key
- Lambda function `ragnar-function`

Apply does not start the RAGnar API. The API still uses the Postgres, Qdrant, and Valkey containers, and the model stays where it is. The RDS instance is an emulator object. It does not replace the `db` service.

## Apply

Terraform is the user binary at `~/.local/bin/terraform`. The emulator credentials are `test` / `test`.

```bash
make docker-up
cd ragnar/terraform
terraform init
terraform apply
```

`providers.tf` sends these service endpoints to MiniStack, turns on path-style S3, and skips the real AWS credential, metadata, and account checks.

## A real AWS account

Delete the `endpoints` block, the three `skip_*` flags, and the `test` keys. Set a real region and a normal credential source. Replace the secret value and the database password before that apply. The database instance is the smallest Postgres shape. MiniStack's create-service reply omits the network block, and the AWS provider crashes while reading it, so this sketch stops at the task definition.

`ministack-result.md` records what the local apply created.
