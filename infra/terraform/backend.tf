terraform {
  backend "s3" {
    bucket       = "rawg-terraform-state-640721113748-us-east-1"
    key          = "rawg-pipeline/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
